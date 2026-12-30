// 🧑‍🎨 10.2 the workshop inside the talk of the editor: a picture's subject is cut out, gets another place behind it and moves by itself; a picture is repaired, changed,
// cleaned, set moving; pictures and music are made by the free makers (server/atelier.py). The person sees before and after, and one tap takes it back.
// D: the editor (js/studio.js), as little of it as is needed here
import * as Back from "./backdrop.js";
import * as Puppet from "./puppet.js";
import { plain } from "./library.js";
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), r3 = v => Math.round(v * 1000) / 1000, el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const canvas = (w, h) => { const c = el("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; }, blobOf = (c, type = "image/jpeg", q = .93) => new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(new Error("التصويرة ما تكتبتش")), type, q));

// ------------------------------------------------------------------ what is asked
const PIC = "(?:تصوير|صور|فوتو|photo|picture|image)\\w*|(?:ال)?(?:تصويره|تصاور|صوره|صور)", isPic = t => new RegExp(PIC).test(t);
const MAKE = "(?:اعمل|اصنع|الف|لحن|ولد|اخلق|خرج|هات|نحب|حب|make|create|generate|compose)(?:لي|لنا|ولي|ها|و)?";
const rest = (text, re) => String(text).replace(/[\u064B-\u0652\u0640]/g, "").match(re)?.[1]?.trim() || "";
// has: { image: the piece on the screen is a picture, pup: it has a subject that was cut out, clips: how many pieces }
export function wants(text, has = {}) {
  const t = plain(text).trim(); if (!t || t.length > 420) return null; const life = Puppet.said(t), ask = /[؟?]\s*$/.test(t) || /^(?:كيفاش|علاش|شنوه|شنو|وين|وقتاش|قداش)/.test(t); if (ask) return null;
  // music, with or without somebody singing
  if (new RegExp(`^${MAKE}\\s+(?:.{0,14}\\s)?(?:موسيقي|غنايه|غناء|اغنيه|بيت|لحن|music|song|beat)`).test(t) && !/فيديو|كليب|فيلم|من التلفون|من المكتبه/.test(t)) return { k: "music", text, voice: /غنايه|غناء|اغنيه|song|sing|كلمات|تتغني/.test(t) };
  // a new picture that is to move at once: «ولّد تصويرة قطوس وحرّكها»
  const mv = t.match(/^(?:اعمل|ارسم|ولد|اخلق|خرج|صور|draw|generate)(?:لي)?\s+(.+?)\s+و\s?(?:بعد\s+)?(?:حرك|خلي|رد)(?:ها|و|ه|هم)?(?:\s|$)(.*)$/); if (mv && !/فيديو|فيلم/.test(mv[1])) return { k: "whole", text: rest(text, /^\S+\s+([\s\S]+?)\s+و\s?(?:بعد\s+)?(?:حرّ?ك|خلّ?ي|ردّ?)/).replace(/^(?:لي\s+)?(?:تصويرة|صورة)\s+(?:متاع\s+)?/, "") || mv[1], pup: life };
  if (!has.image && !has.pup) return null;
  if (/(?:حرك|رد|اعمل|خلي).{0,24}(?:بال ?ai|بالذكاء|بالاي اي|ai\b|بالـ ?ai)/.test(t) && !/صوت|كلام|كتابه/.test(t)) return { k: "video", text: rest(text, /(?:بال\s?AI|بالـ\s?AI|بالذكاء(?: الاصطناعي)?)\s*[:،,]?\s*([\s\S]*)$/i) };
  const bg = /خلفي|باكغراوند|بكغراوند|background/.test(t);
  if (bg) {
    if (/ضباب|بلور|blur|مظلم|ابيض واكحل/.test(t) && !has.pup) return null;
    if (/(?:رجع|عاود).{0,18}(?:خلفي|الاصلي)/.test(t)) return has.pup ? { k: "back", own: true } : null;
    const w = rest(text, /(?:ال)?خلفي[ّ]?(?:ة|تها|تو|ه|ت)?\S*\s+(?:متاع(?:ها|و)?\s+)?(?:و\s?(?:حطّ?|زيد)\s+)?(?:ب|بـ|تكون|تولّ?ي|تولي|الى|إلى|ل)?\s*([\s\S]{2,120})$/).replace(/^(?:و(?=حر|خل)|من التصويرة|متاعها|متاعو|بال)\s*/, "").trim(), cut = /قص|نحي|فسخ|اقلع|من غير|بلا|remove|cut/.test(t), move = /(?:و\s?)?(?:حرك|خلي)/.test(plain(w));
    const words = move ? w.replace(/\s*(?:^|[\s،,])و?\s?(?:حرّ?ك|خلّ?ي)[\s\S]*$/, "").trim() : w, named = plain(words).split(/\s+/).length < 4 ? Back.named(plain(words)) : ""; return { k: has.pup ? "back" : "cut", ...(words.length > 1 && !/^(?:متاع|من |و$)/.test(words) && (named ? { place: named } : { words }) || cut && !has.pup && { own: true }), ...(life && { pup: life }) };
  }
  if (/(?:قص|افصل|اقلع|طلع).{0,16}(?:تصويره|صوره|شخص|بطل|قطوس|منتج|حاجه|وحدها|وحدو)/.test(t) && !/فيديو|مقطع|ثانيه|دقيقه/.test(t)) return { k: "cut", own: true, ...(life && { pup: life }) };
  // a big word between the subject and its place: «اكتب عرض خاص وراها»
  { const m = t.match(/^(?:اكتب|حط|زيد)(?:لي)?\s+(?:(?:كلمه|كتابه|عنوان)\s+)?(.+?)\s+(?:من\s+)?(?:ورا(?:ها|ه|هم)?|خلف(?:ها|ه|هم)?)(?:\s+(\S.*))?$/); if (m && !/شخص|راجل|مرا|وجه|كتابه|كلام/.test(m[2] || "")) { const w = rest(text, /^\S+\s+(?:(?:كلمة|كتابة|عنوان)\s+)?([\s\S]+?)\s+(?:من\s+)?(?:ور[اّ]+ء?|خلف)/).replace(/^[«"':\s]+|[»"'\s]+$/g, ""); if (w) return { k: "word", text: w }; } }
  if (life && (has.pup || /حرك|خلي|رد|تصوير|صوره|وحدها|وحدو/.test(t)) && !/كتابه|كلام|عنوان|كاميرا|لوغو/.test(t)) { const at = t.match(/(?:^| )(?:في|علي|وسط) (?:ال)?(\S+(?: \S+)?)$/)?.[1], place = at && !/هوا/.test(at) ? Back.named(at) : ""; return has.pup ? { k: "life", pup: life, ...(place && { place }) } : { k: "cut", pup: life, ...(place ? { place } : { own: true }) }; }
  if (/^(?:حرك|حركها|حركو)(?:ها|و)?\s*(?:وحدها|وحدو|من غير خلفيتها|التصويره وحدها)/.test(t)) return { k: "cut", own: true };
  if (/صلح|سقم|ريبار|repair|fix|غلط/.test(t) && (isPic(t) || /يد|صوابع|وجه|عين|فم|ساق|hand|face/.test(t)) && !/فيديو|كلام|كتابه|صوت|مونتاج|الوان|ضو/.test(t)) return { k: "repair", text };
  if (/(?:ب|في|من|علي|على)\s?(?:ال)?(?:تصويره|صوره|photo|picture)|^(?:عدل|بدل في) (?:ال)?(?:تصويره|صوره)/.test(t) && /^(?:زيد|حط|بدل|رد|خلي|نحي|فسخ|امسح|عدل|اكتب|لون|change|add|remove|make)/.test(t)) {
    if (/^اكتب|^(?:زيد|حط) (?:كتابه|كلمه|عنوان|موسيقي|صوت|فيديو|مؤثر|موثر|تصويره)/.test(t) || /فوق (?:ال)?(?:تصويره|صوره)/.test(t)) return null; return { k: "edit", text };
  }
  return null;
}

// ------------------------------------------------------------------ the picture's files
const size = m => ({ w: m.img?.width || m.w, h: m.img?.height || m.h });
async function photo(m, most = 1600) { const { w, h } = size(m), k = Math.min(1, most / Math.max(w, h)), c = canvas(w * k, h * k); c.getContext("2d").drawImage(m.img, 0, 0, c.width, c.height); return blobOf(c); }
// the subject alone, cut to its own box; and the mask of where it stood
async function pieces(blob, box) {
  const im = await createImageBitmap(blob), [x0, y0, x1, y1] = [Math.max(0, Math.floor(box[0] * im.width) - 3), Math.max(0, Math.floor(box[1] * im.height) - 3), Math.min(im.width, Math.ceil(box[2] * im.width) + 3), Math.min(im.height, Math.ceil(box[3] * im.height) + 3)], c = canvas(x1 - x0, y1 - y0); c.getContext("2d").drawImage(im, -x0, -y0);
  const m = canvas(im.width, im.height), g = m.getContext("2d"); g.drawImage(im, 0, 0); g.globalCompositeOperation = "source-in"; g.fillStyle = "#fff"; g.fillRect(0, 0, m.width, m.height); g.globalCompositeOperation = "destination-over"; g.fillStyle = "#000"; g.fillRect(0, 0, m.width, m.height);
  return { cut: await blobOf(c, "image/webp", .95), canvas: c, mask: await blobOf(m, "image/png"), box: [x0 / im.width, y0 / im.height, x1 / im.width, y1 / im.height], w: im.width, h: im.height };
}
// without the server: a person can be cut out by the phone itself
async function here(D, m) {
  const { w, h } = size(m), k = Math.min(1, 1100 / Math.max(w, h)), W = Math.round(w * k), H = Math.round(h * k); await D.Who.load(); const q = D.Who.person(m.img, W, H, "lift" + m.id, 0, false, true); if (!q) return null; const c = canvas(W, H); c.getContext("2d").drawImage(q, 0, 0, W, H);
  const d = c.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, W, H).data; let x0 = W, y0 = H, x1 = 0, y1 = 0, n = 0; for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) if (d[(y * W + x) * 4 + 3] > 40) { n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } if (n * 4 < W * H * .02 || n * 4 > W * H * .93) return null;
  return { blob: await blobOf(c, "image/png"), box: [x0 / W, y0 / H, Math.min(1, (x1 + 2) / W), Math.min(1, (y1 + 2) / H)], stands: y1 > H - 8 };
}
// how much of its foot was cut by the edge of the photo: a cup that only touches it stands on its own, a person cut at the waist does not
function base(c) { const d = c.getContext("2d", { willReadFrequently: true }).getImageData(0, Math.max(0, c.height - 3), c.width, 1).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 128) n++; return n / c.width; }
export async function lift(D, m, signal) {
  if (m.lift) return m.lift; let r = null, why = null; if (await D.S.ensureId().catch(() => false)) try { r = await D.S.lift(await photo(m), signal); if (!r) return null; } catch (e) { if (signal?.aborted) throw e; why = e; }
  if (!r) { try { r = await here(D, m); } catch { r = null; } if (!r) throw why || new Error("السرفار ما جاوبش، والتلفون وحدو يقصّ كان الأشخاص."); r.phone = true; }
  const q = await pieces(r.blob, r.box); return m.lift = { ...q, stands: r.box[3] > .985 && base(q.canvas) > .5, phone: r.phone, touch: r.box[2] > .985 ? 1 : r.box[0] < .015 ? -1 : 0 };
}

// ------------------------------------------------------------------ the layers
const pupOf = (D, c) => D.P().over.find(o => o.pup && o.of === c.id) || null;
export const near = D => { const P = D.P(), s = P.over.find(o => o.id === D.sel() && o.pup); if (s) return s; const c = D.clip("image"); return c && pupOf(D, c) || P.over.find(o => o.pup && D.T() >= o.at && D.T() < o.at + o.d) || null; };
export const sceneOf = (D, o) => D.P().clips.find(c => c.id === o.of) || D.at(o.at + .05);
// where the subject stands in a new place: big, on the floor, its cut side hidden by the side of the page
function stand(D, L, place) {
  const [W, H] = D.page(), a = L.canvas.width / L.canvas.height, q = Back.PLACES[place] || {}, hh = Math.min(H * (L.stands ? .66 : place === "podium" ? .44 : .52), W * (L.touch ? .92 : place === "podium" ? .7 : .8) / a), w = hh * a, foot = L.stands ? H * 1.015 : q.air ? H * .66 : H * (q.stand || .83);
  return { x: r3((L.touch > 0 ? W * 1.015 - w / 2 : L.touch < 0 ? w / 2 - W * .015 : W / 2) / W), y: r3((foot - hh / 2) / H), s: r3(w / W) };
}
const same = (D, L, m) => { const [W, H] = D.page(), { w, h } = size(m), s = Math.max(W / w, H / h), [x0, y0, x1, y1] = L.box; return { x: r3(((W - w * s) / 2 + (x0 + x1) / 2 * w * s) / W), y: r3(((H - h * s) / 2 + (y0 + y1) / 2 * h * s) / H), s: r3((x1 - x0) * w * s / W) }; };
// a subject that the photo itself cuts at its foot must not leave the floor
const GROUND = ["still", "breathe", "sway", "wind", "dance", "pulse", "hero"];
export function lively(L, want, own, place) { const p = { k: "breathe", in: own ? "none" : "pop", a: 1, sh: L.stands || own ? "" : "floor", ...(Back.PLACES[place]?.air && { k: "float", sh: "" }), ...want }; if (L.stands && !GROUND.includes(p.k)) { p.k = p.k === "jump" ? "dance" : "sway"; p.held = 1; } if (!Puppet.LIVES[p.k]) p.k = "breathe"; if (Puppet.LIVES[p.k].shine && p.shine == null) p.shine = 1; return p; }
// the light of a place, as it falls on what stands in it: a colour that its picture is multiplied by; none when the place is bright and without a colour
export function lightOf(img) {
  const c = canvas(24, 24), g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0, 24, 24); const d = g.getImageData(0, 0, 24, 24).data, s = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) for (let j = 0; j < 3; j++) s[j] += d[i + j]; const a = s.map(v => v / 576 / 255), M = Math.max(...a, .02), L = a[0] * .3 + a[1] * .59 + a[2] * .11, dim = 1 - .3 * clamp((.42 - L) / .42), t = a.map(v => Math.round(255 * dim * (1 - .3 * (1 - v / M)))); return Math.min(...t) > 247 ? "" : `rgb(${t.join(",")})`;
}
async function placed(D, L, m, w, step, signal) {
  const [W, H] = D.page(), name = (k, n) => ({ k, n });
  if (w.own) { step("نكمّلو الخلفية من وراها"); if (!L.phone || await D.S.ensureId().catch(() => false)) try { const b = await D.S.behind(await photo(m), L.mask); return { m: await D.addMedia(b, "خلفية " + (m.name || "")), ...name("own", "الخلفية متاعها هي، معبّية من وراها") }; } catch (e) { if (signal?.aborted) throw e; } }
  if (w.m) return { m: w.m, ...name("mine", "الخلفية متاعك") };
  if (w.words) {
    step(`نجيبو خلفية ${w.words.slice(0, 40)}`); try { const r = await D.S.make("picture", { text: `خلفية فارغة بلا أشخاص ولا حيوانات، بلاصة نحطّو قدّامها حاجة: ${w.words}`, ratio: D.P().ratio }, s => step(s.stage || "نرسمو الخلفية", s.p), signal); return { m: await D.addMedia(r.blob, "خلفية " + w.words), ...name("made", `خلفية «${w.words}» مرسومة جديدة`) }; } catch (e) { if (signal?.aborted) throw e; }
    try { const q = await D.free(w.words); if (q) return { m: q, ...name("free", `خلفية «${w.words}» من تصويرة مجانية`) }; } catch {}
  }
  const k = w.place || "studio", c = canvas(W, H); Back.paint(c.getContext("2d"), W, H, k, Back.toneOf(L.canvas), w.seed || 7); return { m: await D.addMedia(await blobOf(c, "image/jpeg", .94), "خلفية " + Back.PLACES[k].n), ...name(k, `خلفية ${Back.PLACES[k].n}${w.words ? ` (ما لقيتش «${w.words}» توّا)` : ""}`) };
}
// the piece becomes two layers: the place, and the subject that lives in front of it
export async function cut(D, c, w = {}, step = () => {}, signal) {
  const m = D.media.get(c.m); step("نقصّو التصويرة من خلفيتها"); const L = await lift(D, m, signal); if (!L) throw new Error("ما لقيتش في التصويرة حاجة واضحة نقصّها وحدها.");
  const b = await placed(D, L, m, w, step, signal), own = b.k === "own", s = await D.addMedia(L.cut, "مقصوصة " + (m.name || "")), pup = { ...lively(L, w.pup, own, b.k), ...(!own && { tint: lightOf(b.m.img) }) }, [t0, t1] = D.span(c); s.stands = L.stands; let o;
  D.edit(() => { const P = D.P(), old = pupOf(D, c); if (old) P.over.splice(P.over.indexOf(old), 1); for (const k of ["live", "fz", "bg", "wear", "hd", "track", "key"]) delete c[k]; c.m = b.m.id; c.zoom = own ? "none" : "in"; c.fit = "fill"; o = { id: D.uid(), m: s.id, at: t0, d: t1 - t0, ...(own ? same(D, L, m) : stand(D, L, b.k)), pup, of: c.id, was: m.id, ...(L.stands && { low: 1 }), ...(L.touch && { side: L.touch }) }; P.over.push(o); D.select(o.id); });
  return { o, back: b, pup };
}
// another place behind a subject that is out already
export async function back(D, o, w, step = () => {}, signal) {
  const c = sceneOf(D, o), was = D.media.get(o.was), cutM = D.media.get(o.m); if (!c) throw new Error("ما لقيتش المقطع متاعها."); let L = was?.lift; if (!L) { if (w.own && was) L = await lift(D, was, signal); if (!L) { const q = canvas(cutM.img.width || cutM.w, cutM.img.height || cutM.h); q.getContext("2d").drawImage(cutM.img, 0, 0); L = { canvas: q, stands: !!o.low, touch: o.side || 0 }; } }
  if (w.own && !was) throw new Error("التصويرة الأصلية ما عادش موجودة."); const b = await placed(D, L, was || cutM, w, step, signal);
  D.edit(() => { const own = b.k === "own"; c.m = b.m.id; c.fit = "fill"; c.zoom = own ? "none" : "in"; if (own) Object.assign(o, same(D, L, was)); else if (!o.placed || w.place) Object.assign(o, stand(D, L, b.k)); o.placed = 1; own ? delete o.pup.tint : o.pup.tint = lightOf(b.m.img); o.pup.sh = own || L.stands || Back.PLACES[b.k]?.air ? "" : "floor"; }); D.moved?.(o); return b;
}
export function live(D, o, pup) { let p; D.edit(() => { p = o.pup = { ...o.pup, ...pup }; delete p.held; if (o.low && !GROUND.includes(p.k)) { p.k = p.k === "jump" ? "dance" : "sway"; p.held = 1; } if (pup.k && Puppet.LIVES[p.k].shine) p.shine = 1; }); return p; }

// ------------------------------------------------------------------ before and after
export async function beside(D, a, b) {
  const f = el("div", "ba"), box = el("div", "ba-p"), i = el("img"), j = el("img"), l = el("i"), r = el("input"); i.src = URL.createObjectURL(a); j.src = URL.createObjectURL(b); i.alt = "قبل"; j.alt = "بعد"; await Promise.all([i, j].map(x => x.decode().catch(() => {}))); for (const x of [i, j]) URL.revokeObjectURL(x.src); const k = j.naturalWidth / (j.naturalHeight || 1) || 1, h = Math.min(innerHeight * .27, (Math.min(innerWidth, 440) - 48) / k); box.style.width = Math.round(h * k) + "px"; box.style.height = Math.round(h) + "px";
  r.type = "range"; r.min = 0; r.max = 100; r.value = 50; r.setAttribute("aria-label", "جرّ باش تشوف قبل وبعد"); const go = () => box.style.setProperty("--c", r.value + "%"); r.oninput = go; go(); box.append(i, j, l, el("b", "ba-1", "قبل"), el("b", "ba-2", "بعد"), r); f.append(box); D.ag.put(f); return f;
}

// ------------------------------------------------------------------ the finger says where: the place is painted, and the answer is a mask of the same size
export function finger(img, title = "لوّن بصبعك على البلاصة") {
  return new Promise(done => {
    const { width: w, height: h } = img, k = Math.min(1, 1024 / Math.max(w, h)), W = Math.round(w * k), H = Math.round(h * k), root = el("div", "fg"), top = el("header"), x = el("button", "ib", "✕"), ok = el("button", "cta", "كمّل"), un = el("button", "chip", "من جديد"), stage = el("div", "fg-s"), c = canvas(W, H), m = canvas(W, H), g = c.getContext("2d"), q = m.getContext("2d"), foot = el("footer"), r = el("input"); let any = false, last = null;
    r.type = "range"; r.min = 2; r.max = 16; r.value = 6; r.setAttribute("aria-label", "قدّاش عريض الصبع"); x.setAttribute("aria-label", "سكّر"); ok.disabled = true; const paint = () => { g.globalAlpha = 1; g.drawImage(img, 0, 0, W, H); g.globalAlpha = .55; g.drawImage(m, 0, 0); g.globalAlpha = 1; };
    const end = v => { root.remove(); done(v); }, at = e => { const b = c.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * W, (e.clientY - b.top) / b.height * H]; }, dab = p => { q.strokeStyle = q.fillStyle = "#ff3b5c"; q.lineCap = q.lineJoin = "round"; q.lineWidth = r.value / 100 * W * 1.6; q.beginPath(); q.moveTo(...(last || p)); q.lineTo(p[0] + .01, p[1]); q.stroke(); last = p; any = true; ok.disabled = false; paint(); };
    c.onpointerdown = e => { c.setPointerCapture(e.pointerId); last = null; dab(at(e)); }; c.onpointermove = e => { if (last && e.buttons) dab(at(e)); }; c.onpointerup = c.onpointercancel = () => { last = null; }; un.onclick = () => { q.clearRect(0, 0, W, H); any = false; ok.disabled = true; paint(); }; x.onclick = () => end(null);
    ok.onclick = async () => { if (!any) return; const o = canvas(W, H), z = o.getContext("2d"); z.drawImage(m, 0, 0); z.globalCompositeOperation = "source-in"; z.fillStyle = "#fff"; z.fillRect(0, 0, W, H); z.globalCompositeOperation = "destination-over"; z.fillStyle = "#000"; z.fillRect(0, 0, W, H); end(await blobOf(o, "image/png")); };
    top.append(x, el("b", "", title), ok); foot.append(un, r); stage.append(c); root.append(top, stage, foot); document.body.append(root); paint(); window.__fg = end;
  });
}

