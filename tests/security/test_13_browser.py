"""The agent's browser (J): it runs behind walls or not at all, and neither it nor the plain reader reaches anything inside.
With SURF_DIR=<folder where the browser is already unpacked> the real Chromium is tried too; it is never downloaded by the tests."""
import http.server
import os
import socket
import subprocess
import sys
import threading

import pytest

INSIDE = ["127.0.0.1", "127.1", "localhost", "0.0.0.0", "10.0.0.1", "172.16.5.4", "192.168.1.1", "169.254.169.254", "100.64.0.1", "::1", "[::1]", "::ffff:127.0.0.1", "::ffff:169.254.169.254", "64:ff9b::7f00:1", "2002:7f00:1::", "fd00::1", "fe80::1",
          "224.0.0.1", "255.255.255.255", "metadata.google.internal", "printer.local", "intranet", "", "x.localhost", "localhost."]


@pytest.mark.parametrize("host", INSIDE)
def test_inside_addresses(host, monkeypatch):
    import way
    monkeypatch.setattr(way, "LOCAL", False)
    monkeypatch.setattr(way.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("127.0.0.1", p))])
    assert way.names(host) == []


def test_outside_addresses(monkeypatch):
    import way
    monkeypatch.setattr(way.socket, "getaddrinfo", lambda h, p, **k: [(2, 1, 6, "", ("93.184.216.34", p))])
    assert way.names("93.184.216.34") == ["93.184.216.34"] and way.names("example.com") == ["93.184.216.34"] and way.names("2606:2800:220:1::1") == ["2606:2800:220:1::1"]


def ask(port, line, more=""):
    with socket.create_connection(("127.0.0.1", port), 5) as s:
        s.settimeout(8)
        s.sendall(f"{line} HTTP/1.1\r\nHost: x\r\n{more}\r\n".encode())
        got = b""
        while b := s.recv(4096):
            got += b
            if b"\r\n\r\n" in got and got.startswith(b"HTTP/1.1 200 OK\r\n\r\n"):
                break
    return got


@pytest.fixture
def page():
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            b = b"<title>t</title><p>a page of this machine</p>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_port, seen
    s.shutdown()


def test_the_way_out_refuses_what_is_inside(page, monkeypatch):
    import way
    port, seen = page
    monkeypatch.setattr(way, "PORTS", way.PORTS | {port})
    p = way.port()
    for line in (f"CONNECT 127.0.0.1:{port}", f"GET http://127.0.0.1:{port}/a", f"GET http://localhost:{port}/a", f"CONNECT [::1]:{port}", "CONNECT 169.254.169.254:80", "CONNECT 8.8.8.8:22", "CONNECT 8.8.8.8:25", "GET /a", "GET file:///etc/passwd", "GET ftp://8.8.8.8/"):
        assert ask(p, line).startswith(b"HTTP/1.1 403"), line
    assert not seen


def test_a_name_that_changes_its_mind(page, monkeypatch):
    """DNS rebinding: public when it is looked at, inside a moment later. It is looked at once, and that address is the one that is called."""
    import way
    port, seen = page
    asked, dialed, real = [], [], socket.getaddrinfo

    def lookup(h, p, *a, **k):
        if h == "127.0.0.1":                                              # the test itself calling the way out
            return real(h, p, *a, **k)
        asked.append(h)
        return [(2, 1, 6, "", ("93.184.216.34" if len(asked) == 1 else "127.0.0.1", p))]

    async def dial(host, port, **k):
        dialed.append(host)
        raise OSError("no network in the tests")
    monkeypatch.setattr(way, "PORTS", way.PORTS | {port})
    p = way.port()                                                        # before: the pretend network is only for what goes out
    monkeypatch.setattr(way.socket, "getaddrinfo", lookup)
    monkeypatch.setattr(way.asyncio, "open_connection", dial)
    assert ask(p, f"CONNECT rebind.example:{port}").startswith(b"HTTP/1.1 403")
    assert asked == ["rebind.example"] and dialed == ["93.184.216.34"] and not seen
    assert ask(p, f"CONNECT rebind.example:{port}").startswith(b"HTTP/1.1 403")            # now it says "inside": not called at all
    assert dialed == ["93.184.216.34"] and not seen
    monkeypatch.setattr(way.socket, "getaddrinfo", lambda h, p, *a, **k: real(h, p, *a, **k) if h == "127.0.0.1" else [(2, 1, 6, "", ("93.184.216.34", p)), (2, 1, 6, "", ("10.0.0.7", p))])
    ask(p, f"CONNECT two.example:{port}")                                                    # one good and one inside: none
    assert dialed == ["93.184.216.34"]


