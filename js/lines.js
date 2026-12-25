// ✍️ 6.0 the writing inside the videos of a project: read once on the phone (js/remix.js), kept beside the video, and changed in its own pictures while
// it plays and when it is made (js/retouch.js). A project keeps only what the person changed: P.words[video][line] = { to: "..." } or { off: true }.
// Reading goes on by itself in small steps, the lines that were changed first; whoever listens is told what is there already.
import { scan, words } from "./remix.js";
import { change, closely, over as write, poseAt, spot as spotOf, trace } from "./retouch.js";
import { need, ready } from "./letters.js";
import { reel } from "./eye.js";
import * as Read from "./read.js";
import * as Proj from "./projects.js";
const V = 1, team = new Map(), ears = new Set(), wait = ms => new Promise(r => setTimeout(r, ms)), r2 = v => Math.round(v * 100) / 100;
let still = () => false;                          // true while the video plays: the work waits, so that it plays smoothly
export const calm = f => { still = f; };
export const listen = f => { ears.add(f); return () => ears.delete(f); };
const tell = (w, more = {}) => { Object.assign(w, more); for (const f of ears) try { f(w.id, w); } catch (e) { console.warn(e); } };

// what is kept: without the pictures that are made again when they are needed
const lean = k => { if (!k) return k; const { fits, last, ...o } = k; for (const n of ["hole", "first"]) if (o[n]) { o[n] = { ...o[n] }; delete o[n].c; } if (o.T) { o.T = { ...o.T }; delete o.T.at; delete o.T.by; delete o.T.dots; } return o; };
const keep = w => Proj.keepReading(w.id, { ...w.read, lines: w.read.lines && w.read.lines.map(q => w.now?.has(q) ? { ...q, look: lean(w.rough.get(q)?.look), keys: null, sure: false } : { ...q, look: lean(q.look) }) }).catch(() => {});
const make = (id, read = null) => { const w = { id, read, S: null, state: read?.lines ? "ready" : "new", p: 0, say: "", ctl: new AbortController(), ask: new Set(), rough: new Map(), by: new Map(), now: null }; team.set(id, w); index(w); return w; };
const index = w => { w.by.clear(); for (const q of w.read?.lines || []) { w.by.set(q.id, q); if (!q.keys && q.look) w.rough.set(q, roughly(q)); } };
// a line that was not followed yet: in its place while it rests there
const roughly = q => ({ ...q, keys: [[q.still[0] - .03, 0, 0, 1, 1, 1], [Math.max(q.still[1], q.t) + .03, 0, 0, 1, 1, 1]] });
export const of = id => team.get(id) || null;
export const lines = id => team.get(id)?.read?.lines || null;
export const followed = (id, k) => { const w = team.get(id), q = w?.by.get(k); return !!(q && q.keys && !w.now?.has(q)); };
export async function load(ids) { for (const id of ids) if (!team.has(id)) { const r = await Proj.reading(id).catch(() => null); if (r?.v === V) make(id, r); } }
export function forget(ids = null) { for (const [id, w] of team) if (!ids || ids.includes(id)) { w.ctl.abort(); shut(w); team.delete(id); } if (!team.size) Read.close(); }
const shut = w => { clearTimeout(w.bye); w.S?.R?.close?.(); w.S = null; };
async function film(w) { clearTimeout(w.bye); if (w.S) return w.S; const r = w.read, R = await reel(w.blob); return w.S = { R, d: r.d, long: r.long, w: r.w, h: r.h, ratio: r.ratio, cuts: r.cuts, lines: r.lines }; }

