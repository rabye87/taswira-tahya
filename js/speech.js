// 🗣️ 9.5 the montage by what is said: the video is heard once, every word with its time, and from then on the words are the handle: a word is taken out and the video is
// cut there, a sentence said twice stays once, «خلّي كان وين نحكي على السعر», «حط تصويرة قهوة كي نقول القهوة», «أحسن 30 ثانية». Here is only the thinking (no screen, no network):
// js/speechdesk.js is the page of the words and what does it. The words are kept by file, in the file's own seconds, so that a cut never needs to hear anything again.
import { plain } from "./library.js";
import { english } from "./sights.js";
import { sec } from "./pace.js";

// ------------------------------------------------------------------ what was heard, kept on this phone
const KEEP = "heard_files", all = () => { try { return JSON.parse(localStorage.getItem(KEEP) || "{}"); } catch { return {}; } }, r2 = v => Math.round(v * 100) / 100;
const save = o => { let l = Object.entries(o).sort((a, b) => b[1].at - a[1].at).slice(0, 14); while (l.length) try { localStorage.setItem(KEEP, JSON.stringify(Object.fromEntries(l))); return; } catch { l = l.slice(0, -1); } };
// words of the file mid between a and b (its own seconds): what was there before in that stretch is replaced
export function keep(mid, a, b, words, now = Date.now()) {
  const o = all(), x = o[mid] || { r: [], w: [] }, mine = words.filter(w => (w[0] + w[1]) / 2 >= a && (w[0] + w[1]) / 2 < b).map(([s, e, w]) => [r2(s), r2(e), String(w).slice(0, 40)]);
  x.w = [...x.w.filter(w => { const c = (w[0] + w[1]) / 2; return c < a || c >= b; }), ...mine].sort((p, q) => p[0] - q[0]);
  x.r = [...x.r, [r2(a), r2(b)]].sort((p, q) => p[0] - q[0]).reduce((l, q) => { const p = l.at(-1); p && q[0] <= p[1] + .3 ? p[1] = Math.max(p[1], q[1]) : l.push([...q]); return l; }, []); x.at = now; o[mid] = x; save(o);
}
export const forget = mid => { const o = all(); delete o[mid]; save(o); };
// the pieces of the timeline that somebody can be heard in: a voice laid over the video, else the video itself
const len = c => (c.out - c.in) / (c.speed || 1);
export function pieces(P, media) {
  let t = 0; const v = P.clips.map(c => { const l = len(c), m = media.get(c.m), r = { m: c.m, id: c.id, a: t, b: t + l, in: c.in, out: c.out, k: c.speed || 1, c, on: m?.kind === "video" && !m.mute && !c.wall && !c.bed && !c.rev && c.vol !== 0 }; t += l; return r; }).filter(p => p.on);
  return [...v, ...P.audio.filter(a => !a.music && !a.fx && a.vol !== 0 && media.has(a.m)).map(a => ({ m: a.m0 || a.m, id: a.id, a: a.at, b: a.at + a.out - a.in, in: a.in, out: a.out, k: 1, say: media.get(a.m)?.say || "" }))];
}
const inside = (p, t) => p.c ? sec(p.c, t - p.a) : p.in + (t - p.a) * p.k;                                                  // the timeline's second -> the file's
const outside = (p, s) => { if (!p.c?.curve) return p.a + (s - p.in) / p.k; let a = 0, b = p.b - p.a; for (let i = 0; i < 22; i++) { const m = (a + b) / 2; sec(p.c, m) < s ? a = m : b = m; } return p.a + (a + b) / 2; };
const covered = (x, a, b) => !!x && x.r.some(([p, q]) => p <= a + .35 && q >= b - .35);
// a sentence that the app itself reads aloud: its words are known, they share its time by their length
const share = (text, a, b) => { const l = text.split(/\s+/).filter(Boolean), n = l.reduce((k, w) => k + w.length + 1.5, 0) || 1; let t = a; return l.map(w => { const d = (b - a) * (w.length + 1.5) / n; return [r2(t), r2(t += d), w]; }); };
export const missing = (P, media) => { const o = all(); return pieces(P, media).filter(p => !p.say && !covered(o[p.m], p.in, p.out)); };
// what the ears gave, in seconds of the timeline -> kept by file. from, to: the stretch that they heard
export function store(P, media, words, from, to) {
  for (const p of pieces(P, media)) { if (p.say) continue; const a = Math.max(p.a, from), b = Math.min(p.b, to); if (b - a < .1) continue; keep(p.m, inside(p, a), inside(p, b), words.filter(w => { const c = (w[0] + w[1]) / 2; return c >= a && c < b; }).map(([s, e, w]) => [inside(p, Math.max(p.a, s)), inside(p, Math.min(p.b, e)), w])); }
}
// the captions on the video know their words and times too: nothing is asked again for them
export function fromCaptions(P, media) { const o = all(), by = new Map(); for (const x of P.texts) if (x.cap && x.src && !x.src.bg && x.src.text.split(" ").length === x.src.w.length) { const l = by.get(x.src.m) || []; x.src.text.split(" ").forEach((w, i) => l.push([...x.src.w[i], w])); by.set(x.src.m, l); }
  for (const [mid, l] of by) if (!o[mid]) { l.sort((a, b) => a[0] - b[0]); const ps = pieces(P, media).filter(p => p.m === mid); if (ps.length && l.length > 2) for (const p of ps) keep(mid, p.in, p.out, l); } }
// every word that is heard on the timeline now: { a, b, w, n: its number }
export function words(P, media) {
  const o = all(), l = []; for (const p of pieces(P, media)) { const w = p.say ? share(p.say, p.in, p.out) : o[p.m]?.w || []; let g = 0, z = null; for (const [s, e, t] of w) { if (z != null && s - z > GAP) g++; z = e; const c = (s + e) / 2; if (c < p.in || c >= p.out) continue; l.push({ g, s, a: Math.max(p.a, outside(p, s)), b: Math.min(p.b, outside(p, e)), w: t, m: p.m, id: p.id }); } }
  const pr = x => x.say ? 0 : x.c ? 2 : 1, of = new Map(pieces(P, media).map(p => [p.id, pr(p)])); l.sort((x, y) => x.a - y.a); const L = l.filter(x => !l.some(y => of.get(y.id) < of.get(x.id) && (x.a + x.b) / 2 > y.a - .02 && (x.a + x.b) / 2 < y.b + .02)); L.forEach((x, i) => { x.n = i; }); return L;      // a voice laid over a video is heard in both: it counts once
}
const GAP = .34;       // a breath: after it another sentence begins. It is still one when the breath itself was cut out

