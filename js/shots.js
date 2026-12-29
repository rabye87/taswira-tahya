// 📷 9.7 the pictures of a film are got here, one after the other, while the film is already on the timeline: the free generators of Hugging Face first (they keep the face of the person from
// picture to picture), then the painter of the server, then a real photograph that was looked at and does show its scene. A picture that shows something else is never taken.
// 9.8 when the server has a free GPU and room for the whole film (E.fast), it paints first: some seconds each, looked at by the server, the same face; the others only do what it couldn't.
// E (P.epic, it lives in the project, so a film goes on after the app was closed): { l: [{ k, sc, kind, clip, t, en, plain, q, real, far, sure, who, age, face, m, by, no }], base, seed, ratio, hero, plan, set, at, seen, end }
import * as S from "./server.js";
import { PROVIDERS, runOne, errText, isQuota, isNetwork } from "./remote.js";
import * as learn from "./learn.js";
import * as keys from "./keys.js";
import { LOOK } from "./cast.js";
const SIZE = { "9:16": [576, 1024], "16:9": [1024, 576], "1:1": [832, 832], "4:5": [704, 880] }, pause = ms => new Promise(r => setTimeout(r, ms));
// what is never sent to a generator from here; everything else about the words is judged by the server's readers (server/draw.py)
const BAD = /(?<![\p{L}])(?:nud\w*|naked|nsfw|sexy?|sexual\w*|porn\w*|erotic\w*|lingerie|bikini|topless|gore|gory|behead\w*|torture\w*|suicide|corpse|عاري\S*|عريان\S*|عري|سكس\S*|جنسي?|بورنو)(?![\p{L}])/iu;
// a name in the middle of a sentence may be a real person's: such a line is only drawn after the server's readers said yes
const NAMED = t => /[a-zà-ÿ,] (?!I\b|AI\b|TV\b|UI\b)[A-ZÀ-Þ][a-zà-ÿ]{2,}/.test(t) || /[\u0600-\u06ff]/.test(t);
export const safe = x => !BAD.test(`${x.t} ${x.en}`) && (x.sure || x.read || !NAMED(x.t));
export const FACE = (f, n) => { const kid = f ? "girl" : "boy", one = f ? "woman" : "man", hair = f ? "long dark wavy" : "short dark curly", a = n <= 11 ? `a happy ${n} year old ${kid} with ${hair} hair and brown eyes, child face` : n <= 18 ? `a ${n} year old teenage ${kid} with ${hair} hair and brown eyes, smooth skin` : n <= 35 ? `a ${n} year old ${one} with ${hair} hair and brown eyes` : n <= 52 ? `a ${n} year old ${one} with ${hair} hair with some grey, brown eyes, ${f ? "" : "short beard, "}first wrinkles` : `a ${n} year old ${one} with ${f ? "long" : "short"} ${n <= 68 ? "grey" : "white"} ${f ? "wavy" : "curly"} hair, brown eyes, ${f ? "" : (n <= 68 ? "grey" : "white") + " beard, "}${n <= 68 ? "" : "deep "}wrinkles`; return `close-up portrait of ${a}, dark blue sweater, looking at the camera, plain dark background, soft window light, 35mm film photograph, natural skin texture, shallow depth of field`; };
const token = () => keys.get("hf_token") || undefined;
const toBlob = async u => { if (u instanceof Blob) return u; const r = await fetch(u?.url || u, { signal: AbortSignal.timeout(60000) }); if (!r.ok) throw new Error("HTTP " + r.status); return r.blob(); };
// an answer that is one flat colour is a refusal, not a picture
export async function empty(b) { const m = await createImageBitmap(b), k = document.createElement("canvas"); k.width = k.height = 24; const g = k.getContext("2d", { willReadFrequently: true }); g.drawImage(m, 0, 0, 24, 24); const d = g.getImageData(0, 0, 24, 24).data; let s = 0, q = 0; for (let i = 0; i < d.length; i += 4) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; s += v; q += v * v; } const n = d.length / 4; return m.width < 200 || Math.sqrt(Math.max(0, q / n - (s / n) ** 2)) < 4; }

