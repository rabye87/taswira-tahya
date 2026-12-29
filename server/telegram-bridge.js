// تصويرة تحيا · Telegram bridge (Cloudflare Worker, free).
// Hugging Face Spaces can't reach Telegram, but Telegram and this Worker can reach the Space. So:
//   Telegram ──(webhook)──▶ this Worker ──▶ the Space (/hook/update, /hook/file) ──▶ answers ──▶ Telegram
//   every minute (Cron Trigger): this Worker ──▶ the Space (/hook/outbox) ──▶ finished videos and progress ──▶ Telegram
// Set up: paste this file, add the secret BOT_TOKEN (Rabyebot's key), add a Cron Trigger "* * * * *",
// then open the Worker's address once: it connects Telegram to it.
// The Worker and the Space prove themselves with keys made from BOT_TOKEN; nothing else is shared.
// 2 (8.1): each person's own chat is their database. The Worker tells the Space which file a message holds, brings a file of
// the chat back when the Space asks for it, keeps the index pinned, and comes at once when it is called (POST /poke).
// 3 (9.8): the free GPU of this Cloudflare account paints and thinks for the Space (POST /ai). Add the binding «Workers AI» with the
// name AI. Its free share is 10,000 neurons a day (some 90 pictures); on the free plan Cloudflare stops there and nothing is ever paid.
// 4 (9.9.1): the Space can't always reach this Worker either, so nothing depends on it any more: every minute the Worker goes to the Space, stays
// there for that minute (GET /hook/outbox?wait=20), takes the questions for the GPU (/hook/ask) and brings the answers back (/hook/answer).

const SPACE = "https://rabye-taswira-bot.hf.space"; // the Space's direct address (variable SPACE_URL changes it)
const METHODS = new Set(["sendMessage", "editMessageText", "sendVideo", "sendDocument", "sendChatAction",
  "setMyCommands", "setChatMenuButton", "editMessageMedia", "pinChatMessage", "getChat"]); // the only Telegram calls the Space may ask for
const MAX_FILE = 15 * 1024 * 1024, MOST = 20 * 1024 * 1024; // MOST: what Telegram gives back to a bot
const VERSION = "4";
let here = ""; // this Worker's own address, once somebody called it (variable BRIDGE_URL says it from the first minute)
const enc = new TextEncoder();

async function keyed(env, what) { // hex HMAC-SHA256(BOT_TOKEN, what)
  const k = await crypto.subtle.importKey("raw", enc.encode(env.BOT_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(what)))].map(b => b.toString(16).padStart(2, "0")).join("");
}
function same(a, b) { // are the two keys the same? (it takes as long whatever is wrong)
  let bad = a.length ^ b.length;
  for (let i = 0; i < a.length; i++) bad |= a.charCodeAt(i) ^ (b.charCodeAt(i) || 0);
  return !bad;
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
    const r = await fetch(space(env) + path, { ...init, headers: { ...(init.headers || {}), "x-hook-key": key, "x-bridge": VERSION, "x-bridge-at": here || String(env.BRIDGE_URL || ""), "x-bridge-ai": env.AI ? "1" : "0" } });
    return r.ok ? await r.json() : {};
  } catch { return {}; } // the Space may be asleep or restarting: the next message or minute tries again
}

async function run(env, key, out) { // the Telegram calls the Space asked for, then their answers back to the Space
  for (const a of (out?.actions || []).slice(0, 20)) {
    if (a && (a.bring || a.bring_message) && a.ack) { await bringBack(env, key, a); continue; }
    if (!a || !METHODS.has(a.method) || typeof a.params !== "object" || !a.params) continue;
    const p = { ...a.params };
    let ok = true;
    for (const f of ["video", "document"]) if (f in p) {
      if (typeof p[f] === "string" && p[f].startsWith("/dl/")) p[f] = space(env) + p[f]; // only the Space's own videos
      else ok = false;
    }
    if (p.media && typeof p.media === "object") { // a file of ours takes the place of the one in the message
      if (p.media.type === "document" && typeof p.media.media === "string" && p.media.media.startsWith("/dl/")) p.media = { ...p.media, media: space(env) + p.media.media };
      else ok = false;
    }
    if (!ok) continue;
    const j = await telegram(env, a.method, p), pin = a.method === "getChat" ? j.result?.pinned_message : null;
    if (a.ack) await toSpace(env, key, "/hook/ack", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ ack: a.ack, ok: !!j.ok, message_id: j.result?.message_id ?? null, file_id: (j.result?.document || j.result?.video)?.file_id ?? null,
        ...(pin?.document && { pinned: { file_id: pin.document.file_id, name: pin.document.file_name, bot: !!pin.from?.is_bot } }),
        description: j.ok ? null : String(j.description || "").slice(0, 200) }),
    });
  }
}

