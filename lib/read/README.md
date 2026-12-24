# Reading the writing in a picture, on the phone

- `find.onnx`: PP-OCRv5_mobile_det, `read.onnx`: arabic_PP-OCRv5_mobile_rec (it also reads French and English), `letters.txt`: its letters.
  By PaddlePaddle (huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx and .../arabic_PP-OCRv5_mobile_rec_onnx), Apache-2.0
  (`../licenses/paddleocr-LICENSE.txt`). Changed here: the weights are stored in 16 bits and widened when the model opens (half the download, the same answers).
- `ort.wasm.min.mjs`, `ort-wasm-simd-threaded.mjs`, `ort-wasm-simd-threaded.wasm`: onnxruntime-web 1.31.1 by Microsoft, MIT (`../licenses/onnxruntime-web-1.31.1-LICENSE.txt`).

Used by `js/readwork.js`. Nothing is sent anywhere: the pictures stay on the phone.