// c: what the editor lends { put(x, blob, by), blobOf(id), keep(blob) -> id, save(), on(text), S? , run? }
export async function fill(c, E, signal) {
  const left = () => E.l.filter(x => !x.m && !x.no), gone = () => signal?.aborted, run = c.run || runOne, srv = c.S || S, [W, H] = SIZE[E.ratio] || SIZE["9:16"]; delete E.out; delete E.bad; if (!left().length) return finish(c, E);
  // 1. all the moments are read at once: what each picture shows, in the words of a painter (a new server; an older one leaves the words of the app)
  if (!E.plan && !E.noplan && navigator.onLine) try {
    c.on("نقراو المشاهد"); if (!(await srv.ensureId())) throw new Error("no server"); const first = E.l.findIndex(x => x.face), r = await srv.filmStart(E.l.map((x, i) => x.face ? { face: [E.hero?.sex || "m", x.face], ...(i !== first && first >= 0 && { like: first }) } : { t: x.far ? "" : x.t, who: x.who || "", en: x.far || x.en }), E.ratio, E.hero ? E.hero.sex === "f" ? "a woman with long dark wavy hair and brown eyes, blue clothes" : "a man with short dark curly hair and brown eyes, blue clothes" : "", signal);
    E.plan = r.plan; E.photos = r.photos; E.fast = r.fast ? 1 : 0; for (const w of r.l) { const x = E.l[w.i]; if (!x) continue; if (w.no) { x.no = "refused"; continue; } if (!x.face && !x.far) Object.assign(x, { en: LOOK[0] + w.en.replace(/^(?:a |an )?(?:35mm )?(?:film )?photo(?:graph)? of /i, "") + LOOK[1], plain: w.plain, q: x.q || w.q, read: 1 }); } c.save();
  } catch (e) { if (gone()) return; console.warn("film words:", e.message); if (e.no) { for (const x of left()) if (!safe(x)) x.no = "refused"; } if (e.status === 404 || e.status === 405 || e.no) E.noplan = 1; }
  if (gone()) return;
  const photos = real(c, E, srv, left().filter(x => x.real), gone);       // 2. hands and old objects: a real photograph shows them better, looked for meanwhile
  const quick = () => server(c, E, srv, () => left().filter(x => !x.off && (!x.real || x.late)), gone, signal, true).catch(e => console.warn("quick pictures:", e.message)), open = () => left().filter(x => !x.off), ask = async () => { if (E.fast && E.plan) await quick(); if (!gone() && open().length) await free(c, E, run, W, H, signal, open, gone).catch(e => console.warn("free pictures:", errText(e))); }; await ask(); await photos; if (gone()) return; for (const x of left()) if (x.real) x.late = 1; if (left().some(x => x.late)) await ask(); if (gone()) return;
  if (open().length) await server(c, E, srv, open, gone, signal).catch(e => console.warn("server pictures:", e.message)); if (gone()) return;
  await real(c, E, srv, left(), gone); if (gone()) return; return finish(c, E);
}
function finish(c, E) { E.end = Date.now(); c.save(); return { got: E.l.filter(x => x.m).length, of: E.l.length }; }

