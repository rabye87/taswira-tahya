"""⚡ 6.13 The app's two pages name every file that they start with (<link rel="modulepreload">), so the phone asks for all of them at once. Without it, it finds
them one after the other: each file is read before the phone knows which ones it needs next (five times there and back for the home page).
      python3 server/ahead.py          (before server/csp.py; server/pin.py refuses pages where this was forgotten)"""
import os
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
PAGES = {"index.html": "app.js", "studio.html": "js/studio.js"}
MARK = re.compile(r'(?:<link rel="modulepreload" href="[^"]*">\n)+')
IMPORT = re.compile(r'^(?:import|export)\b(?:[^;"\n]*?\bfrom)?\s*"(\.[^"]+)"', re.M)


def files(first: str) -> list:
    """what a file imports, and what these import, the nearest first; not what is only brought when it is needed (import(...))"""
    seen, turn = [first], [first]
    while turn:
        nxt = []
        for f in turn:
            for x in IMPORT.findall((R / f).read_text(encoding="utf-8")):
                p = os.path.normpath(os.path.join(os.path.dirname(f), x)).replace(os.sep, "/")
                if p not in seen:
                    seen.append(p)
                    nxt.append(p)
        turn = nxt
    return seen


def page(name: str) -> str:
    s = MARK.sub("", (R / name).read_text(encoding="utf-8"))
    at = re.search(r'<link rel="stylesheet"[^>]*>\n', s)
    if not at:
        sys.exit(name + ": no place for the list of files")
    return s[:at.start()] + "".join(f'<link rel="modulepreload" href="{f}">\n' for f in files(PAGES[name])) + s[at.start():]


def good(name: str) -> bool:
    return page(name) == (R / name).read_text(encoding="utf-8")


if __name__ == "__main__":
    for n in PAGES:
        t = page(n)
        print(n, "already right" if good(n) else "written", len(files(PAGES[n])), "files")
        (R / n).write_text(t, encoding="utf-8")
