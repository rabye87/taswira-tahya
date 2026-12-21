// تصويرة تحيا · Telegram bridge (Cloudflare Worker, free).
// Hugging Face Spaces can't reach Telegram, but Telegram and this Worker can reach the Space. So:
//   Telegram ──(webhook)──▶ this Worker ──▶ the Space (/hook/update, /hook/file) ──▶ answers ──▶ Telegram
//   every minute (Cron Trigger): this Worker ──▶ the Space (/hook/outbox) ──▶ finished videos and progress ──▶ Telegram
// Set up: paste this file, add the secret BOT_TOKEN (Rabyebot's key), add a Cron Trigger "* * * * *",
// then open the Worker's address once: it connects Telegram to it.
// The Worker and the Space prove themselves with keys made from BOT_TOKEN; nothing else is shared.

const SPACE = "https://rabye-taswira-bot.hf.space"; // the Space's direct address (variable SPACE_URL changes it)
const METHODS = new Set(["sendMessage", "editMessageText", "sendVideo", "sendDocument", "sendChatAction",
  "setMyCommands", "setChatMenuButton"]); // the only Telegram calls the Space may ask for
const MAX_FILE = 15 * 1024 * 1024;
const enc = new TextEncoder();

async function keyed(env, what) { // hex HMAC-SHA256(BOT_TOKEN, what)
  const k = await crypto.subtle.importKey("raw", enc.encode(env.BOT_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(what)))].map(b => b.toString(16).padStart(2, "0")).join("");
}
const space = env => String(env.SPACE_URL || SPACE).replace(/\/+$/, "");

async function telegram(env, method, params) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(params || {}),
  });
  return r.json().catch(() => ({ ok: false, description: "HTTP " + r.status }));
}

async function toSpace(env, key, path, init = {}) {
  try {
    const r = await fetch(space(env) + path, { ...init, headers: { ...(init.headers || {}), "x-hook-key": key } });
    return r.ok ? await r.json() : {};
  } catch { return {}; } // the Space may be asleep or restarting: the next message or minute tries again
}

async function run(env, key, out) { // the Telegram calls the Space asked for, then their answers back to the Space
  for (const a of (out?.actions || []).slice(0, 20)) {
    if (!a || !METHODS.has(a.method) || typeof a.params !== "object" || !a.params) continue;
    const p = { ...a.params };
    let ok = true;
    for (const f of ["video", "document"]) if (f in p) {
      if (typeof p[f] === "string" && p[f].startsWith("/dl/")) p[f] = space(env) + p[f]; // only the Space's own videos
      else ok = false;
    }
    if (!ok) continue;
    const j = await telegram(env, a.method, p);
    if (a.ack) await toSpace(env, key, "/hook/ack", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ ack: a.ack, ok: !!j.ok, message_id: j.result?.message_id ?? null,
        description: j.ok ? null : String(j.description || "").slice(0, 200) }),
    });
  }
}

async function bringFile(env, key, f) { // a photo or voice someone sent: from Telegram to the Space
  let body = new ArrayBuffer(0), ok = false;
  const g = await telegram(env, "getFile", { file_id: String(f.file_id) });
  const path = g.result?.file_path;
  if (g.ok && path && (g.result.file_size || 0) <= MAX_FILE) {
    const r = await fetch(`https://api.telegram.org/file/bot${env.BOT_TOKEN}/${path}`);
    if (r.ok) { body = await r.arrayBuffer(); ok = body.byteLength > 0 && body.byteLength <= MAX_FILE; }
  }
  const q = new URLSearchParams({ kind: String(f.kind), uid: String(f.uid), chat: String(f.chat), ok: ok ? "1" : "0" });
  return toSpace(env, key, "/hook/file?" + q, { method: "POST", headers: { "content-type": "application/octet-stream" }, body: ok ? body : "" });
}

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    if (!env.BOT_TOKEN) return new Response("taswira bridge: add the secret BOT_TOKEN", { status: 503 });
    const tgSecret = (await keyed(env, "taswira-telegram")).slice(0, 64);
    if (req.method === "POST" && u.pathname === "/telegram") { // a chat message, from Telegram
      if (req.headers.get("x-telegram-bot-api-secret-token") !== tgSecret) return new Response("not allowed", { status: 403 });
      const update = await req.json().catch(() => null);
      if (update) {
        const key = await keyed(env, "taswira-hook");
        const out = await toSpace(env, key, "/hook/update", {
          method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(update) });
        await run(env, key, out);
        if (out.fetch) await run(env, key, await bringFile(env, key, out.fetch));
      }
      return new Response("ok");
    }
    if (req.method === "GET" && u.pathname === "/") { // open once: connects Telegram to this Worker
      const hook = u.origin + "/telegram";
      const info = await telegram(env, "getWebhookInfo", {});
      const set = info.result?.url === hook ? { ok: true } :
        await telegram(env, "setWebhook", { url: hook, secret_token: tgSecret, allowed_updates: ["message"] });
      const key = await keyed(env, "taswira-hook");
      const setup = await toSpace(env, key, "/hook/setup", { method: "POST" });
      await run(env, key, setup);
      const msg = !set.ok ? "⚠️ Telegram: " + (set.description || "no answer")
        : !setup.actions ? "⚠️ Telegram ✅ · the Space didn't answer (asleep? BOT_TOKEN the same in both?)"
        : "✅ taswira bridge: Telegram ⇄ bridge ⇄ Space";
      return new Response(msg, { headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    return new Response("taswira bridge", { status: 404 });
  },
  async scheduled(event, env, ctx) { // every minute: finished videos and progress
    if (!env.BOT_TOKEN) return;
    const key = await keyed(env, "taswira-hook");
    ctx.waitUntil(toSpace(env, key, "/hook/outbox").then(out => run(env, key, out)));
  },
};
