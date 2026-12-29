# Third-party files bundled in this app

They are stored here so the app works without internet.

| File | Project | License |
|---|---|---|
| `lib/gradio-client.js` | @gradio/client 2.9.0 | ISC (package.json); LICENSE file shipped with the package is in `gradio-client-LICENSE.txt` |
| `lib/model-viewer.min.js` | @google/model-viewer 4.4.0 | Apache-2.0 |
| `lib/human/human.esm.js`, `lib/human/models/*` | @vladmandic/human 3.3.6 (BlazeFace + FaceMesh models) | MIT |
| `fonts/Cairo.woff2` | Cairo by Mohamed Gaber, Arabic + Latin subset | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/wide-*.woff2` | Lalezar by Borna Izadpanah (@fontsource/lalezar 5.3.1, unmodified) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/round-*.woff2` | Baloo Bhaijaan 2 by Ek Type, weight 800 (@fontsource/baloo-bhaijaan-2 5.3.1, unmodified) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/book-*.woff2` | Amiri Bold by Khaled Hosny (@fontsource/amiri 5.3.1, unmodified) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/hand-*.woff2` | Aref Ruqaa Bold by Abdullah Aref, Khaled Hosny and Hermann Zapf (@fontsource/aref-ruqaa 5.3.1, unmodified) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/tall-la.woff2` | Oswald (@fontsource-variable/oswald 5.3.1, unmodified) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `fonts/tall-ar.woff2` | Noto Sans Arabic (@fontsource-variable/noto-sans-arabic, one narrow bold cut of it, only the Arabic letters in use) | SIL Open Font License 1.1, see `fonts-OFL.txt` |
| `lib/read/find.onnx`, `lib/read/read.onnx`, `lib/read/letters.txt` | PaddleOCR PP-OCRv5 (mobile det, Arabic mobile rec) by PaddlePaddle; the weights stored in 16 bits | Apache-2.0, see `paddleocr-LICENSE.txt` |
| `lib/read/ort*` | onnxruntime-web 1.31.1 (wasm build) | MIT, see `onnxruntime-web-1.31.1-LICENSE.txt` |
| `lib/talkinghead/engine.js`, `lib/talkinghead/py/**` | Ampixa talkinghead (git 7200e67), the browser engine and its Python ops, adapted: local copies of its libraries and a SHA-256 check on every model file | Apache-2.0, see `ampixa-talkinghead-LICENSE.txt` and `ampixa-talkinghead-NOTICE.txt` (derived from Ditto, Apache-2.0, and LivePortrait, MIT) |
| `lib/talkinghead/vendor/ort/*` | onnxruntime-web 1.31.1 (WebGPU build) | MIT |
| `lib/talkinghead/vendor/pyodide/*` | Pyodide 0.29.0 core | MPL-2.0 (unmodified) |
| `lib/talkinghead/vendor/mediapipe/*` | @mediapipe/tasks-vision 1.2.3 | Apache-2.0 |
| `models/selfie_segmenter.tflite`, `models/selfie_multiclass_256x256.tflite`, `models/blaze_face_short_range.tflite` | MediaPipe models (Google), unmodified: who is in the picture, where the face is | Apache-2.0 |
| `lib/talkinghead/vendor/mp4-muxer.mjs` | mp4-muxer 5.2.2 | MIT |
| `library/orch/orchestra.mp3` | Single notes of Versilian Studios Chamber Orchestra 2 Community Edition (Versilian Studios), cut, levelled and put one after the other | CC0 1.0 |

The server's painter of photographs downloads SDXL-Lightning (ByteDance, from Stable Diffusion XL by Stability AI; the OpenVINO copy of rupeshs, CreativeML Open RAIL++-M) and CLIP ViT-B/32 (OpenAI, MIT; the ONNX copy of Xenova) once, at fixed commits, each file checked against its SHA-256 (`server/weights.py`). They are not stored here.

The talkinghead model weights (8 ONNX files, 167.9 MB, Apache-2.0) are not stored here: the phone downloads them once from huggingface.co/ampixa/talkinghead at commit 4e02c98, checks each file's SHA-256 against the list in `engine.js`, and keeps them in its own storage. numpy and opencv-python for Pyodide come from the Pyodide CDN, version-pinned, and Pyodide checks their SHA-256 against `pyodide-lock.json`.
