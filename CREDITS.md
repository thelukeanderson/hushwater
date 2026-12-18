# Credits and third-party notices

## Narration voice

The narration in `audio/` was synthesised with [Piper](https://github.com/OHF-Voice/piper1-gpl), using the **cori (en_GB, high)** voice model by Bryce Beattie (<https://brycebeattie.com/files/tts/>).

- The model was trained on public-domain recordings from [LibriVox](https://librivox.org) (model card: <https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_GB/cori/high/MODEL_CARD>).
- Voice models are distributed in [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices), which is released under the MIT licence.

Piper itself is used only as a build tool and is not part of this site.

## Script, bells and sounds

- The four meditation scripts in `tools/script.py` were written for Hushwater. They follow general structures of meditation practice (settling, body scan, counting breaths, noting, open awareness, relaxation for sleep), which are common traditions and not owned by anyone.
- The bowl bells are synthesised in `tools/build_audio.py`, and the rain, ocean and hum loops are synthesised from shaped noise and sine tones in `tools/ambience.py`. No recorded samples are used.
- The icon and visual design are original.

Hushwater is an independent project and is not affiliated with, or endorsed by, any meditation app or company.