// the free generators: first one portrait of the person (never of somebody real: it is invented here), then every picture with that same face
async function free(c, E, run, W, H, signal, left, gone) {
  const list = PROVIDERS.photo, tk = token(), usable = p => !c.nofree && !learn.resting(p.space, !!tk) && !E.out?.includes(p.space); if (!navigator.onLine || !list.some(usable)) return;
  const make = async (words, seed, img, face, same = "") => { let last; for (const p of list) { if (!usable(p) || img && !p.face && (face || list.some(q => q.face && usable(q)))) continue; if (gone()) throw new Error("stopped"); try { const b = await toBlob(await run({ ...p, set: { ...p.set, prompt: (img && p.face ? same : "") + words, seed, width: W, height: H } }, img && p.face ? { img } : {}, { token: tk, signal, onStage: () => {} })); if (await empty(b)) throw new Error("empty picture"); learn.recordModel(p.space, { score: 1, token: !!tk }); return { b, by: p.space }; } catch (e) { const m = errText(e); if (gone()) throw e; console.warn(p.space, m.slice(0, 160)); if (isQuota(m)) { learn.recordModel(p.space, { failed: true, quota: true, msg: m, token: !!tk }); last = "quota"; } else { last = m; (E.bad ??= {})[p.space] = (E.bad[p.space] || 0) + 1; if (E.bad[p.space] > 1 || isNetwork(m)) (E.out ??= []).push(p.space); } } } throw new Error(typeof last === "string" ? last : "none"); };
  const people = left().filter(x => x.face || x.who), faces = left().filter(x => x.face); let base = E.base && await c.blobOf(E.base).catch(() => null);
  if (!base && people.length && list.some(p => p.face && usable(p))) { c.on("نخترعو شخصية الفيلم"); const x = faces.find(q => q.face > 18 && q.face <= 35), r = await make(FACE(E.hero?.sex === "f", x?.face || 25), E.seed); base = r.b; E.base = await c.keep(r.b); if (x) await c.put(x, r.b, "gen"); c.save(); }
  const todo = left().filter(x => (!x.real || x.late) && safe(x)).sort((a, b) => !!b.face - !!a.face || !!b.who - !!a.who); let k = 0, stop = null; await Promise.all([0, 1].map(async () => { while (k < todo.length && !stop && !gone()) { const x = todo[k++]; if (x.m) continue; if (!list.some(usable)) return; try { const img = base && (x.face || x.who && x.age > 5) ? base : null, words = x.face ? FACE(E.hero?.sex === "f", x.face) : x.en, r = await make(words, E.seed + x.k * 7 + (x.again || 0) * 1009, img, x.face, x.face ? "The same person as in the picture, the same pose, the same frame and light, now: " : "The same person as in the picture: "); if (gone()) return; await c.put(x, r.b, "gen"); } catch (e) { if (gone()) return; x.tries = (x.tries || 0) + 1; if (x.tries < 2 && !isQuota(errText(e))) todo.push(x); else if (!list.some(usable)) stop = e; } } }));
}
// the painter of the server: it goes on alone when the app is closed; what it has done is fetched when the film is opened again
async function server(c, E, srv, left, gone, signal, only = false) {
  if (only && !E.set && !left().length || !navigator.onLine || !(await srv.ensureId())) return;
  // the ages of a face come from one hand: when the free generators gave only some of them, all are painted here
  const f = E.l.filter(x => x.face), lack = f.filter(x => !x.m).length; if (E.plan && lack && lack < f.length && !E.set) for (const x of f) { x.m = ""; x.by = ""; }
  if (E.plan) {
    if (!E.set) { const r = await srv.filmPaint(E.plan, left().map(x => E.l.indexOf(x))); E.set = r.set; E.at = r.at; c.save(); } const of = Object.fromEntries(Object.entries(E.at).map(([a, b]) => [b, E.l[+a]])); let off = 0; const seen = new Set();
    while (!gone()) { let s; try { s = await srv.filmLook(E.set); off = 0; } catch (e) { if (e.status === 404) { delete E.set; delete E.plan; E.noplan = 1; break; } if (++off > 40) return; await pause(6000); continue; } c.on(s.ahead ? `الرسّام عندو ${s.ahead} قبلنا` : s.stage || "الرسّام يرسم", s.p);
      for (const q of s.l) { const x = of[q.n]; if (!x || seen.has(q.id)) continue; if (q.state === "done") { seen.add(q.id); if (x.m) continue; const b = await srv.filmPic(q.id).catch(() => null); if (b && !gone()) await c.put(x, b, "srv"); } else if (q.state === "error") { seen.add(q.id); if (E.fast && !x.m) x.off = 1; } }
      if (!s.l.some(q => q.state === "wait" || q.state === "work")) { delete E.set; return; } await pause(c.pace || 5000); }
    if (gone() || E.plan || only) return;
  }
  let lost = 0; for (const x of left()) { if (gone()) return; if (BAD.test(x.t + " " + x.en)) { x.no = "refused"; continue; } if (x.real && !x.far || x.face && f.filter(q => q.m).length > 2) continue; try { c.on("الرسّام يرسم"); const r = await srv.draw(x.face ? FACE(E.hero?.sex === "f", x.face) : x.far || x.en || x.t, E.ratio, q => c.on(q.stage || "الرسّام يرسم", q.p), signal); await c.put(x, r, "srv"); } catch (e) { if (gone()) return; if (e.no) x.no = "refused"; if (/^(?:404|429|503)$/.test(e.status) || !e.status && !e.no && ++lost > 1) return; } }
}
// a photograph of the free libraries: only from a server that looks at what it found (9.7), only when it shows the scene
async function real(c, E, srv, l, gone) {
  if (!l.length || !navigator.onLine || srv.late("9.7") || !(await srv.ensureId().catch(() => false))) return;
  let lost = 0; for (const x of l) { if (gone()) return; if (x.m || x.no || x.face || !x.q || x.looked) continue; try { const r = await srv.find("photo", x.q, E.seen ??= [], x.plain || x.en.replace(LOOK[0], "").replace(LOOK[1], "")); if (gone()) return; if (r?.about?.id) E.seen.push(r.about.id); if (r) await c.put(x, r.blob, "photo", r.about); } catch (e) { x.looked = 1; if (e.status === 429 || !e.status && ++lost > 1) return; } }
}
