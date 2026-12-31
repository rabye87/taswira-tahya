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
    # 10.2 the thing in a photo without what is around it (cutout.py): the careful one and the quick one. These two are kept in a release on GitHub, not on Hugging Face
    "cutout": ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/", "", {
        "BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx": "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333"}),
    "cutquick": ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/", "", {
        "isnet-general-use.onnx": "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a"}),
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
    # 9.7 the painter of photographs (draw.py) and the eye that checks what was painted or found (eye.py)
    "drawxl": ("rupeshs/SDXL-Lightning-2steps-openvino-int8", "347b21e571d7b8a716af83f64d68c5c028c51c56", {
        "text_encoder/openvino_model.xml": "1a76bc212c4dd6f93e18867058bc0f556e46ff09f20b79deb9da542db280fc81",
        "text_encoder/openvino_model.bin": "0790ad28ece461644ab0f895ac9512a4b965c942adb63e9a8195b0c3abca437e",
        "text_encoder_2/openvino_model.xml": "cb9235f328494e0b701bdd6885f4238c3d6aa269ca0f27eadcaf41ac6f912e26",
        "text_encoder_2/openvino_model.bin": "e1b5d60f56bd25f26fa4230db953f08d71308b735aaaec9fd6f491a757f04120",
        "tokenizer/vocab.json": "e089ad92ba36837a0d31433e555c8f45fe601ab5c221d4f607ded32d9f7a4349",
        "tokenizer/merges.txt": "9fd691f7c8039210e0fced15865466c65820d09b63988b0174bfe25de299051a",
        "unet/openvino_model.xml": "9132e33ddff6c9fd1dbe8e1959313b6ce182a7a0155091245c1574ff012f5de4",
        "unet/openvino_model.bin": "fde09a907f9619a82a89a8eb83d3742104b2c3ef5b1a740f2fee65191785accc",
        "vae_decoder/openvino_model.xml": "189e16b1fea48c66b6efb6f503181a35d5c5c689a3c3cc6c4bf66d5bfedbd1c2",
        "vae_decoder/openvino_model.bin": "e5d481f233a0e11fe604195814c200b8f98694f42ace08848c0f289ac793c47b",
        "vae_encoder/openvino_model.xml": "7f37707aa6a844bb6d547fb9c64cf23c3ac905696f3224c2420325496752d717",
        "vae_encoder/openvino_model.bin": "4121bcc335dc7909e48e6ba6dcfd922bc2984221f11d5a238bd6c1309058f4ff"}),
    "eye": ("Xenova/clip-vit-base-patch32", "6b7c523703ae26e39be4b03774966f8571c7f523", {
        "vocab.json": "5047b556ce86ccaf6aa22b3ffccfc52d391ea4accdab9c2f2407da5b742d4363",
        "merges.txt": "9fd691f7c8039210e0fced15865466c65820d09b63988b0174bfe25de299051a",
        "onnx/vision_model_quantized.onnx": "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
        "onnx/text_model_quantized.onnx": "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a"}),
    "safe": ("onnx-community/nsfw_image_detection-ONNX", "1ceb3c7fe1e9f3f2507e6df577437f23a9149fd5", {
        "onnx/model_int8.onnx": "bdc941491cd09ae75c5f40b038a5cd64482fa4e2b5297747323c5cda31303920"}),
    # 10.4 the composer (soundlab.py): music and sounds from words on this processor, and the ear that says how near a sound is to some words
    "composer": ("stabilityai/stable-audio-3-optimized", "30cb2644da54bfa63275d1bc7f1fa67fc718680f", {
        "tflite/sa3-sm-music/dit_w8a8.tflite": "1d8ef99bf10f51cc52b68f7b527d3773828e700758b253edd8a8e088a906e241",
        "tflite/sa3-sm-sfx/dit_w8a8.tflite": "d3f99409f446eff9a625768ba2ee09a2347ea90c4897c1662fbcd8837fae3045",
        "tflite/same-s/dec_w8a8.tflite": "2fc31cdc42a54342233fb8c6da636565b1191d97002665e21812e981490434a6",
        "tflite/t5gemma/encoder_fp16.tflite": "8530d0b3e6b9b9dcf1239145c2a853fb749708eaddbb472ff8f0802b50059372",
        "tensorRT/sm_120/t5gemma/tokenizer.json": "7794135caa3ea73918949c902a781cc61dab674a4b59c17d85931c77c1114cbd",
        "LICENSE.md": "d6f6b1a4dce5c852bd6d7d9482d002baf0ccdb71e662250b73be9eec8764ee8d", "LICENSE_GEMMA.md": "e77acc0d3163bb7534675045c584b4d04b387b529239fc4b3647da0a01ba4745"}),
    "ear": ("Xenova/clap-htsat-unfused", "c28f2883575e590e04d3146ff0713c2448d691ba", {
        "tokenizer.json": "dc239041d98de27ffc3975473a1a23e3db4c937b23c138c38bbc66588bd247e5",
        "onnx/audio_model_quantized.onnx": "3fcff2c8824e7bcb83a983f2a49edab3b60cbcf4872ac70efee517355173bd1f",
        "onnx/text_model_quantized.onnx": "1a3df8b197e249816e08415fd040434c44762b2eea7eb7bf8a48a0f0bf3c14e5"}),
    # 10.6 the animator (anim.py): the drawings between two paintings (RIFE 4.25 lite, MIT)
    # 10.7 the voice of the street (human.py): MIT. The movement (living.py): LTX-Video 2B, open weights under Lightricks' own licence (free for everybody who earns less than ten million a year), and Google's reader T5 (Apache 2)
    "human": ("oddadmix/lahgtna-chatterbox-v1", "6b37e50d1952f07306dc9ff3f3d4ff4ddaf32541", {
        "t3_mtl23ls_v2.safetensors": "3bdf136861265c69540059b030d08f75a346ce33fbdaacf02449e671cc9bfa53",
        "s3gen.safetensors": "2b78103c654207393955e4900aac14a12de8ef25f4b09424f1ef91941f161d4e",
        "grapheme_mtl_merged_expanded_v1.json": "df81a7ca7c31796cbe97f7a7142d5a53b12e88e12417ebe98f66602cafaf0461"}),
    "living": ("Lightricks/LTX-Video", "8984fa25007f376c1a299016d0957a37a2f797bb", {
        "ltxv-2b-0.9.8-distilled.safetensors": "76aa8c4786af752fa6f951947129d5290c3c6c0b2fadcadea6b5e114ae2cad8f"}),
    "living-words": ("city96/t5-v1_1-xxl-encoder-bf16", "1b9c856aadb864af93c1dcdc226c2774fa67bc86", {
        "model.safetensors": "565cb2487351282e8e4dbeb88e63f4ad28217ce0439f5a8e6525a924807d2d9b"}),
    "living-speller": ("google-t5/t5-base", "a9723ea7f1b39c1eae772870f3b547bf6ef7e6c1", {
        "tokenizer.json": "d2acde0d8d71dd30a711834b07781b9c89feaac33fd332f60507699282740066"}),
    "between": ("t9749/rife-4.25-lite-onnx", "8d1488a82e19fd2f2ca5b3ee1d1bfacd6787b9df", {
        "rife_v425lite.onnx": "702802d0862ab78f2d72133c6bc3768e7e89b81756f7cd51d1055a2fe3d06577"}),
}
_lock, _seen, _each = threading.Lock(), {}, {}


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


