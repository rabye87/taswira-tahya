// 🗂 6.0 the projects on this phone. Each one is kept by itself, with a small picture, and opens again where it was left. The files (videos, pictures,
// sounds) stand beside them; one that no project uses any more is let go. The home page shows the list, the montage opens and writes them.
let dbp;
const open = () => dbp ??= new Promise((ok, no) => { const r = indexedDB.open("taswira-studio", 1); r.onupgradeneeded = () => { r.result.createObjectStore("media", { keyPath: "id" }); r.result.createObjectStore("kv"); }; r.onsuccess = () => ok(r.result); r.onerror = () => { dbp = null; no(r.error); }; });
export const tx = async (st, mode, f) => { const d = await open(); return new Promise((ok, no) => { const t = d.transaction(st, mode), r = f(t.objectStore(st)); t.oncomplete = () => ok(r?.result); t.onerror = t.onabort = () => no(t.error); }); };
const get = k => tx("kv", "readonly", s => s.get(k)), put = (k, v) => tx("kv", "readwrite", s => s.put(v, k)), drop = k => tx("kv", "readwrite", s => s.delete(k)), deep = x => JSON.parse(JSON.stringify(x));
export const uid = () => "p" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
// the files a project stands on
export const uses = p => new Set(p ? [...p.clips || [], ...p.over || [], ...p.audio || [], ...(p.over || []).flatMap(o => (o.pics || []).map(m => ({ m }))), ...(p.epic ? [{ m: p.epic.base }, ...(p.epic.l || [])] : []), ...Object.values(p.hidden || {}).flatMap(h => [...h.over || [], ...h.audio || []].map(q => q.x)), ...p.layers?.raw || []].flatMap(x => [...(x.layers || []).map(l => l.m), x.m, x.m0, x.snd, x.bed?.m, x.bg?.m, x.rev0?.m, x.rev0?.snd, x.was]).filter(Boolean) : []);
export const bare = p => !p || !(p.clips?.length || p.over?.length || p.texts?.length || p.audio?.length || p.jobs?.length);

// the list, the newest first: [{ id, n, at, d, pic, k }]. The one project of the versions before 6.0 becomes the first of them
export async function list() {
  let l = await get("projects").catch(() => null); const old = l ? null : await get("project").catch(() => null);
  if (old) { l = []; if (!bare(old)) { old.id ||= uid(); await put("p:" + old.id, old); l = [{ id: old.id, n: old.name || "", at: Date.now(), d: (old.clips || []).reduce((s, c) => s + (c.out - c.in) / (c.speed || 1), 0), pic: "", k: "edit" }]; await put("now", old.id); } await put("projects", l); await drop("project"); }
  return (l || []).sort((a, b) => b.at - a.at);
}
export const read = id => id ? get("p:" + id) : null;
export const last = () => get("now");
export async function write(p, about = {}) {
  const l = await list(), i = l.findIndex(x => x.id === p.id), was = i < 0 ? {} : l.splice(i, 1)[0]; if (bare(p) && i < 0 && !p.talk?.goal?.k) return; await put("p:" + p.id, deep(p));
  l.unshift({ ...was, id: p.id, n: p.name || was.n || "", at: Date.now(), k: p.copy ? "copy" : "edit", ...about, pic: about.pic || was.pic || "" }); await put("projects", l); await put("now", p.id);
}
export async function rename(id, n) { const p = await read(id); if (p) { p.name = n; await put("p:" + id, p); } const l = await list(), x = l.find(q => q.id === id); if (x) { x.n = n; await put("projects", l); } }
// the same project once more, to be filled with other words: what was copied once is a mould for the next ones
export async function twin(id) { const p = await read(id), x = (await list()).find(q => q.id === id); if (!p) return null; const q = deep(p); q.id = uid(); q.jobs = []; delete q.brief; q.name = ((x?.n || p.name || "مشروع") + " 2").replace(/ (\d+) 2$/, (_, n) => " " + (+n + 1)); await write(q, { d: x?.d, pic: x?.pic }); return q.id; }
export async function remove(id) { const l = (await list()).filter(x => x.id !== id); await put("projects", l); await drop("p:" + id); await drop("v:" + id); if (await last() === id) await put("now", l[0]?.id || ""); await tidy(); }
// files and readings that no project stands on any more. more: ids that are being used right now
export async function tidy(more = []) {
  const keep = new Set(more), l = await list(); for (const x of l) { for (const m of uses(await read(x.id))) keep.add(m); for (const v of await versions(x.id)) for (const m of uses(v.p)) keep.add(m); }
  const ids = await tx("media", "readonly", s => s.getAllKeys()) || []; for (const m of ids) if (!keep.has(m)) await tx("media", "readwrite", s => s.delete(m));
  const ks = await tx("kv", "readonly", s => s.getAllKeys()) || []; for (const k of ks) if (typeof k === "string" && (k.startsWith("read:") && !keep.has(k.slice(5)) || /^[pv]:/.test(k) && !l.some(x => x.id === k.slice(2)))) await drop(k);
}
// 10.2 how a project was before: a few moments that one can go back to (when it was opened, what came out as a video, every now and then), the newest first
export const versions = async id => (await get("v:" + id).catch(() => null)) || [];
export async function moment(p, why, more = {}) { if (bare(p)) return false; const q = deep(p); q.jobs = []; const l = await versions(p.id), s = JSON.stringify({ ...q, asks: 0 }), i = l.findIndex(v => JSON.stringify({ ...v.p, asks: 0 }) === s); if (i >= 0) { if (more.out) { Object.assign(l[i], { why, ...more }); await put("v:" + p.id, l); } return false; }
  l.unshift({ at: Date.now(), why, ...more, p: q }); while (l.length > 10) { let j = l.length - 1; while (j > 0 && l[j].out) j--; l.splice(j || l.length - 1, 1); } await put("v:" + p.id, l); return true; }
// what a video says, as it was read once (js/lines.js)
export const reading = id => get("read:" + id), keepReading = (id, r) => put("read:" + id, r);
// from one page to the other: a file and what to do with it
export const pass = x => put("in", x);
export async function passed() { const x = await get("in").catch(() => null); if (x) await drop("in"); return x; }
