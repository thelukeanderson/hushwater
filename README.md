# Hushwater

A small, free guided meditation that runs in the browser. Pick 5, 10, 15, 20 or 30 minutes, choose a background sound, press **Begin** and follow the voice.

- **Guided sessions:** a spoken sit in five stages: *Arrive* (deep breaths), *Settle* (body and sounds, then a body scan), *Breathe* (resting with the breath and counting to ten), *Rest* (letting the mind go free) and *Return*. A soft bell opens and closes each one. Longer sessions keep the same shape with more silence.
- **Background sounds:** silence, rain, ocean or a low hum, all generated live with Web Audio.
- **Your practice:** a day streak, total minutes and session count, stored only in this browser.
- **Made for phones:** big tap targets, lock-screen controls, and the screen stays awake during a session. Add it to your home screen and it opens like an app.

No account, no analytics, no build step: static files only.

## Run it locally

```sh
python3 -m http.server 8000
# open http://localhost:8000 (on your phone: http://<your-mac's-LAN-IP>:8000)
```

Opening `index.html` straight from disk won't load the session list; serve the folder.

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
| `index.html` | The whole app: screens, player, background sounds |
| `stats.js` | Streak and minutes logic (pure functions plus localStorage) |
| `audio/session-NN.m4a` | One continuous track per length, so playback survives a locked screen |
| `audio/sessions.json` | Length and phase start times for each track, used for the on-screen label |
| `tools/script.py` | The narration script and the timeline maths that spaces it out |
| `tools/build_audio.py` | Renders the tracks with Piper and mixes in the bells |
| `tools/make_icons.py` | Draws the app icons |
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

This needs macOS (for `afconvert`) and takes under a minute. If a 5-minute session can't fit the lines, the build stops and tells you by how many seconds; mark lines with `min_minutes` to keep them out of shorter sessions.

**Before switching voices, check the licence on the voice's model card.** Many Piper voices are trained on non-commercial or research-only datasets and aren't suitable for a public site. `cori` (en_GB) and `kristin` (en_US) are trained on public-domain LibriVox recordings.

## Tests

```sh
python3 run_tests.py          # Python timeline tests + headless Chrome/Edge browser tests
python3 run_tests.py --show   # open the browser tests in your normal browser instead
```

## Credits

See [CREDITS.md](CREDITS.md).
