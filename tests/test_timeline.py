"""Tests for the session timeline and the rendered audio manifest.

    python3 -m unittest discover tests
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import script  # noqa: E402

CHARS_PER_SECOND = 12.5  # close to the rendered voice, with sentence pauses


def estimate(chars_per_second=CHARS_PER_SECOND):
    return {c["text"]: len(c["text"]) / chars_per_second for c in script.CUES}


class TimelineTests(unittest.TestCase):
    def test_every_length_fits_and_ends_on_time(self):
        secs = estimate()
        for m in script.SESSION_MINUTES:
            with self.subTest(minutes=m):
                plan = script.plan_timeline(m, secs)
                self.assertEqual(plan["duration"], m * 60)
                self.assertAlmostEqual(plan["end_bell_at"], plan["bells"][1], places=6)
                self.assertEqual(plan["bells"][0], 0.0)

    def test_lines_never_overlap_and_keep_their_minimum_gap(self):
        secs = estimate()
        gaps = {c["text"]: c["gap"] for c in script.CUES}
        for m in script.SESSION_MINUTES:
            plan = script.plan_timeline(m, secs)
            cues = plan["cues"]
            self.assertGreaterEqual(cues[0]["at"], script.START_LEAD)
            for a, b in zip(cues, cues[1:] + [None]):
                end = a["at"] + secs[a["text"]] + gaps[a["text"]]
                limit = b["at"] if b else plan["bells"][1]
                self.assertLessEqual(end, limit + 1e-6, f"{m} min: {a['text'][:30]}")

    def test_phases_run_in_order_from_zero(self):
        for m in script.SESSION_MINUTES:
            phases = script.plan_timeline(m, estimate())["phases"]
            self.assertEqual([p["name"] for p in phases], list(script.PHASES))
            self.assertEqual(phases[0]["at"], 0.0)
            ats = [p["at"] for p in phases]
            self.assertEqual(ats, sorted(ats))

    def test_longer_sessions_are_quieter_not_just_longer(self):
        secs = estimate()

        def speech_share(m):
            return sum(secs[c["text"]] for c in script.cues_for(m)) / (m * 60)
        shares = [speech_share(m) for m in script.SESSION_MINUTES]
        self.assertEqual(shares, sorted(shares, reverse=True))
        self.assertLess(speech_share(5), 0.75, "a 5-minute session should still have real silence")

    def test_min_and_max_minutes_filter_cues(self):
        five = {c["text"] for c in script.cues_for(5)}
        ten = {c["text"] for c in script.cues_for(10)}
        short_scan = next(c["text"] for c in script.CUES if c.get("max_minutes") == 5)
        long_only = next(c["text"] for c in script.CUES if c.get("min_minutes") == 30)
        self.assertIn(short_scan, five)
        self.assertNotIn(short_scan, ten)
        self.assertNotIn(long_only, ten)
        self.assertIn(long_only, {c["text"] for c in script.cues_for(30)})

    def test_too_much_speech_is_refused(self):
        with self.assertRaises(script.TimelineError):
            script.plan_timeline(5, estimate(chars_per_second=4))


class ManifestTests(unittest.TestCase):
    def test_manifest_lists_every_session_and_its_file(self):
        with open(os.path.join(ROOT, "audio", "sessions.json")) as f:
            manifest = json.load(f)
        for m in script.SESSION_MINUTES:
            with self.subTest(minutes=m):
                entry = manifest[str(m)]
                self.assertEqual(entry["duration"], m * 60)
                self.assertTrue(os.path.isfile(os.path.join(ROOT, entry["file"])), entry["file"])
                self.assertEqual([p["name"] for p in entry["phases"]], list(script.PHASES))


if __name__ == "__main__":
    unittest.main()
