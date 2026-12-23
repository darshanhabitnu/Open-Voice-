---
title: Voice Studio
emoji: 🎙️
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 8765
pinned: false
---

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

## Deploy on Render
- **Free tier (default in `render.yaml`):** Deploys as a free **Render Static Site** serving `index.html` and `preview/` — full UI, in-browser **Kokoro English** (WASM), 18 pre-made samples, and browser speech fallback. No server-side cloning or paid plan needed.
- **Full backend (paid):** Render's 512 MB free Web Service cannot run PyTorch/OpenVoice/MeloTTS and does not support persistent disks. To deploy the full **OpenVoice V2 + MeloTTS** backend using `Dockerfile`, create a **Docker Web Service** on a **4 GB+ RAM** plan (e.g. `pro`), mount a persistent disk at `/data`, and set the env vars below.

1. Open **New + → Blueprint** on Render (or click the Deploy to Render link for `darshanhabitnu/Open-Voice-`).
2. Deploy with the free static Blueprint as-is, **or** switch to a Docker Web Service (`Dockerfile`) on a 4 GB+ RAM plan and set `AUTH_PASS` (default `AUTH_USER=admin`).

| Env var | Default (local) | Render value | Purpose |
|---|---|---|---|
| `HOST` | `127.0.0.1` | `0.0.0.0` | Bind address |
| `PORT` | `8765` | `8765` | HTTP port |
| `DATA_DIR` | repo dir | `/data` | Directory for `voices/`, `outputs/`, `logs/` |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | `*` | Allowed `Host` header values (comma-separated) |
| `AUTH_USER` / `AUTH_PASS` | unset | `admin` / *(secret)* | Optional HTTP Basic Auth (`/healthz` is exempt) |
| `HF_HUB_OFFLINE` / `TRANSFORMERS_OFFLINE` | `1` | `0` | Allow downloading MeloTTS models on first use |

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
