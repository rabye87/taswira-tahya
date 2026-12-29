# Your server (Hugging Face Space): Rabyebot + the video engine

One Space does three jobs:
- 📨 **Rabyebot** sends you each finished video in Telegram.
- 💬 **Rabyebot answers in the chat**: /start, then a photo and a voice message, and it makes the video there.
- 🖥️ **The video engine** makes the talking video on the Space's CPU. With 🪶 light (⚙️, on by default) every
  talking video is made here and Rabyebot sends it to you, so the phone does nothing heavy and the app can be closed.
  It is slower (minutes for a few seconds of voice) but has no daily limit.

## Set it up once
1. huggingface.co → New → Space. Name `taswira-bot`, SDK **Gradio** → Blank. Hardware: **CPU basic** (free; on a
   free account, new Gradio Spaces start on ZeroGPU and switching to CPU basic needs PRO).
2. Upload `app.py`, `requirements.txt` and `packages.txt` from this folder. The first build takes a few minutes (it installs
   the engine). `app.py` then brings the rest of the server itself, from the one commit written in it, each file checked
   (see 🔄 Updating); the model files download once in the background after it starts.
3. Settings → Variables and secrets → New secret `BOT_TOKEN` = Rabyebot's token from @BotFather.
   Optional variable `ALLOWED_USERS` = your Telegram user id, so only you can use it.
   👁️📏 Two agents need no key and are on by default (`TEAM=off` stops them): the eye (Google's MediaPipe face model,
   the one the engine already uses) and the measurer (OpenCV numbers: head shake, frozen head, mouth with the voice,
   face sharp and itself). They look at each video and make it again with a fix when it isn't natural
   (`AGENT_TRIES`, default 2). Optional secret `GEMINI_API_KEY` (free, Google AI Studio) adds 🤖 Gemini, with the last word.
4. When the Space says Running, copy its direct URL (`https://<user>-taswira-bot.hf.space`)
   into the app, opened from Rabyebot: ⚙️ → 📨 سرفارك → paste → 🔎. It should say the video engine is there.

5. Hugging Face Spaces can't reach api.telegram.org, so Rabyebot talks to Telegram through a small bridge, free on
   Cloudflare: Workers → Create → Hello World → Deploy → Edit code → paste `telegram-bridge.js` → Deploy. Then in the
   Worker's Settings: Variables and Secrets → Add → type **Secret**, name `BOT_TOKEN`, value = Rabyebot's key;
   Trigger events → Add → Cron Triggers → `* * * * *` (every minute). Open the Worker's address once: it should say
   ✅ taswira bridge. Telegram then sends each chat message to the bridge, the bridge hands it to this Space and runs
   the answers, and every minute it takes finished videos and progress (one chat message with the steps and the share
   done). Without the bridge the app still gets each video: it downloads to the phone when you open the app.

   ⚡ 9.8 The same Worker can lend the Space its free GPU (pictures in seconds, a second brain): Worker → Bindings → Add binding → **Workers AI**,
   variable name `AI` → Add binding; then Edit code → paste the new `telegram-bridge.js` → Deploy. The app shows these taps to the owner («تصاور بثواني»)
   and says when it is there. The free plan stops by itself at 10,000 neurons a day; nothing is paid. Without it everything works as before.
   Optional: the variable `BRIDGE_URL` with the Worker's own address (`https://….workers.dev`): the Space then finds the painter in the first minute after it starts
   again; without it, at the first message that somebody writes to the bot.

   **Moving to Telegram's own free server** ([Telegram Serverless](https://core.telegram.org/bots/serverless), a beta with a waiting list): `telegram/` is the same
   bridge for it. When BotFather opens it for the bot: write `/telegram` to the bot (the Space makes a word that works once, for an hour), then in `telegram/`
   `npm install`, `npx tgcloud push` with the CLI token in `TGCLOUD_TOKEN` (never in a file), then write `/start` to the bot: it gets its own key by itself and
   answers. While the Space sleeps no message is lost, it is tried again. Going back: open the Cloudflare Worker's address once.

