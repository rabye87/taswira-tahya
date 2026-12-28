"""6.12 🧱 The models that come from Hugging Face: each file at one fixed commit, and only when it is byte for byte the reviewed one (SHA-256).
A file that differs is deleted and never opened: the feature says it is off, the rest of the server goes on."""
import hashlib
import os
import threading
from pathlib import Path

FILES = {
    "openvoice": ("myshell-ai/OpenVoiceV2", "f36e7edfe1684461a8343844af60babc2efbb727", {
        "converter/config.json": "9dfff60350b8c63f2c664efd92a61b2516efb22671466960f0e5dfebd881fa47",
        "converter/checkpoint.pth": "9652c27e92b6b2a91632590ac9962ef7ae2b712e5c5b7f4c34ec55ee2b37ab9e"}),
    "whisper": ("Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", {
        "config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
        "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
        "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
        "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"}),
    "qwen": ("Qwen/Qwen2.5-1.5B-Instruct-GGUF", "91cad51170dc346986eccefdc2dd33a9da36ead9", {
        "qwen2.5-1.5b-instruct-q4_k_m.gguf": "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"}),
    "gemma": ("bartowski/gemma-2-2b-it-GGUF", "855f67caed130e1befc571b52bd181be2e858883", {
        "gemma-2-2b-it-Q4_K_M.gguf": "e0aee85060f168f0f2d8473d7ea41ce2f3230c1bc1374847505ea599288a7787"}),
    "draw": ("OpenVINO/LCM_Dreamshaper_v7-int8-ov", "340a03e5488f36f7f222e6efa29819850ad7e4be", {
        "text_encoder/openvino_model.xml": "821fe5962a8fdb5a034bb90226a73389a831ae9f96cf9a47ddff9073bb651467",
        "text_encoder/openvino_model.bin": "d956758485dfbf416f58369beb4ee4524339fd299abd827993f77858d153d577",
        "tokenizer/vocab.json": "e089ad92ba36837a0d31433e555c8f45fe601ab5c221d4f607ded32d9f7a4349",
        "tokenizer/merges.txt": "9fd691f7c8039210e0fced15865466c65820d09b63988b0174bfe25de299051a",
        "unet/openvino_model.xml": "abf530a9ddfb966413508ca541b1b2ee3f646e66e0c85e1e03468e54b61f7ce5",
        "unet/openvino_model.bin": "5502e0cd53ac86125bbce5fd950592342f9e12ad02c429c137bd2c211dc231cf",
        "vae_decoder/openvino_model.xml": "e2ecdeba4a9ead4d63386108bee9e866b2cffaaacbf0ddefeb3a7e075c0bc6be",
        "vae_decoder/openvino_model.bin": "fd96c8fece425f22239b8c328ed3e3d580b506352d6f8b3192a17b9a85f03f7b"}),
    # 8.0 a photo comes alive (alive.py): how near things are, what they are, what is behind them
    "depth": ("onnx-community/depth-anything-v2-small", "4472b7362082ad9968fee890ca0f1e5aca36b93d", {
        "onnx/model.onnx": "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"}),
    "scene": ("Xenova/detr-resnet-50-panoptic", "ea24b2d4e0bfae31f0a1299ba3fb892a2df064de", {
        "onnx/model.onnx": "f41a80cd659d1ae2e4981f2423955d983d28657d747e965ddc980b7768042de1"}),
    "behind": ("Carve/LaMa-ONNX", "c3c0c9e468934d62e79c329e35d82dd09ff8c444", {
        "lama_fp32.onnx": "1faef5301d78db7dda502fe59966957ec4b79dd64e16f03ed96913c7a4eb68d6"}),
    # 9.4 the ten voices (voices.py)
    "voices": ("Supertone/supertonic-3", "3cadd1ee6394adea1bd021217a0e650ede09a323", {
        "onnx/duration_predictor.onnx": "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db",
        "onnx/text_encoder.onnx": "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff",
        "onnx/vector_estimator.onnx": "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c",
        "onnx/vocoder.onnx": "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba",
        "onnx/tts.json": "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09",
        "onnx/unicode_indexer.json": "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f",
        "voice_styles/F1.json": "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2",
        "voice_styles/F2.json": "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6",
        "voice_styles/F3.json": "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab",
        "voice_styles/F4.json": "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b",
        "voice_styles/F5.json": "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d",
        "voice_styles/M1.json": "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b",
        "voice_styles/M2.json": "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50",
        "voice_styles/M3.json": "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b",
        "voice_styles/M4.json": "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303",
        "voice_styles/M5.json": "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2"}),
    "safe": ("onnx-community/nsfw_image_detection-ONNX", "1ceb3c7fe1e9f3f2507e6df577437f23a9149fd5", {
        "onnx/model_int8.onnx": "bdc941491cd09ae75c5f40b038a5cd64482fa4e2b5297747323c5cda31303920"}),
}
_lock, _seen = threading.Lock(), {}


def sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def _same(p: Path, want: str) -> bool:
    """Checked in full once by each start of the server; after that, only again when the file changed."""
    if not p.is_file():
        return False
    s = p.stat()
    mark = (s.st_size, s.st_mtime_ns, want)
    if _seen.get(str(p)) != mark:
        if sha(p) != want:
            return False
        _seen[str(p)] = mark
    return True


def bring(name: str, folder) -> Path:
    """All the files of one model, in folder, checked. RuntimeError when one is not the expected one."""
    repo, rev, files = FILES[name]
    folder = Path(folder)
    with _lock:
        for f, want in files.items():
            p = folder / f
            if _same(p, want):
                continue
            p.unlink(missing_ok=True)
            from huggingface_hub import hf_hub_download
            hf_hub_download(repo, f, revision=rev, local_dir=str(folder), force_download=True)
            if not _same(p, want):
                p.unlink(missing_ok=True)
                raise RuntimeError(f"{name}: {os.path.basename(f)} does not match its SHA-256")
    return folder


def other(name: str, repo: str, rev: str, files: dict) -> None:
    """Another model chosen by the Space's variables: only with its commit and its fingerprints, like the ones above."""
    import re
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[0-9a-f]{40}", rev) or not files or not all(re.fullmatch(r"[0-9a-f]{64}", h) for h in files.values()):
        raise RuntimeError(f"{name}: another model needs its full commit (40 digits) and SHA-256 (64 digits) too")
    FILES[name] = (repo, rev, files)
