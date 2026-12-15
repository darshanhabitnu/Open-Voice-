---
name: voice-studio
description: Turn text into speech with the local Voice Studio (OpenVoice V2 and MeloTTS). Use when the user asks for a voiceover, a spoken demo or text to speech in English, Spanish, French, Chinese, Japanese or Korean. Runs on this computer only.
---

# Voice Studio

Local text to speech. Nothing leaves this computer.

## Before you start
- The studio must be running: `~/R&D/voice-studio/run.sh`. Check with `curl -s http://127.0.0.1:8765/api/models`.
- If that call fails, tell the user to start the studio. Do not start it yourself unless asked.
- Never send patient data or any personal data as text.
- Only use `"clone": true` with a voice the user owns or has permission to use. Ask first. Use `"voice": "sample"` for the project demo voice.

## Make speech
```
curl -s -X POST http://127.0.0.1:8765/api/speak \
  -H "X-Studio: 1" \
  -d '{"text":"Your sentence.","model":"EN_NEWEST","speaker":"EN-Newest","speed":1,"clone":false,"watermark":true}'
```
- The answer is `{"id":"<name>.wav","duration":9.2,"took":8.1}`.
- Download the audio: `curl -s -o out.wav http://127.0.0.1:8765/out/<name>.wav`.
- The text limit is 500 characters. About 2.7 words make 1 second.

## Models and speakers (use the exact id)
Get the live list with `curl -s http://127.0.0.1:8765/api/models`. Each model has `id`, `speakers` and `clone` (true or false).

| model id | speakers | clone |
|---|---|---|
| EN_NEWEST | EN-Newest | yes |
| EN | EN-US, EN-BR, EN_INDIA, EN-AU, EN-Default | yes |
| ES, FR, ZH, JP, KR | the same as the model id | yes |
| K_a (Kokoro, English US) | af_heart, af_bella, af_nicole, af_sarah, af_sky, am_adam, am_michael, am_eric | no |
| K_b (Kokoro, English UK) | bf_emma, bf_isabella, bm_george, bm_lewis, bm_daniel | no |
| K_e, K_f, K_h, K_i, K_p (Kokoro: Spanish, French, Hindi, Italian, Portuguese) | see the live list | no |

Kokoro voices cannot be cloned. Use `"clone": false` with them.

## Clone a voice
- Use `"clone": true` and `"voice": "<id>"`. List the voices with `GET /api/models`.
- A new voice is added in the web page at http://127.0.0.1:8765, where the consent box is required. Do not add voices yourself.

## Rules
- Keep `"watermark": true` unless the user asks otherwise. It marks the audio as AI-made.
- Say that the audio is AI-generated when you share it.
- Generation takes 5 to 40 seconds. Wait for the answer. Do not send several requests at once.