// ------------------------------------------------------------------ words that are the same word
const STAY = /^(?:الله|والله|ولا|بلاد|بلاش|فيديو|وقت|وين|واحد|لازم|كان|كل|كيف|بعد|برك|برشا|باهي|لون|ولد|ورد|ورق|لحم|ليل|بنت|بيت|باب|فطور|كتاب|كراء|كرهبه)$/;
const DIG = Object.fromEntries("واحد زوز ثلاث اربع خمس ست سبع ثمني تسع عشر".split(" ").map((w, i) => [i + 1, w]));      // «5» and «خمسة» are one word
export const root = w => { let k = plain(w).replace(/ /g, ""); if (DIG[k]) return DIG[k]; if (STAY.test(k)) return k; k = k.replace(/^(?:[وف])?(?:[بلك])?ال(?=.{2})/, "").replace(/^لل(?=.{2})/, ""); if (k.length > 4) k = k.replace(/^[وف](?=.{3})/, "").replace(/^[بل](?=.{4})/, ""); if (k.length > 4) k = k.replace(/(?:هم|كم|نا|ها|ني|ات|ين|يه)$/, ""); if (k.length > 3) k = k.replace(/[هيكا]$/, ""); return k === "اثن" || k === "اثنين" ? "زوز" : k; };
const slip = (a, b) => { if (Math.abs(a.length - b.length) > 1 || Math.min(a.length, b.length) < (a.length === b.length ? 4 : 5)) return false; let i = 0; while (i < a.length && a[i] === b[i]) i++; const x = a.slice(i), y = b.slice(i); return x.slice(1) === y.slice(1) || x === y.slice(1) || x.slice(1) === y; };
export const alike = (a, b) => a === b || Math.min(a.length, b.length) > 3 && (a.startsWith(b) || b.startsWith(a)) && Math.abs(a.length - b.length) < 3 || slip(a, b);
// nothing is said by these; the hums always, the others when the person takes out what is too much
const HUM = /^(?:ا?م{2,}|ا+م{1,}ا?|ه+م+|ا{2,}ه*|اه+|ا?ه{2,}|ا?ي?ي{2,}|u+h+|u+m+|h+m+|m{2,}|e+u+h*|heu+|e+h+)$/, SOFT = /^(?:يعني|يعنى|معناها|معناتها|فهمتني|فهمتوني|عرفتني|donc|genre|voila|voilà|bah|ben|quoi)$/;
export const hum = w => HUM.test(plain(w).replace(/ /g, "")), soft = w => SOFT.test(plain(w));
const TWICE = /^(?:برشا|شويه|بالشويه|مره|يوم|كلمه|واحد|وحده|حبه|زوز|اثنين|ثلاثه|اربعه|خمسه|سته|سبعه|ثمنيه|تسعه|صفر|لا|اي|ايه|نعم|هيا|يلا|قريب|بكري|دوب|\d+)$/;

// ------------------------------------------------------------------ sentences
const END = /[.!?؟…]$/;
// a few words a line, the way they are written on a video: [{ s, e, w: [[s, e, word]] }]
export function lines(l, most = 4, chars = 22) { const out = []; let q = []; const shut = () => { if (q.length) out.push({ s: q[0].a, e: q.at(-1).b, w: q.map(x => [x.a, x.b, x.w]) }); q = []; }; for (const x of l) { if (hum(x.w)) continue; const p = q.at(-1); if (p && (q.length >= most || x.a - p.b > .5 || x.m === p.m && x.g !== p.g || x.id !== p.id && x.m !== p.m || x.m === p.m && x.s < p.s || END.test(p.w) || q.reduce((n, y) => n + y.w.length + 1, x.w.length) > chars)) shut(); q.push(x); } shut(); out.forEach((x, i) => { const n = out[i + 1]; x.e = Math.min(x.e + .25, n ? n.s : x.e + .25); }); return out; }
export function phrases(l) { const out = []; let q = []; const shut = () => { if (q.length) { out.push({ i: out.length, a: q[0].a, b: q.at(-1).b, w: q, t: q.map(x => x.w).join(" ") }); q = []; } }; for (const w of l) { const p = q.at(-1); if (p && (w.a - p.b > GAP || w.m === p.m && (w.g !== p.g || w.s < p.s) || END.test(p.w) || w.id !== p.id && w.m !== p.m || q.length > 15 && w.a - p.b > .16 || q.length > 26)) shut(); q.push(w); } shut(); return out; }
const body = p => p.w.filter(x => !hum(x.w) && !soft(x.w)).map(x => root(x.w)).filter(Boolean);
const common = (a, b) => { const n = b.length, r = new Array(n + 1).fill(0); for (const x of a) { let d = 0; for (let j = 1; j <= n; j++) { const u = r[j]; r[j] = alike(x, b[j - 1]) ? d + 1 : Math.max(r[j], r[j - 1]); d = u; } } return r[n]; };

// ------------------------------------------------------------------ what is too much: numbers of words
export const hums = (l, more = true) => l.filter(x => hum(x.w) || more && soft(x.w)).map(x => x.n);
// said again at once («نحب نحب نقول»), and a sentence begun again or said a second time: the last one is the good one
export function again(l) {
  const out = new Set(); l.forEach((x, i) => { const y = l.slice(i + 1).find(z => !hum(z.w)); if (!y || hum(x.w) || y.a - x.b > .7) return; const k = plain(x.w); if (k.length > 1 && k === plain(y.w) && !TWICE.test(k)) for (let j = i; j < y.n; j++) out.add(j); });
  const ps = phrases(l), b = ps.map(body), gone = new Set();
  for (let j = 1; j < ps.length; j++) for (let i = Math.max(0, j - 4); i < j; i++) { if (gone.has(i) || ps[j].a - ps[i].b > 25) continue; const n = b[i].length, c = common(b[i], b[j]); if (n >= 3 && c / n >= .75 && c / b[j].length >= .4 || n >= 1 && n < 3 && j === i + 1 && b[j].length > n && ps[j].a - ps[i].b < 3 && b[i].every((w, q) => alike(w, b[j][q]))) { gone.add(i); for (const w of ps[i].w) out.add(w.n); } }
  return [...out].sort((x, y) => x - y);
}

