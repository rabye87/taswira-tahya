// 🎬 9.7 «the director»: a big written prompt with its scenes and their seconds becomes the film it describes. It is read (js/scenario.js), put in shots, and every layer is laid at once: the
// pictures and their camera, the colours of each age, the motion graphics (js/epicart.js), the orchestra that follows the story (js/score.js), the recorded sounds, the last words. The film can be
// watched right away; its pictures come one after the other (js/shots.js) and take their place by themselves, also when the project is opened again later. At the end the order is compared with the film.
import { is, read, told } from "./scenario.js";
import { who, words, keyword, wishes } from "./cast.js";
import * as Score from "./score.js";
import * as Shots from "./shots.js";
import { need as letters } from "./letters.js";
const r3 = v => Math.round(v * 1000) / 1000, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), wait = ms => new Promise(r => setTimeout(r, ms));
export { is };
// the light of each feeling
const TONE = { birth: { b: 1.05, c: .97, s: .92, w: .12, f: .1, v: .28, n: .1 }, calm: { s: .96, w: .08, v: .25, n: .08 }, play: { b: 1.02, s: 1.1, w: .16, v: .2, n: .06 }, rise: { c: 1.06, s: 1.02, v: .3, n: .08 }, epic: { c: 1.1, s: 1.04, w: -.05, v: .36, n: .1 }, love: { s: 1.05, w: .16, v: .28, n: .08 }, time: { c: 1.06, s: .84, v: .4, n: .14 }, dark: { b: .95, c: 1.08, s: .82, w: -.14, v: .45, n: .14 }, old: { s: .82, w: .14, f: .08, v: .42, n: .14 } };
const PAGE = { birth: ["#2b1c14", "#7a4a2a"], play: ["#1d2a16", "#4f7a35"], rise: ["#0f1626", "#2b4468"], epic: ["#0c1020", "#2a3566"], love: ["#2a1220", "#7d3148"], time: ["#0c0d13", "#2c2f3d"], dark: ["#07090f", "#1a2233"], old: ["#1a120c", "#5a3d24"], calm: ["#0e1a20", "#2d5360"] };
// recorded sounds that go with a scene: [the file, another one, how loud, how long at most (0: the whole scene), when it begins]
const AIR = { cry: ["eval/180180", "eval/154834", .2, 2.6, 1], laugh: ["dev/351424", "dev/351174", .3, 2.1, 4.1], birds: ["dev/346302", "dev/361428", .2, 0, 0], city: ["redeclipse-ambience/city_15.ogg", "dev/138277", .26, 0, 0], wind: ["dev/27738", "dev/407021", .16, 0, 0], page: ["soundkit/sfx/book-page-flip.wav", "jinglescript-sfx/page-turn.wav", .4, 1.6, .5], rain: ["dev/270918", "dev/137022", .3, 0, 0], sea: ["dev/77468", "eval/123816", .3, 0, 0], fire: ["dev/371781", "dev/186924", .3, 0, 0], crowd: ["soundkit/sfx/crowd-clapping.wav", "dev/333386", .35, 5, .2] };
const AGE = { en: n => `AGE ${n}`, fr: n => `${n} ANS`, ar: n => n === 1 ? "عام" : n === 2 ? "عامين" : n <= 10 ? `${n} سنين` : `${n} سنة` }, YEARS = { en: "AGE", fr: "ÂGE", ar: "العمر" };
// the name of a part as it may be shown: a story's chapters are, the words of a technician («hook», «product shot», «CTA») are not
const TECH = /\b(?:hook|intro|outro|cta|call to action|reveal|shot|b-?roll|transition|close-?up|montage|teaser|end ?card|logo|final message|scene|sc[eè]ne|plan)\b|المشهد|هوك|لقطة|مشهد/i;
const nameOf = s => s.name.replace(/\s*(?:[&+]|and|et|و)\s*(?:the\s+)?(?:final|last|closing|dernier)\s+(?:message|words?|text)\b.*$/i, "").replace(/[:：.\-–—\s]+$/, "").trim();
const len = t => t.split(/\s+/).filter(Boolean).length;

