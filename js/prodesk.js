// 🎛️ 9.0 the panels of the tools that a professional looks for: where and how clear a thing is with its keys, the colours one by one, the green sheet, a sound
// that rises and goes down, what comes out; the places that TikTok covers; and the person's own brand. Two rows each: what is changed, then by how much.
// d: { P(), T(), total(), edit(f), mark(), save(), paint(), lanes(), tools(), toast(t), media, addMedia, work(name, f), now(f) the moment inside a thing, uid }
import * as Keys from "./frames.js";
import * as Grade from "./grade.js";
import { FONTS } from "./letters.js";
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const B = (box, t, f, on = false, c = "") => { const b = el("button", (on ? "on " : "") + c, t); b.type = "button"; b.onclick = f; if (on !== null) b.setAttribute("aria-pressed", !!on); box.append(b); return b; };
const rows = (o, n = 2) => { o.classList.add("al"); const l = Array.from({ length: n }, () => el("div", "al-r")); o.append(...l); return l; };
function slide(box, d, [a, z, s], v, show, set, name = "") {
  const r = el("input", "long"), out = el("output"); Object.assign(r, { type: "range", min: a, max: z, step: s, value: v }); r.setAttribute("aria-label", name); out.textContent = show(v); r.onpointerdown = () => d.mark(); r.oninput = () => { set(+r.value); out.textContent = show(+r.value); d.paint(); }; r.onchange = () => { d.save(); d.lanes(); d.keyed?.(); }; box.append(r, out); return r;
}
const pc = v => Math.round(v * 100) + "%", tab = { pose: "s", adj: "b", key: "t" };
const seen = (o, box, i) => requestAnimationFrame(() => { const b = box.children[i]; if (b && box.scrollWidth > box.clientWidth) b.scrollIntoView({ block: "nearest", inline: "center" }); });

// ------------------------------------------------------------------ where it is, its size, how it is turned, how clear, what it is mixed with, and its keys
const POSE = { s: "الحجم", r: "الدوران", a: "الشفافية", bl: "المزج", mv: "حركة حاضرة", k: "بين المفاتيح" };
export function pose(o, d, f) {
  const x = f.x, k = Keys.kind(f.k), [r1, r2] = rows(o), u = () => d.now(f), z = Keys.at(x, k, u()), ov = f.k === "over" && d.media.get(x.m)?.ov, l = Object.entries(POSE).filter(([n]) => !(n === "bl" && (k === "clip" || ov)) && !(n === "k" && !Keys.has(x)) && !(n === "a" && ov)); let on = tab.pose; if (!l.some(([n]) => n === on)) on = "s";
  for (const [n, t] of l) B(r1, t, () => { tab.pose = n; d.tools(); }, n === on); seen(o, r1, l.findIndex(q => q[0] === on));
  const set = n => v => Keys.put(x, k, u(), { [n]: v }), top = k === "clip" ? 4 : k === "text" ? 3 : x.mg ? 2.5 : 1.5;
  if (on === "s") slide(r2, d, [k === "over" && !x.mg ? .05 : .2, top, .01], Math.min(top, z.s), pc, set("s"), POSE.s); if (on === "r") slide(r2, d, [-180, 180, 1], z.r, v => Math.round(v) + "°", set("r"), POSE.r); if (on === "a") slide(r2, d, [0, 1, .01], z.a, pc, set("a"), POSE.a);
  if (on === "bl") for (const [n, [t]] of Object.entries(Keys.BLENDS)) B(r2, t, () => d.edit(() => { n === "none" ? delete x.bl : x.bl = n; }), (x.bl || "none") === n);
  if (on === "mv") for (const [n, t] of Object.entries(Keys.PATHS)) B(r2, t, () => { d.edit(() => Keys.path(x, k, n, ...d.ends(f))); d.show(f); });
  if (on === "k") { for (const [n, t] of Object.entries(Keys.EASES)) B(r2, t, () => { d.edit(() => { n === "smooth" ? delete x.ke : x.ke = n; }); d.show(f); }, (x.ke || "smooth") === n); B(r2, "نحّي المفاتيح", () => d.edit(() => Keys.drop(x, k, u()))); }
  if (/^[sra]$/.test(on) && (Keys.has(x) || x.fr || x.rot || x.op != null || x.bl)) B(r2, "رجّعها", () => d.edit(() => Keys.reset(x, k)), null);
}

