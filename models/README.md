# Model files for the neural engine (2.23)

- `allo_uni2005.onnx`, `allo_phones.txt`: the universal phone recognizer of **allosaurus** (Xinjian Li et al.,
  Carnegie Mellon University, https://github.com/xinjli/allosaurus), model `uni2005` from its GitHub release,
  exported unchanged from PyTorch to ONNX (largest difference 2e-5). Licence: GNU GPL-3.0, see `ALLOSAURUS-LICENSE.txt`.
  The feature code that feeds it (`server/nl_phones.py`) is written for this project in numpy.

The LivePortrait models (MIT) and MediaPipe's face landmarker (Apache-2.0) are downloaded by the server from their own
releases and checked against their SHA-256; they are not kept here.