async function bringBack(env, key, a) { // a file that stands in the chat, for the Space: by its number, or by its message
  let id = a.bring, body = null, copy = null;
  if (!id) { // a message says its file only when it is sent once more: a silent copy, taken away at once
    const r = await telegram(env, "forwardMessage", { chat_id: a.chat_id, from_chat_id: a.chat_id, message_id: a.bring_message, disable_notification: true });
    id = r.result?.document?.file_id; copy = r.result?.message_id;
  }
  if (id) {
    const g = await telegram(env, "getFile", { file_id: String(id) }), path = g.result?.file_path;
    if (g.ok && path && (g.result.file_size || 0) <= MOST) {
      const r = await fetch(`https://api.telegram.org/file/bot${env.BOT_TOKEN}/${path}`);
      if (r.ok) body = await r.arrayBuffer();
    }
  }
  if (copy) await telegram(env, "deleteMessage", { chat_id: a.chat_id, message_id: copy }); // only the copy made here
  await toSpace(env, key, "/hook/db?" + new URLSearchParams({ ack: String(a.ack), ok: body ? "1" : "0" }), {
    method: "POST", headers: { "content-type": "application/octet-stream", ...(id && { "x-file-id": String(id) }) }, body: body || "" });
}

async function rounds(env, key, n) { // what waits in the Space, and what our own answers made it ask for
  for (let i = 0; i < n; i++) { const out = await toSpace(env, key, "/hook/outbox"); if (!out.actions?.length) return; await run(env, key, out); }
}

// 4: we can always reach the Space, it can't always reach us. So for the whole minute somebody of us stands there: a message goes at once,
// and a question for the free GPU is taken, asked here, and its answer brought back
async function stay(env, key) {
  const end = Date.now() + 57000, work = [];
  for (let calls = 0; calls < 40 && Date.now() < end;) { // the free plan lets one minute call 50 times
    const out = await toSpace(env, key, "/hook/outbox?wait=20"); calls++;
    for (const a of (out.ask || []).slice(0, 4)) { calls += 2; work.push(ask(env, key, a).catch(() => {})); }
    if (out.actions?.length) { calls += 2 * out.actions.length; await run(env, key, out).catch(() => {}); } // Telegram that doesn't answer doesn't send us home
    if (!out.held) { if (out.actions?.length) await rounds(env, key, 1); break; } // an older Space, or nobody there
  }
  await Promise.all(work);
}

async function ask(env, key, a) {
  if (!/^[\w-]{8,40}$/.test(a?.id || "")) return;
  const q = await fetch(space(env) + "/hook/ask/" + a.id, { headers: { "x-hook-key": key } });
  if (!q.ok) return;
  const r = await gpu(env, String(a.model || ""), q.headers.get("content-type") || "", q);
  await fetch(`${space(env)}/hook/answer/${a.id}?status=${r.status}`, { method: "POST", headers: { "x-hook-key": key, "content-type": "application/octet-stream" }, body: await r.arrayBuffer() });
}

async function gpu(env, model, type, q) { // the question and the answer go through as they are
  if (!env.AI) return new Response("no AI binding", { status: 501 });
  if (!/^@cf\/[\w.-]+\/[\w.-]+$/.test(model)) return new Response("no such model", { status: 400 });
  try {
    return await env.AI.run(model, type.startsWith("multipart/") ? { multipart: { body: q.body, contentType: type } } : await q.json(), { returnRawResponse: true });
  } catch (e) { return new Response(String(e?.message || e).slice(0, 300), { status: 502 }); }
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
  async fetch(req, env, ctx) {
    const u = new URL(req.url);
    if (!env.BOT_TOKEN) return new Response("taswira bridge: add the secret BOT_TOKEN", { status: 503 });
    const tgSecret = (await keyed(env, "taswira-telegram")).slice(0, 64);
    if (u.protocol === "https:") here = u.origin;
    if (req.method === "POST" && u.pathname === "/poke") { // the Space has something now: don't wait for the minute
      const key = await keyed(env, "taswira-hook");
      if (!same(key, req.headers.get("x-hook-key") || "")) return new Response("not allowed", { status: 403 });
      ctx.waitUntil(rounds(env, key, 2));
      return new Response("ok");
    }
    if (req.method === "POST" && u.pathname === "/ai") { // the Space asks this account's free GPU; only the Space has the key
      if (!same(await keyed(env, "taswira-hook"), req.headers.get("x-hook-key") || "")) return new Response("not allowed", { status: 403 });
      return gpu(env, req.headers.get("x-ai-model") || "", req.headers.get("content-type") || "", req);
    }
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
        : "✅ taswira bridge 4: Telegram ⇄ bridge ⇄ Space" + (env.AI ? "\n✅ تصاور بثواني: حاضرة" : "\n⚠️ تصاور بثواني: ناقص تزيد Workers AI في Bindings باسم AI");
      return new Response(msg, { headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    return new Response("taswira bridge", { status: 404 });
  },
  async scheduled(event, env, ctx) { // every minute: finished videos and progress
    if (!env.BOT_TOKEN) return;
    const key = await keyed(env, "taswira-hook");
    ctx.waitUntil(stay(env, key));
  },
};