// ------------------------------------------------------------------ the colours
export function colours(o, d, f) {
  const x = f.x, [r1, r2] = rows(o), a = x.adj || {}, on = tab.adj, K = Object.entries(Grade.KNOBS), put = v => { x.adj = Grade.tidy({ ...(x.adj || {}), [on]: v }); if (!x.adj) delete x.adj; }; B(r1, "وحدو", () => d.work("نقيسو الألوان", () => d.autoGrade([x])), null, "ag");
  for (const [n, [t, , , z]] of K) B(r1, t, () => { tab.adj = n; d.tools(); }, n === on, Math.abs((a[n] ?? z) - z) > .004 ? "set" : ""); seen(o, r1, K.findIndex(q => q[0] === on) + 1);
  const [t, lo, hi, z] = Grade.KNOBS[on]; slide(r2, d, [lo, hi, .02], a[on] ?? z, v => z ? pc(v) : (v > 0 ? "+" : "") + Math.round(v * 100), put, t);
  if (d.P().clips.length > 1) B(r2, "على الكل", () => { d.edit(() => { for (const c of d.P().clips) if (c !== x) { for (const n of ["adj", "lut", "look"]) x[n] ? c[n] = n === "look" ? x[n] : { ...x[n] } : n === "look" ? c.look = "none" : delete c[n]; } }); d.toast("نفس الألوان على المقاطع الكل"); }, null);
  B(r2, x.lut ? "نحّي الملف" : "ملف ألوان LUT", () => x.lut ? d.edit(() => delete x.lut) : file(".cube", async q => { try { const c = Grade.cube(await q.text()), id = d.uid(); d.edit(() => { (d.P().luts ??= {})[id] = { ...c, name: q.name.replace(/\.cube$/i, "").slice(0, 40) }; x.lut = { id, k: 1 }; }); d.toast("ركّبت الألوان متاع الملف"); } catch (e) { d.toast(e.message || "الملف ما تقراش"); } }), !!x.lut);
  if (x.adj || x.lut) B(r2, "رجّع الأصل", () => d.edit(() => { delete x.adj; delete x.lut; }), null);
}
export function file(accept, f) { const i = el("input"); i.type = "file"; i.accept = accept; i.onchange = () => { if (i.files[0]) f(i.files[0]); }; i.click(); }

// ------------------------------------------------------------------ the green sheet
export function sheet(o, d, f) {
  const x = f.x, [r1, r2] = rows(o), K = x.key; B(r1, K ? "نلقاه وحدي" : "نحّي الخضرا ولا الزرقا", () => d.work("نلوّجو على لون الخلفية", () => d.keyOf(f)), !!K && !K.hand, "ag"); B(r1, "خوذ اللون بصبعك", () => d.pick(f), !!K?.hand); if (K) B(r1, "رجّع الخلفية", () => d.edit(() => delete x.key), null); if (K && f.k === "clips") B(r1, "شنوّة وراه", () => d.panel("bg"), null, "ag");
  if (!K) { r2.append(el("span", "", "للفيديو المصوّر قدّام قماش أخضر ولا أزرق: ينحّيه ويحطّ وراه اللي تحب.")); return; }
  const L = { t: ["قدّاش ينحّي", .4], m: ["الحواشي", .35], p: ["ينحّي الخيال الأخضر", .9] }, on = tab.key in L ? tab.key : "t"; for (const [n, [t]] of Object.entries(L)) B(r2, t, () => { tab.key = n; d.tools(); }, n === on); slide(r2, d, [0, 1, .02], K[on] ?? L[on][1], pc, v => { x.key = { ...x.key, [on]: v }; }, L[on][0]);
}

// ------------------------------------------------------------------ a sound that comes up and goes down. a, z: the names of its two fields
export function fades(o, d, f, a, z) {
  const x = f.x, all = Math.min(6, d.long(f) / 2), [r1, r2] = rows(o); for (const [r, n, t] of [[r1, a, "يطلع بالشويّة"], [r2, z, "يهبط بالشويّة"]]) { r.append(el("span", "", t)); slide(r, d, [0, Math.max(.2, all), .1], x[n] || 0, v => v.toFixed(1) + " ث", v => { v ? x[n] = v : delete x[n]; }, t); }
}

