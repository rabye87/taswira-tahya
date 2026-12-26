"""12. What the pages may load and where they may send, what every answer says to the browser, and where the keys are kept."""
import re
import shutil
import subprocess

import pytest
from conftest import ALICE, OWNER, ROOT, job, signed

PAGES = ("index.html", "studio.html")


def rules(text):
    c = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', text)[1]
    return {p.split()[0]: p.split()[1:] for p in c.split(";") if p.strip()}


@pytest.mark.parametrize("page", PAGES)
def test_the_rules_of_the_page(page):
    t = (ROOT / page).read_text(encoding="utf-8")
    r = rules(t)
    assert t.index("Content-Security-Policy") < t.index("<script") and r["default-src"] == ["'none'"] and r["object-src" if "object-src" in r else "default-src"] == ["'none'"]
    assert not {"'unsafe-inline'", "'unsafe-eval'", "*", "https:", "http:", "data:", "blob:"} & set(r["script-src"]) and r["script-src-attr"] == ["'none'"]
    assert r["base-uri"] == ["'none'"] and r["form-action"] in (["'none'"], ["'self'"])
    assert not {"*", "https:", "http:"} & set(r["connect-src"]) and all(x.startswith(("https://", "wss://*.hf.space", "'self'", "blob:", "data:")) for x in r["connect-src"])
    assert "localhost" not in t[:t.index("<script")] and "127.0.0.1" not in t[:t.index("<script")]


@pytest.mark.parametrize("page", PAGES)
def test_no_script_inside_a_tag(page):
    t = (ROOT / page).read_text(encoding="utf-8")
    assert not re.search(r"<[^>]+\son(click|load|error|input|change|submit)\s*=", t) and "javascript:" not in t


def test_the_fingerprint_of_the_inline_script_is_right():
    import csp
    import ahead
    assert all(ahead.good(p) for p in PAGES)                              # otherwise: python3 server/ahead.py
    assert all(csp.good(p) for p in PAGES)                                # otherwise: python3 server/csp.py


def test_no_page_builds_programs_from_text():
    for f in [ROOT / "app.js", ROOT / "sw.js", *(ROOT / "js").glob("*.js")]:
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"\beval\(|new Function\(|document\.write\(", t), f.name


def test_no_secret_in_what_is_published():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    bad = re.compile(rb"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b|\bhf_[A-Za-z0-9]{30,}\b|\bAIza[A-Za-z0-9_-]{35}\b|\bgh[pousr]_[A-Za-z0-9]{36}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    for n in files:
        p = ROOT / n
        if n and p.is_file() and p.stat().st_size < 5_000_000:
            assert not bad.search(p.read_bytes()), n


def test_keys_are_not_left_in_the_open_store():
    """only keys.js may touch these four names in localStorage (to take the old ones out of it)"""
    for f in [ROOT / "app.js", *(ROOT / "js").glob("*.js"), ROOT / "index.html", ROOT / "studio.html"]:
        if f.name != "keys.js":
            t = f.read_text(encoding="utf-8")
            assert not re.search(r"localStorage\.(set|get)Item\(\s*[\"'`](owner_key|guest|hf_token|gemini_key)|localStorage\.(owner_key|guest|hf_token|gemini_key)\b", t), f.name


def test_every_answer_has_its_headers(api, B):
    jid = job(B, ALICE)
    for r in (api.get("/"), api.get("/nothing"), api.get("/me"), api.get("/me", headers={"X-Init-Data": signed(OWNER)}), api.get(f"/render/{jid}/video", headers={"X-Init-Data": signed(ALICE)})):
        h = r.headers
        assert h["x-content-type-options"] == "nosniff" and h["referrer-policy"] == "no-referrer" and "strict-transport-security" in h, r.url
        assert h.get("access-control-allow-origin") != "*" and "access-control-allow-credentials" not in h
        assert "server" not in h or "uvicorn" not in h["server"]


def test_the_page_of_a_video(api, B):
    import guard
    jid = job(B, ALICE, log=["<script>alert(1)</script>"], now="<img src=x onerror=alert(1)>")
    a, b = (api.get(f"/watch/{jid}/{guard.sign('watch', jid)}") for _ in range(2))
    c = a.headers["content-security-policy"]
    n = re.search(r"'nonce-([\w-]+)'", c)[1]
    assert f'<script nonce="{n}">' in a.text and n not in b.text and "'unsafe-inline'" not in re.search(r"script-src([^;]*)", c)[1] and "frame-ancestors" in c and "default-src 'none'" in c
    assert not re.search(r"<[^>]+\son\w+\s*=", a.text)


@pytest.mark.skipif(not shutil.which("node"), reason="no node here")
def test_the_app_only_talks_to_a_space():
    """a link can't send the app (and the keys in it) to somebody else's server"""
    t = (ROOT / "js" / "server.js").read_text(encoding="utf-8")
    m = re.search(r"(?:export )?const okUrl\s*=\s*(.+?);\s*(?:\n|export|const|//)", t, re.S) or re.search(r"(?:export )?(function okUrl\(.*?\n?\})\s*\n", t, re.S)
    assert m, "okUrl"
    code = "globalThis.location={hostname:'rabye87.github.io'};const f=" + m[1] + ";const L=" + repr(["https://rabye-taswira-bot.hf.space", "https://evil.example", "http://rabye-taswira-bot.hf.space", "https://x.hf.space.evil.example", "https://evil.example/.hf.space", "https://a@evil.example#.hf.space", "https://u:p@x.hf.space", "http://localhost:80", "javascript:alert(1)//.hf.space", ""]) + ";console.log(JSON.stringify(L.map(u=>!!f(u))))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True)
    assert r.stdout.strip() == "[true" + ",false" * 9 + "]", r.stdout + r.stderr[-300:]
