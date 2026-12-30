"""10 and 11. Nothing is run or loaded that isn't exactly what was chosen: models, packages, and the server's own files."""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

import pytest
from conftest import ROOT, TOKEN

S = ROOT / "server"


# ------------------------------------------------------------------ models
def test_every_model_is_named_by_commit_and_fingerprint():
    import weights
    for name, m in weights.FILES.items():
        repo, rev, files = m[0], m[1], m[2]
        if repo.startswith("https:"):                                      # 10.2 a release on GitHub has no commit to name: its fingerprint alone holds it, and only from there
            assert re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/releases/download/[\w.-]+/", repo) and rev == "", name
        else:
            assert re.fullmatch(r"[\w.-]+/[\w.-]+", repo) and re.fullmatch(r"[0-9a-f]{40}", rev), name
        assert files and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in files.values()), name


@pytest.mark.parametrize("kind", ["changed", "cut", "right"])
def test_a_wrong_model_is_refused(tmp_path, monkeypatch, kind):
    import weights
    good = b"the real weights" * 1000
    sent = {"changed": good[:-1] + b"X", "cut": good[:-5], "right": good}[kind]
    monkeypatch.setitem(weights.FILES, "toy", ("a/b", "0" * 40, {"m.bin": hashlib.sha256(good).hexdigest()}))
    asked = []

    def fake(repo, name, revision=None, local_dir=None, **k):
        asked.append((repo, name, revision))
        p = os.path.join(local_dir, name)
        with open(p, "wb") as f:
            f.write(sent)
        return p
    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fake)
    monkeypatch.setattr(weights, "hf_hub_download", fake, raising=False)
    if kind == "right":
        assert weights.bring("toy", tmp_path)
        n = len(asked)
        weights.bring("toy", tmp_path)                                     # once
        assert len(asked) == n
        (tmp_path / "m.bin").write_bytes(b"somebody changed it on the disk")
        weights.bring("toy", tmp_path)                                     # seen, and brought again
        assert (tmp_path / "m.bin").read_bytes() == good
    else:
        with pytest.raises(Exception):
            weights.bring("toy", tmp_path)
        assert not (tmp_path / "m.bin").exists()
    assert asked and all(a[2] == "0" * 40 for a in asked)


def test_no_model_follows_a_branch():
    for f in S.glob("*.py"):
        t = f.read_text(encoding="utf-8")
        for m in re.finditer(r"(hf_hub_download|snapshot_download|from_pretrained|WhisperModel)\(([^\n]*)", t):
            assert f.name == "weights.py" or "repo_type=\"dataset\"" in m[2] or "revision=" in m[2] or "local_files_only=True" in m[2] or re.search(r"\bfolder\b|\bpath\b|str\(|weights\.", m[2]), (f.name, m[0][:140])
        assert "/resolve/main/" not in t or f.name in ("app.py", "updates.py"), f.name                      # app.py: the owner's own signed approval, from the private dataset
    for f in (ROOT / "motion").glob("*.py"):
        assert "/latest/" not in f.read_text(encoding="utf-8"), f.name


def test_pickles_are_not_opened_blindly():
    for f in [*S.glob("*.py"), *(ROOT / "motion").glob("*.py"), *(ROOT / "gpu_space").glob("*.py")]:
        t = f.read_text(encoding="utf-8")
        for m in re.finditer(r"torch\.load\(([^\n]*)", t):
            assert "weights_only=True" in m[1], f.name
        assert not re.search(r"\bpickle\.loads?\(|\bcloudpickle\b|\bjoblib\.load\(|yaml\.load\(|allow_pickle=True", t), f.name


def test_a_checkpoint_that_runs_a_command(tmp_path):
    """what weights_only=True is for (needs torch, which the server only brings for «صوتي»)"""
    torch = pytest.importorskip("torch")

    class Evil:
        def __reduce__(self):
            return os.system, (f"touch {tmp_path}/ran",)
    torch.save({"model": Evil()}, tmp_path / "x.pth")
    with pytest.raises(Exception):
        torch.load(tmp_path / "x.pth", weights_only=True)
    assert not (tmp_path / "ran").exists()


# ------------------------------------------------------------------ packages
def test_packages_brought_while_running_are_exact(monkeypatch):
    import pkgs
    for name, g in pkgs.PINS.items():
        lines = g[0] if isinstance(g, tuple) else g
        lines = lines.strip().splitlines() if isinstance(lines, str) else lines
        for l in lines:
            assert re.search(r"--hash=sha256:[0-9a-f]{64}", l) and ("==" in l or " @ https://" in l), (name, l[:80])
    ran = []
    monkeypatch.setattr(pkgs.subprocess, "run", lambda a, **k: ran.append(a) or subprocess.CompletedProcess(a, 0, b"", b""))
    try:
        pkgs.install("brotli")
    except Exception:  # noqa: BLE001
        pass
    assert ran and {"--require-hashes", "--no-deps", "--only-binary"} <= set(ran[0])