// ------------------------------------------------------------------ what a sentence is about
const KIND = {
  price: "سعر سوم ثمن دينار دنانير مليم فلوس بقداش قداش تخفيض سولد برومو بروموسيون رخيص غالي بلاش prix dinar promo ثمان اسعار تكلف يسوي", place: "عنوان شارع نهج تونس سوسه صفاقس نابل بنزرت المنستير المهديه القيروان قابس مدنين جربه توزر قفصه القصرين باجه جندوبه الكاف سليانه زغوان اريانه منوبه المرسي adresse موقع زورونا زوروها", near: "بلاصه محل حانوت قدام بحذا ايجا ايجاو",
  call: "تليفون نومرو رقم كلمونا كلمني كلمنا اتصل اتصلو واتساب whatsapp صفحه انستغرام فايسبوك ميساج مساج بروفي", hello: "اهلا مرحبا سلام عسلامه مرحبتين صباح مساء اسمي", bye: "بسلامه شكرا يعيشكم متابعه ابونيو لايك كومنتير شاركو شارك تابع تابعو تابعونا تنساش تنساوش",
  time: "وقت ساعه توقيت مفتوح نحلو نسكرو نهار غدوه الاحد الاثنين الثلاثاء الاربعاء الخميس الجمعه السبت",
}, OFK = new Map(Object.entries(KIND).flatMap(([k, v]) => v.split(" ").map(w => [root(w), k])));
const ASK = { price: /^(?:سعر|سوم|ثمن|فلوس|قداش|اسعار|تكلف|تخفيض)$/, place: /^(?:عنوان|بلاص|محل|موقع|وين)$/, call: /^(?:تليفون|نومر|رقم|اتصال|تواصل|كنتاكت)$/, hello: /^(?:ترحيب|تحي|سلام|اهل|مقدم|مرحب)$/, bye: /^(?:خاتم|وداع|متابع|اشتراك|ابوني|شكر)$/, time: /^(?:توقيت|وقت|اوقات)$/ };
const kindOf = w => OFK.get(root(w)) || (/^\d{2} ?\d{3} ?\d{3}$|^\d{8}$/.test(plain(w)) ? "call" : null);
const LITTLE = /^(?:في|من|على|علي|عن|مع|و|ف|ب|ل|ال|الي|لل|هذا|هذي|هاذا|هاذي|هاك|اللي|كي|كان|انو|باش|متاع|متاعي|متاعنا|تاع|شي|حاجه|الحاجه|هو|هي|انا|انت|احنا|متاع(?:ك|و|ها|هم|كم)|برك|زاده|توا|ثم|ثمه|فيه|فيها|يا|او|ولا|the|a|le|la|de|du|des)$/;
const bits = q => plain(q).split(" ").filter(w => w && !LITTLE.test(w));
// q, as the person says it -> where it is said: { say: [from, to] numbers of words that are just that, ps: sentences about it }
export function find(l, q) {
  const ps = phrases(l), Q = bits(q), full = plain(q).split(" ").filter(Boolean).map(root).filter(Boolean), K = l.map(x => root(x.w)), say = []; if (!full.length) return { say, ps: [], q };
  const SM = l.map(x => LITTLE.test(plain(x.w))), run = F => { for (let i = 0; i + F.length <= K.length; i++) if (F.every((w, j) => SM[i + j] ? w === K[i + j] : alike(w, K[i + j]))) { say.push([l[i].n, l[i + F.length - 1].n]); i += F.length - 1; } };
  if (full.length === 1 && hum(q)) l.forEach(x => hum(x.w) && say.push([x.n, x.n])); else { run(full); const f2 = Q.map(root).filter(Boolean); if (!say.length && f2.length && f2.length < full.length) run(f2); }
  const hit = new Set(say.map(([a]) => ps.find(p => p.w.some(x => x.n === a))?.i)), qs = Q.map(root).filter(Boolean), en = english(q), k1 = Object.entries(ASK).find(([, r]) => qs.some(w => r.test(w)))?.[0];
  if (hit.size) return { say, ps: ps.filter(p => hit.has(p.i)), q };
  const mark = ps.map(p => { const b = p.w.map(x => root(x.w)), n = qs.filter(w => b.some(y => alike(w, y))).length; let s = qs.length ? n / qs.length : 0; if (k1 && p.w.some(x => kindOf(x.w) === k1)) s = Math.max(s, .8); else if (k1 === "place" && p.w.some(x => kindOf(x.w) === "near")) s = Math.max(s, .55); else if (en && p.w.some(x => { const e = english(x.w); return e && e === en; })) s = Math.max(s, .7); return s; }), top = Math.max(0, ...mark);
  return { say, ps: top < .5 ? [] : ps.filter((p, i) => mark[i] >= Math.max(.5, top * .75)), q };
}

// «السعر والعنوان», «السعر، القهوة»: each of them
export function findAll(l, q) { const f = find(l, q), p = q.split(/\s*[،,]\s*و?\s*|\s+و(?=\S)/).map(s => s.replace(/^(?:على|عن|وين نحكي على)\s+/, "").trim()).filter(Boolean); if (f.say.length || p.length < 2) return f; const a = p.map(s => find(l, s)), ps = new Map(a.flatMap(x => x.ps.map(y => [y.i, y]))); return ps.size ? { say: a.flatMap(x => x.say), ps: [...ps.values()].sort((x, y) => x.i - y.i), q, no: p.filter((s, i) => !a[i].ps.length) } : f; }

// ------------------------------------------------------------------ from words to seconds
// gone: numbers of words that go -> stretches to cut, last first. What stays keeps a small breath on each side; a pause between two words that both go, goes too
export function cuts(l, gone, total, { breath = .11, tail = 1.6 } = {}) {
  const G = new Set(gone), out = []; for (let i = 0; i < l.length; i++) { if (!G.has(l[i].n)) continue; let j = i; while (j + 1 < l.length && G.has(l[j + 1].n)) j++; const p = l[i - 1], n = l[j + 1]; let a = l[i].a, b = l[j].b;
    if (!p) a = a < tail ? 0 : Math.max(0, a - .1); else { const g = a - p.b; a = g > breath * 2 ? p.b + breath : p.b + Math.max(0, g * .5); } if (!n) b = total - b < tail ? total : b + .12; else { const g = n.a - b; b = g > breath * 2 ? n.a - breath : n.a - Math.max(0, g * .5); }
    if (b - a > .06) out.push([a, b]); i = j; }
  return out.reverse();
}
// only these stay (numbers of words)
export const others = (l, stay, total) => { const S = new Set(stay); return cuts(l, l.filter(x => !S.has(x.n)).map(x => x.n), total, { tail: 1e9 }); };
// only these, one close after the other: no long pause is left between them
export const tight = (l, stay, total) => { const S = new Set(stay), k = l.filter(x => S.has(x.n)), out = []; if (!k.length) return []; for (let i = 0; i <= k.length; i++) { const p = k[i - 1], n = k[i], a = p ? p.b + .1 : 0, b = n ? n.a - .1 : total; if (p && n && n.n === p.n + 1 && n.a - p.b < .3) continue; if (b - a > .06) out.push([Math.max(0, a), b]); } return out.reverse(); };
// pauses inside the talk, longer than most: only a breath of them is left
export const pauses = (l, total, most = .55, left = .22) => l.flatMap((x, i) => { const n = l[i + 1]; return n && n.a - x.b > most ? [[x.b + left / 2, n.a - left / 2]] : []; }).reverse();
// a cut falls where the sound is lowest near it, never in the middle of a letter. d: samples, r: how many a second
export function quiet(list, d, r) {
  const e = t => { const i = Math.max(0, Math.round((t - .012) * r)), n = Math.min(d.length, i + Math.round(.024 * r)); let s = 0; for (let j = i; j < n; j++) s += d[j] * d[j]; return n > i ? s / (n - i) : 0; }, low = (t, a, b) => { let q = t, v = e(t) * .8; for (let x = t - a; x <= t + b; x += .01) { const w = e(x); if (w < v) { v = w; q = x; } } return q; };
  return list.map(([a, b]) => { const x = a <= .02 ? 0 : low(a, .05, .06), y = low(b, .06, .05); return y - x > .06 ? [x, y] : [a, b]; });
}