// ------------------------------------------------------------------ in the talk
const LIFE = [["تنطّ", "jump"], ["تشطح", "dance"], ["تعوم في الهوا", "float"], ["تدور", "turn"], ["بطل الإشهار", "hero"]];
const bad = (e, sig) => sig?.aborted ? "بطّلتها." : /[\u0621-\u064a]/.test(e.message || "") ? e.message : "ما نجّمتش نعملها توّا. عاود جرّب، ولا بتصويرة أخرى.";      // what a machine says stays with the machine
export async function run(D, w, text = "") {
  const { ag } = D, quit = new AbortController(), sig = quit.signal, step = (t, p) => ag.step(t, p > .02 ? p : undefined), say = t => { D.log("", t); ag.keep(t, true); }; ag.wait(true, () => quit.abort()); D.hold(true); let next = null, held = null;
  try {
    if (w.k === "music") { next = await music(D, w, step, sig, say); return; }
    let c, o = near(D);
    if (w.k === "whole") { const f = await picture(D, w.text, step, sig); c = await D.put(f.blob, w.text.slice(0, 40)); if (!c) return; w = { k: "cut", own: true, ...(w.pup && { pup: w.pup }) }; o = null; }
    else c = o ? sceneOf(D, o) : D.clip("image"); if (!c && !o) return void say("حطّ تصويرة قبل، ومبعد نعملها.");
    if (w.k === "life" && o && w.place) await back(D, o, w, step, sig); if (w.k === "life" && o) { const p = live(D, o, w.pup); say(`ولّات ${Puppet.nameOf(p)}.${p.held ? " التصويرة مقصوصة من لوطى، على هذاكا خلّيتها لاصقة في القاعة." : ""}`); D.glance(o.at, Math.min(4, o.d)); next = lives(D, o); return; }
    if (w.k === "back" && o) { const b = await back(D, o, w, step, sig); say(`بدّلت الخلفية: ${b.n}.`); D.glance(o.at, 2.5); next = places(D, o); return; }
    if (w.k === "word") { if (!o) o = (await cut(D, c, { own: true }, step, sig)).o; D.word(o, w.text); say(`كتبت «${w.text}» وراها، والحاجة واقفة قدّام الكلمة.`); D.glance(o.at, Math.min(4, o.d)); next = lives(D, o).slice(0, 4); return; }
    if (w.k === "cut" || w.k === "back" || w.k === "life") { const r = await cut(D, c, { ...w, ...(!w.words && !w.place && !w.m && { own: true }) }, step, sig); say(`قصّيتها من خلفيتها وولّات طبقة وحدها. ${r.back.n}، وهي ${Puppet.nameOf(r.pup)}.`); D.glance(r.o.at, Math.min(4, r.o.d)); next = [...lives(D, r.o).slice(0, 3), ["بدّل الخلفية", () => { D.buttons(places(D, r.o)); }]]; return; }
    // the picture itself changes: the piece, or the subject when that is what is chosen
    const m = D.media.get(o && !D.clip("image") ? o.was || c.m : c.m), src = await photo(m);
    if (w.k === "video") { const r = await D.S.make("video", { photo: src, text: w.text || "", ratio: D.P().ratio, secs: 5 }, s => step(s.stage || "نحرّكو التصويرة", s.p), sig), v = await D.addMedia(r.blob, "تتحرّك " + (m.name || "")); D.edit(() => { for (const k of ["live", "fz", "zoom"]) delete c[k]; c.zoom = "none"; c.m = v.id; c.in = 0; c.out = v.dur; }); say("ولّات فيديو تتحرّك فيه وحدها."); D.glance(D.span(c)[0], 4); next = [["رجّع التصويرة", () => D.undo(), true]]; return; }
    const r = await D.S.make(w.k, { photo: src, text: w.k === "repair" ? "" : w.text || text, ...(w.mask && { mask: w.mask }) }, s => step(s.stage || "نخدمو على التصويرة", s.p), sig), n = await D.addMedia(r.blob, m.name || "تصويرة"); if (n.w !== m.w && m.name) n.name = m.name;
    if (!r.did.length && w.k === "repair") { say(r.left.length ? `لقيت: ${r.left.join("، ")}. أما ما نجّمتش نصلّحها بلا ما نفسّد التصويرة. لوّن عليها بصبعك ونعاودو.` : "شفتها بالدقّة وما لقيت فيها حتى غلطة."); if (r.left.length) next = [["لوّن بصبعك", () => byHand(D, c, "edit")]]; return; }
    ag.wait(false); const card = await beside(D, src, r.blob); D.edit(() => { for (const x of D.P().clips) if (x.m === m.id) { x.m = n.id; delete x.live; } }); say(`${w.k === "repair" ? "صلّحت" : w.k === "erase" ? "فسّختها، وعبّيت بلاصتها" : "بدّلتها"}${r.did.length && w.k !== "erase" ? ": " + r.did.join("، ") : ""}.${r.left.length ? ` باقي: ${r.left.join("، ")}.` : ""}`);
    held = card; next = [["قصّها وحرّكها", () => D.ask("قص التصويرة من خلفيتها")], ["لوّن بصبعك وصلّح", () => byHand(D, c, "edit"), true], ["رجّع القديمة", () => D.undo(), true]];
  } catch (e) { say(bad(e, sig)); if (w.k === "music" && !sig.aborted) next = [["زيد موسيقى من عندنا", () => D.ask("زيد موسيقى " + text.replace(/^\S+\s+(?:موسيقى|غناية|أغنية)\s*/, "").slice(0, 60))]]; else if (/edit|erase/.test(w.k) && !sig.aborted && !w.mask && D.clip("image")) next = [["لوّن البلاصة بصبعك", () => byHand(D, D.clip("image"), w.k, w.text)]]; }
  finally { D.hold(false); ag.wait(false); if (next) D.buttons(next); if (held) ag.hold(held); D.changed(); }
}
export const lives = (D, o) => LIFE.filter(([, k]) => k !== o.pup.k && !(o.low && !GROUND.includes(k))).map(([n, k]) => [n, () => run(D, { k: "life", pup: { k } }), true]);
export const places = (D, o) => [...["podium", "pop", "sunset", "night", "garden"].map(k => [Back.PLACES[k].n, () => { D.select(o.id); run(D, { k: "back", place: k }); }, true]), ["تصويرة من عندي", () => D.pickBack(o)], ...(o.was ? [["الخلفية متاعها", () => { D.select(o.id); run(D, { k: "back", own: true }); }, true]] : [])];
// a picture from words: the free makers first, then the server's own painter
export async function picture(D, text, step, signal) { let first; try { return await D.S.make("picture", { text, ratio: D.P().ratio }, s => step(s.ahead ? `في الصف، قدّامك ${s.ahead}` : s.stage || "نرسمو", s.p), signal); } catch (e) { if (signal?.aborted || e.no) throw e; first = e; } try { return { blob: await D.S.draw(text, D.P().ratio, s => step(s.ahead ? `في الصف، قدّامك ${s.ahead}` : s.stage || "نرسمو", s.p), signal) }; } catch (e) { throw signal?.aborted || e.message ? e : first; } }
async function music(D, w, step, signal, say) {
  const all = D.total(), secs = clamp(all || 30, 8, 180), r = await D.S.make("music", { text: w.text, secs, voice: D.voiced() }, s => step(s.stage || "نلحّنو", s.p), signal), m = await D.addMedia(r.blob, (r.sung ? "غناية " : "موسيقى ") + w.text.slice(0, 28));
  if (!D.P().clips.length) { D.keepSound?.(m); D.ag.keep("", true); const a = el("audio"); a.controls = true; a.src = m.url || URL.createObjectURL(m.blob); D.ag.put(a); say("هاي حاضرة، اسمعها. زيد فيديو ولا تصاور ونركّبها عليهم."); return null; }
  D.edit(() => { const P = D.P(); P.audio = P.audio.filter(a => !a.music); P.audio.push({ id: D.uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, all), vol: r.sung ? .8 : .5, music: true }); }); say(`${r.sung ? "عملت غناية جديدة بكلماتها" : "عملت موسيقى جديدة على قدّ الفيديو"} وركّبتها.${r.lyrics ? `\n${r.lyrics.slice(0, 260)}` : ""}`); D.glance(0, 6);
  return [["وحدة أخرى", () => run(D, w)], ["نحّيها", () => D.undo(), true]];
}
export async function byHand(D, c, k = "edit", text = "") {
  const m = D.media.get(c.m); if (!m?.img) return; D.ag.close(); const mask = await finger(m.img, k === "erase" ? "لوّن على اللي باش يتفسّخ" : "لوّن على البلاصة اللي فيها الغلطة"); if (!mask) return; D.ag.open(); if (k === "erase") return run(D, { k, mask }); if (text) return run(D, { k, mask, text });
  D.log("", "شنوّة نعمل في البلاصة هذي؟ مثلاً: «صلّح اليد»، «ردّها حمراء»، «زيد وردة»."); D.expect(t => run(D, { k: "edit", mask, text: t }, t));
}