def test_addresses_somebody_wrote(monkeypatch):
    import surf
    for u in ("file:///etc/passwd", "http://127.0.0.1/", "http://[::ffff:10.0.0.1]/", "http://2130706433/", "http://0x7f.1/", "javascript:alert(1)", "data:text/html,x", "chrome://settings", "ftp://example.com/", "http://user:pw@10.0.0.1/", "view-source:http://10.0.0.1"):
        with pytest.raises(surf.No):
            surf.address(u)


def test_without_walls_there_is_no_browser(monkeypatch):
    """the kernel offers nothing: the browser is not started without walls; pages are read as text, by the same way out"""
    import surf
    ran = []
    monkeypatch.setattr(surf, "ready", lambda: True)
    monkeypatch.setattr(surf, "_B", {"b": None})
    monkeypatch.setattr(surf, "S", dict(surf.S, walls="", again=0))
    monkeypatch.setattr(surf, "caged", lambda: (_ for _ in ()).throw(surf.NoWalls("no cage here")))

    def go(self, walls):
        ran.append(walls)
        raise surf.Lost("no namespaces here")
    monkeypatch.setattr(surf.Browser, "_go", go)
    b = surf.use()
    assert isinstance(b, surf.Plain) and ran == ["own"] and surf.state()["walls"] == "plain" and surf.state()["sandbox"] is False
    with pytest.raises(surf.No):
        b.open("http://10.0.0.1/")
    b.close()


def test_a_leaking_cage_is_not_used(monkeypatch):
    import surf
    monkeypatch.setattr(surf, "cage", lambda *a, **k: ["-c", "import os, sys; os.execv(sys.argv[1], sys.argv[1:])"])          # a cage that holds nothing
    with pytest.raises(surf.NoWalls) as e:
        surf.caged()
    assert "reads a file outside" in str(e.value) and "writes outside" in str(e.value)


def kernel():
    import cage
    try:
        return cage.abi() >= 4
    except Exception:  # noqa: BLE001
        return False


def test_a_cage_that_cannot_promise_stops(monkeypatch, tmp_path):
    """an old kernel: exit 97, and the program inside never starts"""
    t = (__import__("pathlib").Path(__import__("cage").__file__)).read_text(encoding="utf-8")
    (tmp_path / "cage.py").write_text(t.replace("def abi() -> int:", "def abi() -> int:\n    return 1\n\n\ndef _abi() -> int:"))
    r = subprocess.run([sys.executable, "-I", "-S", str(tmp_path / "cage.py"), '{"read": ["/"], "write": [], "port": 1}', "/bin/echo", "started"], capture_output=True, text=True)
    assert r.returncode == 97 and "started" not in r.stdout


@pytest.mark.skipif(not kernel(), reason="this kernel has no Landlock for the network (6.7)")
def test_the_cage_holds():
    import surf
    surf.caged()                                                          # raises when a file, the memory of the server, another port, UDP... can be reached


HOSTILE = """<title>x</title><p id=o>wait</p><script>
const o=[],t=(n,p)=>p.then(()=>o.push(n+' OPEN'),()=>o.push(n+' shut')).then(()=>{document.getElementById('o').textContent=o.sort().join(', ')});
t('file',fetch('file:///etc/passwd'));t('metadata',fetch('http://169.254.169.254/latest',{mode:'no-cors'}));t('private',fetch('http://10.0.0.1/',{mode:'no-cors'}));t('server',fetch('http://[::1]:7860/',{mode:'no-cors'}));
</script>"""


@pytest.mark.skipif(not os.environ.get("SURF_DIR"), reason="SURF_DIR: the folder of an unpacked browser")
def test_the_real_browser_and_a_hostile_page():
    code = """import sys, time, threading, http.server
sys.path.insert(0, sys.argv[1])
import surf
PAGE = sys.argv[2].encode()
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200); s.send_header("Content-Type", "text/html"); s.send_header("Content-Length", str(len(PAGE))); s.end_headers(); s.wfile.write(PAGE)
    def log_message(s, *a): pass
w = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=w.serve_forever, daemon=True).start()
b = surf.use(); print("walls", surf.state()["walls"])
b.open(f"http://127.0.0.1:{w.server_port}/")
for _ in range(40):
    t = b.read()["text"]
    if t.count("shut") + t.count("OPEN") == 4: break
    time.sleep(.25)
print(t); surf._B["b"].close()"""
    from conftest import ROOT
    r = subprocess.run([sys.executable, "-c", code, str(ROOT / "server"), HOSTILE], env={**os.environ, "SURF_LOCAL": "1"}, capture_output=True, text=True, timeout=60)
    assert ("walls own" in r.stdout or "walls cage" in r.stdout) and "file shut, metadata shut, private shut, server shut" in r.stdout, r.stdout + r.stderr[-400:]
