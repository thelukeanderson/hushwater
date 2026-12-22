"""Tests for the session timeline, the scripts and the rendered audio manifest.

    python3 -m unittest discover tests
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import script  # noqa: E402

# Close to the rendered voice (about 135 words a minute with sentence pauses), rounded slower to be safe.
CHARS_PER_SECOND = 11.0


def estimate(chars_per_second=CHARS_PER_SECOND):
    return {t: len(t) / chars_per_second for t in script.all_texts()}


def every_session():
    for theme in script.THEMES:
        for minutes in script.SESSION_MINUTES:
            yield theme, minutes


class TimelineTests(unittest.TestCase):
    def test_every_session_fits_and_ends_on_time(self):
        secs = estimate()
        for theme, m in every_session():
            with self.subTest(theme=theme, minutes=m):
                plan = script.plan_timeline(theme, m, secs)
                self.assertEqual(plan["duration"], m * 60)
                self.assertAlmostEqual(plan["end_of_speech"], m * 60 - script.END_TAIL, places=6)
                self.assertEqual(plan["bells"][0], 0.0)

    def test_sleep_has_no_closing_bell_and_the_others_do(self):
        secs = estimate()
        for theme, m in every_session():
            bells = script.plan_timeline(theme, m, secs)["bells"]
            self.assertEqual(len(bells), 1 if theme == "sleep" else 2, theme)

    def test_lines_never_overlap_and_keep_their_minimum_gap(self):
        secs = estimate()
        gaps = {c["text"]: c["gap"] for t in script.THEMES.values() for c in t["cues"]}
        for theme, m in every_session():
            plan = script.plan_timeline(theme, m, secs)
            cues = plan["cues"]
            self.assertGreaterEqual(cues[0]["at"], script.START_LEAD)
            for a, b in zip(cues, cues[1:] + [None]):
                end = a["at"] + secs[a["text"]] + gaps[a["text"]]
                limit = b["at"] if b else m * 60 - script.END_TAIL
                self.assertLessEqual(end, limit + 1e-6, f"{theme} {m} min: {a['text'][:30]}")

    def test_phases_run_in_the_theme_order_from_zero(self):
        for theme, m in every_session():
            phases = script.plan_timeline(theme, m, estimate())["phases"]
            self.assertEqual(tuple(p["name"] for p in phases), script.THEMES[theme]["phases"], theme)
            self.assertEqual(phases[0]["at"], 0.0)
            ats = [p["at"] for p in phases]
            self.assertEqual(ats, sorted(ats))

    def test_longer_sessions_are_quieter_not_just_longer(self):
        secs = estimate()
        for theme in script.THEMES:
            def share(m):
                return sum(secs[c["text"]] for c in script.cues_for(theme, m)) / (m * 60)
            shares = [share(m) for m in script.SESSION_MINUTES]
            self.assertEqual(shares, sorted(shares, reverse=True), theme)
            self.assertLess(share(5), 0.6, f"{theme}: a 5-minute session should still have real silence")

    def test_min_and_max_minutes_filter_cues(self):
        five = {c["text"] for c in script.cues_for("calm", 5)}
        ten = {c["text"] for c in script.cues_for("calm", 10)}
        short_scan = next(c["text"] for c in script.CALM if c.get("max_minutes") == 5)
        long_only = next(c["text"] for c in script.CALM if c["min_minutes"] == 30)
        self.assertIn(short_scan, five)
        self.assertNotIn(short_scan, ten)
        self.assertNotIn(long_only, ten)
        self.assertIn(long_only, {c["text"] for c in script.cues_for("calm", 30)})

    def test_themes_differ_in_the_middle(self):
        middles = {k: {c["text"] for c in t["cues"]} - {c["text"] for c in script.ARRIVE + script.SETTLE + script.RETURN}
                   for k, t in script.THEMES.items()}
        keys = list(middles)
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                self.assertFalse(middles[a] & middles[b], f"{a} and {b} share theme-specific lines")

    def test_too_much_speech_is_refused(self):
        with self.assertRaises(script.TimelineError):
            script.plan_timeline("calm", 5, estimate(chars_per_second=4))


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "audio", "sessions.json")) as f:
            cls.manifest = json.load(f)

    def file_exists(self, url):
        self.assertRegex(url, r"\?v=[0-9a-f]{10}$", "every URL carries a content hash")
        self.assertTrue(os.path.isfile(os.path.join(ROOT, url.split("?")[0])), url)

    def test_manifest_offers_the_voices_in_build_order(self):
        with open(os.path.join(ROOT, "tools", "build_audio.py")) as f:
            build = f.read()
        self.assertTrue(self.manifest["voices"], "at least one voice")
        positions = [build.index(f'"{v}": dict(') for v in self.manifest["voices"]]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(list(self.manifest["themes"]), list(script.THEMES))

    def test_manifest_lists_every_session_and_its_file(self):
        for voice, v in self.manifest["voices"].items():
            self.assertTrue(v["title"] and v["accent"] and v["model"], voice)
            for theme, m in every_session():
                with self.subTest(voice=voice, theme=theme, minutes=m):
                    entry = v["sessions"][theme][str(m)]
                    self.assertEqual(entry["duration"], m * 60)
                    self.file_exists(entry["file"])
                    self.assertTrue(entry["file"].startswith(f"audio/{voice}/"), entry["file"])
                    self.assertEqual(tuple(p["name"] for p in entry["phases"]), script.THEMES[theme]["phases"])

    def test_the_app_offers_exactly_the_built_voices(self):
        import re
        with open(os.path.join(ROOT, "index.html")) as f:
            html = f.read()
        chips = re.findall(r'name="voice" value="([a-z_]+)"', html)
        self.assertEqual(chips, list(self.manifest["voices"]))
        for voice, v in self.manifest["voices"].items():
            self.assertIn(f"<b>{v['title']}</b><small>{v['accent']}</small>", html)

    def test_every_background_sound_has_three_levels(self):
        self.assertEqual(sorted(self.manifest["ambience"]), ["hum", "ocean", "rain"])
        for name, levels in self.manifest["ambience"].items():
            self.assertEqual(sorted(levels), ["1", "2", "3"], name)
            for url in levels.values():
                self.file_exists(url)

    def test_no_stray_audio_files(self):
        listed = {e["file"].split("?")[0] for v in self.manifest["voices"].values()
                  for t in v["sessions"].values() for e in t.values()}
        listed |= {u.split("?")[0] for lv in self.manifest["ambience"].values() for u in lv.values()}
        on_disk = set()
        for d, _, files in os.walk(os.path.join(ROOT, "audio")):
            on_disk |= {os.path.relpath(os.path.join(d, f), ROOT) for f in files if f.endswith(".m4a")}
        self.assertEqual(on_disk, listed)


if __name__ == "__main__":
    unittest.main()
