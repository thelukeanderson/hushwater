"""Render the Hushwater session tracks and background loops.

    .venv/bin/python tools/build_audio.py                 # every voice in VOICES
    .venv/bin/python tools/build_audio.py --voice emma    # just one voice (others are kept)

Needs the `kokoro` package (which brings numpy and downloads the Kokoro-82M
model on first use) and macOS `afconvert` for the AAC encode. Piper voices are
also supported (`piper-tts`, with the .onnx model in --models).

For every voice, theme and length it voices each cue, levels every line to the
same loudness, lays the lines out with tools/script.py and mixes in a
synthesised bowl bell. Tracks go to audio/<voice>/<theme>-NN.m4a. The
background loops (tools/ambience.py) are rendered at three levels when they are
missing, or with --ambience. Everything is listed in audio/sessions.json, with
a content hash on each URL so caches refresh when a file changes.

Each session is one continuous file, so it keeps playing with the phone locked.
Rendered lines are cached in tools/.cache, keyed by text, voice and settings.

    --sample out.wav   render a short passage in the chosen voice(s) and stop
                       (one WAV per voice: out-heart.wav, out-emma.wav, ...)

Only add a voice whose licence allows free public use: check its model card.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import wave

import re

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambience  # noqa: E402
import script  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "audio")
CACHE = os.path.join(ROOT, "tools", ".cache")

# The voices offered in the app, in the order shown. The first is the default.
# `pace` is relative to the engine's normal speed: below 1 is slower.
# Guided meditation sits around 110-130 words a minute.
VOICES = {
    "heart": dict(title="Heart", accent="American", engine="kokoro", model="af_heart", lang="a", pace=0.8),
    "emma": dict(title="Emma", accent="British", engine="kokoro", model="bf_emma", lang="b", pace=0.85),
    "michael": dict(title="Michael", accent="American", engine="kokoro", model="am_michael", lang="a", pace=0.9),
    # A Piper voice looks like this (model file in --models):
    # "cori": dict(title="Cori", accent="British", engine="piper", model="en_GB-cori-high.onnx", pace=0.71),
}
KOKORO_REPO = "hexgrad/Kokoro-82M"
SENTENCE_GAP = 1.0       # seconds between sentences within one line
VOICE_RMS_DB = -21.0     # loudness of speech (RMS of the voiced parts), the same for every line
PEAK_LIMIT = 0.94

BELL_PEAK = 0.32
SLEEP_BELL_PEAK = 0.16   # a softer opening bell when you're about to sleep
# Background loudness (RMS dBFS) for the three levels; the voice sits at VOICE_RMS_DB.
AMBIENCE_LEVELS = {1: -42.0, 2: -35.0, 3: -29.0}

VOICE_BITRATE = 40000
AMBIENCE_BITRATE = 48000

SAMPLE_TEXT = ("Welcome. Find a comfortable place to sit, with your back upright but not stiff. "
               "Let's begin with a few deeper breaths. Breathe in through the nose... "
               "and slowly out through the mouth.")


def db(x):
    return 10 ** (x / 20)


def voiced_rms(a, sr):
    frame = int(sr * 0.05)
    frames = a[: len(a) // frame * frame].reshape(-1, frame)
    rms = np.sqrt((frames ** 2).mean(axis=1))
    loud = frames[rms > rms.max() * 0.1]
    return float(np.sqrt((loud ** 2).mean()))


def level(a, sr, target_db):
    a = a * (db(target_db) / voiced_rms(a, sr))
    peak = float(np.max(np.abs(a)))
    if peak > PEAK_LIMIT:  # gentle: tame the odd loud syllable rather than the whole line
        a = np.tanh(a / PEAK_LIMIT) * PEAK_LIMIT
    return a


def bell(sr, peak, seconds=12.0, base=196.0):
    """A soft singing-bowl strike: inharmonic partials with long, staggered decays."""
    t = np.arange(int(sr * seconds)) / sr
    partials = [(1.0, 1.0, 5.5), (1.004, 0.55, 5.0), (2.71, 0.45, 3.2),
                (5.15, 0.18, 1.8), (8.43, 0.07, 1.0)]
    sig = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * base * r * t) for r, a, d in partials)
    sig = sig * np.minimum(1.0, t / 0.008)
    return sig / np.max(np.abs(sig)) * peak


class Kokoro:
    sample_rate = 24000
    _pipelines = {}

    def __init__(self, v):
        from kokoro import KPipeline
        if v["lang"] not in Kokoro._pipelines:
            Kokoro._pipelines[v["lang"]] = KPipeline(lang_code=v["lang"], repo_id=KOKORO_REPO)
        self.pipeline, self.model, self.pace = Kokoro._pipelines[v["lang"]], v["model"], v["pace"]

    def sentence(self, text):
        return np.concatenate([r.audio.numpy() for r in self.pipeline(text, voice=self.model, speed=self.pace)])


class Piper:
    def __init__(self, v, models):
        from piper import PiperVoice, SynthesisConfig
        self.voice = PiperVoice.load(os.path.join(models, v["model"]))
        self.sample_rate = self.voice.config.sample_rate
        self.cfg = SynthesisConfig(length_scale=1 / v["pace"])

    def sentence(self, text):
        return np.concatenate([c.audio_float_array for c in self.voice.synthesize(text, syn_config=self.cfg)])


def load_engine(v, models):
    return Kokoro(v) if v["engine"] == "kokoro" else Piper(v, models)


def sentences(text):
    """Split a line at sentence ends (including "..."), so each gets a pause after it."""
    return [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p]


def synth(engine, v, text):
    key = hashlib.sha1(f"{v['engine']}|{v['model']}|{v['pace']}|{SENTENCE_GAP}|{text}".encode()).hexdigest()[:16]
    path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path):
        return np.load(path)
    parts = []
    for sentence in sentences(text):
        if parts:
            parts.append(np.zeros(int(engine.sample_rate * SENTENCE_GAP), dtype=np.float32))
        parts.append(engine.sentence(sentence).astype(np.float32))
    audio = np.concatenate(parts)
    np.save(path, audio)
    return audio


def write_wav(path, sr, samples):
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def encode(samples, sr, rel_path, bitrate):
    """Write audio/<rel_path> as AAC and return its URL with a short content hash."""
    out = os.path.join(AUDIO, rel_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "mix.wav")
        write_wav(wav, sr, samples)
        subprocess.run(["afconvert", wav, out, "-f", "m4af", "-d", "aac", "-b", str(bitrate)], check=True)
    with open(out, "rb") as f:
        digest = hashlib.sha1(f.read()).hexdigest()[:10]
    return f"audio/{rel_path}?v={digest}"


def render_sessions(name, engine, v):
    sr = engine.sample_rate
    texts = sorted(script.all_texts())
    clips = {t: level(synth(engine, v, t), sr, VOICE_RMS_DB) for t in texts}
    seconds = {t: len(c) / sr for t, c in clips.items()}
    words = sum(len(t.split()) for t in texts)
    print(f"{name}: {len(clips)} lines, {sum(seconds.values()):.0f}s of speech, "
          f"{words / sum(seconds.values()) * 60:.0f} words a minute")

    themes = {}
    for key in script.THEMES:
        ding = bell(sr, SLEEP_BELL_PEAK if key == "sleep" else BELL_PEAK)
        sessions = {}
        for minutes in script.SESSION_MINUTES:
            plan = script.plan_timeline(key, minutes, seconds)
            mix = np.zeros(int(plan["duration"] * sr), dtype=np.float32)
            for c in plan["cues"]:
                clip = clips[c["text"]]
                i = int(c["at"] * sr)
                mix[i:i + len(clip)] += clip
            for at in plan["bells"]:
                i = int(at * sr)
                n = min(len(ding), len(mix) - i)
                mix[i:i + n] += ding[:n]
            fade = int(sr * 2)
            mix[-fade:] *= np.linspace(1, 0, fade)
            url = encode(mix, sr, f"{name}/{key}-{minutes:02d}.m4a", VOICE_BITRATE)
            sessions[str(minutes)] = {"file": url, "duration": plan["duration"], "phases": plan["phases"]}
            print(f"  {url}  ({len(plan['cues'])} lines)")
        themes[key] = sessions
    return themes


def render_ambience(sr):
    out = {}
    for name, make in ambience.SOUNDS.items():
        base = make(sr)
        base = base / np.sqrt(np.mean(base ** 2))
        out[name] = {}
        for lvl, rms_db in AMBIENCE_LEVELS.items():
            out[name][str(lvl)] = encode(base * db(rms_db), sr, f"ambience/{name}-{lvl}.m4a", AMBIENCE_BITRATE)
        print(f"  ambience {name}: levels {', '.join(out[name])}")
    return out


def main():
    global SENTENCE_GAP
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", action="append", choices=list(VOICES),
                    help="render only this voice (repeatable); the others are kept from the last build")
    ap.add_argument("--models", default=".", help="folder holding Piper .onnx models (default: current folder)")
    ap.add_argument("--ambience", action="store_true", help="re-render the background loops")
    ap.add_argument("--sample", help="render a short sample passage per voice to this WAV path and stop")
    ap.add_argument("--pace", type=float, help="override every chosen voice's pace (below 1 is slower)")
    ap.add_argument("--sentence-gap", type=float, help=f"override pause between sentences (default {SENTENCE_GAP})")
    args = ap.parse_args()

    SENTENCE_GAP = args.sentence_gap if args.sentence_gap is not None else SENTENCE_GAP
    names = args.voice or list(VOICES)
    if args.pace:
        for n in names:
            VOICES[n]["pace"] = args.pace
    os.makedirs(CACHE, exist_ok=True)

    if args.sample:
        stem, ext = os.path.splitext(args.sample)
        for n in names:
            engine = load_engine(VOICES[n], args.models)
            sr = engine.sample_rate
            a = level(synth(engine, VOICES[n], SAMPLE_TEXT), sr, VOICE_RMS_DB)
            out = f"{stem}-{n}{ext or '.wav'}"
            write_wav(out, sr, np.concatenate([np.zeros(sr // 2), a, np.zeros(sr // 2)]))
            print(f"sample: {out} ({len(a) / sr:.1f}s, {len(SAMPLE_TEXT.split()) / (len(a) / sr) * 60:.0f} wpm)")
        return

    manifest_path = os.path.join(AUDIO, "sessions.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
    old_voices = manifest.get("voices", {})

    voices = {}
    for n, v in VOICES.items():
        if n not in names:
            if n in old_voices:
                voices[n] = old_voices[n]
            continue
        for old in glob.glob(os.path.join(AUDIO, n, "*.m4a")):
            os.remove(old)
        engine = load_engine(v, args.models)
        voices[n] = {"title": v["title"], "accent": v["accent"], "model": f"{v['engine']}:{v['model']}",
                     "sessions": render_sessions(n, engine, v)}

    # tracks from older layouts, or from voices no longer offered
    for old in glob.glob(os.path.join(AUDIO, "*.m4a")):
        os.remove(old)
    for d in glob.glob(os.path.join(AUDIO, "*", "")):
        name = os.path.basename(os.path.dirname(d))
        if name != "ambience" and name not in voices:
            for old in glob.glob(os.path.join(d, "*.m4a")):
                os.remove(old)
            if not os.listdir(d):
                os.rmdir(d)

    ambience_ = manifest.get("ambience")
    if args.ambience or not ambience_:
        ambience_ = render_ambience(Kokoro.sample_rate)

    manifest = {
        "voices": voices,
        "themes": {k: {"title": t["title"], "blurb": t["blurb"]} for k, t in script.THEMES.items()},
        "ambience": ambience_,
    }
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
