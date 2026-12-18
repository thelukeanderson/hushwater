# Hushwater

A small, free guided meditation that runs in the browser. Pick a theme, choose 5, 10, 15, 20 or 30 minutes and a background sound, press **Begin** and follow the voice.

- **Four themes:**
  - **Calm:** breath counting, then letting the mind rest.
  - **Focus:** counting and noting wandering, to steady attention.
  - **Ease:** softening tension and letting worries be.
  - **Sleep:** lying down, relaxing the body, then drifting off. It has no closing bell, and the screen is allowed to sleep.

  Each theme settles in the same way, and longer sessions keep the same shape with more silence.
- **Background sounds:** silence, rain, ocean or a low hum, with Soft, Medium or Loud levels you can change during a session.
- **Works offline:** each session you play is saved on the device (marked with a dot) and works without a connection afterwards.
- **Your practice:** a day streak, total minutes and session count, stored only in this browser.
- **Made for phones:** big tap targets, lock-screen controls, playback that keeps going with the screen locked, and the screen stays awake during non-sleep sessions. Add it to your home screen and it opens like an app.
- **Link previews:** sharing the link shows a title, a description and an image.

No account, no analytics, no build step: static files only.

## Run it locally

```sh
python3 -m http.server 8000
# open http://localhost:8000 (on your phone: http://<your-mac's-LAN-IP>:8000)
```

Opening `index.html` straight from disk won't load the session list; serve the folder. (Python's simple server can't serve byte ranges, so skipping around in a track may not work locally; GitHub Pages and `python3 run_tests.py --show` are fine.)

## Publish on GitHub Pages

1. Create an empty public repository on GitHub (for example `hushwater`).
2. From this folder:
   ```sh
   git remote add origin git@github.com:<you>/hushwater.git
   git push -u origin main
   ```
3. On GitHub, go to **Settings → Pages → Build and deployment**, set *Source* to **Deploy from a branch**, then set the branch to **main** and the folder to **/ (root)**.
4. After a minute the site is at `https://<you>.github.io/hushwater/`. On iPhone, open it in Safari, then choose **Share → Add to Home Screen**.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | The whole app: screens, player, background sound and volume control |
| `stats.js` | Streak and minutes logic (pure functions plus localStorage) |
| `sw.js` | Service worker: offline app files, and saved audio served with byte ranges |
| `audio/<theme>-NN.m4a` | One continuous track per theme and length, so playback survives a locked screen |
| `audio/ambience/<sound>-<level>.m4a` | Seamless 64-second background loops at three levels (iOS ignores `audio.volume`) |
| `audio/sessions.json` | Every file's URL (with a content hash), length and phase start times |
| `tools/script.py` | The four scripts and the timeline maths that spaces them out |
| `tools/build_audio.py` | Renders the tracks with Piper, levels the voice, mixes the bells, renders the loops |
| `tools/ambience.py` | Synthesises rain, ocean and hum as exactly periodic loops |
| `tools/make_icons.py`, `tools/og.html`, `tools/make_og.sh` | App icons and the 1200×630 link-preview image |
| `TODO.md` | Planned work (daily reminders) |
| `tests.html`, `tests/` | Browser tests and Python timeline tests |

## Changing the words or the voice

Edit the cues in `tools/script.py`, then re-render:

```sh
python3 -m venv .venv && .venv/bin/pip install piper-tts
# a voice model: both the .onnx and the .onnx.json file
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/cori/high/en_GB-cori-high.onnx
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/cori/high/en_GB-cori-high.onnx.json
.venv/bin/python tools/build_audio.py --voice en_GB-cori-high.onnx
```

This needs macOS (for `afconvert`) and takes about two minutes. To try a different pace before a full build, render a short sample:

```sh
.venv/bin/python tools/build_audio.py --voice en_GB-cori-high.onnx --length-scale 1.5 --sample sample.wav
afplay sample.wav
```

The defaults are at the top of `tools/build_audio.py`: `LENGTH_SCALE` (pace), `SENTENCE_GAP`, the voice loudness, the bell volumes and the three background levels. If a 5-minute session can't fit the lines, the build stops and tells you by how many seconds; mark lines with `min_minutes` to keep them out of shorter sessions.

**Before switching voices, check the licence on the voice's model card.** Many Piper voices are trained on non-commercial or research-only datasets and aren't suitable for a public site. `cori` (en_GB) and `kristin` (en_US) are trained on public-domain LibriVox recordings.

## Tests

```sh
python3 run_tests.py          # Python timeline tests + headless Chrome/Edge browser tests
python3 run_tests.py --show   # open the browser tests in your normal browser instead
```

## Updating the live site

Pushing to `main` republishes within a minute or two. Every audio URL carries a content hash, so phones fetch re-rendered audio rather than reusing an old saved copy. If you change the list of app files in `sw.js`, bump `SHELL` (for example to `hushwater-shell-v3`).

## Credits

See [CREDITS.md](CREDITS.md).
