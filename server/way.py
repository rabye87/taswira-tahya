"""🚪 6.12 The one way out for whatever opens addresses that somebody wrote (the agent's browser, the plain reader, «take the picture of this page»).

A small proxy on this machine only. For every connection it looks the name up ONCE, refuses it unless every address found is on the open internet,
and connects to that very address. So a name that says "public" when it is asked and "inside" a second later (DNS rebinding) gets nowhere: nobody
looks it up a second time. A redirect, a picture in a page, a script's request: all of them are new connections, and all pass here."""
import asyncio
import ipaddress
import os
import socket
import threading
from urllib.parse import urlsplit

PORTS = {80, 443, 8080, 8443}
MOST, QUIET = 96, 75                 # connections at once, seconds without a word
OUT = os.environ.get("SURF_PROXY", "")                      # only where the way out is itself a proxy (tests)
LOCAL = os.environ.get("SURF_LOCAL") == "1"                 # only for the tests: pages of this very machine
S = {"port": 0, "open": 0, "refused": 0}
_L, _up = threading.Lock(), threading.Event()


def inside(ip) -> bool:
    """Not an address of the open internet. The IPv4 address that hides in some IPv6 ones is looked at too."""
    ip = ipaddress.ip_address(str(ip).split("%")[0])
    if ip.version == 6:
        hid = ip.ipv4_mapped or ip.sixtofour or (ip.teredo or (None, None))[1]
        if hid is None and ip in ipaddress.ip_network("64:ff9b::/96"):
            hid = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
        if hid is not None and inside(hid):
            return True
    return not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_unspecified


def names(host: str) -> list:
    """The addresses of a name, or [] when it may not be opened: one address inside is enough to refuse all of it."""
    host = (host or "").strip("[]").rstrip(".").lower()
    if LOCAL and host in ("127.0.0.1", "localhost"):
        return ["127.0.0.1"]
    if not host or host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".corp", ".arpa")):
        return []
    try:
        return [] if inside(host) else [host]
    except ValueError:
        pass
    if "." not in host:
        return []
    try:
        l = list(dict.fromkeys(a[4][0] for a in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
    except (OSError, UnicodeError):
        return []
    return [] if any(inside(a) for a in l) else l


async def _dial(host, port):
    """A connection to it, or None."""
    if port not in PORTS and not LOCAL:
        return None
    loop = asyncio.get_running_loop()
    if OUT and not (LOCAL and host in ("127.0.0.1", "localhost")):
        l = await loop.run_in_executor(None, names, host)
        try:                                                 # a name that this machine can't look up itself is left to the proxy; a known inside one never
            ipaddress.ip_address(host.strip("[]"))
            known = True
        except ValueError:
            known = "." not in host or host.rstrip(".").endswith((".localhost", ".local", ".internal", ".lan", ".home", ".corp", ".arpa"))
        if not l and (known or await loop.run_in_executor(None, _resolves, host)):
            return None
        p = urlsplit(OUT)
        r, w = await asyncio.wait_for(asyncio.open_connection(p.hostname, p.port or 80), 15)
        w.write(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode())
        head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 20)
        if b" 200" not in head.split(b"\r\n")[0]:
            w.close()
            return None
        return r, w
    for a in (await loop.run_in_executor(None, names, host))[:4]:
        try:
            return await asyncio.wait_for(asyncio.open_connection(a, port), 12)
        except (OSError, asyncio.TimeoutError):
            continue
    return None


def _resolves(host):
    try:
        return bool(socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM))
    except (OSError, UnicodeError):
        return False


async def _pipe(r, w):
    try:
        while b := await asyncio.wait_for(r.read(1 << 16), QUIET):
            w.write(b)
            await asyncio.wait_for(w.drain(), QUIET)
    except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
        pass
    finally:
        try:
            w.close()
        except OSError:
            pass


async def _one(r, w):
    async def no(code, why):
        S["refused"] += code == 403
        w.write(f"HTTP/1.1 {code} {why}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode())
        await w.drain()
        w.close()
    S["open"] += 1
    try:
        if S["open"] > MOST:
            return await no(503, "Busy")
        head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 20)
        first, *rest = head.decode("latin-1").split("\r\n")
        method, target, _ = first.split(" ", 2)
        if method == "CONNECT":
            u = urlsplit("//" + target)
        else:
            u = urlsplit(target)
            if u.scheme != "http":                           # somebody who talks to this port as if it were a web page
                return await no(403, "Forbidden")
        host, port = u.hostname or "", u.port or 80
        far = await _dial(host, port)
        if not far:
            return await no(403, "Forbidden")
        fr, fw = far
        if method == "CONNECT":
            w.write(b"HTTP/1.1 200 OK\r\n\r\n")
        else:                                                # one request, then the line is closed: the next one is looked at again
            path = (u.path or "/") + ("?" + u.query if u.query else "")
            keep = [h for h in rest if h and h.split(":")[0].strip().lower() not in ("proxy-connection", "connection", "proxy-authorization", "keep-alive")]
            fw.write("\r\n".join([f"{method} {path} HTTP/1.1", *keep, "Connection: close", "", ""]).encode("latin-1"))
        await asyncio.gather(_pipe(r, fw), _pipe(fr, w))
    except (OSError, ValueError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
        try:
            w.close()
        except OSError:
            pass
    finally:
        S["open"] -= 1


def _run():
    async def go():
        s = await asyncio.start_server(_one, "127.0.0.1", 0, limit=1 << 16)
        S["port"] = s.sockets[0].getsockname()[1]
        _up.set()
        async with s:
            await s.serve_forever()
    asyncio.run(go())


def port() -> int:
    """The proxy's port (it starts at the first use)."""
    with _L:
        if not _up.is_set():
            threading.Thread(target=_run, daemon=True, name="way").start()
            if not _up.wait(10):
                raise RuntimeError("the way out did not open")
    return S["port"]


def out() -> str:
    return f"http://127.0.0.1:{port()}"