// what the film is made of, with nothing of the page in it: { cuts, shots, over, air, hits, score }
export function plan(p) {
  const shots = [], over = [], air = [], hits = [], S = p.scenes, black = S.at(-1).shots.find(x => x.kind === "black"), dark = black ? black.a : p.secs, put = (mg, at, d, more = {}) => { at = r3(Math.max(0, at)); d = r3(Math.min(d, dark - at)); if (d > .35) over.push({ mg, at, d, x: .5, y: .5, s: 1, full: 1, ...more }); }, chapters = p.life || /chapter|title card|titres? de|عناوين|فصول/i.test(p.whole.mg.join(" ")), sub = n => (AGE[p.lang] || AGE.en)(n);
  S.forEach((s, i) => { const v = s.shots.filter(x => x.kind !== "black"); v.forEach((x, j) => { const a = j ? Score.snap(s, x.a) : s.a; if (shots.length && j) shots.at(-1).d = r3(a - shots.at(-1).a); const w = words(p, s, x); shots.push({ sc: i, a, d: r3(s.b - a), kind: x.kind, t: x.t, cam: x.cam || "", past: x.past, age: s.age, mood: s.mood, first: !j, turn: j ? /birth|love|old|calm|time/.test(s.mood) ? "mix" : "none" : s.turn, ...w }); }); });
  // 1. one line through the whole film: the heart, then the years of a life
  const has = k => S.some(s => s.gfx.includes(k)); if (p.life && (has("line") || has("pulse"))) put("life", 0, dark, { beat: Score.grid(S[0]).beat * (S[0].mood === "birth" ? 1 : 2), turn: has("pulse") && S.length > 1 ? S[1].a : 0, items: S.map(s => ({ t: r3(s.a), n: s.age ?? "" })) });
  S.forEach((s, i) => {
    const v = shots.filter(x => x.sc === i), end = Math.min(s.b, dark), d = end - s.a, g = s.gfx, ages = v.some(x => x.kind === "ages"), n0 = nameOf(s), name = chapters && n0 && !TECH.test(n0) ? n0 : "", say = i === S.length - 1 && black ? [] : s.say, cd = name ? clamp(d * .4, 1.5, 2.5) : 0, more = v[1]?.a ?? s.a + cd; let free = s.a + (cd ? cd + .1 : .25);
    if (g.includes("dust")) put("dust", s.a, d); if (g.includes("rays")) { put("rays", s.a, Math.min(d, 2.8)); if (d > 6) put("rays", s.a + d * .6, 2.6); }
    // 2. the pictures of what was lived; the face that grows older
    // 9.8.1 the count begins when the chapter's name has gone (they stand in the same place), with the age of the face that is seen then
    if (ages) { const x = v.find(q => q.kind === "ages"), l = agesOf(p, s, i), k = l.length, t0 = x.a - s.a, w0 = cd ? cd + .14 : 0, cuts = l.map((_, j) => j ? r3(Score.snap(s, x.a + (x.d * .94) * j / k) - x.a) : 0); x.ages = l; x.cuts = cuts; over.push({ mg: "ages", at: x.a, d: x.d, x: .5, y: .5, s: 1, full: 1, ages: 1, cuts, pics: [] }); put("memories", x.a + x.d * .3, x.d * .52, { past: i, many: 8, dim: 0, edge: 1, pics: [] }); const old = l.map((v, j) => ({ t: r3(cuts[j] - w0), v })), now = old.filter(q => q.t <= .2).at(-1) || old[0]; put("years", s.a + w0 + t0, x.d - w0, { steps: [{ t: 0, v: now.v }, ...old.filter(q => q.t > .2)].filter((q, j, a) => !j || q.t > a[j - 1].t), word: YEARS[p.lang] || YEARS.en }); free = s.b; }
    else if (g.includes("years") && s.age != null) { const from = S.slice(0, i).reverse().find(q => q.age != null)?.age ?? 0; if (from !== s.age) { const at = Math.max(free, v.length > 1 ? more : 0), n = Math.min(end - at, g.includes("words") ? 2.4 : 3.6); put("years", at, n, { steps: [{ t: 0, v: from }, { t: r3(n * .72), v: s.age }], word: YEARS[p.lang] || YEARS.en, depth: g.includes("photos") ? 0 : 1 }); free = at + n + .1; } }
    if (g.includes("photos") && i) put("memories", s.a + d * .5, d * .46, { past: i, many: 6, dim: 0, pics: [] }); if (g.includes("pages")) put("pages", s.a + d * .1, Math.min(d * .5, 5), p.lang === "ar" ? { months: ["جانفي", "فيفري", "مارس", "أفريل", "ماي", "جوان", "جويلية", "أوت", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"] } : p.lang === "fr" ? { months: ["JAN", "FÉV", "MAR", "AVR", "MAI", "JUIN", "JUIL", "AOÛT", "SEP", "OCT", "NOV", "DÉC"] } : {});
    if (name) put("chapter", s.a + .1, cd, { text: name, ...(!i && has("pulse") && { at2: .7 }), ...(s.age && !ages && !over.some(o => o.mg === "years" && o.at >= s.a && o.at < s.b) && { sub: sub(s.age) }) });      // where the years are counted, the count says the age
    // 3. what is written: the wishes by hand, one word for a shot, the lines that the prompt gives
    let hand = null; if (g.includes("hand")) { hand = v.at(-1) && v.length > 1 ? v.at(-1) : null; put("dreams", hand ? hand.a + .1 : free, hand ? hand.d - .15 : end - free, { items: wishes(p).slice(0, (hand ? hand.d : end - free) < 3 ? 3 : 4) }); }
    if (say.length) { const l = say.map(x => x.t.split("\n").map(q => q.trim()).filter(Boolean).join("\n")), all = l.reduce((a, t) => a + 1 + len(t), 0); let t = Math.min(free, end - 1.6); const room = end - t - .1; for (const q of l) { const n = room * (1 + len(q)) / all; put(len(q) < 3 ? "keyword" : "chapter", t, Math.min(n - .08, 2.6 + len(q) * .5), { text: q }); t += n; } }
    else if (g.includes("words") || !p.life && !g.length && p.whole.mg.some(t => /typograph|kinetic|كتابة|typo/i.test(t))) { let was = ""; for (const [j, x] of v.entries()) { const w = keyword(p, x), at = Math.max(x.a + .12, free); if (!w || w === was || x === hand || x.kind === "ages" || x.a + x.d - at < 1) continue; was = w; put("keyword", at, x.a + x.d - at - .06, { text: w, side: j % 2 ? 1 : -1 }); } }
    // 4. the sounds
    if (i) hits.push({ k: s.turn === "blur" || s.turn === "fade" ? "rise" : "whoosh", at: r3(Math.max(0, s.a - (s.turn === "blur" || s.turn === "fade" ? .9 : .22))), vol: .34 }); if (i && /rise|epic|time/.test(s.mood)) hits.push({ k: "boom", at: s.a, vol: .3 }); v.slice(1).forEach(x => { if (x.d > .8) hits.push({ k: "whoosh", at: r3(x.a - .16), vol: .13 }); });
    for (const k of s.sfx) { const a = AIR[k]; if (!a) continue; const at = r3(s.a + Math.min(a[4], Math.max(0, d - 1.5))); air.push({ k, at, d: r3(Math.min(end + .6, p.secs) - at), most: a[3], vol: a[2] }); if (k === "page") for (const q of [1.4, 2.5, 3.8]) if (q < d - 1) air.push({ k, at: r3(s.a + q), d: 1.2, most: 1.2, vol: .3 }); }
  });
  // 5. the last words, alone on black, each long enough to be read
  if (black) { const l = p.ends.length ? p.ends : [""], w = l.map(t => 1.6 + len(t) * .55), all = w.reduce((a, b) => a + b, 0), room = p.secs - dark; let t = dark; l.forEach((text, i) => { const d = r3(i === l.length - 1 ? p.secs - t : room * w[i] / all); over.push({ mg: "closing", at: r3(t), d, x: .5, y: .5, s: 1, full: 1, text, ...(i ? {} : { fade: Math.min(.8, room * .2) }), ...(i === l.length - 1 && { last: 1 }) }); t += d; }); hits.push({ k: "boom", at: r3(dark + .1), vol: .22 }); shots.at(-1).d = r3(p.secs - shots.at(-1).a); }
  // what is drawn over what: the pictures under the light, the light under the words
  const Z = ["ages", "pages", "memories", "rays", "dust", "life", "years", "dreams", "keyword", "chapter", "closing"]; over.sort((a, b) => Z.indexOf(a.mg) - Z.indexOf(b.mg) || a.at - b.at);
  return { shots, over, air, hits, dark, score: { secs: p.secs, fin: dark < p.secs ? dark : 0, heart: has("pulse") || S.some(s => s.sfx.includes("heart")), clock: S.some(s => s.sfx.includes("clock")) } };
}
// the ages that one face goes through, up to the one of its scene and a little further when the story does
function agesOf(p, s, i) { const next = p.scenes.slice(i + 1).find(x => x.age != null)?.age, to = next && next > (s.age || 0) ? next : s.age || 78, l = [8, 16, 26, 42, 60, 78].filter(n => n < to - 5); return [...l, to].slice(-6); }

let on = null;                         // the film whose pictures are on their way
export const busy = () => on;
export const stop = () => { on?.ctl.abort(); on = null; };
const box = p => { const b = document.createElement("div"), h = document.createElement("b"), rows = {}; b.className = "brief"; h.textContent = p.title ? `فيلم: ${p.title.slice(0, 60)}` : "الفيلم"; b.append(h); return { b, row(k, t) { const q = document.createElement("p"), i = document.createElement("i"), s = document.createElement("span"); s.textContent = t; q.append(i, s); b.append(q); rows[k] = [q, s]; }, mark(k, cls, t) { const r = rows[k]; if (!r) return; r[0].className = cls; if (t) r[1].textContent = t; } }; };

// c: what the studio lends. own: the person's files, in the order they were given
export async function direct(c, text, { own = [] } = {}) {
  const p = read(text); if (!p) return null; const { ag, media, uid } = c, w = plan(p), t = told(p), ui = box(p); let quit = false; stop(); const halt = () => { if (quit) throw Object.assign(new Error("بطّلتها."), { quit: true }); };
  ui.row("s", `السيناريو: ${t.scenes} مشاهد، ${t.shots} لقطة، ${Math.round(p.secs)} ثانية`); ui.row("g", "الحركة والكتابة"); ui.row("m", "الموسيقى تتبع القصّة"); ui.row("a", "الأصوات"); ui.row("r", "المراجعة"); ui.row("p", "التصاور"); ag.put(ui.b); ag.wait(true, () => { quit = true; }); ui.mark("s", "ok"); ui.mark("g", "now"); ag.step("نركّبو المشاهد"); await Promise.race([Promise.all(["book", "hand"].map(k => letters(k).catch(() => {}))), wait(6000)]);
  const P = c.P(), E = P.epic = { v: 1, text: text.slice(0, 12000), title: p.title, secs: p.secs, ratio: p.ratio, hero: p.hero, life: p.life, seed: 1 + Math.floor(Math.random() * 9e5), seen: [], l: [], at: Date.now() }; P.ratio = p.ratio; P.name = (p.title || "فيلم").slice(0, 40); if (p.fps) P.out = { ...(P.out || {}), fps: p.fps };
  // the clips: exactly the seconds that were asked, on a page of the scene's light until its picture is there
  const files = []; for (const f of own) try { files.push(f.kind ? f : await c.addMedia(f, f.name || "من عندي")); } catch (e) { console.warn(e); } halt(); const pics = files.filter(m => m.kind !== "audio"), tune = files.find(m => m.kind === "audio"), wall = {}; P.clips = []; P.over = []; P.texts = []; P.audio = [];
  for (const [i, x] of w.shots.entries()) {
    halt(); wall[x.mood] ??= await c.wallClip("own", 6, pageOf(x.mood)); const q = JSON.parse(JSON.stringify(wall[x.mood])); Object.assign(q, { id: uid(), in: 0, out: x.d, trans: x.turn, flm: 1 }); P.clips.push(q); const age = x.age, e = { k: i, sc: x.sc, kind: x.kind, clip: q.id, t: x.t, en: x.en, q: x.q, plain: "", age, mood: x.mood, cam: x.cam, ...(x.real && { real: 1 }), ...(x.far && { far: x.far }), ...(x.sure && { sure: 1 }), ...(p.hero && age > 5 && { who: who(p.hero, age) }), ...(x.say && { say: x.say }) };
    if (x.kind === "ages") x.ages.forEach((n, j) => E.l.push({ ...e, k: i * 10 + j, face: n, j, sure: 1, who: "", real: 0, ...(j && { clip: "" }) })); else E.l.push({ ...e, k: i * 10 });
  }
  for (const o of w.over) P.over.push({ ...o, id: uid(), flm: 1 }); ui.mark("g", "ok", `الحركة والكتابة: ${w.over.length} طبقة`); if (pics.length) mine(c, E, pics); dress(c); c.seek(0); c.changed();
  // the music and the sounds
  ui.mark("m", "now"); ag.step("الأوركسترا تعزف"); try { const m = tune || await (async () => { const { blob } = await Score.score(p.scenes, w.score, v => ag.step(`الأوركسترا تعزف ${Math.round(v * 100)}%`)); return c.addMedia(blob, "🎻 موسيقى الفيلم"); })(); halt(); P.audio.push({ id: uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, p.secs), vol: .95, music: true, flm: 1, ...(tune && { fade: 1.5 }) }); ui.mark("m", "ok", tune ? `الموسيقى: ${tune.name}` : "الموسيقى: أوركسترا على قدّ كل مشهد"); } catch (e) { if (e.quit) throw e; console.warn(e); try { await c.putMusic("cinema"); ui.mark("m", "ok", "الموسيقى: سينما"); } catch { ui.mark("m", "no", "الموسيقى ما ركبتش"); } }
  ui.mark("a", "now"); ag.step("نركّبو الأصوات"); const n = await noises(c, w, () => quit); halt(); const vo = await speak(c, p, ui, () => quit); halt(); ui.mark("a", "ok", `الأصوات: ${n}${vo ? ` و${vo} جمل مقروية` : ""}`); c.changed();
  ui.mark("r", "now"); ag.step("نراجعو الطلب مع الفيلم"); const bad = compare(p, P, c.total(), { music: 1 }); ui.mark("r", bad.length ? "no" : "ok", bad.length ? bad.join(" · ") : `راجعت: ${Math.round(c.total())} ثانية بالضبط، ${t.scenes} مشاهد في وقتهم${p.ends.length ? "، والكلام في اللخر كيما كتبتو" : ""}`); ag.wait(false); c.save();
  go(c, ui); return { p, E, told: t, bad, secs: c.total() };
}
const WIDE = { "9:16": 9 / 16, "16:9": 16 / 9, "1:1": 1, "4:5": .8 };
const pageOf = m => { const [a, b] = PAGE[m] || PAGE.calm; return { c: a, c2: b, dots: false }; };
// the person's own pictures come first: each goes to a shot, in their order; a video fills its shot
function mine(c, E, l) { const s = E.l.filter(x => !x.face); s.forEach((x, i) => { const m = l.length >= s.length ? l[i] : i % Math.max(1, Math.round(s.length / l.length)) === 0 ? l[Math.floor(i / Math.max(1, Math.round(s.length / l.length)))] : null; if (m) { x.m = m.id; x.by = "own"; } }); }

// every clip shows its own picture; one that isn't there yet borrows a picture of the same scene, seen from nearer; else its page. The same state always gives the same film
export function dress(c) {
  const P = c.P(), E = P.epic; if (!E) return; const of = x => x.m && c.media.get(x.m) ? c.media.get(x.m) : null, scene = {}; for (const x of E.l) if (of(x)) (scene[x.sc] ??= []).push(x); let n = 0;
  // a tall picture in a wide film: its upper part is what matters, a head is never cut
  const cams = ["push", "slide", "pull", "orbit", "rise", "float"]; for (const [i, x] of E.l.entries()) {
    // a picture that the person put there by hand stays; an old one stays until the new one is there
    const q = P.clips.find(q => q.id === x.clip); if (!q || !q.flm || q.shows && (q.m !== q.shows.replace("~", "") || !of(x) && !q.shows.endsWith("~"))) continue;
    const near = !of(x) && (scene[x.sc] || []).filter(y => !y.face).sort((a, b) => Math.abs(a.k - x.k) - Math.abs(b.k - x.k))[0], s = of(x) ? x : near, m = s && of(s); if (!m || q.shows === s.m + (near ? "~" : "")) continue; const d = q.out - q.in, own = !!of(x);
    for (const k of ["wall", "own", "live", "kf", "ke", "fr", "speed", "vol"]) delete q[k]; Object.assign(q, { m: m.id, in: 0, out: d, speed: 1, vol: 1, look: "none", zoom: "none", fit: "fill", shows: s.m + (near ? "~" : ""), adj: { b: 1, c: 1, s: 1, ...TONE[x.mood] } }); if (m.kind === "video") { const a = Math.max(0, Math.min(m.dur * .2, m.dur - d)), z = Math.min(m.dur, a + d); Object.assign(q, { in: r3(a), out: r3(z), speed: +((z - a) / d).toFixed(4), vol: 0 }); n++; continue; }
    const cam = x.cam || cams[i % cams.length], z = own ? 1.03 : 1.5, e = own ? (d < 2.6 ? .1 : .14) : .08, side = i % 2 ? 1 : -1, over = m.w && m.h ? m.h / m.w * WIDE[E.ratio || "9:16"] : 1, y0 = (own ? 0 : .1) + (over > 1.2 ? Math.min(.45, (over - 1) * .2) : 0); q.kf = cam === "slide" ? [0, 1].map(k => ({ t: r3(d * k), x: .045 * side * (k ? 1 : -1), y: y0, s: z + .1, r: 0, a: 1 })) : cam === "rise" ? [0, 1].map(k => ({ t: r3(d * k), x: 0, y: y0 + (k ? .028 : -.028), s: z + .08, r: 0, a: 1 })) : cam === "pull" ? [0, 1].map(k => ({ t: r3(d * k), x: 0, y: y0, s: z + e * (1 - k), r: 0, a: 1 })) : [0, 1].map(k => ({ t: r3(d * k), x: cam === "orbit" ? .02 * side * (k ? 1 : -1) : 0, y: y0, s: z + e * k, r: cam === "float" ? .4 * side * (k ? 1 : -1) : 0, a: 1 })); q.ke = "line"; n++;
  }
  // the layers that show pictures of the film: the ages of the face, what was lived before
  const faces = E.l.filter(x => x.face); for (const o of P.over) { if (!o.flm) continue; if (o.mg === "ages") { const l = faces.map(x => of(x)); o.pics = l.some(Boolean) ? l.map((m, j) => (m || l.slice(0, j).reverse().find(Boolean) || l.find(Boolean)).id) : []; } else if (o.mg === "memories" && o.past != null) o.pics = E.l.filter(x => !x.face && x.sc < o.past && of(x) && of(x).kind === "image").map(x => x.m).slice(-10); }
  return n;
}
async function noises(c, w, quit) {
  const P = c.P(), { uid } = c; let n = 0; for (const h of w.hits) { try { await c.putSfx(h.k, h.at); Object.assign(P.audio.at(-1), { vol: h.vol, flm: 1 }); n++; } catch {} }
  if (navigator.onLine) try { const Lib = await import("./library.js"), all = await Lib.sounds(), got = {}, slow = Date.now() + 25000; const one = async k => { for (const f of AIR[k].slice(0, 2)) { const s = all.find(x => x.path === f || x.path.endsWith("/" + f)); if (s) try { return got[k] = await c.addMedia(await Lib.grab(s), s.name); } catch {} } }; await Promise.race([Promise.all([...new Set(w.air.map(a => a.k))].map(one)), wait(Math.max(0, slow - Date.now()))]); if (quit()) return n; for (const a of w.air) { const m = got[a.k]; if (!m) continue; const d = Math.min(a.most || a.d, a.d); for (let t = 0; t < d - .4; t += m.dur - .3) { const len = Math.min(m.dur, d - t), first = !t, end = t + m.dur >= d - .4; P.audio.push({ id: uid(), m: m.id, at: r3(a.at + t), in: 0, out: r3(len), vol: a.vol, fx: true, flm: 1, fi: first ? .4 : .25, fade: end ? .7 : .3 }); if (m.dur < .8) break; } n++; } } catch (e) { console.warn("sounds:", e.message); }
  return n;
}
// lines that the prompt gives to a voice
async function speak(c, p, ui, quit) { const l = p.scenes.flatMap(s => s.vo.map(t => ({ s, t: t.replace(/^["“«]|["”»]$/g, "").trim() }))).filter(x => len(x.t) > 1 && !/^(?:none|no|sans|aucune?|بلا|لا)\b/i.test(x.t)); let n = 0; for (const x of l) { if (quit()) return n; try { const m = await c.addMedia(await c.say(x.t), "🗣️ " + x.t.slice(0, 24), { say: x.t }); c.P().audio.push({ id: c.uid(), m: m.id, at: r3(x.s.a + .5), in: 0, out: Math.min(m.dur, p.secs - x.s.a - .5), vol: 1, flm: 1 }); n++; } catch { break; } } return n; }

// what was asked against what is there, said in the words of here
export function compare(p, P, total, { music } = {}) {
  const l = [], cut = {}; let t = 0; for (const c of P.clips) { cut[r3(t)] = 1; t += (c.out - c.in) / (c.speed || 1); } if (Math.abs(total - p.secs) > .06) l.push(`الطول ${total.toFixed(1)} ثانية وإنت طلبت ${p.secs}`); if (P.ratio !== p.ratio) l.push(`القياس ${P.ratio} موش ${p.ratio}`);
  const late = p.scenes.filter(s => !Object.keys(cut).some(k => Math.abs(k - s.a) < .06)); if (late.length) l.push(`${late.length} مشاهد موش في وقتهم`); for (const e of p.ends) if (!P.over.some(o => o.mg === "closing" && o.text === e)) l.push(`الكلام «${e.split("\n")[0].slice(0, 30)}» ناقص`); if (music && !P.audio.some(a => a.music)) l.push("الموسيقى ناقصة"); return l;
}

// another picture for one shot: the one that is there stays until the new one comes
export function redo(c, id) { const E = c.P().epic, i = E?.l.findIndex(x => x.clip === id && !x.face); if (!E || i < 0) return ""; const x = E.l[i], q = c.P().clips.find(k => k.id === id); if (q && q.shows && q.m !== q.shows.replace("~", "")) q.shows = q.m; x.m = null; delete x.looked; delete x.no; x.again = (x.again || 0) + 1; delete E.end; delete E.set; stop(); go(c); return x.t; }

// the pictures, in the background: the film stays there to be watched and changed meanwhile
export function go(c, ui = null) {
  const P0 = c.P(), E = P0.epic; if (!E || E.end || on?.id === P0.id) return; stop(); const ctl = new AbortController(), id = P0.id, me = on = { id, ctl }, same = () => c.P().id === id && c.P().epic, need = () => E.l.length, got = () => E.l.filter(x => x.m).length; ui ??= (() => { const u = box(E); u.row("p", ""); c.ag.put(u.b); return u; })(); const say = (t, v) => { if (!same()) return; ui.mark("p", "now", `التصاور: ${got()} من ${need()}${t ? " · " + t + (v > .02 && v < 1 ? ` ${Math.round(v * 100)}%` : "") : ""}`); c.pill?.({ got: got(), of: need() }); }; say("");
  const help = { on: say, save: () => { if (same()) c.save(); }, keep: async b => (await c.addMedia(b, "شخصية الفيلم")).id, blobOf: async m => c.media.get(m)?.blob, nofree: c.nofree, S: c.S, run: c.run, pace: c.pace,
    put: async (x, b, by, about) => { if (!same()) throw Object.assign(new Error("another project"), { quit: true }); const m = await c.addMedia(b, (x.t || "تصويرة").slice(0, 30)); if (!same()) return; const y = c.P().epic.l.find(q => q.k === x.k); if (y) { y.m = m.id; y.by = by; } x.m = m.id; x.by = by; if (about) c.credit(m, about); if (x.face || c.P().clips.some(q => q.id === x.clip && q.flm)) dress(c); c.redraw(); c.save(); say(""); } };
  (async () => {
    try { const r = await Shots.fill(help, E, ctl.signal); if (!r || !same()) return; const no = need() - got(); ui.mark("p", got() ? "ok" : "no", `التصاور: ${got()} من ${need()}${no ? "، والباقي من نفس المشهد" : ""}`); await deep(c, E, ctl.signal, say, same); if (!same()) return; ui.mark("p", got() ? "ok" : "no", `التصاور: ${got()} من ${need()}${no ? "، والباقي من نفس المشهد" : ""}`); c.redraw(); c.save(); c.pill?.(null); c.done?.({ got: got(), of: need(), no: E.l.filter(x => x.no).length }); }
    catch (e) { console.warn("film pictures:", e.message); } finally { if (on === me) on = null; }
  })();
}
// 🎥 when the pictures are there: the depth of each one is asked, and the camera goes through it instead of over it
async function deep(c, E, signal, say, same) {
  if (!c.canDeep()) return; const P = c.P(); let last = "", i = 0, bad = 0; for (const x of E.l) { if (signal.aborted || !same() || bad > 1) return; const q = P.clips.find(k => k.id === x.clip); if (!q || !q.flm || q.live || x.face || q.shows !== x.m) { i++; continue; } const m = c.media.get(x.m); if (m?.kind !== "image") { i++; continue; } try { say("نحرّكو التصاور"); if (await c.depthOf(m)) { const d = q.out - q.in, v = await c.camera(m, d, { cams: x.cam ? [x.cam] : ["push", "slide", "orbit", "rise", "pull"], last, k: .9, i }); if (v && same() && P.clips.includes(q) && q.shows === x.m) { q.live = v; last = v.cam; delete q.kf; delete q.ke; q.zoom = "none"; c.redraw(); c.save(); } } } catch (e) { bad++; console.warn("depth:", e.message); } i++; }
}