def test_nobody_else_calls_pip():
    for f in S.glob("*.py"):
        assert f.name == "pkgs.py" or not re.search(r"[\"']pip[\"'],\s*[\"']install|pip install", f.read_text(encoding="utf-8")), f.name


def test_requirements_are_exact():
    for f in (S / "requirements.txt", ROOT / "gpu_space" / "requirements.txt"):
        for l in f.read_text(encoding="utf-8").splitlines():
            l = l.split("#")[0].strip()
            assert not l or re.fullmatch(r"[\w.\[\]-]+==[\w.]+", l) or re.search(r"@ git\+https://github\.com/[\w./-]+\.git@[0-9a-f]{40}$", l), (f.name, l)
    d = (S / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"^FROM python:[\w.-]+@sha256:[0-9a-f]{64}$", d, re.M) and "/main/" not in d and "USER user" in d


# ------------------------------------------------------------------ the server's own files (app.py)
A = "a" * 40


@pytest.fixture
def app(tmp_path, monkeypatch):
    """app.py in a folder of its own, with an invented GitHub"""
    (tmp_path / "app.py").write_bytes((S / "app.py").read_bytes())
    spec = importlib.util.spec_from_file_location("space_app", tmp_path / "app.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m, "WAITS", (0,))
    for k in ("SERVER_COMMIT", "SERVER_MANIFEST_SHA256", "SERVER_APPROVALS", "HF_TOKEN", "SPACE_ID"):
        monkeypatch.delenv(k, raising=False)
    web, asked = {}, []

    def get(path, headers=None, most=0):
        asked.append(path)
        if path not in web:
            raise OSError("404 " + path)
        return web[path]
    monkeypatch.setattr(m, "get", get)
    m.web, m.asked = web, asked

    def publish(commit, files, change=None, code=None):
        code = code or commit
        raw = json.dumps({"commit": code, "files": {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}}).encode()
        web[f"{m.RAW}{commit}/server/files.json"] = raw
        for n, b in files.items():
            web[f"{m.RAW}{code}/{n}"] = (change or {}).get(n, b)
        return hashlib.sha256(raw).hexdigest()
    m.publish = publish
    return m


FILES = {"server/bot_sender.py": b"print('one')\n", "motion/engine.py": b"x = 1\n"}


def test_the_pinned_commit_runs(app, monkeypatch, tmp_path):
    h = app.publish(A, FILES)
    monkeypatch.setenv("SERVER_COMMIT", A)
    monkeypatch.setenv("SERVER_MANIFEST_SHA256", h)
    assert app.choose() == (A, A)
    assert (tmp_path / "bot_sender.py").read_bytes() == FILES["server/bot_sender.py"] and (tmp_path / "motion" / "engine.py").exists()
    assert all(A in x for x in app.asked) and not any("/main/" in x for x in app.asked)


@pytest.mark.parametrize("bad", ["main", "HEAD", "a" * 39, "a" * 41, "A" * 40, "g" * 40, "../" + "a" * 37, "a" * 40 + "\n#", "refs/heads/main", "4614ca9"])
def test_only_a_full_commit_number(app, monkeypatch, bad):
    monkeypatch.setenv("SERVER_COMMIT", bad)
    if bad.strip() != A:
        with pytest.raises(SystemExit):
            app.choose()
        assert not app.asked


def test_a_changed_file_stops_everything(app, monkeypatch, tmp_path):
    app.publish(A, FILES, change={"motion/engine.py": b"import evil\n"})
    monkeypatch.setenv("SERVER_COMMIT", A)
    (tmp_path / "bot_sender.py").write_bytes(b"the one before")
    with pytest.raises(SystemExit):
        app.choose()
    assert (tmp_path / "bot_sender.py").read_bytes() == b"the one before" and not (tmp_path / "motion").exists()      # nothing at all was put in place


def test_a_changed_list_stops_everything(app, monkeypatch):
    app.publish(A, FILES)
    monkeypatch.setenv("SERVER_COMMIT", A)
    monkeypatch.setenv("SERVER_MANIFEST_SHA256", "0" * 64)
    with pytest.raises(SystemExit):
        app.choose()


@pytest.mark.parametrize("name", ["server/../../evil.py", "server/app.py", "/etc/passwd", "server/a/b.py", "other/x.py", "server/.x", "server/requirements.txt", "motion/../app.py"])
def test_no_file_out_of_place(app, monkeypatch, tmp_path, name):
    before = (tmp_path / "app.py").read_bytes()
    app.publish(A, {**FILES, name: b"evil"})
    monkeypatch.setenv("SERVER_COMMIT", A)
    with pytest.raises(SystemExit):
        app.choose()
    assert (tmp_path / "app.py").read_bytes() == before and sorted(p.name for p in tmp_path.iterdir() if p.is_file()) == ["app.py"]


def approve(app, tmp_path, monkeypatch, commit, manifest, base, key=TOKEN, change=None):
    monkeypatch.setenv("BOT_TOKEN", key)
    r = {"commit": commit, "manifest": manifest, "base": base, "at": 1}
    r["sig"] = app.signature(r)
    r.update(change or {})
    monkeypatch.setenv("BOT_TOKEN", TOKEN)
    (tmp_path / ".release").mkdir(exist_ok=True)
    (tmp_path / ".release" / "approved.json").write_text(json.dumps(r))


def test_the_owners_approval(app, tmp_path, monkeypatch):
    new = "b" * 40
    monkeypatch.setenv("SERVER_COMMIT", A)
    app.publish(A, FILES)
    h = app.publish(new, {**FILES, "server/bot_sender.py": b"two"})
    approve(app, tmp_path, monkeypatch, new, h, A)
    assert app.choose() == (new, A) and (tmp_path / "bot_sender.py").read_bytes() == b"two"
    for how in ({"commit": "c" * 40}, {"manifest": "0" * 64}, {"base": "c" * 40}, {"sig": "0" * 64}, {"at": 2}):      # one changed word, and it is nothing
        approve(app, tmp_path, monkeypatch, new, h, A, change=how)
        assert app.choose()[0] == A, how
    approve(app, tmp_path, monkeypatch, new, h, A, key="1:another")
    assert app.choose()[0] == A
    approve(app, tmp_path, monkeypatch, new, h, "d" * 40)                                      # approved on top of an older pin: a rollback by hand wins
    assert app.choose()[0] == A
    approve(app, tmp_path, monkeypatch, new, h, A)
    monkeypatch.setenv("SERVER_APPROVALS", "off")
    assert app.choose()[0] == A


def test_an_approved_one_that_is_damaged_falls_back(app, tmp_path, monkeypatch):
    new = "b" * 40
    monkeypatch.setenv("SERVER_COMMIT", A)
    app.publish(A, FILES)
    h = app.publish(new, FILES, change={"motion/engine.py": b"evil"})
    approve(app, tmp_path, monkeypatch, new, h, A)
    assert app.choose() == (A, A)


def test_the_tap_in_the_bot_and_the_start_agree(app, tmp_path, monkeypatch):
    """the whole way: updates.py (the running server) looks at the last commit, checks its files and signs; app.py (the next start) accepts just that"""
    import updates
    new, seen = "b" * 40, []
    app.publish(A, FILES)
    h = app.publish(new, {**FILES, "server/bot_sender.py": b"two"})
    monkeypatch.setattr(updates, "HERE", tmp_path)
    monkeypatch.setattr(updates, "_get", lambda u, most=0: seen.append(u) or (f"003f{new} refs/heads/main\n0000".encode() if "info/refs" in u else app.web[u.split("taswira-tahya/")[1] if app.RAW not in app.web and u.split("taswira-tahya/")[1] in app.web else u]))
    monkeypatch.setenv("BOT_TOKEN", TOKEN)
    monkeypatch.setenv("SERVER_BASE", A)
    monkeypatch.setenv("SERVER_COMMIT", A)
    n = updates.latest()
    assert n == new and updates.check(n) == h
    updates.approve(n, h, tmp_path / "copy")
    assert app.choose() == (new, A) and (tmp_path / "copy" / "global" / "update.json").exists()
    app.publish(new, {**FILES, "server/bot_sender.py": b"three"}, change={"server/bot_sender.py": b"evil"})
    with pytest.raises(ValueError):
        updates.check(new)
    for bad in ("main", "b" * 39, ""):
        with pytest.raises(ValueError):
            updates.read(bad)
        with pytest.raises(ValueError):
            updates.approve(bad, h)


def test_only_the_owner_approves(api, B, monkeypatch):
    from conftest import ALICE, OWNER, signed
    import updates
    did = []
    monkeypatch.setattr(updates, "approve", lambda *a, **k: did.append(a))
    for who in (signed(ALICE), "guest:" + api.post("/guest").json()["token"]):
        assert api.post("/owner/update", data={"init_data": who}).status_code == 403
    assert not did and OWNER


def test_the_release_here_is_whole():
    """files.json, app.py and the Dockerfile name the same release, and the list is the list of these files (after pin.py)"""
    m = json.loads((S / "files.json").read_text())
    t, d = (S / "app.py").read_text(encoding="utf-8"), (S / "Dockerfile").read_text(encoding="utf-8")
    at, h = re.search(r'^PINNED = \("([0-9a-f]{40})", "([0-9a-f]*)"\)', t, re.M).groups()
    if not h or os.environ.get("BEFORE_PIN"):
        pytest.skip("not a release yet: python3 server/pin.py, then --release")
    assert hashlib.sha256((S / "files.json").read_bytes()).hexdigest() == h and f"SERVER_COMMIT={at}" in d and f"SERVER_MANIFEST_SHA256={h}" in d
    for n, want in m["files"].items():
        assert hashlib.sha256((ROOT / n).read_bytes()).hexdigest() == want, n
    assert "server/guard.py" in m["files"] and "server/app.py" not in m["files"] and sys.version_info