def _release(url: str, p: Path) -> None:
    """a file of a release on GitHub, written beside its place first: a half one never takes the name"""
    import httpx
    half = p.with_suffix(".half")
    try:
        with httpx.stream("GET", url, timeout=60, follow_redirects=True) as r, open(half, "wb") as f:
            r.raise_for_status()
            for b in r.iter_bytes(1 << 20):
                f.write(b)
                if f.tell() > 2_000_000_000:
                    raise RuntimeError("too big")
        half.replace(p)
    finally:
        half.unlink(missing_ok=True)


def bring(name: str, folder) -> Path:
    """All the files of one model, in folder, checked. RuntimeError when one is not the expected one."""
    repo, rev, files = FILES[name]
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    import fcntl
    with _lock:
        mine = _each.setdefault(str(folder), threading.Lock())       # 10.7 a model of ten gigabytes on its way doesn't keep the small ones waiting
    with mine, open(folder / ".lock", "w") as one:       # 9.9.1 two processes of this server may want the same model at the same time
        fcntl.flock(one, fcntl.LOCK_EX)
        for f, want in files.items():
            p = folder / f
            if _same(p, want):
                continue
            p.unlink(missing_ok=True)
            if repo.startswith("https://github.com/"):
                _release(repo + f, p)
            else:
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