// ------------------------------------------------------------------ what comes out: its form, how fine, how many pictures a second
export const SIZES = { 720: "720 خفيف", 1080: "1080", 1440: "2K", 2160: "4K" }, RATES = { 24: "24 سينما", 30: "30", 60: "60 ناعم" };
export function out(o, d, ratios) {
  const P = d.P(), q = P.out || {}, [r1, r2, r3] = rows(o, 3), set = m => d.edit(() => { const n = { ...(P.out || {}), ...m }; for (const k in n) if (n[k] == null || n[k] === { q: 1080, fps: 30, loud: 1 }[k]) delete n[k]; if (Object.keys(n).length) P.out = n; else delete P.out; });
  for (const k of Object.keys(ratios)) B(r1, k, () => d.edit(() => { P.ratio = k; }), P.ratio === k).dir = "ltr"; B(r1, q.all ? "يخرج في المقاسات الكل" : "خرّجو بالمقاسات الكل", () => set({ all: q.all ? null : 1 }), !!q.all, "ag");
  r2.append(el("span", "", "الجودة")); for (const [k, t] of Object.entries(SIZES)) B(r2, t, () => set({ q: +k }), (q.q || 1080) === +k); r2.append(el("span", "", "في الثانية")); for (const [k, t] of Object.entries(RATES)) B(r2, t, () => set({ fps: +k }), (q.fps || 30) === +k);
  B(r3, "صوت بقوّة TikTok", () => set({ loud: q.loud === 0 ? null : 0 }), q.loud !== 0); B(r3, "وريني البلايص اللي يغطّيهم TikTok", () => { zone(!zoned()); d.tools(); }, zoned());
}

// ------------------------------------------------------------------ what the buttons and the words of TikTok and Reels cover: drawn on the screen only
let zoneBox = null, spot = null; const ZONE = "studio_zone"; export const zoned = () => { try { return localStorage.getItem(ZONE) === "1"; } catch { return false; } };
export function zone(on) { try { on ? localStorage.setItem(ZONE, "1") : localStorage.removeItem(ZONE); } catch {} spot?.(); }
export function zones(stage, cv, ratio) {
  spot = () => {
    if (!zoned()) { zoneBox?.remove(); zoneBox = null; return; } if (!zoneBox) { zoneBox = el("div"); zoneBox.id = "zone"; zoneBox.setAttribute("aria-hidden", "true"); stage.append(zoneBox); } const r = cv.getBoundingClientRect(), s = stage.getBoundingClientRect(), tall = ratio() === "9:16"; Object.assign(zoneBox.style, { left: r.left - s.left + "px", top: r.top - s.top + "px", width: r.width + "px", height: r.height + "px" }); if (zoneBox.dataset.k === String(tall)) return; zoneBox.dataset.k = tall;
    zoneBox.innerHTML = tall ? `<svg viewBox="0 0 108 192" preserveAspectRatio="none"><path class="no" d="M0 0H108V14H0zM0 160H108V192H0zM92 84H108V160H92z"/><path class="in" d="M6 14H92V160H6z"/><g class="ic"><circle cx="100" cy="92" r="4.500"/><path d="M100 109c-6-4-5-9-2-9 1.500 0 2 1.500 2 1.500s.5-1.500 2-1.500c3 0 4 5-2 9z"/><path d="M95 118h10v7h-6l-2 2v-2h-2z"/><path d="M96 135h8v10l-4-3-4 3z"/><circle cx="100" cy="153" r="4"/><path d="M6 167h40M6 173h64M6 179h50"/><path d="M36 7h14M58 7h14"/></g></svg>` : `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="in" d="M5 5H95V95H5z"/></svg>`;
  };
  new ResizeObserver(() => spot()).observe(cv); new ResizeObserver(() => spot()).observe(stage); spot(); return () => { if (zoneBox) zoneBox.dataset.k = ""; spot(); };
}

