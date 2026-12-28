// 🗄️ 8.1 the person's own discussion with the bot is the database. Telegram keeps it without any limit: the projects of this phone and the videos,
// photos and sounds they stand on go there by themselves, in silence, and come back from there on any phone, after the app was cleared too. The
// server only carries them (server/chatdb.py); the list of what is there is sealed and kept in the person's own Telegram (CloudStorage).
import * as Proj from "./projects.js";
import * as S from "./server.js";
const PIECE = 12e6, FEW = 15e6, KEY = "chatdb_v1", tx = Proj.tx, get = k => tx("kv", "readonly", s => s.get(k)).catch(() => null), put = (k, v) => tx("kv", "readwrite", s => s.put(v, k)).catch(() => {}), wait = ms => new Promise(r => setTimeout(r, ms));
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join(""), sha = async b => hex(await crypto.subtle.digest("SHA-256", b)), mb = n => n < 1e6 ? Math.max(1, Math.round(n / 1e3)) + " KB" : (n / 1e6).toFixed(n < 1e7 ? 1 : 0) + " MB";
export const st = { items: {}, on: false, reads: false, known: false, busy: "", held: 0, bad: "", left: 0, late: false }; let told = () => {}, seen = () => {};
export const wanted = () => localStorage.getItem("chatdb") ?? (S.isOwner() ? "1" : ""), able = () => S.hasChat() && !!crypto.subtle;

// ------------------------------------------------------------------ the sealed list: in Telegram's own storage of this person, and on this phone
const cloud = () => { const w = window.Telegram?.WebApp; return w?.initData && w.isVersionAtLeast?.("6.9") ? w.CloudStorage : null; }, ask = (f, ...a) => new Promise(ok => { const t = setTimeout(() => ok(null), 6000); try { cloud()[f](...a, (e, v) => { clearTimeout(t); ok(e ? null : v); }); } catch { clearTimeout(t); ok(null); } });
async function kept() { if (cloud()) { const h = await ask("getItem", KEY), n = +(h || "").split(":")[0]; if (n > 0 && n <= 900) { const keys = [...Array(n)].map((_, i) => `${KEY}_${i}`), out = []; for (let i = 0; i < n; i += 40) { const r = await ask("getItems", keys.slice(i, i + 40)); if (!r) return get(KEY); for (const k of keys.slice(i, i + 40)) out.push(r[k] || ""); } const t = out.join(""); if (t.length === +h.split(":")[1]) return t; } } return get(KEY); }
let inCloud = ""; async function keep(t) { if (!t || t === inCloud) return; await put(KEY, t); if (cloud()) { const n = Math.ceil(t.length / 4000); if (n > 900) return; for (let i = 0; i < n; i++) if (await ask("setItem", `${KEY}_${i}`, t.slice(i * 4000, i * 4000 + 4000)) == null) return; await ask("setItem", KEY, `${n}:${t.length}`); } inCloud = t; }
export async function open(index) { const r = await S.dbOpen(index ?? await kept()); Object.assign(st, { items: r.items, on: r.on, reads: r.reads, bad: r.bad || "", known: true }); keep(r.index); return r; }

