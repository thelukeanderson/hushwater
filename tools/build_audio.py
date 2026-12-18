"""Render the Hushwater session tracks and background loops.

    <piper-venv>/bin/python tools/build_audio.py --voice path/to/en_GB-cori-high.onnx

Needs the `piper-tts` package (which brings numpy) and macOS `afconvert` for
the AAC encode. For every theme and length it voices each cue with Piper,
levels every line to the same loudness, lays the lines out with
tools/script.py and mixes in a synthesised bowl bell. It also renders the
background loops (tools/ambience.py) at three levels. Everything is listed in
audio/sessions.json, with a content hash on each URL so caches refresh when a
file changes.

Each session is one continuous file, so it keeps playing with the phone locked.
Rendered lines are cached in tools/.cache, keyed by text, voice and settings.

    --sample out.wav   render a short passage with the current settings and stop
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

import numpy as np
from piper import PiperVoice, SynthesisConfig

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ambience  # noqa: E402
import script  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "audio")
CACHE = os.path.join(ROOT, "tools", ".cache")

# Voice delivery. 1.0 is Piper's normal pace; guided meditation sits around 110-130 words a minute.
LENGTH_SCALE = 1.4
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


def synth(voice, text, voice_id):
    key = hashlib.sha1(f"{voice_id}|{LENGTH_SCALE}|{SENTENCE_GAP}|{text}".encode()).hexdigest()[:16]
    path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path):
        return np.load(path)
    cfg = SynthesisConfig(length_scale=LENGTH_SCALE)
    parts = []
    for chunk in voice.synthesize(text, syn_config=cfg):
        if parts:
            parts.append(np.zeros(int(chunk.sample_rate * SENTENCE_GAP), dtype=np.float32))
        parts.append(chunk.audio_float_array.astype(np.float32))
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


def render_sessions(voice, voice_id, sr, only_theme=None):
    texts = sorted(script.all_texts())
    clips = {t: level(synth(voice, t, voice_id), sr, VOICE_RMS_DB) for t in texts}
    seconds = {t: len(c) / sr for t, c in clips.items()}
    words = sum(len(t.split()) for t in texts)
    print(f"{len(clips)} lines, {sum(seconds.values()):.0f}s of speech, "
          f"{words / sum(seconds.values()) * 60:.0f} words a minute")

    themes = {}
    for key, theme in script.THEMES.items():
        if only_theme and key != only_theme:
            continue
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
            url = encode(mix, sr, f"{key}-{minutes:02d}.m4a", VOICE_BITRATE)
            sessions[str(minutes)] = {"file": url, "duration": plan["duration"], "phases": plan["phases"]}
            print(f"  {url}  ({len(plan['cues'])} lines)")
        themes[key] = {"title": theme["title"], "blurb": theme["blurb"], "sessions": sessions}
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
    global LENGTH_SCALE, SENTENCE_GAP
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", required=True, help="path to a Piper .onnx voice model")
    ap.add_argument("--theme", help="render just this theme (others are kept from the last build)")
    ap.add_argument("--sample", help="render a short sample passage to this WAV and stop")
    ap.add_argument("--length-scale", type=float, help=f"override pace (default {LENGTH_SCALE})")
    ap.add_argument("--sentence-gap", type=float, help=f"override pause between sentences (default {SENTENCE_GAP})")
    args = ap.parse_args()

    LENGTH_SCALE = args.length_scale or LENGTH_SCALE
    SENTENCE_GAP = args.sentence_gap if args.sentence_gap is not None else SENTENCE_GAP

    os.makedirs(CACHE, exist_ok=True)
    voice = PiperVoice.load(args.voice)
    sr = voice.config.sample_rate
    voice_id = os.path.basename(args.voice)

    if args.sample:
        a = level(synth(voice, SAMPLE_TEXT, voice_id), sr, VOICE_RMS_DB)
        write_wav(args.sample, sr, np.concatenate([np.zeros(sr // 2), a, np.zeros(sr // 2)]))
        print(f"sample: {args.sample} ({len(a) / sr:.1f}s, {len(SAMPLE_TEXT.split()) / (len(a) / sr) * 60:.0f} wpm)")
        return

    manifest_path = os.path.join(AUDIO, "sessions.json")
    manifest = {}
    if args.theme and os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
    else:  # full build: clear out tracks from older layouts
        for old in glob.glob(os.path.join(AUDIO, "*.m4a")):
            os.remove(old)

    themes = manifest.get("themes", {})
    themes.update(render_sessions(voice, voice_id, sr, args.theme))
    manifest = {
        "voice": voice_id,
        "themes": {k: themes[k] for k in script.THEMES if k in themes},
        "ambience": manifest.get("ambience") if args.theme else render_ambience(sr),
    }
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
