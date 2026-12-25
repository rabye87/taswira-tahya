# Security remediation report: version 6.12 (2026-12-25)

What was found in 6.11 (commit `4614ca9`), what 6.12 does about it, how that was tested, and what is still open. This is a report on the ten areas that were asked
for and on what was met on the way. It is not a promise that nothing else exists: **no project is 100% secure**, and this one was not tested by an outside party.

Backup before any change: branch `backup/pre-security-6.11`. Related: [`SECURITY_TEST_REPORT.md`](SECURITY_TEST_REPORT.md),
[`SECURITY_DEPLOYMENT_GUIDE.md`](SECURITY_DEPLOYMENT_GUIDE.md), [`SECURITY_DEPENDENCY_REPORT.md`](SECURITY_DEPENDENCY_REPORT.md).

## 1. Before and after

| | Weakness in 6.11 (read in the code) | Level | 6.12 | State |
|---|---|---|---|---|
| **A** | At each start `app.py` ran whatever the branch `main` held. The hashes came from the same branch, so they proved nothing against a changed branch. The Dockerfile did the same with no hash | **Critical** | One full commit number, and the SHA-256 of its list of files. All files are checked before any is put in place; one difference and nothing starts. The owner approves the next version in the bot; the approval is signed | Fixed **once the new `app.py` is pasted in the Space** (guide, step 1) |
| **B** | `client_ip()` believed the first entry of `X-Forwarded-For`, which the visitor writes: a new invented address was a new visitor with new limits | **Critical** | The line is read only when the connection comes from a trusted proxy, and only the entries our own proxies wrote, counted from the end. How many they are is set or **measured** by a call to ourselves; until known, all the unknown share one count. Limits per person, per place, for all guests, for the free AI, for the queue and for uploads | Fixed; the measuring is to be seen on the real Space |
| **C** | Old FastAPI, Starlette, python-multipart in the Dockerfile (13 advisories); most lines without a version; packages installed while running with no check | **High** | Exact versions everywhere; the ones installed while running also by SHA-256 | Fixed; 1 advisory without a fix (Pillow, unused part) |
| **D** | What was sent went to FFmpeg by its extension or its declared type. FFmpeg could follow a playlist to other files. Many commands had no time limit | **High** | `media.py`: the first bytes decide the kind; then length, size and what is inside; every FFmpeg input is limited to local files of the known kinds; a time limit on each command; no shell | Fixed |
| **E** | OpenVoice was opened with `weights_only=False` (a changed model file could run commands) from a moving branch; Whisper, Qwen, Gemma without a commit or hash | **High** | `weights.py`: full commit and SHA-256 for each file; `weights_only=True`, tried on the real checkpoint (it holds only tensors) | Fixed |
| **F** | A video sent through `/send` by **anybody** was kept in the owner's private dataset. Files left by a restart, and other people's avatars, stayed. The app said "deleted after six hours" with nothing that did it on time | **High** | Only the owner's own are kept (one gate, `keep_video`). A cleaner every five minutes, tested. The app and the README now say what is kept, for how long, and what goes to Gemini | Fixed; see 4.6 for old items |
| **G** | The owner's key for the browser never ended and could not be cancelled without changing the bot's token | **High** | Sessions: a link that works once (15 min), a session of 30 days, `/logout` for all at once, a version number. The server keeps only fingerprints | Fixed |
| **H** | Links to a video's page never ended; the same key opened the page and the owner's talk with the agents | Medium | Signed end time, seven days at most; the talk needs a separate key, sent in a header | Fixed |
| **I** | No rules for the pages; keys as plain text in `localStorage`; `?srv=` could send the app, and its keys, to another server | Medium | Content-Security-Policy with no inline script and no `eval`; keys encrypted with a key the browser doesn't give out; only `https://<name>.hf.space` can be the server; every text from outside is escaped | Fixed as far as GitHub Pages allows (4.3) |
| **J** | When Chromium's own sandbox did not start, the agent's browser ran with `--no-sandbox` | **High** | Chromium's sandbox, or a cage made of the kernel's Landlock and seccomp that is **tried with an escaping program first**, or no browser: pages are read as text. Everything goes out by one local proxy that refuses inside addresses | Fixed; which of the three the real Space allows is to be seen there |

## 2. What was met on the way (5, "additional review")

**Verified and repaired**
- *Resource exhaustion*: a request could fill the memory before its size was looked at. It is now counted while it arrives (`guard.Gate`), with a limit per address of the server and for all together.
- *SSRF, DNS rebinding*: names were looked up once to be judged and a second time to be opened. Now it is one look-up, and that very address is called (`way.py`).
- *Stored text shown as HTML*: a few places in the pages put a server's text in the page with only part of it escaped.
- *Secrets in the error log* that a person can copy from the app: scrubbed.
- *Availability, not security*: after one "talking photo", the lips, «حسّن» and the ear of «كتابة» failed until the next restart, because that engine took one set of
  threads for the whole program. Seen on 6.11 and 6.12 with the same test, repaired in 6.12.

