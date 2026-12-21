// Tiny IndexedDB wrapper. Two stores:
//  results: finished videos / 3D models (kept on the phone, viewable offline)
//  jobs:    the outbox: jobs waiting for a connection, with their input files
const DB_NAME = "taswira-tahya", VERSION = 1;
let dbp;

function open() {
  dbp ??= new Promise((res, rej) => {
    const r = indexedDB.open(DB_NAME, VERSION);
    r.onupgradeneeded = () => {
      const db = r.result;
      if (!db.objectStoreNames.contains("results")) db.createObjectStore("results", { keyPath: "id" }).createIndex("created", "created");
      if (!db.objectStoreNames.contains("jobs")) db.createObjectStore("jobs", { keyPath: "id" }).createIndex("created", "created");
    };
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
  return dbp;
}

async function tx(store, mode, fn) {
  const db = await open();
  return new Promise((res, rej) => {
    const t = db.transaction(store, mode), s = t.objectStore(store);
    let out; const r = fn(s);
    if (r) r.onsuccess = () => { out = r.result; };
    t.oncomplete = () => res(out);
    t.onerror = () => rej(t.error); t.onabort = () => rej(t.error);
  });
}

export const put = (store, v) => tx(store, "readwrite", s => s.put(v));
export const get = (store, id) => tx(store, "readonly", s => s.get(id));
export const del = (store, id) => tx(store, "readwrite", s => s.delete(id));
export const all = async store => ((await tx(store, "readonly", s => s.getAll())) || []).sort((a, b) => b.created - a.created);
export const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

// Ask the browser not to clear our data when the phone is low on space.
export async function persist() {
  try { if (navigator.storage?.persist && !(await navigator.storage.persisted())) await navigator.storage.persist(); } catch {}
}
export async function usage() {
  try { const e = await navigator.storage.estimate(); return { used: e.usage || 0, quota: e.quota || 0 }; } catch { return null; }
}
