// 🔑 6.12 what opens a door (the owner's session, this phone's guest pass, the person's own Gemini and Hugging Face keys) is no longer written
// as plain text in the browser's simple storage. It is kept encrypted in the phone's database, with a key that the browser holds and doesn't
// give out, not even to this app. The rest of the app reads it from memory, so nothing waits.
// What this does not do: a script that already runs inside this page can use the app as the app does. The page's own rules (its
// Content-Security-Policy) are what keeps such a script out.
const NAMES = ["owner_key", "guest", "hf_token", "gemini_key"], M = {}, AT = "taswira-keys";
let db = null, lock = null, line = Promise.resolve(); const changed = new Set(), most = ms => new Promise(r => setTimeout(r, ms));
const ch = "indexedDB" in globalThis && "BroadcastChannel" in globalThis ? new BroadcastChannel(AT) : null;       // the other open page of the app hears a change
const old = { get: n => { try { return localStorage.getItem(n) || ""; } catch { return ""; } }, drop: n => { try { localStorage.removeItem(n); } catch {} } };

const wait = r => new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const box = how => db.transaction("k", how).objectStore("k");
async function open() {
  const q = indexedDB.open(AT, 1); q.onupgradeneeded = () => q.result.createObjectStore("k"); db = await wait(q); db.onversionchange = () => { db.close(); db = null; };
  lock = await wait(box("readonly").get("lock"));
  if (!lock) { const mine = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]); try { await wait(box("readwrite").add(mine, "lock")); lock = mine; } catch { lock = await wait(box("readonly").get("lock")); } }      // two pages at once: the first one's
}
async function read(n) {
  const x = await wait(box("readonly").get(n)); if (!x) return "";
  try { return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: x.iv, additionalData: new TextEncoder().encode(n) }, lock, x.data)); } catch { return ""; }
}
async function write(n, v) {
  if (!v) return wait(box("readwrite").delete(n));
  const iv = crypto.getRandomValues(new Uint8Array(12)), data = await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: new TextEncoder().encode(n) }, lock, new TextEncoder().encode(v)); await wait(box("readwrite").put({ iv, data }, n));
}

export const get = n => M[n] || "";
// -> a promise that is done when it is kept (it is already in use before that)
export function set(n, v) {
  v = String(v || "").trim(); changed.add(n); if (v) M[n] = v; else delete M[n];
  return line = line.then(async () => { try { await Promise.race([ready, most(3000)]); if (!db) throw 0; await write(n, v); old.drop(n); ch?.postMessage(n); } catch { old.drop(n); } });      // it can't be kept safely: it is there until the app is closed
}
export const drop = (n, only) => only === undefined || M[n] === only ? set(n, "") : line;
if (ch) ch.onmessage = async e => { if (!NAMES.includes(e.data) || !db) return; try { const v = await read(e.data); if (v) M[e.data] = v; else delete M[e.data]; } catch {} };

// at the start: what is kept, and what an older version of the app had left in the simple storage moves here
async function start() {
  await open();
  for (const n of NAMES) { if (changed.has(n)) continue; const v = old.get(n).trim(); if (v) { await write(n, v); old.drop(n); } else { const k = await read(n); if (k && !changed.has(n)) M[n] = k; } }
}
for (const n of NAMES) { const v = old.get(n).trim(); if (v) M[n] = v; }
export const ready = start().catch(e => { console.warn("keys", e?.name || e); });
await Promise.race([ready, most(1500)]);
