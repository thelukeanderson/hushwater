# Credits and third-party notices

## Narration voices

The narration in `audio/<voice>/` was generated with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad, using its **af_heart** (Heart), **bf_emma** (Emma) and **am_michael** (Michael) voices.

- The model weights and voices are released under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), which allows commercial and public use. The licence places no restrictions on generated audio, and no attribution is required for it; this credit is given as a courtesy.
- According to its model card, Kokoro was trained only on permissively licensed or non-copyrighted audio: public-domain recordings, audio under licences such as Apache and MIT, CC BY datasets (Koniwa `tnc`, CC BY 3.0; SIWIS, CC BY 4.0), and synthetic audio from large commercial text-to-speech services. No custom voice clones of real people were used.
- The voices are synthetic. No real person was recorded for Hushwater.

Kokoro and its phonemiser (misaki, espeak-ng) are used only as build tools and are not part of this site.

## Script, bells and sounds

- The four meditation scripts in `tools/script.py` were written for Hushwater. They follow general structures of meditation practice (settling, body scan, counting breaths, noting, open awareness, relaxation for sleep), which are common traditions and not owned by anyone.
- The bowl bells are synthesised in `tools/build_audio.py`, and the rain, ocean and hum loops are synthesised from shaped noise and sine tones in `tools/ambience.py`. No recorded samples are used.
- The icon and visual design are original.

Hushwater is an independent project and is not affiliated with, or endorsed by, any meditation app or company.