// ------------------------------------------------------------------ the person's own brand: logo, name, colour, letters. Kept on this phone, put on any video with a tap
const BR = "studio_brand"; export const brand = () => { try { return JSON.parse(localStorage.getItem(BR) || "null") || {}; } catch { return {}; } }, branded = () => { const b = brand(); return !!(b.logo || b.name || b.color || b.font); };
const keep = b => { try { localStorage.setItem(BR, JSON.stringify(b)); return true; } catch { return false; } };
async function small(blob) { const i = await createImageBitmap(blob), k = Math.min(1, 360 / Math.max(i.width, i.height)), c = el("canvas"); c.width = Math.max(1, Math.round(i.width * k)); c.height = Math.max(1, Math.round(i.height * k)); c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); i.close?.(); return c.toDataURL("image/png"); }
// put on the video that is open -> what was done, in words
export async function dressIn(d) {
  const b = brand(), P = d.P(), did = []; let m = null; if (b.logo) { m = [...d.media.values()].find(q => q.name === "اللوغو متاعي" && q.kind === "image" && P.over.some(o => o.brand && o.m === q.id)); if (!m || m.of !== b.logo.length) { const bin = Uint8Array.from(atob(b.logo.split(",")[1]), c => c.charCodeAt(0)); m = await d.addMedia(new Blob([bin], { type: "image/png" }), "اللوغو متاعي"); m.of = b.logo.length; } }
  d.edit(() => {
    P.over = P.over.filter(o => !o.brand); P.texts = P.texts.filter(x => !x.brand); const wide = P.ratio === "16:9", all = Math.max(.5, d.total());
    if (m) { const s = (wide ? .1 : .17) * Math.min(1, Math.sqrt(m.w / m.h)); P.over.push({ id: d.uid(), m: m.id, at: 0, d: all, x: 1 - s / 2 - .045, y: wide ? .11 : P.ratio === "9:16" ? .125 : .09, s, op: .92, brand: 1 }); did.push("اللوغو"); }
    else if (b.name) { P.texts.push({ id: d.uid(), text: b.name, at: 0, d: all, px: .5, py: P.ratio === "9:16" ? .1 : .07, pos: "top", size: .55, style: "clean", anim: "none", op: .85, brand: 1, ...(b.font && { font: b.font }) }); did.push("الإسم"); }
    if (b.color) { for (const x of P.texts) if (!x.brand) x.color = b.color; for (const o of P.over) if (o.mg && o.mg !== "film" && o.mg !== "free" && o.mg !== "pen") o.color = b.color; did.push("اللون"); } if (b.font != null && b.font !== "") { for (const x of P.texts) x.font = b.font; did.push("الخط"); }
  }); return did.length ? `حطّيت ماركتك: ${did.join("، ")}.` : "";
}
let box = null; export function brandClose() { box?.remove(); box = null; }
export function brandPage(d) {
  brandClose(); const b = brand(), S = ["#ffffff", "#ffd23f", "#f2b33d", "#ff4d4d", "#ff8ad1", "#b07cff", "#4da3ff", "#2fd3c9", "#3ddc84", "#151515"]; box = el("section", "lines brand"); box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "ماركتي"); const head = el("header"), body = el("div", "body"), done = el("button", "", "تمّ"); done.onclick = brandClose; head.append(el("b", "", "ماركتي"), done); box.append(head, body);
  const save = () => { if (!keep(b)) d.toast("التلفون معبّي، ما نجّمتش نحفظها"); go.disabled = !branded(); }, H = t => body.append(el("h3", "", t));
  body.append(el("p", "", "حطّهم مرّة وحدة. مبعد بضغطة ولا بكلمة «حطّ ماركتي» يتركّبو على أي فيديو.")); H("اللوغو"); const lg = el("div", "br-l"), im = el("img"); im.alt = ""; const show = () => { im.hidden = !b.logo; if (b.logo) im.src = b.logo; pick.textContent = b.logo ? "بدّل اللوغو" : "اختار اللوغو"; no.hidden = !b.logo; }, pick = B(lg, "", () => file("image/*", async f => { try { b.logo = await small(f); save(); show(); } catch { d.toast("التصويرة ما تحلّتش"); } }), null), no = B(lg, "نحّيه", () => { delete b.logo; save(); show(); }, null); lg.prepend(im); body.append(lg);
  H("الإسم ولا الحساب"); const n = el("input"); n.type = "text"; n.dir = "auto"; n.maxLength = 40; n.placeholder = "مثلاً: ‎@moncafe"; n.value = b.name || ""; n.setAttribute("aria-label", "الإسم"); n.oninput = () => { const v = n.value.trim(); v ? b.name = v : delete b.name; save(); }; body.append(n);
  H("لون الكتابة"); const cs = el("div", "br-c"), paint = () => { [...cs.children].forEach(q => q.classList.toggle("on", q.dataset.c === b.color)); }; for (const c of S) { const q = B(cs, "", () => { b.color === c ? delete b.color : b.color = c; save(); paint(); }, null); q.dataset.c = c; q.style.background = c; q.setAttribute("aria-label", "لون"); } const own = el("input"); own.type = "color"; own.value = b.color || "#f2b33d"; own.setAttribute("aria-label", "لون آخر"); own.oninput = () => { b.color = own.value; save(); paint(); }; cs.append(own); body.append(cs);
  H("الخط"); const fs = el("div", "br-f"), F = () => { fs.replaceChildren(); for (const [k, v] of Object.entries(FONTS)) B(fs, v[0], () => { b.font === k || !k ? delete b.font : b.font = k; save(); F(); }, (b.font || "") === k); }; F(); body.append(fs);
  const go = el("button", "cta all", "حطّها على الفيديو هذا"); go.onclick = async () => { if (!d.total()) return d.toast("حطّ فيديو ولا تصويرة قبل"); go.disabled = true; try { const s = await dressIn(d); brandClose(); d.toast(s || "ما ثمّا شي نحطّوه"); } catch (e) { d.toast(e.message || String(e)); go.disabled = false; } }; go.disabled = !branded(); body.append(go); document.body.append(box); show(); paint();
}
