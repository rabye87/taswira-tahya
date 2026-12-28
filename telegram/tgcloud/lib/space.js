// تصويرة تحيا on Telegram's own free server (core.telegram.org/bots/serverless). Step 1: the bridge, that was a Cloudflare Worker (server/telegram-bridge.js).
//   Telegram ──▶ handlers/message ──▶ the Space (/hook/update, /hook/file) ──▶ answers ──▶ Telegram
//   every minute: tasks/outbox ──▶ the Space (/hook/outbox) ──▶ finished videos and progress ──▶ Telegram
// The bot's token is nowhere in here: the platform calls Telegram for us, and the Space gives this project a key of its own (link(), below).
import { api, fetch, kv, tasks } from 'sdk';

const SPACE = 'https://rabye-taswira-bot.hf.space';
const METHODS = new Set(['sendMessage', 'editMessageText', 'sendVideo', 'sendDocument', 'sendChatAction', 'setMyCommands', 'setChatMenuButton']); // the only calls the Space may ask for
const MAX_FILE = 15 * 1024 * 1024, KEY = 'space-key';
export const TRIES = 9, WAIT = 40;                       // a Space that sleeps needs one to three minutes to get up

// -> { out } what the Space answered; { away: true } it didn't (asleep, starting again); { no: true } it doesn't know this key
export async function ask(key, path, init = {}) {
  try {
    const r = await fetch(SPACE + path, { ...init, headers: { ...(init.headers || {}), ...(key && { 'x-hook-key': key }) } });
    if (r.status === 403) return { no: true };
    return r.ok ? { out: await r.json() } : { away: true };
  } catch { return { away: true }; }
}
export const post = (key, path, data) => ask(key, path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(data) });

async function call(method, params) {
  try { const x = await api[method](params); return { ok: true, message_id: x?.message_id ?? null, description: null }; } catch (e) { return { ok: false, message_id: null, description: String(e?.description || e?.message || 'error').slice(0, 200) }; }
}

// the Telegram calls the Space asked for, then their answers back to the Space
export async function run(key, out) {
  for (const a of (out?.actions || []).slice(0, 20)) {
    if (!a || !METHODS.has(a.method) || typeof a.params !== 'object' || !a.params) continue;
    const p = { ...a.params }; let ok = true;
    for (const f of ['video', 'document']) if (f in p) { if (typeof p[f] === 'string' && p[f].startsWith('/dl/')) p[f] = SPACE + p[f]; else ok = false; } // only the Space's own files
    if (!ok) continue;
    const r = await call(a.method, p); if (a.ack) await post(key, '/hook/ack', { ack: a.ack, ...r });
  }
}

// a photo or a voice that somebody sent: from Telegram to the Space
async function bring(key, f) {
  let body = new Uint8Array(0);
  try { const id = String(f.file_id), g = await api.getFile({ file_id: id }); if ((g.file_size || 0) <= MAX_FILE) { const b = await api.getFileContent(id); if (b.byteLength <= MAX_FILE) body = b; } } catch {}
  const q = ['kind', 'uid', 'chat'].map(k => `${k}=${encodeURIComponent(String(f[k]))}`).join('&');
  return ask(key, `/hook/file?${q}&ok=${body.byteLength ? 1 : 0}`, { method: 'POST', headers: { 'content-type': 'application/octet-stream' }, body });
}

// The Space's key for this project. «/telegram», written by the owner while the old bridge still works, makes the Space hide a word in the bot's list of commands, for the
// owner's own chat only and for a language that nobody there uses; only the bot itself can read that list. The word works once and for an hour.
const HIDDEN = chat => ({ scope: { type: 'chat', chat_id: chat }, language_code: 'eo' });
async function link(chat) {
  let word = ''; try { word = (await api.getMyCommands(HIDDEN(chat))).find(c => c.command === 'link')?.description || ''; } catch {}
  if (!/^[\w-]{30,80}$/.test(word)) return ''; const r = await post('', '/hook/link', { word }); if (!r.out?.key) return '';
  await kv.set(KEY, r.out.key); try { await api.deleteMyCommands(HIDDEN(chat)); } catch {} const s = await ask(r.out.key, '/hook/setup', { method: 'POST' }); await run(r.out.key, s.out); return r.out.key;
}
export const theKey = () => kv.get(KEY);

// one message, given to the Space. n: how many times it was tried. Nothing is lost while the Space sleeps: it is tried again by itself
export async function give(update, n = 0) {
  const chat = update.message?.chat?.id; let key = await theKey() || await link(chat); if (!key) return void await call('sendMessage', { chat_id: chat, text: '🔧 البوت يتنقل لبلاصة جديدة، دقيقة ويرجع.' });
  let r = await post(key, '/hook/update', update); if (r.no) { await kv.delete(KEY); key = await link(chat); if (!key) return void await call('sendMessage', { chat_id: chat, text: '🔧 البوت يتنقل لبلاصة جديدة، دقيقة ويرجع.' }); r = await post(key, '/hook/update', update); }
  if (r.out) { await run(key, r.out); if (r.out.fetch) await run(key, (await bring(key, r.out.fetch)).out); return; }
  if (n === 0) await call('sendMessage', { chat_id: chat, text: '😴 سرفار الفيديو راقد. نفيّقو فيه توّا، ونجاوبك وحدي في دقيقة ولا زوز. ما تعاودش تبعث.' });
  if (n < TRIES) await tasks.enqueue('again', { update, n: n + 1 }, { delay: WAIT }); else await call('sendMessage', { chat_id: chat, text: '😕 السرفار ما فاقش. حلّ التطبيق ولا عاود ابعث رسالتك بعد شوية.' });
}