// ------------------------------------------------------------------ there: what is new on this phone
const thin = () => { const c = navigator.connection; return !!c && (c.saveData || c.type === "cellular"); };
async function send(id, kind, name, blob, about, last) {
  const n = Math.max(1, Math.ceil(blob.size / PIECE)), marks = [], cut = i => blob.slice(i * PIECE, (i + 1) * PIECE); for (let i = 0; i < n; i++) marks.push(await sha(await cut(i).arrayBuffer())); const all = await sha(new TextEncoder().encode(marks.join("")));
  for (let i = 0; i < n; i++) { for (let k = 0; ; k++) try { const r = await S.dbPut({ id, kind, name: name || "", i, n, sha: all, about: JSON.stringify(about || {}), last: last && i === n - 1 ? 1 : 0, file: cut(i) }); if (r.ok) return; break; } catch (e) { if (k > 2 || [400, 403, 429, 503].includes(e.status)) throw e; await wait(3000 * (k + 1)); } }
}
async function tiny(pic) { if (!pic) return ""; try { const b = await createImageBitmap(await (await fetch(pic)).blob()), c = document.createElement("canvas"), k = 90 / Math.max(b.width, b.height); c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); c.getContext("2d").drawImage(b, 0, 0, c.width, c.height); const t = c.toDataURL("image/jpeg", .5); return t.length < 4000 ? t : ""; } catch { return ""; } }
const facts = ({ blob, id, face, faceTo, faceS, ...x }) => ({ ...x, type: blob.type }), old = x => x && !x.ok && Date.now() - x.t > 12e5, there = id => st.items[id] && !old(st.items[id]);
let running = null; export const sync = (how = {}) => running ??= (navigator.locks ? navigator.locks.request("chatdb", { ifAvailable: true }, l => l && go(how)) : go(how)).catch(e => { st.bad = e.status === 429 ? "عدّينا الحدّ متاع اليوم، نكمّلو غدوة." : e.status === 503 ? "" : st.bad; }).finally(() => { running = null; st.busy = ""; told(st); });
async function go({ force = false } = {}) {
  if (!able() || !st.on) return; const sent = await get("chatdb:sent") || {}, l = await Proj.list(); st.held = 0; const todo = [];
  for (const x of l) { if (sent[x.id] === x.at && there(x.id)) continue; const p = await Proj.read(x.id); if (p) todo.push([x, p]); } st.left = todo.length; let n = 0;
  for (const [x, p] of todo) {
    st.busy = `نبعثو «${x.n || "مونتاج"}» للـdiscussion متاعك (${++n}/${todo.length})`; told(st); const files = {}, new1 = []; for (const m of Proj.uses(p)) { const r = await tx("media", "readonly", s => s.get(m)).catch(() => null); if (!r?.blob) continue; files[m] = facts(r); if (!there(m)) new1.push(r); }
    const big = new1.reduce((s, r) => s + r.blob.size, 0); if (big > FEW && thin() && !force) { st.held += big; continue; }
    for (const r of new1) { await send(r.id, "m", r.name, r.blob, {}); st.items[r.id] = { k: "m", t: Date.now(), ok: false }; }
    await send(x.id, "p", x.n || "مونتاج", new Blob([JSON.stringify({ v: 1, p, files, about: { d: x.d, k: x.k, at: x.at, pic: x.pic } })], { type: "application/json" }), { d: Math.round((x.d || 0) * 10) / 10, at: x.at, k: x.k || "edit", pic: await tiny(x.pic) }, true); st.items[x.id] = { k: "p", n: x.n, t: Date.now(), ok: false, x: {} }; sent[x.id] = x.at; await put("chatdb:sent", sent); st.left--;
  }
  const mine = todo.map(([x]) => x.id).filter(id => st.items[id] && !st.items[id].ok); st.busy = ""; if (!mine.length) return;                    // Telegram's word on each: then only it counts as kept
  for (let i = 0; i < 14 && !document.hidden; i++) { st.late = true; told(st); await wait(i < 4 ? 6000 : 15000); await open(""); if (mine.every(id => st.items[id]?.ok) || st.bad) break; } st.late = false;
}
export async function gone(id, p) { if (!st.items[id] && !st.known) return; const others = new Set(); for (const x of await Proj.list()) for (const m of Proj.uses(await Proj.read(x.id))) others.add(m); const ids = [id, ...[...Proj.uses(p)].filter(m => !others.has(m))]; for (const i of ids) delete st.items[i]; const sent = await get("chatdb:sent") || {}; delete sent[id]; await put("chatdb:sent", sent); if (st.known) try { await S.dbGone(ids); await open(""); } catch {} }