// ------------------------------------------------------------------ the best of it
export function weigh(l) {
  const ps = phrases(l), n = new Map(), bad = new Set(again(l)), of = ps.map(p => bits(p.t).filter(w => !hum(w) && !soft(w) && w.length > 2).map(root)); for (const b of of) for (const w of new Set(b)) n.set(w, (n.get(w) || 0) + 1);
  return ps.map((p, i) => { const b = of[i], k = new Set(p.w.map(x => kindOf(x.w)).filter(Boolean)); let s = [...new Set(b)].reduce((q, w) => q + Math.min(3, n.get(w)) * .6 + .25, 0) / Math.sqrt(Math.max(2, b.length)); if (k.has("price")) s += 1.7; if (k.has("call")) s += 1.3; if (k.has("place")) s += 1; if (/\d/.test(p.t)) s += .8; if (/[؟?]|^(?:علاش|كيفاش|شنوه|تعرف|عندك)/.test(plain(p.t))) s += .7; if (i === 0 && k.has("hello")) s += .9; if (i === ps.length - 1 && k.has("bye")) s += .8; if (!b.length || p.w.every(x => bad.has(x.n) || hum(x.w))) s = -9; return { ...p, s }; });
}
// at most so many seconds: numbers of the words that stay, in their order, without what is said twice and without the hums
export function best(l, secs) {
  const ps = weigh(l).filter(p => p.s > -9), bad = new Set([...again(l), ...hums(l)]), w = p => p.w.filter(x => !bad.has(x.n)), d = p => { const q = w(p); return q.reduce((s, x, i) => s + x.b - x.a + (q[i + 1] ? Math.min(.24, Math.max(0, q[i + 1].a - x.b)) : 0), 0) + .24; }, take = []; let t = 0;
  for (const p of [...ps].sort((a, b) => b.s / Math.sqrt(d(b) + .6) - a.s / Math.sqrt(d(a) + .6))) if (t + d(p) <= secs + .1) { take.push(p); t += d(p); }
  if (!take.length && ps.length) { const p = [...ps].sort((a, b) => b.s - a.s)[0]; let q = 0; return w(p).filter(x => (q += x.b - x.a + .03) <= secs).map(x => x.n); }
  return take.sort((a, b) => a.i - b.i).flatMap(p => w(p).map(x => x.n));
}
export const clean = (l, ns) => { const bad = new Set([...again(l), ...hums(l)]); return ns.filter(n => !bad.has(n)); };
// short ones out of a long one: stretches that begin with something strong -> [{ ns: numbers of words, a, b, t: its first words }]
export function shorts(l, n = 3, secs = 30) {
  const ps = weigh(l), bad = new Set([...again(l), ...hums(l)]), all = []; for (let i = 0; i < ps.length; i++) { let s = 0; for (let j = i; j < ps.length && ps[j].b - ps[i].a <= secs + .5; j++) { s += Math.max(0, ps[j].s); const d = ps[j].b - ps[i].a; if (d >= Math.min(6, secs * .5) || j === ps.length - 1 && d > 3) all.push({ i, j, d, s: s / Math.sqrt(d + 4) + Math.max(0, ps[i].s) * .35 + (/[.!؟?]$/.test(ps[j].t) ? .3 : 0) }); } }
  const out = []; for (const x of all.sort((a, b) => b.s - a.s)) if (out.length < n && !out.some(y => x.i <= y.j && y.i <= x.j)) out.push(x); return out.sort((a, b) => a.i - b.i).map(x => { const w = ps.slice(x.i, x.j + 1).flatMap(p => p.w).filter(y => !bad.has(y.n)); return { ns: w.map(y => y.n), a: ps[x.i].a, b: ps[x.j].b, t: w.slice(0, 7).map(y => y.w).join(" ") }; }).filter(x => x.ns.length);
}
// without anybody to think: hello first, what it is, its price, where, how to call, goodbye. -> numbers of sentences
export const logic = l => { const R = { hello: 0, price: 3, place: 4, near: 4, time: 5, call: 6, bye: 7 }, ps = phrases(l), r = ps.map((p, i) => { const k = p.w.map(x => kindOf(x.w)).filter(Boolean); return k.includes("bye") ? 7 : k.includes("hello") && p.w.length < 9 ? 0 : k.length ? Math.max(...k.map(q => R[q] ?? 2)) : 2; }); return ps.map((p, i) => i).sort((a, b) => r[a] - r[b] || a - b); };
export const hook = l => [...weigh(l)].filter(p => p.s > -9 && p.b - p.a < 6).sort((a, b) => b.s + (kindOf(b.w[0].w) === "hello" ? -3 : 0) - a.s - (kindOf(a.w[0].w) === "hello" ? -3 : 0))[0];
// pictures for what is said: { t, d, q: what to look for, w: the word }, never on the first words (the face is seen first), never two close to each other
export function scenes(l, total, { most = 8, gap = 4.2, from = 1.8 } = {}) {
  const out = [], used = new Set(); let free = Math.min(from, total * .15); for (const p of phrases(l)) for (const x of p.w) { if (x.a < free || out.length >= most) continue; const q = english(x.w); if (!q || used.has(q) || LITTLE.test(plain(x.w)) || hum(x.w)) continue; const end = Math.min(p.b + .15, total - .1), t = Math.max(free, p.a, Math.min(x.a, end - 1.8)), d = Math.min(3, Math.max(1.3, end - t), total - t - .1); if (d < 1.2 || t > x.b) continue; used.add(q); out.push({ t, d, q, w: x.w }); free = t + Math.max(gap, d + 1.4); }      // it goes with its own sentence, not over the next one
  return out;
}

