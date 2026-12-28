"""🧙 9.1 The stronger ones, for the engineer (coder.py): who they are today, and how they are asked.

  writes      the strongest free model that this server's key may use (Gemini 4 Hydrogen came in November 2026; the rest of the server takes the «flash» family,
              so its share is there for the engineer), then the full flash ones
  advises     another one than the one that wrote: after two wrong answers it looks at the mistake with fresh eyes, says the cause and the way in words, no code
Only names that Google gives for nothing are ever asked (FREE): a stronger one that costs money is never touched, whatever the key could pay for.
A name that says «enough for today» rests until midnight in California, one that is gone rests for a day. Only our own public code and the shape of an error are sent."""
import base64
import re
import threading
import time

import gem

FREE = re.compile(r"gemini-(\d+)(?:\.(\d+))?-(hydrogen|flash)(?!-lite)[a-z0-9.-]*")
_L = threading.RLock()
_S = {"t": 0.0, "names": [], "off": {}, "who": ""}


class Nobody(RuntimeError):
    """none of them answers now"""


def _rank(n):
    m = FREE.fullmatch(n)
    return (m[3] != "hydrogen", -int(m[1]), -int(m[2] or 0), "preview" in n or "exp" in n, len(n), n)


def names(k=None) -> list:
    """the strongest first; asked once in six hours"""
    with _L:
        if _S["names"] and time.time() - _S["t"] < 21600:
            return list(_S["names"])
    got = []
    try:
        r = gem.web.get(f"{gem.API}?pageSize=200", headers={"x-goog-api-key": k or gem.key()}, timeout=12)
        for m in r.json().get("models", []):
            n = str(m.get("name", "")).replace("models/", "")
            if FREE.fullmatch(n) and not any(x in n for x in gem.NOT) and "generateContent" in (m.get("supportedGenerationMethods") or []):
                got.append(n)
    except Exception:  # noqa: BLE001
        pass
    with _L:
        if got:
            _S["names"], _S["t"] = sorted(got, key=_rank), time.time()
        return list(_S["names"])


def awake(k=None) -> list:
    with _L:
        return [n for n in names(k) if _S["off"].get(n, 0) < time.time()]


def _rest(n, code, text=""):
    w = gem.room(text) if code == 429 else 86400 if code in (403, 404) else 60
    with _L:
        _S["off"][n] = gem.midnight() if w is None else time.time() + w


def ask(prompt: str, tokens=2200, temp=.2, skip=(), k=None, most=3, deep=True, shots=()) -> tuple:
    """-> (the words, who said them). skip: names that are not asked this time; shots: pictures (JPEG) that belong to the question. Nobody when none of them answers"""
    k = k or gem.key()
    if not k:
        raise Nobody("no key")
    for n in [n for n in awake(k) if n not in skip][:most]:
        for think in (({"thinkingLevel": "high"}, {"thinkingLevel": "low"}, None) if deep else ({"thinkingLevel": "low"}, None)):
            try:
                r = gem.web.post(f"{gem.API}/{n}:generateContent", headers={"x-goog-api-key": k}, timeout=280, json={"contents": [{"role": "user", "parts": [{"text": prompt}, *[{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(b).decode()}} for b in shots]]}], "generationConfig": {"temperature": temp, "maxOutputTokens": tokens + (20000 if deep else 4000), **({"thinkingConfig": think} if think else {})}})
            except Exception:  # noqa: BLE001
                _rest(n, 0)
                break
            if r.status_code == 400 and think and "API key" not in r.text:
                continue                                                 # it doesn't know this way of saying how long to think
            if r.status_code != 200:
                _rest(n, r.status_code, r.text)
                break
            try:
                t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")).strip()
            except (KeyError, IndexError, TypeError, ValueError):
                t = ""
            if t:
                _S["who"] = n
                return t, n
            break
    raise Nobody("none")


def plain(n: str) -> str:
    """gemini-4-hydrogen → Gemini 4 Hydrogen"""
    return "Claude" if n == "claude" else " ".join(w.capitalize() for w in re.sub(r"-(?:latest|preview.*|it|\d{2}-\d{4})$", "", n or "").split("-"))[:40]