// ------------------------------------------------------------------ back: what is there and not on this phone
export const away = l => { const has = new Set(l.map(x => x.id)); return Object.entries(st.items).filter(([id, x]) => x.k === "p" && x.ok && !has.has(id)).map(([id, x]) => ({ id, n: x.n, at: x.x?.at || x.t, d: x.x?.d || 0, k: x.x?.k, pic: /^data:image\/jpeg;base64,/.test(x.x?.pic || "") ? x.x.pic : "" })).sort((a, b) => b.at - a.at); };
async function fetchOne(id, say, name) {
  const x = st.items[id]; if (!x) throw new Error("ما لقيناهش في الـdiscussion."); const out = []; for (let i = 0; i < x.c; i++) for (let t = 0; ; t++) { const r = await S.dbGet(id, i); if (r.blob) { out.push(r.blob); break; } if (r.need) throw Object.assign(new Error(`حلّ الشات متاع البوت، لوّج على الملف ${r.need}، وابعثهولو Forward. ومبعد اضغط هوني مرّة أخرى.`), { need: r.need }); if (t > 45) throw new Error("Telegram طوّل. عاود بعد شويّة."); say(`نجيبو ${name} من Telegram...`); await wait(t < 5 ? 3000 : 5000); } return new Blob(out);
}
export async function bring(id, say = () => {}) {
  say("نجيبو المشروع من Telegram..."); const j = JSON.parse(await (await fetchOne(id, say, "المشروع")).text()); if (!j?.p || j.p.id !== id) throw new Error("المشروع هذا ما يتقراش."); const need = [...Proj.uses(j.p)]; let n = 0;
  for (const m of need) { n++; if (await tx("media", "readonly", s => s.getKey(m)).catch(() => null)) continue; if (!st.items[m]) continue; const f = j.files?.[m] || {}, b = await fetchOne(m, say, `الملف ${n}/${need.length}`), { type, ...x } = f; await tx("media", "readwrite", s => s.put({ ...x, id: m, blob: new Blob([b], { type: type || "" }) })); }
  await Proj.write(j.p, { d: j.about?.d, pic: /^data:image\//.test(j.about?.pic || "") ? j.about.pic : "" }); const sent = await get("chatdb:sent") || {}, x = (await Proj.list()).find(q => q.id === id); if (x) { sent[id] = x.at; await put("chatdb:sent", sent); } return id;
}

// ------------------------------------------------------------------ what is said about it, in one line, and its one button
export function line(s) {
  if (!s.known || !able()) return null; const n = Object.values(s.items).filter(x => x.k === "p" && x.ok).length; if (!wanted()) return { text: "نحطّو مشاريعك في الـdiscussion متاعك مع البوت؟ ما يضيعو حتى كي تبدّل التلفون.", act: "إي" };
  if (s.bad) return /initiate|not found|blocked/i.test(s.bad) ? { text: "حلّ البوت في Telegram واضغط Start، ومبعد عاود.", act: "عاود" } : { text: /[\u0600-\u06ff]/.test(s.bad) ? s.bad : "Telegram ما قبلش ملف. نعاودو؟", act: "عاود" }; if (s.busy) return { text: s.busy + "..." }; if (s.held) return { text: `مازال ${mb(s.held)} يستنّاو الـWiFi.`, act: "ابعثهم توّا" };
  if (s.late) return { text: "وصلو للسرفار، Telegram يحفظ فيهم..." }; if (!s.on) return n ? { text: `${n} مشاريع محفوظين في الـdiscussion متاعك.` } : null; return n ? { text: n === 1 ? "مشروع واحد محفوظ في الـdiscussion متاعك." : n === 2 ? "زوز مشاريع محفوظين في الـdiscussion متاعك." : `${n} مشاريع محفوظين في الـdiscussion متاعك.` } : null;
}
export async function press(s, ui) { if (!wanted()) localStorage.setItem("chatdb", "1"); s.bad = ""; s.busy = "نبداو"; ui(s); await open("").catch(() => {}); s.busy = ""; await sync({ force: !!s.held }); seen(); }
export async function wake(ui, redraw) { told = ui; seen = redraw; if (!able()) return; await open(); redraw(); ui(st); if (!Object.keys(st.items).length && st.reads) { await wait(7000); await open(""); redraw(); } if (wanted()) { await sync(); redraw(); } }
// from the montage: a while after the last change
let later = 0; export function soon() { if (!able() || wanted() !== "1") return; clearTimeout(later); later = setTimeout(async () => { try { if (!st.known) await open(); await sync(); } catch {} }, 60000); }
