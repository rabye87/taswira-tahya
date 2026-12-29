# Deploying 6.12 on Hugging Face Spaces

The app itself (GitHub Pages) needs nothing: phones take the new version alone. The server needs two files pasted **once**, because a Space never changes its own
`app.py`. Until then everything keeps working, with the new server files but still the old, unpinned way of bringing them.

## 1. Once, by hand (about five minutes, plus the build)
1. Open the Space `Rabye/taswira-bot` → **Files** → `app.py` → ✏️ **Edit**. Delete everything, paste the new
   [`server/app.py`](server/app.py), **Commit changes to main**.
2. The same with `requirements.txt` ← [`server/requirements.txt`](server/requirements.txt).
3. **Settings → Factory rebuild**. Wait for **Running**.
4. In Telegram, send `/app` to Rabyebot and open the link it gives. It works once, for 15 minutes; the browser then stays connected for 30 days.

Check, in the Space's **Logs**: `server files: <commit> <n> checked, <n> new`, then within a minute or so `[guard] proxies in front of this server: <n>`. If it says `not measured`,
everything works, but the visitors without a known address share one count; set `TRUSTED_PROXY_HOPS` (section 3).

## 2. The next versions
Rabyebot says that a new version waits, with the start of its commit number. `/update` (or the button) brings that commit, checks every file, signs the approval and starts
again. Nothing changes without this tap. If one file differs, nothing is changed and the bot says so.

For the person who publishes:
```
# after the code is committed, with a new version number
python3 server/csp.py            # the pages' rules (fingerprint of the inline script); commit if it wrote something
python3 server/pin.py            # server/files.json: the SHA-256 of every file; commit it
python3 server/pin.py --release  # writes that commit and its SHA-256 into app.py and the Dockerfile; commit, push
```

## 3. Settings of the Space (Settings → Variables and secrets)
Nothing has to be added. The secrets `BOT_TOKEN`, `GEMINI_API_KEY`, `HF_TOKEN` stay as they are.

| New variable | Default | What it does |
|---|---|---|
| `SERVER_COMMIT` | written in `app.py` | the one commit to run (40 digits). Anything else stops the start |
| `SERVER_MANIFEST_SHA256` | written in `app.py` | SHA-256 of that commit's `server/files.json` |
| `SERVER_APPROVALS` | `on` | `off`: `/update` approvals are ignored, only the pin counts |
| `TRUSTED_PROXY_HOPS` | measured by the server | how many proxies write in `X-Forwarded-For`. Set it only if the log says "not measured" |
| `TRUSTED_PROXIES` | the private networks | networks whose `X-Forwarded-For` is read |
| `OWNER_SESSION_DAYS` | `30` | how long the owner's browser stays connected |
| `OWNER_SESSION_VERSION` | `1` | change it and every owner session ends at the next start |
| `FFMPEG_MAX_SEC` / `RENDER_MAX_SEC` | `1800` / `14400` | the longest one ffmpeg command / one drawing may take |
| `GUEST_PASSES_DAY`, `GUEST_JOBS_DAY`, `PUBLIC_JOBS_DAY`, `GUEST_AI_DAY`, `PUBLIC_AI_DAY`, `PUBLIC_QUEUE`, `PUBLIC_AI_AT_ONCE`, `UPLOADS_MB` | 300, 40, 80, 300, 600, 8, 6, 600 | limits for all the guests, or everybody but the owner, together |
| `OPEN_MODEL_*`, `DIRECTOR_MODEL_*` | the reviewed models | another model: repo, file, **and** full commit **and** SHA-256, or it is refused |
| `SURF_ALLOW_UNSANDBOXED` | not set | `1` lets the agent's browser run without walls. **Do not set it** |

| `GITHUB_FIX_KEY` (secret) | not set | 8.2: lets the engineer publish a repair after the owner's tap. A fine-grained GitHub key, for `taswira-tahya` only, «Contents: read and write» and nothing else, with an end date. Whoever has it can write in the repository: only in the Space's secrets, never in a chat. Without it repairs are given as a file |
| `CODER` | `on` | `off`: the engineer doesn't work and doesn't listen, and the server never goes back by itself after a release of its |

| Gone | Instead |
|---|---|
| `VOICE_REPO`, `CAPTIONS_MODEL`, `LLAMA_WHEELS`, `OPEN_MODEL_REPO`/`DIRECTOR_MODEL_REPO` alone | they could name any file on the internet; the models are now fixed in `server/weights.py` |

## 4. Closing doors
- `/logout` to Rabyebot: every browser of the owner, every unused link, at once.
- The bot's token leaked: @BotFather → `/revoke`, put the new token in the Space **and** in the Cloudflare Worker, restart both. All sessions, guest passes, links and
  approvals made with the old one stop working by themselves.

## 5. Docker instead of Gradio
Put `Dockerfile`, `app.py` and `requirements.txt` from `server/` in the Space (SDK Docker). To run another release, change the two `ENV` lines or set the two variables.
This image was not built during this work (no Docker in the workspace): build it once before counting on it.

## 6. The optional GPU Space (`gpu_space/`)
Its `requirements.txt` is now for Python 3.12: the Space's `README.md` needs the line `python_version: "3.12"`. Not tried on real ZeroGPU hardware.

## 7. Going back
| What went wrong | What to do |
|---|---|
| A new server version misbehaves | in the Space, set `SERVER_COMMIT` and `SERVER_MANIFEST_SHA256` to the release before (both are in that release's `app.py`), restart. A pin set by hand wins over approvals made on another pin |
| All of 6.12 must go | the branch `backup/pre-security-6.11` (commit `4614ca9`) is the whole project as it was. Paste its `server/app.py` and `server/requirements.txt` in the Space, and put `main` back on it: `git push origin backup/pre-security-6.11:main --force-with-lease` |

After going back to 6.11: the owner sends `/app` again, and keys typed in the app (Gemini, Hugging Face) are typed again, because 6.12 moved them to the locked store. No video,
library item or learned thing is lost: 6.12 changes no stored format.
