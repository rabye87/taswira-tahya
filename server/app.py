# السرفار متاع تصويرة تحيا: يجيب آخر نسخة من GitHub كل ما يتحلّ، ويتثبّت من كل ملف
import hashlib, json, time, urllib.request
from pathlib import Path

REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya/"
HERE = Path(__file__).resolve().parent


def get(path):
    for wait in (0, 3, 10, 30):
        time.sleep(wait)
        try:
            return urllib.request.urlopen(REPO + path, timeout=60).read()
        except OSError as e:
            err = e
    raise err


def update():
    m, new = json.loads(get("main/server/files.json")), {}
    for name, sha in m["files"].items():
        f = HERE / name.removeprefix("server/")
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != sha:
            new[f] = get(m["commit"] + "/" + name)
            if hashlib.sha256(new[f]).hexdigest() != sha:
                raise ValueError(name)
    for f, data in new.items():
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(data)
    print("server files:", m["commit"], len(new), "updated", flush=True)


try:
    update()
except Exception as e:
    print("server files: kept the old ones:", repr(e), flush=True)

if __name__ == "__main__":
    import uvicorn
    from bot_sender import app
    uvicorn.run(app, host="0.0.0.0", port=7860)
