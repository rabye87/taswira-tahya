# Security test report: version 6.12 (2026-12-25, real server added 2026-12-26)

Everything ran on a work machine with invented keys, empty folders and pretended Telegram, Gemini and Hugging Face. Nothing was sent to the real server, no real person's data was
used, nothing was deleted anywhere. Section 6 is the one exception: harmless checks on the real server, with a guest pass and a test pattern.

## 1. The attack tests (`tests/security/`)
```
pip install -r server/requirements.txt pytest        # and ffmpeg
python -m pytest tests/security -q                   # SURF_DIR=<folder with the agent's Chromium> adds the test with a real browser
```
**232 passed, 1 skipped.** The skipped one needs torch; it was run apart, with the official torch 2.15.0, and passed.

| Asked for | File | Among what is tried |
|---|---|---|
| 1 Telegram authentication | `test_01_telegram_auth.py` | forged, changed, old, future and incomplete data; the bridge's key on each `/hook/` address |
| 2 Owner authorization | `test_02_owner.py` | another person and a guest on every owner's address; the 6.11 key is refused |
| 3 Expired sessions | `test_02_owner.py` | the end of a session, a link used twice or after 15 minutes, `/logout`, a new version number |
| 4 Forged `X-Forwarded-For` | `test_04_place.py` | one and two proxies, two lines, inside addresses, rubbish, not measured yet, no proxy |
| 5 Global guest quotas | `test_04_place.py` | per place, unknown places, all guests; **twelve requests in the same moment**; the AI's seats; a restart |
| 6 File formats | `test_06_files.py` | false names, cut files, too long, too big; real MP3, WAV, M4A, OGG, WEBM, MP4, MOV, JPG, PNG, WEBP pass |
| 7 FFmpeg protocols | `test_06_files.py` | playlists and concat lists that point to other files or to a network address; every FFmpeg call of the server goes through the same gate |
| 8 Expired links | `test_08_links.py` | each kind after its time, one letter changed, a later end written in it, a signature of another kind or video |
| 9 Other people's files | `test_08_links.py` | jobs, downloads, history, drawings; `../` in names; only the owner's videos kept; the cleaner after six hours |
| 10 Wrong model checksum | `test_10_supply.py` | a changed model, another commit, a package without its hash, a poisoned checkpoint |
| 11 Update commit | `test_10_supply.py` | short or non-hex numbers, a branch's name, one changed file, a false approval, an approval of another pin, no network |
| 12 Frontend rules | `test_12_pages.py` | the pages' policy and fingerprint, the server's headers, no secret in the repository, keys not in simple storage |
| Browser's walls | `test_13_browser.py` | the real Chromium with a hostile page that tries files, inside addresses, the cloud's metadata and our own server; names that change address; a cage with a hole is refused |

## 2. The same attack, before and after
| Attack | 6.11 | 6.12 |
|---|---|---|
| 100 guest passes from one place, each with an invented address in front | 100 given | 12 given (60 for everybody together while the proxies are not measured) |
| A video sent by somebody else than the owner | written in the owner's list | not kept |
| The owner's browser key | the same for ever | ends, and is closed by `/logout` |
| Talking photo, then «حسّن» | the second one fails until a restart | both work |

## 3. What tests found in this very work
- Checking a file before counting it opened a gap: twelve requests of the same moment all passed the limit of one. Counting and starting are now one step (`register`),
  as for `/send`. Both tests fail when the repair is taken out.
- Some links of old library items ended while the app still held them: the app now asks for a fresh one.

## 4. The project's own tests (nothing lost)
| What | Result |
|---|---|
| Server: chat, library, history, team, assistant, learning, search, sending (17 scripts) | pass. The live search for pictures could not be tried at the end: both picture sites answered 429 (too many questions from this machine) |
| Orders and film plans, without a browser | 133 + 39 + 30, all right |
| App in a phone-sized Chromium: editor, library, assistant, captions, film maker, download, share (28 scripts) | pass, no message of a blocked script or address |
| One sentence → whole film | 26 s, 1080×1920, H.264 with sound |
| Owner's link, locked keys, video page (15 checks) | pass |
| The app of 6.11 with the new server; the new app with a 6.11 server | guest, captions and download work in both |
| Real engines on this machine: talking photo, lips on a video, hands, movement, captions, 4K | each made its file, one after the other in the same server |
| Voice | torch brought and checked by the server's own installer; the real OpenVoice file opened with `weights_only=True`; a voice was converted and its words heard back right |

## 5. Tools
| Tool | Result |
|---|---|
| `pip-audit` | Pillow CVE-2026-137940 (no fix yet, part not used); 0 in what is installed while running; details in the dependency report |
| `bandit -ll` | 0 high, 19 medium, each read: 11 are addresses opened with a fixed `https://` start or by the local proxy, 4 are the owner's own private datasets, 4 are the listening address, a folder's name, an answer in XML from a public site, and the mode of a program we install |
| `pyflakes` | nothing new; three undefined names in an unused branch of the borrowed OpenVoice file |
| `node --check`, `py_compile` | all files |

## 6. On the real Space, after the owner put the new files (2026-12-26)
| Check | Result |
|---|---|
| Version and files | 6.12 runs; its `app.py` and `requirements.txt` are the published ones |
| 14 guest passes over one connection, each with another invented address | 12 given, then refused: the proxies were measured, the place's own number counts (60 would mean "not measured") |
| False owner's key, false Telegram person, another site, the bridge's door without its key | refused |
| Links with a false or changed signature, a later end written in, `../` | refused |
| A playlist sent as a video | refused (415) |
| A test picture through «حسّن», its link, then deleted | made; the link opened it; after deleting, 404 |

## 7. Not tested
Which wall the browser of the real Space gets (only the owner's own pages show it), the Docker image, the GPU Space, real iPhones, and an attack by an outside person.

## 8. The painter (7.0, `tests/security/test_14_painter.py`, on this machine)
A model writes a program, and the server runs it: this is the most dangerous thing the server does, so it has a wall of its own (`brush.py`).

| Attack | Result |
|---|---|
| From inside, past the JavaScript engine: open a file, list a folder, open a connection, start a program, make a process, send a signal | each refused by the kernel; when one gets through, the painter stays off |
| Programs that ask for `fetch`, `require`, `os`, `std`, `process.env`, `XMLHttpRequest`, `Worker`, a module | they don't exist there |
| Endless loop, memory that grows, endless recursion, a text that doubles, a regular expression that never ends | stopped by the limits |
| A canvas of 99 999 pixels, a film of 999 999 seconds | cut to the limits, or refused |
| Another person writes the painter's words, presses its keys, sends a copy | nothing starts, nothing is told |
| A copy with a false list, a path in a name, wrong types, 70 MB of nothing in a small file | refused, nothing is changed |

Not tested: the wall on the real Space (it tries itself there at every start and says so in the log), and an attack by an outside person.
