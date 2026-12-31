"""6.12 📦 What this server installs by itself after it started (the engines that are too heavy for every start). Every package is one exact file:
its version and its SHA-256 are written here, pip refuses anything else (--require-hashes), takes nothing that has to be built, and brings
nothing along that is not in this list (--no-deps). The files are for Linux x86_64, Python 3.12 (the Space) and 3.13.
To move to a newer version: change the version and the fingerprints together, run pip-audit (SECURITY_DEPLOYMENT_GUIDE.md), then the tests."""
import importlib
import os
import subprocess
import sys
import tempfile
import threading

_H = " --hash=sha256:"
_LLAMA = "https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.25/llama_cpp_python-0.3.25-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl"
_TORCH = "https://download.pytorch.org/whl/cpu/torch-2.15.0%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl"
PINS = {
    "whisper": (["faster-whisper==1.2.1" + _H + "79a66ad50688c0b794dd501dc340a736992a6342f7f95e5811be60b5224a26a7",
                 "ctranslate2==4.9.4" + _H + "8bd37fe8d5146685c38b3f09f9d01d4f061096383b3a9f44a7fb8a07d1c78d6c" + _H + "79c4756b2b1f53826bdbe869cf2d8747b2a65013ead20e5cb1457e8288cf902e",
                 "av==19.1.0" + _H + "11b038fd6a842030fb7d2bc9bb43c1fe3fe57009f98fe7c9ac9a5c26e1c4c190",
                 "tokenizers==0.23.3" + _H + "376851d22bcf9d650a5c3090bb83e6cf9e895fbf0595369fa4cd43c1f69b5f87"], ()),
    "arabic": (["arabic-reshaper==3.1.0" + _H + "ab71c16c18550443e07e7d3e99f30cf076fb84acc081118a3d6001c09d5b5fff",
                "python-bidi==0.6.12" + _H + "37dc0384605729d1556cfe47aa84900ae67963f17d6a19c930449d1493a01f96" + _H + "862d4c6035f9b75f86ba450d42bebf8cca1ed97a2badb07b5638877fc95bdc97"], ()),
    "openvino": (["openvino==2025.4.1" + _H + "88f074286d420c1a1a95e7f2ba11109a899f2f3b3fd818cfe1e47ead22cc7e45" + _H + "68f8d6cfd74c7a74d68a62c8156830ddaa5b9f1f782d3643def83f659c0a6671"], ()),
    "piper": (["piper-tts==1.9.2" + _H + "d6a62533362dc536efba5a71723a53c12676466904bea0ffe0d9e731b2e212a5",
               "pathvalidate==3.3.1" + _H + "5263baab691f8e1af96092fa5137ee17df5bdfbd6cff1fcac4d6ef4bc2e1735f"], ()),
    "brotli": (["brotli==1.2.1" + _H + "4b9dd0173ca5e01d1eb307d3c184fe8c09bdc168ede560889b1018d216d38c61" + _H + "264fd5b200f6f6170cb551a4b9fcaabf8aa846ddaefe72db4d5f49f9d3743df9"], ()),
    "llama": (["llama-cpp-python @ " + _LLAMA + _H + "84ff8713213fd942f2f4bef9ecec206c36fc8302293b71d08e7ba2f9f4a216b2",
               "diskcache==5.6.4" + _H + "b7e1a5b62f7a3846abce2e809251c681af45e53f6b1f2ef30d354026cdafb622"], ()),
    # torch for the processor only (the one on PyPI brings two gigabytes for graphics cards); its SHA-256 is the one in docling-serve's public uv.lock
    "torch": (["torch @ " + _TORCH + _H + "0955c7e3446326293f48af18fad67872fa31dee5a36a87690eb9e5be8b465be3",
               "sympy==1.14.0" + _H + "e091cc3e99d2141a0ba2847328f5479b05d94a6635cb96148ccb3f34671bd8f5",
               "mpmath==1.3.0" + _H + "a0b2b9fe80bbcd81a6647ff13108738cfb482d481d826cc0e02f5b35e5c88d2c",
               "networkx==3.7" + _H + "e3fd2c13a7814cee3746340d8d7f8598a67f16a58bf47fb7f8793fab6efca1b0",
               "setuptools==84.2.1" + _H + "ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2"], ()),
    # 7.0 the painter (brush.py): a small JavaScript engine for the drawing programs, and the painter's hand. Only behind the wall of brush.py
    "painter": (["quickjs-ng==0.18.0.2" + _H + "46f6d9e0340a00e091b07b34000ad88fcc647e39f65302b74bbfb3603e96f378",
                 "skia-python==144.1" + _H + "b8d0b6995f95308edbf0ef57e1f31ee9bb5ac5d428c1e0ab8e5e9deda2783698" + _H + "a008767c16671f3704ea5e1a8cee99854047044632c0d71a37105d6b632b816a"], ()),
    # 10.4 the composer (soundlab.py): Google's small engine for models on a plain processor. What else it asks for is here with onnx, onnxruntime and huggingface-hub
    "composer": (["ai-edge-litert==2.5.1" + _H + "9b6b1d0bc7d6f6df36a9236a4f3f8bb2bca17a2613c0351f91caea36755753ef" + _H + "e342ed1246b72c7bf449c8618b2ac01ba8fd4469f0b68afe70f4fd81436b14b1",
                  "tokenizers==0.23.3" + _H + "376851d22bcf9d650a5c3090bb83e6cf9e895fbf0595369fa4cd43c1f69b5f87"], ()),
    # 10.7 the voice of the street (human.py) and the movement (living.py). Both ask for "torch" too; what only listens to samples (torchaudio, s3tokenizer, omegaconf) isn't needed: human_child.py
    "human": (["chatterbox-tts==0.1.7" + _H + "83782500e3ad4e7c919132e9d7eb8755f29f57c5bde5ec48c655ca23a4eb113c",
               "conformer==0.3.2" + _H + "b957faa683e9e75061257f77407318428f2ad0fb5262bfc2e9b55fc2fffdfa03",
               "diffusers==0.44.0" + _H + "7e3237c05c099b384ea444dcebe9a0b338c4c1a56c4b14c55221a36190543b1d",
               "einops==0.8.2" + _H + "54058201ac7087911181bfec4af6091bb59380360f069276601256a76af08193",
               "kernels==0.19.3" + _H + "93e947f89d41afb366e51578def8bc992ee8acb053e47ca4dd7199656037b40e",
               "regex==2026.12.32" + _H + "f4db3658418f57d400773c31d46668ceff2386bab083837f73ea79ec542f4f11",
               "resemble-perth==1.0.1" + _H + "65e9c37531b1a128a4a56226b75dece4521683cf3611b0b2a5ffe234f00c9342",
               "safetensors==0.8.0" + _H + "fd6f3f93c9a0a7cc2788ee63fb763353d4bd2e89b0751bc78fcf7dda00bea774",
               "tokenizers==0.23.3" + _H + "376851d22bcf9d650a5c3090bb83e6cf9e895fbf0595369fa4cd43c1f69b5f87",
               "transformers==5.27.1" + _H + "fa82934c056b7cbec8f5db14b2a9ed6ea80ca9e61594f35e434ce208ed5f3ca8"], ()),
    # 8.2 the engineer (bench.py): runs the attack tests on a copy of the server, inside the cage only
    "tests": (["pytest==9.2.0" + _H + "07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588",
               "pluggy==1.7.0" + _H + "7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec",
               "iniconfig==2.3.1" + _H + "9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7",
               "pygments==2.21.1" + _H + "25abec17e464ad42ce80606a0f2f9d9097c59868e168ec41f28620c1d74f15e6"], ()),
}
_lock = threading.Lock()


def install(group: str) -> None:
    """Puts one group in place. RuntimeError when a file is not the expected one: the feature stays off, nothing else is tried."""
    lines, more = PINS[group]
    with _lock, tempfile.TemporaryDirectory(prefix="pkgs-") as d:
        f = os.path.join(d, "pins.txt")
        with open(f, "w", encoding="utf-8") as w:
            w.write("\n".join(lines) + "\n")
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--require-hashes", "--only-binary", ":all:", "--disable-pip-version-check", *more, "-r", f],
                           capture_output=True, text=True, timeout=2400, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError("pip: " + (r.stderr or r.stdout)[-200:])
    importlib.invalidate_caches()