// m: { id, blob }. Its cuts, then its lines, then where each goes. Called again it goes on from where it was
export function start(m) {
  const w = team.get(m.id) || make(m.id); w.blob = m.blob; if (w.going) return w.going; const { signal } = w.ctl;
  return w.going = (async () => {
    try {
      if (!w.read) {
        tell(w, { state: "cuts", say: "نشوفو الفيديو لقطة بلقطة", p: 0 }); const S = w.S = await scan(m.blob, { signal, on: p => tell(w, { p: p * .25 }) }), first = S.R.first || 0, mids = [0, ...S.cuts, S.d].map((t, i, a) => [t, a[i + 1]]).filter(([a, b]) => b - a > .06), shots = []; let i = 0;
        for await (const c of S.R.at(mids.map(([a, b]) => a + Math.min((b - a) * .6, Math.max((b - a) / 2, b - a - .5))), 160)) { const [a, b] = mids[i++]; let pic = ""; if (c) { const k = document.createElement("canvas"); k.width = c.width; k.height = c.height; k.getContext("2d").drawImage(c, 0, 0); pic = k.toDataURL("image/jpeg", .72); } shots.push([a, b, pic]); }
        w.read = { v: V, first, d: S.d, long: S.long, w: S.w, h: S.h, ratio: S.ratio, cuts: S.cuts, pal: S.pal, hits: S.hits, loud: S.loud, shots, lines: null }; keep(w); tell(w, { state: "reading", say: "نقراو الكتابة", p: .25, news: "cuts" }); delete w.news;
      }
      if (!w.read.lines) {
        const S = await film(w); tell(w, { state: "reading" }); const L = S.lines = await words(S, { signal, on: (t, p, l) => { for (const q of l || []) if (q.rp > .85 && q.t.length > 1) (w.found ??= new Set()).add(q.t); tell(w, { say: t, p: .25 + (p ?? 0) * .6 }); } }); await closely(S, L, { signal, on: p => tell(w, { say: "نشوفو كيفاش مكتوبين", p: .85 + p * .15 }) });
        w.read.lines = L; index(w); await keep(w); tell(w, { state: "ready", say: "", p: 1, news: "lines" }); delete w.news;
      } else if (w.state !== "ready") tell(w, { state: "ready", say: "", p: 1 });
      await pump(w);
    } catch (e) { shut(w); if (!signal.aborted) { console.warn(e); tell(w, { state: w.read?.lines ? "ready" : "bad", say: e?.message || "ما نجّمتش نقراه", p: 0 }); } }
    finally { w.going = null; if (w.ask.size && !signal.aborted && w.state === "ready") start(m); }
  })();
}
// where the lines go, a few at a time: first the ones that were changed, then the others in the order they are seen, the big ones before the small
async function pump(w) {
  const { signal } = w.ctl, open = q => q.look && !q.keys, size = q => q.box.h * w.read.h / Math.min(w.read.w, w.read.h);
  for (;;) {
    if (signal.aborted) return; const L = w.read.lines, want = [...w.ask].map(id => w.by.get(id)).filter(q => q && open(q)); for (const id of [...w.ask]) { const q = w.by.get(id); if (!q || !open(q)) w.ask.delete(id); }
    const next = want.length ? want.slice(0, 6) : L.filter(open).filter(q => size(q) > .034).slice(0, 5); if (!next.length) break;
    if (!want.length) { for (let i = 0; still() && i < 600; i++) { await wait(300); if (signal.aborted) return; if (w.ask.size) break; } if (w.ask.size) continue; }
    const S = await film(w); w.now = new Set(next); tell(w, { step: next.map(q => q.id) }); try { await trace(S, next, { signal, on: p => tell(w, { part: p }) }); } catch (e) { if (signal.aborted) throw e; console.warn(e); for (const q of next) q.keys ??= []; } finally { w.now = null; }
    for (const q of next) { q.keys ??= []; if (q.keys.length) w.rough.delete(q); else if (!w.rough.has(q) && q.look) w.rough.set(q, roughly(q)); } await keep(w); tell(w, { step: null, done: next.map(q => q.id) }); w.done = null;
  }
  clearTimeout(w.bye); w.bye = setTimeout(() => !w.going && shut(w), 20000);
}
// these lines were changed: they are followed before the others
export function ask(m, ids) { const w = team.get(m.id); if (!w) return; for (const id of ids) { const q = w.by.get(id); if (q?.look && !q.keys) w.ask.add(id); } if (w.ask.size && !w.going) start(m); }
// before the video is made: every line that was changed knows its way
export async function settle(p, media, on = () => {}, off = () => false) {
  for (const id of new Set([...Object.keys(p.words || {}), ...p.clips.filter(c => c.bed?.L).map(c => c.bed.m)])) {
    const m = media.get(id), ids = mine(p, id); if (!m || !ids.length || !p.clips.some(c => (c.bed?.L ? c.bed.m : c.m) === id)) continue; if (!team.has(id)) await load([id]); if (!lines(id)) { const go = start(m); while (!lines(id) && team.get(id)?.state !== "bad") { on("نقراو الكتابة", team.get(id)?.p || 0); await Promise.race([go, wait(400)]); if (off()) return; } }
    await Promise.all(ids.map(k => need(p.words?.[id]?.[k]?.f || team.get(id)?.by.get(k)?.look?.face))); ask(m, ids); const w = team.get(id), left = () => ids.filter(k => { const q = w?.by.get(k); return q?.look && (!q.keys || w.now?.has(q)); }).length, all = left(); while (left()) { on("نتبّعو الكلام الجديد في الفيديو", 1 - (left() - (w.part || 0) * Math.min(left(), 6)) / Math.max(1, all)); if (!w.going) ask(m, ids); await wait(250); if (off() || w.ctl.signal.aborted) return; }
  }
}