// ------------------------------------------------------------------ what the person asks, in their words
const V = "(?:قاعد |قاعده |باش )?(?:[نيت]?(?:قول|قولو|حكي|حكيو|ذكر|ذكرو|هدر|تكلم|تكلمو|نطق)|قلت|قلنا|قال|قالت|قالو|حكيت|حكي|حكات|حكينا|حكاو|ذكرت|ذكرنا|تكلمت|تكلمنا|[يت]?تقال|تحكات|نسمع|نسمعو|تسمع|يتسمع|(?:نوصل|نوصلو|يوصل|توصل|نجي|نجيو|يجي|تجي) (?:ل|لل|علي |ل )(?:كلمه|جمله|كلمت))(?:ها|هم|ه|و|لهم|لكم)?(?: (?:فيها|فيه|فيهم))?(?: (?:علي|عن|ع|في))?", CONJ = "(?:من اول ما|من وقت|من وقت ما|من وين|من لوين|لوين|وقت اللي|وقتلي|وقت|ساعه اللي|كي|كيف|لما|عندما|وين|فين|حتي|لين|بعد ما|قبل ما|كل ما|كل مره|المقطع اللي|الجمله اللي|البلاصه اللي|الكلام اللي|اللحظه اللي|الحاجه اللي|اللي)";
const SAID = new RegExp(`(?:^| )(${CONJ}) (?:انا |هو |هي |احنا )?(${V})(?= |$)`), DEL = /^(?:نحي|نحيلي|نحيو|نحيها|فسخ|فسخلي|امسح|احذف|قص|قصلي|اقصص|قصها|شيل|اقلع|حيد|نظف|نظفلي)(?: |$)/, KEEPV = /^(?:(?:ا?حتفظ|احتافظ) (?:كان )?ب|(?:خلي|خليلي|خليو|سيب|ابقي|نحب|حبيت|اعطيني|هات|عطيني)(?:لي)? (?:كان|غير|بس|فقط)(?= )|(?:خلي|خليلي|اعطيني|هات|نحب)(?:لي)?(?= .* (?:برك|بركه|بس|فقط)$))/, GO = /^(?:وين|فين|وقتاش|في انا (?:ثانيه|وقت|دقيقه)|امشي|امشيلي|روح|هزني|طير|اوقف|وقف|وصلني|لوج|لوجلي|القالي|وريني)(?: |$)/;
const NUMS = { "خمس": 5, "خمسه": 5, "ست": 6, "سته": 6, "سبع": 7, "سبعه": 7, "ثمنيه": 8, "ثمانيه": 8, "تسعه": 9, "عشره": 10, "عشر": 10, "خمسطاش": 15, "عشرين": 20, "ثلاثين": 30, "اربعين": 40, "خمسه واربعين": 45, "ستين": 60, "نص دقيقه": 30, "دقيقه": 60, "دقيقه ونص": 90, "دقيقتين": 120 };
export const seconds = k => { let m = k.match(/(\d+(?:[.,]\d+)?) ?(ثانيه|ثواني|ثوان|ث|s|sec|secondes?|دقيقه|دقايق|دقيقتين|min|minutes?)(?= |$)/); if (m) return +m[1].replace(",", ".") * (/^(?:دق|min)/.test(m[2]) ? 60 : 1); m = k.match(/(?:^| )[لب]?(نص دقيقه|دقيقه ونص|دقيقتين|دقيقه)(?= |$)/); if (m) return NUMS[m[1]]; m = k.match(/(?:^| )[لب]?(خمسه واربعين|\S+) (?:ثانيه|ثواني)(?= |$)/); return m && (NUMS[m[1]] || NUMS[m[1].replace(/^[لب]/, "")]) || 0; };
const cleanQ = s => s.replace(/^[\s:،,.؛«»"“”']+|[\s:،,.؛«»"“”'؟?!]+$/g, "").trim();
// the same place in the sentence as it was typed: how many words of it come before
const after = (text, n) => text.trim().split(/\s+/).slice(n).join(" "), count = s => s.trim() ? s.trim().split(/\s+/).length : 0;
const TALK = "(?:ال)?(?:كلام|كلامي|كلامو|كلامها|هدره|هدرتي|حديث|كلمات|جمل|جمله|كلمه|صوتي|طرف|حاجات|حاجه)";
export function wants(text, { spoken = true, texts = 0 } = {}) {
  const tidy = String(text || "").trim().replace(/\s+/g, " ").replace(/([،,.!؟?؛:«»"“”])(?=\S)/g, "$1 ").replace(/(\S)(?=[«"“])/g, "$1 ").replace(/\s+/g, " "), k = tidy.split(" ").map(w => plain(w).replace(/ /g, "") || "·").join(" "), K = k.replace(/ ?· ?/g, " ").trim(); let m; if (!K || !spoken || /^(?:تعلم|تذكر|احفظ|سمي)/.test(K)) return null;
  const quoted = tidy.match(/[«"“]\s*([^«»"“”]{2,90}?)\s*[»"”]/)?.[1];
  if ((m = K.match(new RegExp(`^(?:شنوه|شنوا|شنو|اش) (?:اللي )?(?:${V}) (?:في |عند |في (?:ال)?ثانيه |(?:ال)?ثانيه )+(?:ال)?(?:ثانيه |دقيقه )?(\\d+)(?::| )?(\\d\\d)?$`)))) return { k: "what", t: m[2] ? +m[1] * 60 + +m[2] : +m[1] };
  if ((m = k.match(new RegExp(`^(?:قداش|كم) (?:من )?(?:مره|مرات) (?:${V}) (?=\\S)`)))) return { k: "count", q: cleanQ(quoted || after(tidy, count(m[0]))) };
  if (/^(?:اقسم|قسم|قسملي|قص|قصلي|جزا|جزي)(?:لي)? (?:ال)?فيديو (?:علي (?:حساب )?|حسب |بحسب )?(?:ال)?(?:جمل|جمله جمله|جمله بجمله|كلام)$/.test(K)) return { k: "split" };
  if ((m = K.match(/^(?:خرج|خرجلي|اعمل|اعملي|اعمللي|اعطيني|طلع|طلعلي|قص|قصلي|هات|نحب|استخرج|جيبلي)(?: لي)? (?:منو |من (?:ال)?فيديو )?(\d+|زوز|ثلاثه|ثلاث|اربعه|اربع|خمسه|خمس|برشا)? ?(?:ال)?(?:(?:فيديوات|مقاطع|مقطعات|كليبات|حلقات) (?:قصار|قصيره|صغار|shorts|ريلز)|shorts?|ريلز|reels|شورتس|شورت|ستوريات)(?= |$)/)) && /(?:منو|من (?:ال)?(?:فيديو|كلام|هذا)|ثانيه|ثواني|قصار|\d)/.test(K)) return { k: "shorts", n: Math.min(6, +m[1] || { "زوز": 2, "ثلاثه": 3, "ثلاث": 3, "اربعه": 4, "اربع": 4, "خمسه": 5, "خمس": 5, "برشا": 5 }[m[1]] || 3), s: seconds(K) };
  if (/^(?:اعمل|اعملي|اعمللي|خرج|خرجلي|طلع|طلعلي)(?: لي)? (?:منو|من (?:ال)?(?:فيديو|كلام|كلامي)(?: هذا)?) (?:ال)?(?:اعلان|اشهار|ريلز|ريل|reel|بروموسيون|بروموشن|promo|ستوري|تيزر|teaser|short|شورت|تيكتوك|tiktok)(?= |$)|^(?:اعمل|رد|حول)(?:لي|و)? (?:ال)?(?:فيديو|كلام|كلامي) (?:هذا )?(?:اعلان|اشهار|ريلز|ريل|reel|بروموسيون|promo|ستوري|تيزر|تيكتوك|tiktok)(?= |$)/.test(K)) return { k: "best", s: seconds(K) || 20, dress: true, soft: true };
  if (/^(?:عاود )?(?:رتب|رتبلي|نظم|نظملي|عاود رتب)(?:لي)? (?:ال)?(?:كلام|كلامي|جمل|جملي|هدرتي|حديثي)(?: (?:بال|ب|كيما|علي|باش|و|من).*)?$/.test(K) || /^(?:عاود )?(?:رتب|نظم)(?:لي)? (?:ال)?(?:كلام|جمل)/.test(K)) return { k: "mind", way: "order", ask: tidy };
  if (/(?:^| )(?:ال)?(?:هوك|hook|بدايه (?:قويه|تشد|باهيه|تجذب|محترفه)|(?:اقوي|احسن|اهم) (?:بدايه|جمله|حاجه (?:قلتها )?(?:في|لل) ?(?:ال)?(?:اول|بدايه)))(?= |$)/.test(K) && /^(?:حط|حطلي|اعمل|اعملي|اعمللي|زيد|زيدلي|ابدا|نحب|خلي|لقالي|اختار|اختارلي|القي|لوجلي|بدا|قدم)/.test(K) && !/نكتب|اكتب|كتابه|عنوان/.test(K)) return { k: "mind", way: "hook", ask: tidy, soft: !/قلت|كلام|جمله/.test(K) };
  if (/^(?:نحي|نحيلي|فسخ|فسخلي|قص|قصلي|امسح|احذف|شيل) (?:كل |اي )?(?:(?:ال)?(?:شي|حاجه|حاجات) )?(?:(?:ال)?(?:لي|الي) )?(?:ما )?(?:عندوش|عندهاش|عندهمش|ليهش|ليهاش) (?:حتي )?(?:علاقه|دخل) (?:ب|مع|في).*$/.test(K) && !/(?:فوق|تحت|مكتوب|كتابه|لون|موسيقي|تصوير|لقط)/.test(K)) return { k: "mind", way: "", ask: tidy };
  if (/^(?:نحي|نحيلي|فسخ|فسخلي|قص|قصلي|امسح|احذف|شيل) (?:ال)?(?:كلام|جمل|جمله|حاجات|طرف|طروف)(?:ي)? (?:ال)?(?:لي|الي) (?:عاودت|كررت|عاودتو|عاودتها|كررتو|كررتها|عاودتهم|كررتهم|تعاود|تعاودت|تتعاود|يتعاود)(?: (?:مرتين|زوز مرات|برشا|اكثر من مره))?$/.test(K)) return { k: "twice" };
  if (new RegExp(`^(?:نحي|نحيلي|فسخ|قص|قصلي|امسح|احذف|خلي|خليلي|شيل)(?:لي)? (?:كان |برك |كل )?(?:ال)?(?:كلام|جمل|كلمات|حاجات|بلايص|طرف|طروف|الاجزاء|اجزاء) (?:ال)?(?:اللي|الي|الممله|ممله|الضعيفه|ضعيفه|المقلقه|الباهيه|الخايبه|خايبه|الطويله|موش|الموش|ما)`).test(K) && !/(?:فوق|تحت|مكتوب|كتابه|كاتبين|يظهر|لون|موسيقي|مزيكا|سكوت|ساكت|تصوير|لقط)/.test(K) && !SAID.test(k)) return { k: "mind", way: "", ask: tidy };
  // the whole of it on a page
  if (/^(?:(?:نحب|حبيت) )?(?:(?:ا?[نعم]?عمل(?:لي|و)? )?مونتاج (?:ب|من |علي )(?:ال)?كلام|(?:نقص|قص|نقصو) (?:من|ب|علي) (?:ال)?كلام|(?:وريني|حل|حللي|افتح|هات|نشوف|نحب نشوف|اكتبلي هوني|اقرالي) (?:لي )?(?:ال)?كلام(?: (?:اللي|الكل))? (?:في|متاع|اللي في|قلتو في|اللي قلتو في)? ?(?:ال)?فيديو|(?:شنوه|شنوا|شنو|اش) (?:اللي )?(?:قلت|قال|قالت|نقول|يقول|تقول|حكيت|تقال|يتقال|قاعد يقول|قاعد نقول)(?: (?:في|فيه|فيها))?(?: (?:ال)?فيديو)?|نص (?:ال)?فيديو|(?:transcript|transcription))$/.test(K)) return { k: "show" };
  // the hums, what is said twice, all of it together
  const del = DEL.test(K) || /^(?:ما نحبش|بلاش|بلا) /.test(K), fill = /(?:^| )(?:و)?(?:ا+م+|ه?م{2,}|اه+|ا{2,}|يعني|معناتها|التاتاه|التمتمه|تاتاه|زوايد|الزوايد|euh|(?:كلام|كلمات|حاجات) (?:ال)?(?:زايد|زايده|فارغ|فارغه)|(?:ال)?(?:كلام|كلمات) (?:ال)?(?:زايد|زايده|فارغ|فارغه))(?= |$)/.test(K);
  const dup = /(?:^| )(?:ال)?(?:معاود|معاوده|معاودين|مكرر|مكرره|تكرار|يتعاود|تتعاود|متعاود|متعاوده)(?= |$)|(?:عاودت|عاودتو|عاودتها|عاودتهم|نعاود|نعاودو|يعاود|تعاود|كررت|كررتو|كررتها)(?: |$)|(?:قلت|قلتها|قلتو|نقولو|نقولها|حكيت) (?:مرتين|زوز مرات|برشا مرات)/.test(K);
  if (!/^(?:صلح|صلحلي|حسن|خلي|رد|رتب)(?: لي)? (?:ال)?(?:كلام|كلمات)$/.test(K) && /^(?:نظف|نظفلي|صلح|صلحلي|سقم|سقملي|قاد|رتب|صفي|حسن|خلي|رد)(?: لي)? (?:ال)?(?:كلام|كلامي|كلامو|هدرتي|حديثي)(?: (?:الكل|و ?خليه|محترف|محترفه|بروفيسيونال|pro|نظيف|نقي|باهي|مزيان|مرتب|وخليه|ونظمو|ونظفو|من الزوايد|و ?نحي (?:ال)?زوايد))*$/.test(K)) return { k: "clean", pro: /محترف|بروف|pro/.test(K) };
  if (del && dup && fill || del && (fill || dup) && /سكوت|سكتات|[ينت]سكت|[ينت]غلط/.test(K) || del && fill && /معاود|مكرر/.test(K)) return { k: "clean" }; if (del && dup && (new RegExp(TALK).test(K) || K.split(" ").length < 4 || /تكرار|معاود|عاودت|كررت|قلت/.test(K))) return { k: "twice" };
  if (del && fill && !quoted && !SAID.test(k)) { const w = K.split(" ").slice(1).filter(x => !/^(?:و|من|في|ال|كلمه|كلمات|كل|كلام|كلامي|الكلام|الكلمات|كلمتي|و?يعني|و?معناتها|زوايد|الزوايد|الزايد|الزايده|زايد|زايده|فارغ|فارغه|الفارغ|التاتاه|تاتاه|التمتمه|هاذوكم|هاذم|متاعي|نحبش|نحبوش|نسمع|نسمعو|نسمعها|هاذيكا|الفيديو|فيديو|لي|الكل|euh)$/.test(x) && !hum(x.replace(/^و/, ""))); if (!w.length) return { k: "hums", only: !/زايد|زوايد|فارغ|تات|تمتم/.test(K) && !/يعني|معناتها/.test(K) ? "hum" : "" }; }
  // the best of it, so many seconds
  const s = seconds(K); if (/(?:^| )(?:ال)?(?:مهم|مهمه|اهم|احسن|افضل|اقوي|زبده|خلاصه|ملخص|لخص|لخصلي|لخصو|المفيد|مفيد|highlights?|best)(?= |$)/.test(K) && (s || /(?:^| )(?:كلام|كلامي|الكلام|قلت|قلتو|زبده|الزبده|لخص|لخصلي|لخصو|خلاصه|الخلاصه|ملخص|اهم|المهم)(?= |$)/.test(K)) && !/(?:تصويره|لقطات|لقطه|موسيقي|مشهد|مقطع في|فكره|افكار|برومت|لون|ستيل)/.test(K) && !SAID.test(k) && (s || /^(?:خلي|اعطيني|خرج|خرجلي|لخص|لخصلي|لخصو|اختصر|هات|نحب|قصر|قصرو|قص)/.test(K))) return { k: "best", s, soft: !/كلام|قلت|قلنا/.test(K) };
  // pictures by themselves, for what is said
  if (/^(?:حط|حطلي|زيد|زيدلي|ركب|ركبلي|اعمل|لوجلي|نحب)(?: لي)? (?:ال)?(?:تصاور|صور|لقطات|فيديوات|b ?roll|بي ?رول)(?= |$)/.test(K) && /(?:b ?roll|بي ?رول|(?:علي|حسب|مع|كيما|بحسب|وقت|في وقت|يمشيو مع|تمشي مع|يتبعو|تتبع|اللي يناسبو|تناسب|يناسبو) (?:ال)?(?:كلام|كلامي|كلامو|كلامها|اللي (?:نقول|نقولو|قلت|قلتو|يقول|يتقال|نحكي عليه)|شنوه (?:نقول|قلت|يقول)))/.test(K) || /^(?:زيد|حط|اعمل|نحب)?(?: لي)? ?b ?roll$/.test(K)) return { k: "scenes" };
  // the first or the last sentence, when the words aren't written on the video
  if (!texts && (m = K.match(/^(?:نحي|فسخ|قص|امسح|احذف|شيل)(?:لي)? (?:ال)?(اول|اخر|لخره?|جمله|كلمه)(?: (?:ال)?(جمله|كلمه|حاجه))?(?: (?:ال)?(اولي|اخيره|لخره|لخرانيه|لولي))?(?: (?:قلتها|اللي قلتها|نقولها|في الكلام|من الكلام))?$/)) && /جمله|كلمه/.test(K) && (/^(?:اول|اخر)$/.test(m[1]) || m[3])) return { k: "edge", end: /اخر|لخر|اخير/.test(`${m[1]} ${m[3] || ""}`), one: /كلمه/.test(K) };
  // «وين قلت ...», «في أنا ثانية قلت»
  if ((m = k.match(new RegExp(`^(?:وين|فين|وقتاش|في انا (?:ثانيه|وقت|دقيقه)|قداش) (${V}) (?=\\S)`)))) { const q = cleanQ(quoted || after(tidy, count(m[0]))); if (q) return { k: "go", q }; }
  // «زوم على كلمة القهوة», «صوت كاشير مع كلمة خمسة»
  if ((m = tidy.match(/^(\S.*?)\s+(?:على|علي|فوق|مع|في|عند)\s+(?:ال)?(?:كلمة|كلمه|جملة|جمله)\s+(\S.*)$/)) && /(?:زوم|قرب|كبر|ملصق|ايموجي|صوت|موثر|تصويره|صوره|فلاش|رجه|لمعه|zoom|emoji|\p{Extended_Pictographic})/u.test(plain(m[1]) + m[1]) && !/(?:لون|كتابه|بال(?:احمر|اصفر|اخضر|ازرق))/.test(plain(m[1]))) { const q = cleanQ(quoted || m[2]).replace(/ (?:كل مرة|ديما|برك)$/, ""); if (q && q.length < 60) return { k: "at", q, rest: m[1], all: /كل مرة|ديما/.test(m[2]) }; }
  // «... وقت اللي نقول السعر»: something at the moment of a word
  if ((m = k.match(SAID))) {
    const n0 = count(k.slice(0, m.index)), n1 = n0 + count(m[0]), pre = cleanQ(tidy.split(" ").slice(0, n0).join(" ")), post = tidy.split(" ").slice(n1).join(" "), c = m[1], p = plain(pre); let q = cleanQ(quoted && post.includes(quoted) ? quoted : post), rest = pre, all1 = /^كل /.test(c) || /(?:^| )كل (?:مره|وقت)$/.test(p) || /(?:كل مره|ديما|الكل)$/.test(plain(q)); q = q.replace(/ (?:كل مرة|ديما|برك|بركة|فقط)$/, ""); if (c === "اللي" && !p && !/^(?:نحي|قص|خلي)/.test(K)) return null;
    if (!pre || /^(?:نحب|حبيت|و|توا)$/.test(p)) { const cut = q.match(/^(.+?)\s*[،,:]\s*(.+)$/) || q.match(/^(.+?)\s+((?:حط|زيد|اكتب|كبر|كبّر|اعمل|دير|قرب|قرّب|نقص|نقّص|علي|علّي|ركب|ركّب|بدل|بدّل|سكت|سكّت|نحي|نحّي|قص|قصّ)(?:لي|ها|و)?(?:\s.+|$))/); if (!cut) return null; q = cleanQ(cut[1]); rest = cleanQ(cut[2]); }
    if (!q && rest && /(?:ها|هم|ه|و)$/.test(m[2].trim())) { q = cleanQ(quoted || rest.replace(/^\s*(?:نحب\s+)?(?:[ات]?كت[بّ]+(?:لي)?|حط(?:لي)?|زيد(?:لي)?)\s+/, "").replace(/\s+(?:كبير|كبيرة|كبار|صغير|صغيرة|بال\S+|في الوسط|لفوق|لوطى|فوق|تحت)(?=\s|$)/g, "").replace(/^(?:كلمة|جملة)\s+/, "")); if (/^(?:[ات]?كت[بّ]+(?:لي|ها|هم|و)?|.*كلام.*|الجمل|الجملة|كل شي|كل كلمة|كلمة كلمة|اللي)$/.test(q)) return null; if (q) return { k: "at", q, rest, all: all1 }; }      // «اكتب 5 دينارات وقت اللي نقولها»
    const r = plain(rest).replace(/^(?:نحب|حبيت|توا|باهي|طيب) /, ""); q = q.replace(/^(?:كلمة|كلمه|جملة|على|علي|عن)\s+(?=\S)/, ""); if (!q || q.length > 90) return null; if (/^(?:عليه|عليها|عليهم|فيه|فيها|واحد|حد|شكون|باش|هو|هي|هما|موافق|(?:في )?(?:ال)?(?:فيديو|مقطع|لقطة|لقطه)|في الفيديو)$/.test(plain(q)) || /مكتوب|يبان|يتكتب/.test(plain(q)) && /^اللي$/.test(c) || /^(?:نحب|حبيت)? ?كلام /.test(r) || /يتكتب|مكتوبه? /.test(r) && c === "كي" && !/اكتب/.test(r)) return null; q = q.replace(/\s+(?:و?حتى )?(?:لل?آخر|للاخر|لل?لخر|لللخر|للآخر)$/, ""); const it = /^(?:ها|هم|هذا|هذي|هاذي|كلمه|شي)$/.test(plain(q)); if (it && !/اكتب/.test(r)) return null;
    if (/ من$/.test(r) && DEL.test(r)) return { k: "from", q }; if (/^من |^لوين$/.test(c) && DEL.test(r + " ")) return { k: "from", q }; if (c === "بعد ما" && DEL.test(r + " ") && /(?:كل|اللي|الباقي|شي)/.test(r)) return { k: "from", q, past: true }; if (c === "قبل ما" && DEL.test(r + " ")) return { k: "until", q }; if (/^(?:حتي|لين)$/.test(c) && DEL.test(r + " ")) return { k: "until", q };
    if (KEEPV.test(r + " ") || /^(?:خلي|خليلي)(?: كان| برك)?$/.test(r) || /^(?:خلي|اعطيني|هات)$/.test(r) && /برك|فقط/.test(K)) return { k: "keep", q }; if (DEL.test(r + " ") && r.split(" ").length < 5 && !/(?:موسيقي|كتابه|تصويره|صوت|خلفيه|لون|ملصق|ايموجي)/.test(r)) return { k: "cut", q, word: /كلمه|كلمات/.test(r) }; if (GO.test(r + " ") && /^\S+(?: (?:لي|ال)?(?:فيديو|خط|مباشره|ديراكت|طول|وين|البلاصه|بلاصه|ثانيه|كي|هوني|لل?وقت|للحظه|لحظه|المقطع|مقطع))*$/.test(r) || !pre && !rest) return { k: "go", q };
    if (/^(?:ابدا|ابداه|ابداها|نبداو|حط|حطلي|قدم)(?: (?:ال)?(?:فيديو|مقطع|جمله|كلام|طرف))?$/.test(r) && /^(?:وين|المقطع|الجمله|البلاصه|الكلام|اللي)/.test(c)) return { k: "order", l: [q] };
    if (/^(?:اعمل|دير|حط|زيد)?(?:لي)? ?(?:ال)?(?:مونتاج|فيديو)$/.test(r)) return null; return r ? { k: "at", q, rest, all: all1, it, past: c === "بعد ما", before: c === "قبل ما" } : null;
  }
  // «خلّي كان السعر والعنوان», «نحّي الجملة متاع اليمن», «نحّي "..."»
  if ((m = K.match(/^(?:نحي|فسخ|قص|امسح|احذف|شيل)(?:لي)? (?:ال)?(?:جمله|كلمه|كلام|طرف|مقطع) (?:متاع |اللي فيها |اللي فيه |علي |اللي علي )/)) && !texts) { const q = cleanQ(quoted || after(tidy, count(m[0]))); if (q && !/^(?:الفيديو|الموسيقى|الأول|الاول|الآخر|اللخر)$/.test(q)) return { k: "cut", q, soft: true, word: /كلمه/.test(m[0]) }; }
  if (quoted && DEL.test(K + " ") && !/كتابه|نص|مكتوب/.test(K)) return { k: "cut", q: quoted, soft: true }; if (!texts && (m = K.match(/^(?:نحي|فسخ|قص|امسح|احذف)(?:لي)? (?:كل )?(?:ال)?كلم(?:ه|ات) (?=\S)/))) { const q = cleanQ(after(tidy, count(m[0]))); if (q) return { k: "cut", q, word: true, soft: true }; }
  if ((m = K.match(/^(?:خلي|خليلي|احتفظ|سيب|اعطيني)(?:لي)? (?:كان|غير|بس) (?:ب?(?:ال)?(?:كلام|جمله|طرف|مقطع|جمل) )?(?:علي |متاع |اللي علي |اللي فيها )?(?=\S)/))) { const q = cleanQ(quoted || after(tidy, count(m[0]))); if (q && !/مشهد|لقطة|تصاور|\d|كتابة|موسيقى|صوت|^(?:ال)?(?:نصّ?|مقطع|أول|اول|آخر|اخر|لخر|ثاني|ثالث)(?=\s|$)|تصويرة|فيديو|لقطات|وجهي|واضح|موسيقي|مزيكا|كلامي?$|كلام و/.test(q)) return { k: "keep", q, soft: true }; }
  // the order of what is said: «ابدا بالسعر ومبعد أهلا بيكم»
  if ((m = K.match(/^(?:نحب )?(?:ابدا|ابداه|ابداها|نبداو|خلي(?:ه|ها)? (?:ي|ت)بدا) (?:ب|من )/)) && !/\d|#|ثانيه|دقيقه|تصوير|لقط|فيديو|مشهد|موسيق|انترو|عنوان مكتوب/.test(K)) { const l = after(tidy, count(m[0].replace(/ب$/, ""))).split(/\s*(?:[،,]|ومبعد|و مبعد|مبعد|وبعد|ثم|بعدها|وبعدها)\s*/).map(x => cleanQ(x).replace(/^(?:ب(?=ال)|بـ|ب )/, "")).filter(Boolean); if (l.length && !/^(?:جديد|اليوم|الأول|الاول|اللول|الصفر|غدوة|توّا|هوني|وين)/.test(l[0])) return { k: "order", l, soft: true }; }
  if (!texts && (m = tidy.match(/^(?:حطّ?|هزّ?|قدّ?م|جيب|خلّ?ي)(?:لي)?\s+(.{2,40}?)\s+(?:في|لل?)\s*(?:ال)?(?:أول|اول|لول|بداية)(?:\s+(?:الفيديو|الكلام))?$/)) && !/تصوير|لقط|فيديو|مشهد|موسيق|كتاب|عنوان|لوغو|صوت|ملصق|مقطع|انترو|\d/.test(m[1])) return { k: "order", l: [cleanQ(m[1])], soft: true };
  if ((m = K.match(/^(?:نحب |خلي )?(?:ال)?(?:فيديو|كلام|مونتاج)? ?(?:ي|ت|ن)?بدا(?:و)? (?:ب|من )/)) && !/\d/.test(K)) { const q = cleanQ(after(tidy, count(m[0].replace(/ب$/, "")))).replace(/^ب(?=ال)/, ""); if (q && !/^(?:جديد|الأول|الاول|اللول|الصفر)/.test(q)) return { k: "order", l: q.split(/\s*(?:[،,]|و?مبعد|وبعد|ثم)\s*/).filter(Boolean), soft: true }; }
  if ((m = tidy.match(/^(?:بدّ?ل\s+)?(?:ال)?(?:ترتيب|الترتيب)\s*:?\s*(.{2,40}?)\s+قبل[،,]?\s+(?:و\s*)?(?:(?:وبعد|بعد|مبعد|ومبعد|من بعد|وبعدها)\s+)?(.{2,40})$/))) return { k: "order", l: [cleanQ(m[1]), cleanQ(m[2])], soft: true };
  if (!texts && (m = tidy.match(/^(?:حطّ?|هزّ?|جيب|رجّ?ع|خلّ?ي)(?:لي)?\s+(.{2,40}?)\s+(قبل|بعد|مورا|ورا)\s+(.{2,40})$/)) && !/تصوير|لقط|فيديو|مشهد|موسيق|كتاب|عنوان|لوغو|صوت|ملصق|مقطع|\d/.test(m[1] + m[3])) return { k: "order", l: [cleanQ(m[1])], near: cleanQ(m[3]), late: m[2] !== "قبل", soft: true };
  return null;
}
