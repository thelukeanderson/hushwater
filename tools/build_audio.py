"""Render the Hushwater session tracks.

    <piper-venv>/bin/python tools/build_audio.py --voice path/to/en_GB-cori-high.onnx

Needs the `piper-tts` package (which brings numpy) and macOS `afconvert` for
the AAC encode. For each session length it voices every cue with Piper, lays
the lines out with tools/script.py, mixes in a synthesised bowl bell at the
start and end, and writes audio/session-NN.m4a plus audio/sessions.json, which
the page reads for the phase labels.

Each session is one continuous file, so it keeps playing with the phone locked.
Rendered lines are cached in tools/.cache, keyed by text, voice and settings.
"""
import argparse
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
import script  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "audio")
CACHE = os.path.join(ROOT, "tools", ".cache")

LENGTH_SCALE = 1.18      # a touch slower than normal speech
SENTENCE_GAP = 0.75      # seconds between sentences within one line
VOICE_PEAK = 0.80
BELL_PEAK = 0.32
BITRATE = 40000


def bell(sr, seconds=12.0, base=196.0):
    """A soft singing-bowl strike: inharmonic partials with long, staggered decays."""
    t = np.arange(int(sr * seconds)) / sr
    partials = [(1.0, 1.0, 5.5), (1.004, 0.55, 5.0), (2.71, 0.45, 3.2),
                (5.15, 0.18, 1.8), (8.43, 0.07, 1.0)]
    sig = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * base * r * t) for r, a, d in partials)
    attack = np.minimum(1.0, t / 0.008)
    sig = sig * attack
    return sig / np.max(np.abs(sig)) * BELL_PEAK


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", required=True, help="path to a Piper .onnx voice model")
    ap.add_argument("--only", type=int, help="render just this session length")
    args = ap.parse_args()

    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(AUDIO, exist_ok=True)
    voice = PiperVoice.load(args.voice)
    sr = voice.config.sample_rate
    voice_id = os.path.basename(args.voice)

    texts = {c["text"] for c in script.CUES}
    clips = {t: synth(voice, t, voice_id) for t in sorted(texts)}
    peak = max(float(np.max(np.abs(c))) for c in clips.values())
    clips = {t: c / peak * VOICE_PEAK for t, c in clips.items()}
    seconds = {t: len(c) / sr for t, c in clips.items()}
    print(f"{len(clips)} lines, {sum(seconds.values()):.0f}s of speech in all")

    manifest_path = os.path.join(AUDIO, "sessions.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)

    ding = bell(sr)
    for minutes in script.SESSION_MINUTES:
        if args.only and minutes != args.only:
            continue
        plan = script.plan_timeline(minutes, seconds)
        mix = np.zeros(int(plan["duration"] * sr), dtype=np.float32)
        for cue in plan["cues"]:
            clip = clips[cue["text"]]
            i = int(cue["at"] * sr)
            mix[i:i + len(clip)] += clip
        for at in plan["bells"]:
            i = int(at * sr)
            n = min(len(ding), len(mix) - i)
            mix[i:i + n] += ding[:n]
        fade = int(sr * 2)  # soften the very end of the closing bell
        mix[-fade:] *= np.linspace(1, 0, fade)

        name = f"session-{minutes:02d}.m4a"
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "mix.wav")
            write_wav(wav, sr, mix)
            subprocess.run(["afconvert", wav, os.path.join(AUDIO, name),
                            "-f", "m4af", "-d", "aac", "-b", str(BITRATE)], check=True)
        manifest[str(minutes)] = {
            "file": f"audio/{name}",
            "duration": plan["duration"],
            "phases": plan["phases"],
        }
        size = os.path.getsize(os.path.join(AUDIO, name)) / 1e6
        print(f"{name}: {minutes} min, {len(plan['cues'])} lines, {size:.1f} MB")

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
