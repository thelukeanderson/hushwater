"""Synthesise the Hushwater background sounds as seamless loops (numpy only, no samples).

Noise is shaped in the frequency domain and turned back into audio with an
inverse FFT, which makes it exactly periodic over the loop length, so the loop
point has no click or gap. Every modulation also repeats a whole number of
times per loop, and tones are snapped to frequencies that complete whole cycles.
"""
import numpy as np

LOOP_SECONDS = 64


def _shaped(n, sr, rng, gain):
    freqs = np.fft.rfftfreq(n, 1 / sr)
    spec = (rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))) * gain(np.maximum(freqs, 1.0))
    spec[0] = 0
    out = np.fft.irfft(spec, n)
    return out / np.sqrt(np.mean(out ** 2))


def _lowpass(f, fc, order=2):
    return 1 / np.sqrt(1 + (f / fc) ** (2 * order))


def _highpass(f, fc, order=2):
    return 1 / np.sqrt(1 + (fc / f) ** (2 * order))


def _cycle(t, cycles, total):
    """A sine that completes `cycles` whole cycles over the loop."""
    return np.sin(2 * np.pi * cycles * t / total)


def rain(sr, seed=7):
    n = sr * LOOP_SECONDS
    rng = np.random.default_rng(seed)
    t = np.arange(n) / sr
    hiss = _shaped(n, sr, rng, lambda f: f ** -0.4 * _highpass(f, 700) * _lowpass(f, 7000))
    body = _shaped(n, sr, rng, lambda f: f ** -1.0 * _lowpass(f, 350))
    sig = hiss * (1 + 0.12 * _cycle(t, 4, LOOP_SECONDS) + 0.06 * _cycle(t, 9, LOOP_SECONDS)) + 0.55 * body
    # scattered droplets: tiny decaying pings, wrapped around the loop so it stays seamless
    drop_len = int(sr * 0.02)
    dt = np.arange(drop_len) / sr
    for _ in range(int(LOOP_SECONDS * 30)):
        at = rng.integers(0, n)
        freq = rng.uniform(1800, 5200)
        ping = np.sin(2 * np.pi * freq * dt) * np.exp(-dt / rng.uniform(0.002, 0.006)) * rng.uniform(0.3, 1.2)
        idx = (at + np.arange(drop_len)) % n
        sig[idx] += ping
    return sig


def ocean(sr, seed=11):
    n = sr * LOOP_SECONDS
    rng = np.random.default_rng(seed)
    t = np.arange(n) / sr
    low = _shaped(n, sr, rng, lambda f: f ** -1.0 * _lowpass(f, 500))
    wash = _shaped(n, sr, rng, lambda f: f ** -0.5 * _highpass(f, 350) * _lowpass(f, 2800))
    # five swells per loop, unevenly sized by a slower cycle
    phase = (1 - np.cos(2 * np.pi * 5 * t / LOOP_SECONDS)) / 2
    swell = phase ** 1.6 * (0.8 + 0.2 * _cycle(t, 2, LOOP_SECONDS))
    return low * (0.45 + 0.55 * swell) + wash * (0.08 + 0.9 * swell ** 2)


def hum(sr, seed=None):
    n = sr * LOOP_SECONDS
    t = np.arange(n) / sr

    def tone(freq, amp):
        snapped = round(freq * LOOP_SECONDS) / LOOP_SECONDS
        return amp * np.sin(2 * np.pi * snapped * t)
    root = tone(110, 0.5) + tone(110.35, 0.4)                 # slow beating
    upper = tone(164.8, 0.22) + tone(220.2, 0.1) + tone(330.4, 0.04)
    bright = 0.65 + 0.35 * _cycle(t, 2, LOOP_SECONDS)         # gently opening and closing
    return root + upper * bright


SOUNDS = {"rain": rain, "ocean": ocean, "hum": hum}
