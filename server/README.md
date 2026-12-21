# Your server (Hugging Face Space): Rabyebot + the video engine

One free Space does two jobs:
- 📨 **Rabyebot** sends you each finished video in Telegram.
- 🖥️ **The video engine** makes the talking video on the Space's CPU when the free GPU of Hugging Face is used up.
  It is slower (a few minutes for a few seconds of voice) but has no daily limit, and the phone does nothing heavy.

## Set it up once
1. huggingface.co → New → Space. Name `taswira-bot`, SDK **Docker** → Blank, hardware **CPU basic (free)**, Public.
2. Files → Add file → Create a new file named `Dockerfile`, paste the `Dockerfile` from this folder, commit.
   The first build takes a few minutes (it installs the engine).
3. Settings → Variables and secrets → New secret `BOT_TOKEN` = Rabyebot's token from @BotFather.
   Optional variable `ALLOWED_USERS` = your Telegram user id, so only you can use it.
4. When the Space says Running, copy its direct URL (`https://<user>-taswira-bot.hf.space`)
   into the app: ⚙️ → 📨 سرفارك → paste → 🔎. It should say the video engine is there.

Already made the Space for the bot? Replace its `Dockerfile` with the new one (step 2); the Space rebuilds by itself.

## Safety
- The bot token stays in the Space secret; the app never sees it.
- Every request must carry Telegram's signed Mini App data for this bot: only people who open the app in Rabyebot
  can use the server, each video goes only to the person who made it, and nobody can see another person's videos.
- Limits: one video at a time, two waiting per person, 20 a day per person, 15 MB per file, voice cut at 12 s
  (variable `MAX_AUDIO_SEC`). Finished videos are deleted from the server after an hour.
- `ENGINE=off` (variable) turns the video engine off and keeps the bot.

The engine is [Ampixa talkinghead](https://github.com/Ampixa/talkinghead) (Apache-2.0), pinned to the reviewed commit,
with its ONNX Runtime CPU renderer; its weights come from its own Hugging Face repo at the version the package pins.