**Looked at, in order**: Telegram's signature on every request, compared in constant time; the bridge's key on the five `/hook/` addresses; other people's jobs, downloads, drawings and history;
file names in addresses; CSRF (no cookies: a foreign site has nothing to ride on, and its origin is refused); no secret in the repository or its published files.

**Hypotheses, not proven**: a person with the video's link can pass it on while it lives (that is what a link is); a hostile file could still meet an unknown flaw inside FFmpeg itself.

## 3. What changed in the code

| New | For |
|---|---|
| `server/updates.py`, `server/app.py`, `server/pin.py` | A |
| `server/guard.py` | B, H, sizes, headers |
| `server/pkgs.py`, `server/weights.py` | C, E |
| `server/media.py` | D |
| `server/sessions.py` | G |
| `server/csp.py`, `js/keys.js` | I |
| `server/cage.py`, `server/way.py` | J |
| `tests/security/` | the tests |

Changed: `app.js`, `index.html`, `studio.html`, `sw.js`, `js/{agent,library,orders,server,shelf}.js`, `motion/{engine,learn,moves}.py`, `gpu_space/requirements.txt`,
`server/{agents_team,bot_sender,brain_report,captions,director_agent,draw,enc,enhance,finder,lipsync,mesh_lipsync,neural_lipsync,nl_render,open_agent,reader,shelf,studio,surf,vault,voice,watch_learn}.py`,
`server/{watch.html,requirements.txt,Dockerfile,README.md,files.json}`. No feature was removed and no screen redesigned. The whole difference: `git diff backup/pre-security-6.11 main`.

The heart of four of them:
```python
# A, app.py: all or nothing
if sha(new[f]) != h: raise ValueError("not the expected file: " + name)      # before any file is written
# B, guard.py: only what our proxies wrote
if not k or len(way) < k: return None                                       # not known: shares one count
a = _ip(way[-k])
# D, media.py: before every -i
out += ["-protocol_whitelist", "file,pipe,fd"] + ["-format_whitelist", FORMATS] + ["-i", src]
# E, voice.py, after the commit and SHA-256 of weights.py
sd = torch.load(ckpt, map_location="cpu", weights_only=True)
```

**What an old phone or an old server sees.** Addresses and answers are the same; `watch_key` was added to `/render/{id}`. An app from before keeps working with the new server and the new app with a
6.11 server. The owner's old browser key is refused by the new server: `/app` in the bot gives a new link.

## 4. What is still open

1. **Until `app.py` is pasted by hand, A is not fixed**: the Space's old `app.py` still takes the branch `main`. The bot says so to the owner.
2. **The GitHub account is trusted.** Who can publish on `main` can offer a version, and the owner can approve it without seeing what is in it. Two-step sign-in on GitHub, Hugging Face,
   Cloudflare and Telegram matters more than any line here.
3. **GitHub Pages sends no headers**: `frame-ancestors` can't be set for the app (Telegram's web version shows it in a frame anyway). All the projects of `rabye87.github.io` share
   one origin: another page published there could read this app's storage. Don't publish others' code there, or give the app its own domain. `connect-src` allows every
   `*.hf.space`, because the free engines live there.
4. **To be seen on the real Space**: how many proxies stand before it, and which wall the browser gets. The owner's `/me` shows both. If the measuring fails, limits are still there but shared by all the unknown.
5. **Daily counts are on the Space's own disk**: a new machine starts them again. The free Space has no lasting disk.
6. **Old items**: videos that others sent before 6.12 may already be in the owner's private dataset `taswira-videos`. Nothing was deleted: that is the owner's to decide.
7. **Gemini's free tier**: Google may use what is sent to improve its products. The app says it now. A paid key changes that; no key turns it off.
8. **Pillow CVE-2026-137940** has no fixed version yet; the part concerned is not used. Two torch advisories in the optional GPU Space.
9. **Not tried**: the Docker image, the GPU Space on real hardware, the CPU torch file from pytorch.org (the same version from conda-forge was).
10. The Cloudflare bridge compares Telegram's secret with `!==`. Measuring that over the internet is not realistic; it was left so that nothing has to be pasted again.

## 5. Assessment
The two critical and six high findings have repairs that were run and attacked, not only written. A waits for one paste by the owner. The strongest remaining risks are outside the code: the accounts, and
the shared `github.io` origin.