// ---------------------------------------------------------------- one picture
const two = [0, 1].map(() => { const c = document.createElement("canvas"); c.width = c.height = 8; return [c, c.getContext("2d", { willReadFrequently: true })]; });
let slow = 1, costs = 0;                          // while it plays the picture is changed smaller, when the phone is slow
// f: the picture (a video, a canvas); its second in the file; ch: what was changed in this video; W, H: how big it will be shown -> the picture with the new words
export function on(f, m, ch, sec, W, H, { out = false, playing = false } = {}) {
  const w = team.get(m.id); if (!w?.read?.lines) return f; const t = sec - (w.read.first || 0), l = [];
  for (const id in ch) { const q0 = w.by.get(id); if (!q0) continue; const q = !w.now?.has(q0) && q0.keys?.length ? q0 : w.rough.get(q0); if (!q?.look?.size || t < q.keys[0][0] - .1 || t > q.keys.at(-1)[0] + .15) continue; l.push([q, ch[id].off ? "" : ch[id].to || "", ch[id]]); const f = ch[id].f || q.look.face; if (f && !ready(f)) need(f); }
  if (!l.length) return f; const fw = f.videoWidth || f.width, fh = f.videoHeight || f.height, k = Math.min(1, Math.max(W / fw, H / fh)) * (playing ? slow : 1), cw = Math.max(2, Math.round(fw * k)), chh = Math.max(2, Math.round(fh * k)), [c, g] = two[out ? 1 : 0]; if (c.width !== cw || c.height !== chh) { c.width = cw; c.height = chh; }
  const t0 = performance.now(); g.drawImage(f, 0, 0, cw, chh); try { change(g, cw, chh, t, l); } catch (e) { console.warn(e); } if (playing) { costs = costs * .8 + (performance.now() - t0) * .2; if (costs > 26 && slow > .45) { slow = Math.max(.42, slow * .8); costs = 14; } } return c;
}
// the words of a shot over the picture that was put in its place. ids: the lines that were seen in it; k: how many times bigger the video was than this place, and where
export function over(g, id, ids, ch, sec, W, H, key) {
  const w = team.get(id); if (!w?.read?.lines) return 0; const t = sec - (w.read.first || 0), l = [];
  for (const i of new Set([...ids, ...Object.keys(ch || {}).filter(i => ch[i].to)])) { const q0 = w.by.get(i), v = ch?.[i]; if (!q0 || v?.off) continue; const q = !w.now?.has(q0) && q0.keys?.length ? q0 : w.rough.get(q0); if (!q?.look?.size || !q.keys || t < q.keys[0][0] - .05 || t > q.keys.at(-1)[0] + .05) continue; l.push([q, v?.to || q.txt, v]); const f = v?.f || q.look.face; if (f && !ready(f)) need(f); }
  if (!l.length) return 0; try { return write(g, W, H, t, l, key); } catch (e) { console.warn(e); return 0; }
}
// every line of a video that is written again: those that were changed, and those of a shot whose picture was changed
export const mine = (p, id) => [...new Set([...Object.keys(p.words?.[id] || {}), ...p.clips.filter(c => c.bed?.m === id).flatMap(c => c.bed.L || [])])];
// where a line is at a second of the file, in parts of the picture: { x, y, w, h, a } or null
export function place(id, k, sec) { const w = team.get(id), q = w?.by.get(k); if (!q) return null; const t = sec - (w.read.first || 0), K = q.keys?.length && !w.now?.has(q) ? q.keys : null; if (t < (K ? K[0][0] : q.t0) - .04 || t > (K ? K.at(-1)[0] : q.t1) + .06) return null; let i = K ? K.findIndex(x => x[0] > t) : -1; if (!K) return { ...q.box }; if (i < 0) i = K.length; const a = K[Math.max(0, i - 1)], b = K[i] || a, f = a === b ? 0 : Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))), v = n => a[n] + (b[n] - a[n]) * f; return { x: q.box.x + v(1), y: q.box.y + v(2), w: q.box.w * v(3), h: q.box.h * v(3), a: (q.box.a || 0) + (v(6) || 0) }; }
// where the new words of a changed line are at a second of the file
export function spot(id, k, sec, v) { const w = team.get(id), q0 = w?.by.get(k), q = q0 && (!w.now?.has(q0) && q0.keys?.length ? q0 : w.rough.get(q0)); if (!q?.look?.size || !v?.to) return null; const p = poseAt(q, sec - (w.read.first || 0)); return p && p.o > .2 ? spotOf(q, v.to, w.read.w / w.read.h, v, p) : null; }
export const rest = (id, k) => { const w = team.get(id), q = w?.by.get(k); return q ? r2(q.t + (w.read.first || 0) + .005) : 0; };