A free Space sleeps after 48 hours with no use; the next request wakes it (about a minute).
(`Dockerfile` is the same server for a Docker Space: put `app.py` and `requirements.txt` next to it.)
All the variables, moving to 6.12 and going back: [`SECURITY_DEPLOYMENT_GUIDE.md`](../SECURITY_DEPLOYMENT_GUIDE.md).

## Safety
- The bot token stays in the Space secret; the app never sees it.
- Every request carries Telegram's signed Mini App data, a signed guest pass (the app outside Telegram), or a session of the
  owner's browser (`/app` in the bot gives a link that works once; `/logout` closes them all). A person only sees their own videos.
- Links to a video end by themselves (12 hours for a download, at most 7 days for the stages page) and can't be changed.
- Limits per person, per place (IP address, as our own proxies report it) and for all guests together, for videos and for the free AI:
  `guard.py` says them. Finished videos of others than the owner are deleted from the server about six hours after they are done;
  only the owner's own are kept, in the owner's private dataset.
- What is sent is looked at before ffmpeg opens it (`media.py`); models and packages only at the reviewed version and SHA-256
  (`weights.py`, `pkgs.py`); the agent's browser runs behind walls or not at all (`surf.py`, `cage.py`, `way.py`).
- With the Worker's binding `AI` (9.8), the words of pictures to paint, the film's invented face, and (when Gemini is used up) the questions that were for it go
  to Cloudflare's Workers AI. Only the Space can ask it, with the bridge's key.
- With `GEMINI_API_KEY`, words, small pictures and sound go to Google's Gemini. On its free tier Google may use them to improve its
  products: don't send anything secret. Without the key nothing goes there.
- `ENGINE=off` (variable) turns the video engine off and keeps the bot.

