// 🔎 4.3 «زيد تصويرة متاع ...»: the phone itself asks the open libraries (Wikimedia Commons, then Openverse; no key, no account),
// so nobody waits for a server; the server (server/finder.py) is only asked when neither answers. Free licences only.
const FREE = /^(cc0|pdm|public domain|pd|cc[ -]by|by)/i, HOST = "https://upload.wikimedia.org/", OV = "https://api.openverse.org/v1/images/";
const clean = v => (new DOMParser().parseFromString(String(v || ""), "text/html").body.textContent || "").replace(/\s+/g, " ").trim().slice(0, 120);
const wait = ms => new Promise(r => setTimeout(r, ms));
async function ask(url, ms = 9000) {              // one polite second try when the library says how long to wait
  for (let i = 0; ; i++) { const r = await fetch(url, { signal: AbortSignal.timeout(ms), credentials: "omit", referrerPolicy: "no-referrer" }); if (r.ok) return r; const s = +r.headers.get("retry-after"); if (i || r.status !== 429 || !(s > 0 && s <= 6)) throw new Error("HTTP " + r.status); await wait(s * 1000 + 300); }
}
async function commons(q, video) {
  const [prop, p] = video ? ["videoinfo", "vi"] : ["imageinfo", "ii"], u = new URLSearchParams({ origin: "*", action: "query", format: "json", generator: "search", gsrnamespace: 6, gsrlimit: 16, gsrsearch: `filetype:${video ? "video" : "bitmap"} ${q}`, prop, [p + "prop"]: "url|size|mime|extmetadata" + (video ? "|derivatives" : ""), [p + "urlwidth"]: 1280 });
  const d = await (await ask("https://commons.wikimedia.org/w/api.php?" + u)).json(), out = []; if (d.error) throw new Error("commons " + d.error.code);      // «too busy» isn't «nothing found»
  for (const x of Object.values(d.query?.pages || {}).sort((a, b) => a.index - b.index)) {
    const i = x[prop]?.[0], m = i?.extmetadata || {}, license = clean(m.LicenseShortName?.value); if (!i || !FREE.test(license) || !String(i.url).startsWith(HOST)) continue; let file = i.thumburl || i.url;
    if (video) { const s = +i.duration || 0; if (s < 1 || s > 90) continue; const can = document.createElement("video"), v = (i.derivatives || []).filter(v => String(v.src).startsWith(HOST) && v.height >= 240 && v.height <= 1080 && can.canPlayType(String(v.type).replace(/&quot;/g, '"')) && (v.bandwidth || 2e6) * s / 8 < 30e6).sort((a, b) => Math.abs(a.height - 720) - Math.abs(b.height - 720))[0]; if (!v) continue; file = v.src; }
    else if (Math.min(i.width, i.height) < 500) continue;
    if (String(file).startsWith(HOST)) out.push({ id: "cm:" + x.pageid, title: clean(x.title.slice(5).replace(/\.\w+$/, "").replace(/_/g, " ")).slice(0, 60), by: clean(m.Artist?.value).slice(0, 60), license, file });
  }
  return out;
}
async function audio(q) {                         // a sound: the kind every phone plays, the short ones first
  const u = new URLSearchParams({ origin: "*", action: "query", format: "json", generator: "search", gsrnamespace: 6, gsrlimit: 20, gsrsearch: "filetype:audio " + q, prop: "videoinfo", viprop: "url|size|mime|extmetadata|derivatives" });
  const d = await (await ask("https://commons.wikimedia.org/w/api.php?" + u)).json(), out = []; if (d.error) throw new Error("commons " + d.error.code);      // «too busy» isn't «nothing found»
  for (const x of Object.values(d.query?.pages || {}).sort((a, b) => a.index - b.index)) {
    const i = x.videoinfo?.[0], m = i?.extmetadata || {}, license = clean(m.LicenseShortName?.value), s = +i?.duration || 0; if (!i || !FREE.test(license) || s < .2 || s > 120) continue;
    const mp3 = (i.derivatives || []).find(v => /mpeg|mp3/.test(v.type) && String(v.src).startsWith(HOST))?.src || (/mpeg|wav|ogg/.test(i.mime) && i.size < 12e6 ? i.url : ""); if (String(mp3).startsWith(HOST)) out.push({ id: "cm:" + x.pageid, title: clean(x.title.slice(5).replace(/\.\w+$/, "").replace(/_/g, " ")).slice(0, 60), by: clean(m.Artist?.value).slice(0, 60), license, file: mp3, page: String(i.descriptionurl || ""), s });
  }
  return out.sort((a, b) => (a.s > 20) - (b.s > 20));
}
async function openverse(q) {
  const d = await (await ask(OV + "?" + new URLSearchParams({ q, page_size: 12, license_type: "commercial,modification", mature: "false" }))).json();
  return (d.results || []).filter(x => /^[0-9a-f-]{36}$/.test(x.id)).map(x => ({ id: "ov:" + x.id, title: clean(x.title).slice(0, 60), by: clean(x.creator).slice(0, 60), license: `${x.license || ""} ${x.license_version || ""}`.trim().toUpperCase(), file: `${OV}${x.id}/thumb/?full_size=true&compressed=false` }));
}
const ways = (what, q) => what === "sound" ? [() => audio(q)] : what === "video" ? [() => commons(q, true)] : [() => commons(q, false), () => openverse(q)];
async function get(what, x) { const b = await (await ask(x.file, 40000)).blob(); if (what === "sound" && b.size > 1000 && /audio|ogg/.test(b.type)) return { blob: b.type.startsWith("audio/") ? b : new Blob([b], { type: "audio/ogg" }), about: x }; return b.size > 2000 && b.type.startsWith(what === "video" ? "video/" : "image/") ? { blob: b, about: x } : null; }
// { blob, about } or null when there is nothing free; throws when no library answered
export async function look(what, q, skip = []) {
  let err = null, said = false;
  for (const f of ways(what, q)) {
    let got; try { got = (await f()).filter(x => !skip.includes(x.id)); said = true; } catch (e) { err = e; continue; }
    for (const x of got.slice(0, 3)) try { const g = await get(what, x); if (g) return g; } catch (e) { err = e; }
  }
  if (err || !said) throw err || new Error("بلا جواب"); return null;
}
// 6.9 several at once: one search, then the files, each given to on() as soon as it is here. What the search gave is kept: «others» asks nobody again
const left = new Map();
export async function many(what, q, n, skip = [], on = () => {}, stop = () => false) {
  const key = what + ":" + q; let err = null, had = 0, list = (left.get(key) || []).filter(x => !skip.includes(x.id)); if (list.length < n) for (const f of ways(what, q)) { try { const l = await f(); list.push(...l.filter(x => !skip.includes(x.id) && !list.some(y => y.id === x.id))); } catch (e) { err = e; } if (list.length > n) break; } left.set(key, list);
  const next = async () => { while (had < n && list.length && !stop()) { const x = list.shift(); try { const g = await get(what, x); if (g && had < n && !stop()) { had++; on(g); } } catch (e) { err = e; } } }; await Promise.all([next(), next()]); if (!had && err) throw err; return had;
}
