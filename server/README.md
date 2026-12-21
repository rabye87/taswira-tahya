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
2. Upload `app.py`, `bot_sender.py`, `requirements.txt` and `packages.txt` from this folder. The first build takes a few
   minutes (it installs the engine); the engine's model files download once in the background after it starts.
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

A free Space sleeps after 48 hours with no use; the next request wakes it (about a minute).
(`Dockerfile` is the same server for a paid Docker Space.)

## Safety
- The bot token stays in the Space secret; the app never sees it.
- Every request must carry Telegram's signed Mini App data for this bot: only people who open the app in Rabyebot
  can use the server, each video goes only to the person who made it, and nobody can see another person's videos.
- Limits: one video at a time, two waiting per person, 20 a day per person, 15 MB per file, voice cut at 12 s
  (variable `MAX_AUDIO_SEC`). Finished videos are deleted from the server after six hours.
- `ENGINE=off` (variable) turns the video engine off and keeps the bot.

The engine is [Ampixa talkinghead](https://github.com/Ampixa/talkinghead) (Apache-2.0), pinned to the reviewed commit,
with its ONNX Runtime CPU renderer; its weights come from its own Hugging Face repo at the version the package pins.