The engine is [Ampixa talkinghead](https://github.com/Ampixa/talkinghead) (Apache-2.0), pinned to the reviewed commit,
with its ONNX Runtime CPU renderer; its weights come from its own Hugging Face repo at the version the package pins.

## 👄 يحكي فيديو: a video + a voice → the same video speaking the voice

Upload `lipsync.py`, `latentsync_remote.py`, `lipsync_agent.py` and `watch.html` next to `bot_sender.py` (nothing else to install: `gradio_client` comes
with the Space's Gradio; the CPU engine uses the onnxruntime, mediapipe, opencv and scipy the server already brings,
and the `libegl1 libgles2` packages already in `packages.txt`).

- **In Rabyebot:** send a video with a face (up to 15 MB), then a voice message or an audio file. The progress message
  shows each step; the video comes back in the chat.
- **In the app:** mode 👄 يحكي فيديو goes to this server whenever it has the mode (🔎 in ⚙️ checks it).
- **Engine 1, GPU: LatentSync** (ByteDance, Apache-2.0) on a Hugging Face ZeroGPU Space, paid with the owner's daily
  GPU minutes (PRO: 40 min a day). The voice is cut at its pauses into pieces of at most 7.5 s, each piece goes to
  LatentSync with the matching piece of the video, the pieces are joined and the original voice goes on top.
  About 0.7 GPU minute per 5 s of voice: roughly 25 videos of 10 s, or 8 of 30 s, a day.
  - `HF_TOKEN` (**secret**): a Hugging Face token of the owner (read access). Without it, engine 1 is off.
  - `LATENTSYNC_SPACE` (variable, optional): default `fffiloni/LatentSync`. A private copy in the owner's account
    (e.g. `Rabye/latentsync`, ZeroGPU hardware) keeps the videos off a public Space.
- **Engine 2, CPU (fallback):** when the GPU minutes are used up or the GPU Space does not answer, the same job runs on
  the CPU and the caption says so. MediaPipe finds the face in every frame (small and moving faces too, the biggest
  face at each new shot); EDTalk 256 (Apache-2.0) redraws the lower face from the voice; GFPGAN 1.4 sharpens it; the
  original skin, beard and light are put back wherever they still fit. About 3 s of CPU per frame at 25 frames a
  second (a 10 s voice takes 12 to 15 minutes); `LIPSYNC_QUALITY=fast` is about 4 times faster, softer mouth.
- Footage shorter than the voice plays forward then backward; longer footage is cut to the voice.
- **Limits:** voice cut at 30 s (`LIPSYNC_SEC`), the app's video up to 40 MB; `LIPSYNC=off` turns the mode off.
- **CPU model files** (about 590 MB, downloaded once from FaceFusion's GitHub releases and Google's MediaPipe storage,
  each checked against its SHA-256 before use): edtalk_256, gfpgan_1.4, face_landmarker.

### 🤖 The agent (lipsync_agent.py)
- **Chooses** the engine: LatentSync first; the CPU when the GPU minutes are used up, or when the owner's ratings say
  the CPU does better for that kind of face (small or normal).
- **Measures** every result on the server (MediaPipe on each frame: the mouth opening against the voice, piece by
  piece, the mouth in pauses). With the `GEMINI_API_KEY` secret, Gemini also looks at frames (natural mouth, teeth,
  artefacts, same person).
- **Fixes**: voice early/late → moves the voice; a piece whose mouth doesn't follow the voice → another take of that
  piece only; the face left out → the CPU engine; the best version is kept.
- **Talks**: after the video, the bot shows 👍 ممتاز / 😐 متوسّط / 👎 خايب. The owner can also write (or, with
  `GEMINI_API_KEY`, say in a voice message) what to change, in Darija: «الفم يتأخّر», «الفم يسبق», «عاود اللخر»,
  «مضبّب في الثانية 5», «جرّب الـ CPU»… The agent says what it understood and sends a fixed copy.
- **Learns** (`learned.json` next to the models, `LIPSYNC_LEARN` to move it): which engine the owner rates better per
  kind of face, which fixes help (a fix that never helps stops being tried), an offset the owner asked for twice
  becomes the default, the CPU mouth size he prefers. On a Space without persistent storage it starts over after a
  restart.
- **The stages page** (button «👀 شوف الـ agent يخدم» under the progress message, `/watch/<job>/<key>`): like an editing
  app: the picture, a timeline (film strip, voice with its cuts, the pieces coloured as they are made and fixed), and
  the agent's cards with before/after pictures and its numbers. Updates live; needs Hugging Face's `SPACE_HOST`
  (set by the Space itself).

### 🧩 The agent's own engine and its database (2.17)
- `mesh_lipsync.py`: lip sync by code. The lower face is a mesh of 88 x 72 = 6336 pieces driven by ~110 MediaPipe points
  (thin-plate spline); for each frame the voice gives a mouth shape (prior from the syllables + a ridge mapping learned
  from the database), the closest frames of the same face are picked (kept continuous), warped onto the face and blended.
- The database (`<models>/agentdb`): per face, frames of its own video and every LatentSync piece that came out in sync,
  with its voice. Out-of-sync pieces are left out; a video rated ≤4/10 removes what it taught; a fix request weighs it
  down. A private copy goes to the Hugging Face dataset `<owner>/taswira-agent-db` (needs `HF_TOKEN` with write access,
  or set `AGENT_DB_REPO`); without it the database lives on the Space only and resets on restart.
- The agent runs the code engine next to LatentSync once it has learned a face (≥150 LatentSync frames), and before the
  CPU engine when the GPU can't be used. The best score wins; the owner's ratings decide how much it is trusted.
- A face the code engine has proved itself on (owner's ratings 7+ on its last videos, or close to LatentSync on new
  sound with 400+ LatentSync frames) starts with the code engine and uses no GPU unless the result is below 7.5/10.
- Health (`/`) shows `db`: the copy's state, faces and frames.
- 👀 `watch_learn.py` (2.18): when no video is being made, the agent looks at 30 s of a public-domain film from the
  Internet Archive (the item's own licence must say public domain), at most `AGENT_WATCH_PER_DAY` (120) a day, and keeps
  numbers only (sound features + mouth shape change) from stretches where the face on screen is visibly speaking; the
  clip is deleted once read. `AGENT_WATCH=0` turns it off. A video sent to the bot with «تعلّم» is learned from the
  same way (and the face is kept). `/brain` tells what was learned. Health (`/`) shows `watch`.

## 2.19 · «📂 خدماتي»: videos kept for good
- Every finished video, with the photo or video and the voice it was made from, is kept in a private dataset on the
  owner's Hugging Face account, `<owner>/taswira-videos` (or `VAULT_REPO`), by `vault.py`. It outlives the server's
  six hours and its restarts; only the person deletes it. `VAULT=off` turns it off. Needs a Write `HF_TOKEN`.
- `GET /mine` lists the person's videos being made and kept (Mini App signed data); `/v/{uid}/{jid}/{sig}/video|thumb`
  serve a kept one by an unguessable link; `DELETE /mine/{jid}` deletes; `POST /mine/{jid}/again` makes it again.
- The app's 🗂️ has «☁️ في سرفارك» and «📱 في التلفون»; Rabyebot's /videos opens it.

## 2.20 · a clearer mouth, more watching, an evening report in Telegram
- The code engine gives back lip and teeth detail when the face in the video is bigger than the database's
  (`mesh_lipsync.clearer`), and keeps new database pictures at JPEG 94.
- The agent watches up to 300 places a day (AGENT_WATCH_PER_DAY), 45 s apart (AGENT_WATCH_PAUSE).
- `brain_report.py`: every evening at REPORT_HOUR (21, Tunis time) Rabyebot sends its owner what the agent learned,
  a 7-day picture, and a copy of the database (zip in parts under 20 MB) when it grew 2% or a week went by.
  The owner is ALLOWED_USERS, or whoever last sent /brain or /report. `/report` sends it now. AGENT_REPORT=off stops it.

## 2.21 · the agent tunes its own engine, and says what it changed
- `self_tune.py`: per face, the code engine has three settings the agent moves by itself, one step at a time and inside
  fixed limits: how much the mouth opens (gain 0.9–2.0), how clear lips and teeth are (sharp 0.5–1.6), and the mouth's
  timing (±3 frames). It changes settings only, never code.
- What moves them: the owner's words on a fix of a code-engine video («ما يتحرّكش», «مفتوح برشا», «مضبّب», «يتأخّر»…),
  and its own measure (the mouth late or early by the same frames in two videos in a row).
- Each change is on trial: a rating of 7+ keeps it, 4 or less takes it back, and so does a measured drop of 0.8 over
  the next two videos. Three videos with no complaint and it stays.
- Every change, and engine-wide ones (LatentSync timing, CPU mouth, a face that no longer needs the GPU), is written in
  Tunisian Arabic in `global/changelog.json` of the agent's database (pushed with it). The owner sees them on the stages
  page of the job, in the chat while it runs, in the evening report and in /brain.

### 💾 The database in Telegram, both ways
- Every evening something was learned, the bot sends its owner the whole database (`agent-db-<date>.zip`, in parts of 14 MB).
- Bringing it back: the owner forwards the parts, with their captions, to the bot. Names inside are checked, the server's
  present copy is sent first, then the files are put in place. Files the copy doesn't have stay.

### 👐 Hands that talk and learn
- Owner: «يديه» (or `/hands`), a photo, a voice. `motion/` draws the arms, head and body on the voice, the lip sync engine does
  the mouth, then the hands take a two-round lesson with Gemini in the background (`global/motion.json`). A video sent with «تعلّم»
  teaches its gestures too.

### 🔄 Updating
- `app.py` never runs what the branch `main` holds at the moment. It runs one commit: the one written in it (`PINNED`), or in the
  variables `SERVER_COMMIT` and `SERVER_MANIFEST_SHA256`, or a newer one that the owner approved with `/update` in the bot (the
  approval is signed with the bot's key and names the commit and the SHA-256 of its list). Every file is checked before any is
  put in place; one that differs and nothing starts.
- A release: `python3 server/csp.py` → commit → `python3 server/pin.py` → commit `files.json` → `python3 server/pin.py --release` →
  commit → push. The bot tells the owner that a new version waits, with its number; `/update` approves it.
  `app.py` and `requirements.txt` on the Space are only changed by hand.
