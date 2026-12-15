# Voice Studio

A local web page for text to speech. It uses OpenVoice V2 with MeloTTS (voice cloning) and Kokoro (standard voices). It runs on your own computer only.

## Live preview
The page `index.html` also works on GitHub Pages in a preview mode. It shows the real interface and plays 18 pre-made samples from `preview/audio/`. It cannot speak typed text, and cloning is off. All samples use standard voices, so no cloned voice is published.

## Models
| Engine | Models | Styles | Clone |
|---|---|---|---|
| OpenVoice + MeloTTS | English (newest, regional), Spanish, French, Chinese, Japanese, Korean | 11 | yes |
| Kokoro | English US, English UK, Spanish, French, Hindi, Italian, Portuguese | 24 | no |

## Requirements
- Mac or Linux, Python 3.9 for OpenVoice, `ffmpeg`, `uv`
- OpenVoice from https://github.com/myshell-ai/OpenVoice in `~/R&D/OpenVoice` (change the path with `OPENVOICE_DIR`)
- Notes from a real install on an Apple Silicon Mac:
  - The model download links in the OpenVoice README return 404. Use the Hugging Face repo `myshell-ai/OpenVoiceV2`.
  - Install with the package `av` pinned to 12.3.0 and `setuptools<81`.
  - Korean and Japanese packages clash on a case-insensitive file system. Install the Korean one with `--target` in a separate folder.
- Kokoro (optional): `brew install espeak-ng`, then a Python 3.11 environment in `engines/kokoro/.venv` with `kokoro` and `soundfile`.

## Start
- `./run.sh`, then open http://127.0.0.1:8765
- Wait for the line "Voice Studio ready".

## Safety
- It listens on 127.0.0.1 only and refuses other host names. It has no login, so do not put it on the internet.
- Models load in offline mode, so download them once first.
- No text is saved. A log of times and lengths is kept in `logs/`.
- Adding a voice needs a consent tick. Clone only your own voice or one you have written permission to use.
- The invisible watermark is on by default.
- Do not enter patient or personal data.

## Skill
`skills/voice-studio/SKILL.md` tells an agent how to call the local API. Read it first. It has no scripts. Copy the folder into your agent's skills folder to use it.

## Limits
CPU only. One request at a time. Text limit 500 characters.
