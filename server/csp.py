"""🧾 6.12 The rules of the app's two pages (their Content-Security-Policy): what they may run and whom they may talk to. GitHub Pages can't send
headers, so the rules are in the page itself, before anything else in it. The one script written inside each page is named by its SHA-256, and it
holds the version's number: so the rules are written again at each version.      python3 server/csp.py          (server/pin.py refuses pages where this was forgotten)
Not possible from inside a page: frame-ancestors (who may show the app in a frame) and reports. Telegram on the web shows the app in a frame anyway."""
import base64
import hashlib
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
PAGES = ("index.html", "studio.html")
MARK = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">\n')
CONNECT = ("https://*.hf.space wss://*.hf.space",                       # the app's server, and the free engines (Gradio Spaces)
           "https://huggingface.co https://*.huggingface.co https://*.hf.co",   # which Spaces are awake, model files, free recordings, the person's own vision models
           "https://generativelanguage.googleapis.com",                  # the person's own Gemini key
           "https://commons.wikimedia.org https://upload.wikimedia.org https://api.openverse.org",       # free pictures, videos, sounds
           "https://raw.githubusercontent.com https://cdn.jsdelivr.net https://registry.npmjs.org")       # free sounds, movements (read as text), Pyodide's checked packages


def rules(page: str) -> str:
    """The rules for this page's text."""
    inside = re.findall(r"<script>(.*?)</script>", page, re.S)
    own = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() + "'" for s in inside)
    return "; ".join((
        "default-src 'none'",
        f"script-src 'self' {own} 'wasm-unsafe-eval' https://telegram.org/js/",          # no 'unsafe-inline', no eval; the two libraries that compute need WebAssembly
        "script-src-attr 'none'",
        "style-src 'self' 'unsafe-inline'",                              # the app sets styles on its parts everywhere
        "img-src 'self' data: blob: https://*.hf.space https://upload.wikimedia.org https://api.openverse.org",
        "media-src 'self' data: blob: https://*.hf.space",
        "font-src 'self' data:",
        "connect-src 'self' data: blob: " + " ".join(CONNECT),
        "worker-src 'self' blob:",
        "manifest-src 'self'",
        "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-src 'none'"))


def write(name: str) -> bool:
    p = R / name
    s = p.read_text(encoding="utf-8")
    bare = MARK.sub("", s)
    head = '<meta charset="utf-8">\n'
    if bare.count(head) != 1 or bare.index(head) > 200:
        sys.exit(name + ": the place of the rules is not found")
    new = bare.replace(head, f'{head}<meta http-equiv="Content-Security-Policy" content="{rules(bare)}">\n')
    if new != s:
        p.write_text(new, encoding="utf-8")
    return new != s


def good(name: str) -> bool:
    s = (R / name).read_text(encoding="utf-8")
    return f'content="{rules(MARK.sub("", s))}">' in s


if __name__ == "__main__":
    print({n: "written" if write(n) else "already right" for n in PAGES})
