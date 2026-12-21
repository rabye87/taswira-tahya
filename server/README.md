# Rabyebot sender (Hugging Face Space)

1. huggingface.co → New → Space. Name `taswira-bot`, SDK **Docker** → Blank, hardware CPU basic (free), Public.
2. Files → Add file → Create a new file named `Dockerfile`, paste the `Dockerfile` from this folder, commit.
3. Settings → Variables and secrets → New secret `BOT_TOKEN` = Rabyebot's token from @BotFather.
   Optional variable `ALLOWED_USERS` = your Telegram user id, so only you can use it.
4. When the Space says Running, copy its direct URL (`https://<user>-taswira-bot.hf.space`)
   into the app: ⚙️ → 📨 Rabyebot → paste → 🔎 → switch on.

The token stays in the Space secret; the app never sees it. Each request must carry Telegram's signed Mini App data
for this bot, and the video goes only to the person who made it.
