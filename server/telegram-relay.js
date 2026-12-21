// تصويرة تحيا · a small relay to Telegram's Bot API, as a free Cloudflare Worker.
// Hugging Face Spaces can't reach api.telegram.org, so the server (bot_sender.py) sends its Bot API calls here
// (Space variable TELEGRAM_API = this Worker's address) and the Worker passes them on unchanged.
// It passes only the calls the server makes, and only for the bot set in ALLOWED_BOT (the number before ":" in
// the bot's key, which is public: it is the bot's own Telegram id). The bot's key is never stored here.
const METHODS = new Set(["getWebhookInfo", "setMyCommands", "setChatMenuButton", "getUpdates", "sendMessage",
  "editMessageText", "sendVideo", "getFile", "getMe"]);

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    const m = u.pathname.match(/^\/(file\/)?bot(\d+):[A-Za-z0-9_-]+\/(.+)$/);
    if (!m) return new Response("تصويرة تحيا relay", { status: 404 });
    const [, file, botId, rest] = m;
    if (env.ALLOWED_BOT && botId !== String(env.ALLOWED_BOT).trim()) return new Response("not allowed", { status: 403 });
    if (!file && !METHODS.has(rest)) return new Response("not allowed", { status: 403 });
    if (file && req.method !== "GET") return new Response("not allowed", { status: 405 });
    const headers = new Headers();
    const ct = req.headers.get("content-type");
    if (ct) headers.set("content-type", ct);
    return fetch("https://api.telegram.org" + u.pathname + u.search, {
      method: req.method, headers, body: req.method === "GET" ? undefined : req.body,
    });
  },
};
