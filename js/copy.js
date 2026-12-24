// 🔬 5.8 a video is taken apart and made again. The phone's own eye does it (js/eye.js: shapes, writing, movement, cuts, the camera), so every video
// gives a film of its own, at once and with no server. The server's Gemini, when it answers, then reads the pictures once: the words, the names of the
// shots, what each filmed shot shows, and the shots that came out weakest. The other video's pictures and sound are only looked at: nothing of them
// goes into the new film.
import { build, dress, watch } from "./eye.js";
import { fit, like, paint, tidy } from "./fit.js";
import { fill, level } from "./say.js";
import { cast, keysOf, placeAt, putWords, wordsOf } from "./film.js";
import { FILMS } from "./films.js";
import * as S from "./server.js";
export { like };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), r2 = v => Math.round(v * 100) / 100, deep = x => JSON.parse(JSON.stringify(x)), rest = () => new Promise(r => setTimeout(r)), gone = s => { if (s?.aborted) throw new DOMException("", "AbortError"); };
const rgb = c => [1, 3, 5].map(i => parseInt((c || "#000000").slice(i, i + 2), 16)), far = (a, b) => { const p = rgb(a), q = rgb(b); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
// the advert that the ready film was made from, known by its length, its cuts and its colours: what was made by hand is better than what is made in a hurry
const known = D => Math.abs(D.long - 27.1) < .5 && [7.08, 17.08].every(c => D.cuts.some(x => Math.abs(x - c) < .3)) && far(D.pal.bg, "#121418") < 40 && D.pal.acc && far(D.pal.acc, "#55b9b2") < 70;

// file -> { D: what was measured, F: the film, like: 0 to 1 }. D.reel stays open for deepen(): whoever asks closes it
export async function see(file, { on = () => {}, signal, name = "", what = "" } = {}) {
  const D = await watch(file, p => on("نتفرّج فيه لقطة بلقطة", p * .9), signal); try {
    gone(signal); on("نفهمو الأشكال والكتابة", .91); await rest(); let F;
    if (known(D)) { F = { ...deep(FILMS.app), ready: true }; for (const s of F.shots) s.layers = cast(s.layers); }
    else { F = build(D); if (!F.shots.some(s => s.real || s.layers.length)) throw new Error("ما لقيت فيه لا شكل ولا كتابة، لون واحد برك"); await dress(D, F).catch(() => {}); gone(signal); await document.fonts?.load?.("800 40px Cairo", "تصويرة").catch(() => {}); fill(F, { name, what }); on("نقارنو بالأصل", .95); await fit(D, F, p => on("نقارنو بالأصل", .95 + p * .04)); gone(signal); tidy(F); F.shots.forEach((s, i) => { s.n = `${s.real ? "لقطة" : "مشهد"} ${i + 1}`; }); const now = new Date(); F.n = `فيديوك ${Math.round(D.d)}ث · ${now.getHours()}:${String(now.getMinutes()).padStart(2, "0")}`; }
    return { D, F, like: like(D, F) };
  } catch (e) { D.reel?.close?.(); throw e; }
}
const LOOK = { warm: "دافية", cinema: "سينما", cool: "باردة", vivid: "حيّة برشا", bw: "أبيض وأكحل" }, s1 = v => String(Math.round(v * 10) / 10);
// what was found in it, in a few plain lines (the reverse engineering that the person reads)
export const many = (n, a, b) => n === 1 ? `${a} ${/ة$/.test(a) ? "وحدة" : "واحد"}` : n === 2 ? `زوز ${b}` : `${n} ${n > 10 ? a : b}`, secs = s => { const n = Math.round(s); return n < 2 ? "ثانية" : n === 2 ? "ثانيتين" : `${n} ${n < 11 ? "ثواني" : "ثانية"}`; };
export function found({ D, F }) {
  const real = F.shots.filter(s => s.real), drawn = F.shots.filter(s => !s.real), T = F.texts || [], out = [], n = F.shots.length, mean = D.d / Math.max(1, D.cuts.length + 1);
  out.push([real.length === n ? "فيديو مصوّر بالكاميرا" : real.length ? "نصّو مصوّر ونصّو مرسوم بالحركة" : "فيديو مرسوم بالحركة", `${many(n, "مشهد", "مشاهد")} في ${secs(D.d)}`]);
  if (D.cuts.length) out.push([real.length > 1 ? `يقصّ كل ${s1(mean)} ثانية` : many(D.cuts.length, "قصّة", "قصّات"), (real.length > 1 ? "القصّات: " : "عند الثانية ") + D.cuts.slice(0, 7).map(c => s1(c)).join("، ") + (D.cuts.length > 7 ? "..." : "")]);
  if (T.length) { const m = T.reduce((s, t) => s + t.d, 0) / T.length, low = T.filter(t => t.y > .6).length > T.length / 2; out.push([`${many(T.length, "كتابة", "كتابات")} فوق الصورة`, `كل وحدة تقعد ${s1(m)} ثانية، ${low ? "لوطى" : "في الوسط ولفوق"}`]); }
  const words = drawn.reduce((s, q) => s + q.layers.filter(l => l.k === "text").length, 0), things = drawn.reduce((s, q) => s + q.layers.filter(l => l.k !== "text").length, 0); if (drawn.length) out.push([[things && many(things, "شكل", "أشكال"), words && many(words, "كتابة", "كتابات")].filter(Boolean).join(" و ") || "لون واحد", "عاودت صنعتهم بالكود، كل واحد في بلاصتو ووقتو"]);
  const z = real.filter(s => s.zoom !== "none"); if (z.length) out.push([`الكاميرا تتحرّك في ${many(z.length, "لقطة", "لقطات")}`, z.some(s => s.zoom === "in") ? "تقرّب بالشويّة" : "تبعد بالشويّة"]);
  const f = real.filter(s => s.trans !== "none"); if (f.length) out.push([`${f.some(s => s.trans === "white") ? "ضوّ أبيض" : "أسود"} بين اللقطات`, "عند " + f.map(s => s1(s.t)).join("، ") + " ثانية"]);
  const L = [...new Set(real.map(s => LOOK[s.look]).filter(Boolean))]; if (L.length) out.push([`ألوان ${L.join(" و ")}`, "نفسها في فيديوك"]); if (D.hits?.length > 3) out.push([`${many(D.hits.length, "ضربة", "ضربات")} في الصوت`, "الإيقاع اللي يمشي عليه"]); return out;
}

// ---------------------------------------------------------------- Gemini reads it once, quietly, after the film is there
// many small pictures on one, each with its second (or its number) written on it
export function sheet(list, cols, w, h, name = q => q.t.toFixed(2)) { const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = cols * w; c.height = Math.ceil(list.length / cols) * h; g.fillStyle = "#333"; g.fillRect(0, 0, c.width, c.height); list.forEach((q, i) => { const x = i % cols * w, y = Math.floor(i / cols) * h, k = Math.min((w - 4) / q.c.width, (h - 4) / q.c.height), W = q.c.width * k, H = q.c.height * k, f = Math.max(11, Math.round(Math.min(w, h * .8) * .11)); g.drawImage(q.c, x + (w - W) / 2, y + (h - H) / 2, W, H); const s = name(q, i); g.font = `700 ${f}px sans-serif`; g.direction = "ltr"; g.textAlign = "left"; g.textBaseline = "top"; g.fillStyle = "#000"; g.fillRect(x + 2, y + 2, g.measureText(s).width + 8, f * 1.3); g.fillStyle = "#ff0"; g.fillText(s, x + 6, y + 2 + f * .16); }); return new Promise(r => c.toBlob(r, "image/jpeg", .78)); }
const spread = (l, n) => l.length <= n ? l : [...Array(n)].map((_, i) => l[Math.round(i * (l.length - 1) / (n - 1))]);
// every writing of the film with its place in the original: n is its number for everyone
export function lines(F) {
  const W = wordsOf(F.shots), S = F.ratio === "16:9" ? [9 / 16, 1] : F.ratio === "1:1" ? [1, 1] : F.ratio === "4:5" ? [1, .8] : [1, 9 / 16], out = W.map((w, n) => { const s = F.shots[w.i], l = s.layers[w.j], u = l.t + Math.min(1, (Math.min(l.to ?? s.d, s.d) - l.t) * .6), p = placeAt(l, u); return { n, k: w.n, shot: w.i + 1, t: r2(s.t + u), v: w.v, at: { x: p.x, y: p.y, w: (l.w || .4) * S[0] * p.s, h: (l.h || .1) * S[1] * p.s } }; });
  (F.texts || []).forEach((x, j) => out.push({ n: W.length + j, k: "caption", shot: F.shots.findIndex(s => x.at >= s.t && x.at < s.t + s.d) + 1, t: x.at, v: x.text, at: { x: x.x, y: x.y, w: x.w * S[0], h: x.h * x.lines * S[1] } })); return { W, all: out };
}
async function crops(D, l) {                        // the writings of the original, cut out and numbered: read rightly, not guessed
  const q = [...l].sort((a, b) => a.t - b.t), out = []; let i = 0; for await (const src of D.reel.at(q.map(x => x.t), 480)) { const x = q[i++]; if (!src) continue; const w = clamp(x.at.w * 1.25 + .04, .12, 1) * src.width, h = clamp(x.at.h * 1.7 + .01, .04, .6) * src.height, c = document.createElement("canvas"); c.width = Math.round(w); c.height = Math.round(h); c.getContext("2d").drawImage(src, clamp(x.at.x * src.width - w / 2, 0, Math.max(0, src.width - w)), clamp(x.at.y * src.height - h / 2, 0, Math.max(0, src.height - h)), w, h, 0, 0, c.width, c.height); out.push({ n: x.n, c }); } return out.sort((a, b) => a.n - b.n);
}
async function call(step, job, pics, signal) { for (let i = 0; ; i++) try { return await S.remake(step, job, pics, null, { signal }); } catch (e) { if (i || signal?.aborted || e.status) throw e; await new Promise(r => setTimeout(r, 2500)); } }
// { D, F } -> { F: the better film, st: what was read, changed: numbers of the shots drawn again }
export async function deepen({ D, F }, about, { on = () => {}, signal } = {}) {
  const N = deep(F), { W, all } = lines(N), items = all.filter(x => x.k !== "item"), wide = D.ratio === "16:9", pics = [await sheet(spread(D.pics, 48), wide ? 6 : 8, wide ? 260 : 150, wide ? 146 : D.ratio === "9:16" ? 266 : 190)]; on("Gemini يقرا الكتابة ويفهم المشاهد");
  if (items.length) { const c = await crops(D, items.slice(0, 60)); gone(signal); if (c.length) pics.push(await sheet(c, 4, 300, 96, q => "#" + q.n)); }
  const st = await call("read", { about, facts: { secs: D.d, ratio: D.ratio, cuts: D.cuts, hits: D.hits.slice(0, 24), palette: D.pal }, shots: N.shots.map((s, i) => ({ n: i + 1, t: s.t, to: r2(s.t + s.d), k: s.real ? "filmed" : "drawn" })), texts: all.slice(0, 120).map(({ n, k, shot, t, v }) => ({ n, k, shot, t, v })) }, pics, signal); gone(signal);
  for (const x of st.texts || []) { if (!x.v) continue; if (x.n < W.length) putWords(N.shots, W[x.n], x.v); else if (N.texts?.[x.n - W.length]) N.texts[x.n - W.length].text = x.v; } for (const x of st.shots || []) { const s = N.shots[x.n - 1]; if (!s) continue; if (x.name) s.n = x.name; if (x.q && s.real) s.q = x.q; if (x.see) s.see = x.see; } if (st.title) N.n = st.title; level(N); tidy(N);
  // the drawn shots that are least like theirs are looked at again, nearer; what comes is kept only when it is closer
  const low = N.ready ? [] : N.shots.map((s, i) => [s.real ? 1 : like(D, N, s), i]).filter(x => x[0] < .74 && N.shots[x[1]].d > .7).sort((a, b) => a[0] - b[0]).slice(0, 3), changed = []; let k = 0;
  for (const [was, i] of low) {
    const s = N.shots[i], near = [], ts = spread([...Array(10)].map((_, j) => r2(s.t + (j + .5) * s.d / 10)), s.d < 2 ? 6 : 8); on(`نعاودو المشهد ${i + 1} من أقرب`, ++k / (low.length + 1)); let j = 0; try {
      for await (const src of D.reel.at(ts, 300)) { const t = ts[j++]; if (!src) continue; const c = document.createElement("canvas"); c.width = src.width; c.height = src.height; c.getContext("2d").drawImage(src, 0, 0); near.push({ t, c }); } gone(signal); const w = wide ? 420 : 300, h = Math.round(w * D.H / D.W), r = await call("again", { about, facts: { ratio: D.ratio, palette: { ...D.pal } }, n: i + 1, shot: { t: s.t, to: r2(s.t + s.d), name: s.n, see: s.see || "" }, layers: s.layers }, [await sheet(near, 4, w, h), await sheet(near.map(q => ({ t: q.t, c: paint(N, q.t, w, h) })), 4, Math.round(w * .7), Math.round(h * .7))], signal), L = cast(r.layers); if (!L.length) continue;
      const old = { layers: s.layers, cam: s.cam }; s.layers = L; const cam = keysOf(r.cam); if (cam.length) s.cam = cam; else delete s.cam; tidy({ ...N, shots: [s] }); if (like(D, N, s) > was + .015) changed.push(i); else { delete s.cam; Object.assign(s, old); if (!old.cam) delete s.cam; }
    } catch (e) { if (signal?.aborted) throw e; if (e.status) break; }
  }
  return { F: N, st, changed, like: like(D, N) };
}
