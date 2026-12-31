# Dependency report: version 6.12 (2026-12-25)

Tool: `pip-audit` 2.10.1 (PyPI advisory database). Checked: everything a Space of Gradio 6.34.0 on Python 3.12 gets from
`server/requirements.txt` (109 packages, resolved and installed in an environment of its own), the packages the server installs while it
runs (`server/pkgs.py`), and the optional GPU Space (`gpu_space/requirements.txt`).

| Set | Before (6.11) | Now (6.12) |
|---|---|---|
| `server/requirements.txt` on the Space | most lines with no version or only a minimum: each build could bring something else | 26 exact versions; 1 known advisory (Pillow, below) |
| `server/Dockerfile` | fastapi 0.115.12, python-multipart 0.0.20 and the starlette they bring: 7 + 6 advisories; image named by a moving tag; server file taken from the branch `main` | the same exact versions as the Space, the image named by its digest, files from one checked commit |
| Installed while running (whisper, piper, llama, openvino, torch, brotli, Arabic shaping) | `pip install` by name, newest version, no check | exact version **and** SHA-256, `--require-hashes --no-deps --only-binary`: 0 known advisories |
| Optional GPU Space | no versions; what it resolved to had 98 advisories (torch 2.7.1, pillow 12.3.0, filelock 4.1.0…) | exact versions on Python 3.12; 3 left (below) |

## The web stack

| Package | Old Dockerfile | Now |
|---|---|---|
| fastapi | 0.115.12 | 0.168.5 |
| starlette | (whatever fastapi 0.115 allowed) | 1.11.2 |
| python-multipart | 0.0.20 | 0.0.37 |
| uvicorn | 0.34.2 | 0.58.0 |
| httpx | 0.28.1 | 0.29.0 |

These are the versions that Gradio 6.34.0 itself accepts (`pip install --dry-run` of the whole list with `gradio[oauth,mcp]==6.34.0`, `spaces` and
`websockets` finds no conflict). The whole server was run and tested with them.

## Known advisories that stay

| Package | Advisory | Why it stays | What limits it |
|---|---|---|---|
| pillow 13.0.0 (Space and GPU Space) | CVE-2026-137940, in `ImageMath` | no fixed version exists yet | `ImageMath` is used neither by our code nor by any installed package (searched) |
| torch 2.10.0 (GPU Space only) | PYSEC-2026-139, PYSEC-2025-194 | fixed in 2.13.0, which ZeroGPU did not offer when this was written | that Space is optional and off by default; it opens only its own checked models. Raise it when ZeroGPU offers a newer one |

## Models (not packages, checked the same way)
`server/weights.py` names every Hugging Face model by full commit and every file by SHA-256: OpenVoice V2, faster-whisper-small, Qwen 2.5 1.5B, Gemma 2 2B,
LCM Dreamshaper (OpenVINO), the picture-safety model. The lip-sync models (`lipsync.py`, `neural_lipsync.py`, `motion/`) already had, or now have, the same.

10.4 adds the composer (`stabilityai/stable-audio-3-optimized`: the two small sound models, their decoders and the T5Gemma reader of words) and the ear (`Xenova/clap-htsat-unfused`).
They run in a process of their own (`server/soundlab_child.py`) that gets a list of allowed variables only, never a key. Packages: `ai-edge-litert` 2.5.1 and `tokenizers` 0.23.3, pinned by SHA-256 in `server/pkgs.py`.
Recorded sounds and pieces come from three fixed addresses only and are only ever decoded as audio.

Licences of these: This Stability AI Model is licensed under the Stability AI Community License, Copyright © Stability AI Ltd. All Rights Reserved. The agreement comes down with the files (`LICENSE.md`, with `LICENSE_GEMMA.md`
for the reader of words); it is free for people and companies that earn less than one million US dollars a year, and asks for the words "Powered by Stability AI", which stand in the app's settings and in the README. CLAP: Apache-2.0.
FreePD pieces: public domain. FSD50K: only the clips under CC0.

10.6 adds the drawings between two paintings (`t9749/rife-4.25-lite-onnx`, MIT, one file, by commit and SHA-256). The faces of a drawn film are made by the LivePortrait files that were there already (MIT), in a process of their own
(`server/anim_face.py`) that gets a list of allowed variables only, never a key. No new package.

## What was not possible to check here
- The build of the Docker image (no Docker here) and of the GPU Space (no ZeroGPU here).

## The file of torch
`torch-2.15.0+cpu` comes from `download.pytorch.org`. Its SHA-256 was first taken from the public `uv.lock` of docling-serve, then compared with the file itself (209,530,490 bytes):
the same. The server's own installer brought it with `--require-hashes`, and a voice was converted with it.

## Doing it again
```
python -m venv v && v/bin/pip install pip-audit "gradio[oauth,mcp]==6.34.0" -r server/requirements.txt
v/bin/pip-audit --local
```
Do it once a month, and before each release that touches a requirements file. A new version of a package in `server/pkgs.py` needs its new SHA-256
(from `https://pypi.org/pypi/<name>/<version>/json`).
