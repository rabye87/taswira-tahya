// 🧰 10.2 everything in one place: the sheet with all the tools of the app, each one done here in the editor, and the pages that used to be elsewhere (the director, the painter,
// the free makers, the projects and how they were before) opened over it. Nothing sends the person to another page; closing a sheet shows the video where it was.
import { plain } from "./library.js";
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; }, X = "M6 6l12 12M18 6 6 18", svg = d => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", d); s.append(p); return s; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };

// groups: [[name, [{ ic, n: its name, s: what it does in a few words, w: other ways to look for it, f }]]]; icon(ic) -> its line
let root = null, last = "";
export const isOpen = () => !!root;
export function close() { root?.remove(); root = null; document.body.classList.remove("over"); }
export function open(groups, icon, say, q0 = "") {
  close(); root = el("section"); root.id = "one"; root.setAttribute("role", "dialog"); root.setAttribute("aria-label", "الأدوات الكل"); const h = el("header"), x = btn("ib", "", close), q = el("input"), tabs = el("nav"), list = el("div", "one-l"); x.append(svg(X)); x.setAttribute("aria-label", "سكّر"); h.append(el("b", "", "الأدوات الكل"), x);
  q.type = "search"; q.placeholder = "لوّج: خلفية، موسيقى، 4K..."; q.setAttribute("aria-label", "لوّج على أداة"); q.enterKeyHint = "search"; const all = groups.map(([n, l]) => [n, l.filter(Boolean)]).filter(([, l]) => l.length);
  const tile = t => { const b = btn("one-t" + (t.hot ? " hot" : ""), "", () => { last = t.n; close(); t.f(); }), i = el("i"); i.append(svg(icon(t.ic))); const d = el("span"); d.append(el("b", "", t.n)); if (t.s) d.append(el("small", "", t.s)); b.append(i, d); return b; };
  const draw = () => { const w = plain(q.value).trim().split(/\s+/).filter(Boolean), hit = t => { const s = plain([t.n, t.s, t.w].join(" ")); return w.every(k => s.includes(k.replace(/^ال(?=..)/, ""))); }; let n = 0; list.replaceChildren(...all.flatMap(([name, l]) => { const g = w.length ? l.filter(hit) : l; if (!g.length) return []; n += g.length; const s = el("section"), o = el("div", "one-g"); s.dataset.g = name; s.append(el("h3", "", name)); o.append(...g.map(tile)); s.append(o); return [s]; }));
    tabs.classList.toggle("hide", !!w.length); if (!n) { list.append(el("p", "one-0", `ما ثمّاش أداة بالاسم هذا. قول «${q.value.trim()}» للمساعد وهو يعملها.`), btn("cta", "قولها للمساعد", () => { const t = q.value.trim(); close(); say(t); })); } };
  tabs.append(...all.map(([n]) => btn("", n, () => list.querySelector(`[data-g="${n}"]`)?.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }))));
  const mark = () => { const top = list.getBoundingClientRect().top; let on = 0; [...list.querySelectorAll("section")].forEach((s, i) => { if (s.getBoundingClientRect().top - top < 60) on = i; }); if (list.scrollTop + list.clientHeight > list.scrollHeight - 4) on = all.length - 1; [...tabs.children].forEach((b, i) => { b.classList.toggle("on", i === on); if (i === on && root.dataset.on !== String(i)) { root.dataset.on = i; tabs.scrollTo({ left: b.offsetLeft - tabs.clientWidth / 2 + b.offsetWidth / 2, behavior: "auto" }); } }); };
  q.oninput = draw; list.onscroll = mark; q.onkeydown = e => { if (e.key === "Enter") { const b = list.querySelectorAll(".one-t"); if (b.length === 1) b[0].click(); else q.blur(); } if (e.key === "Escape") close(); };
  root.append(h, q, tabs, list); document.body.append(root); document.body.classList.add("over"); q.value = q0; draw(); mark(); return root;
}

// ------------------------------------------------------------------ a page over the editor
let inn = null, ends = null, styled = null;
export const inside = () => !!inn;
export function shut() { try { ends?.(); } catch (e) { console.warn(e); } ends = null; inn?.remove(); inn = null; document.body.classList.remove("over"); }
// the sheets of the home page carry their clothes in styles.css: the ones they need are taken from there, for inside this page only
const NEED = /^(?:\.(?:btn|pill|tl|gy|dr|pt|en|cf|small|muted|meter)\b|audio\b)/;
async function dress() {
  return styled ??= fetch("styles.css").then(r => r.text()).then(async t => { const s = new CSSStyleSheet(); await s.replace(t); const out = [], take = (r, w = x => x) => { if (r.type === 1) { const l = r.selectorText.split(/,(?![^(]*\))/).map(q => q.trim()), g = l.filter(q => NEED.test(q)); if (r.selectorText === ":root") out.push(`#inn{${r.style.cssText}}`); else if (g.length) out.push(w(`${g.map(q => "#inn " + q).join(",")}{${r.style.cssText}}`)); } else if (r.type === 4) for (const q of r.cssRules) take(q, x => `@media ${r.conditionText}{${x}}`); else if (r.type === 7) out.push(r.cssText); }; for (const r of s.cssRules) take(r); const e = el("style"); e.textContent = out.join("\n"); document.head.prepend(e); }).catch(e => { styled = null; console.warn(e); });
}
// fill(box) writes it and gives back how it ends
export async function page(title, fill, home = false) {
  close(); shut(); inn = el("section"); inn.id = "inn"; const me = inn; inn.setAttribute("role", "dialog"); inn.setAttribute("aria-label", title); const h = el("header"), x = btn("ib", "", shut), box = el("div", "inn-b"); x.append(svg(X)); x.setAttribute("aria-label", "سكّر"); h.append(el("b", "", title), x); inn.append(h, box); document.body.append(inn); document.body.classList.add("over"); if (home) await dress(); if (inn !== me) return; const e = await fill(box); if (inn === me) ends = e || null; else try { e?.(); } catch {} return box;
}

// ------------------------------------------------------------------ a gallery whose pictures move: only the ones that are seen are drawn, and not more often than needed
// groups: [[name, [{ n, w, d: seconds, f: what a tap does, draw(g, w, h, t) }]]]
export function gallery(title, groups, say) {
  return page(title, box => {
    const W = 216, H = 270, on = new Map(), calm = matchMedia("(prefers-reduced-motion:reduce)").matches; let live = true, last = 0; const q = el("input"), list = el("div"); q.type = "search"; q.className = "gl-q"; q.placeholder = "لوّج: سوم، نجوم، عدّاد..."; q.setAttribute("aria-label", "لوّج");
    const eye = new IntersectionObserver(l => { for (const e of l) { const x = e.target.item; if (e.isIntersecting) on.set(e.target, performance.now()); else on.delete(e.target); if (e.isIntersecting) paint(e.target, x.d * .62); } }, { root: box, rootMargin: "40px" }), paint = (c, t) => { const g = c.getContext("2d"); try { g.save(); c.item.draw(g, W, H, t); } catch (e) { console.warn(e); } finally { g.restore(); } };
    const loop = now => { if (!live) return; if (now - last > 45 && !document.hidden) { last = now; const t0 = performance.now(); for (const [c, at] of [...on].sort((a, b) => (a[0].at0 || 0) - (b[0].at0 || 0))) { c.at0 = now; paint(c, ((now - at) / 1000 + .01) % (c.item.d + .5)); if (performance.now() - t0 > 14) break; } } requestAnimationFrame(loop); };
    const draw = () => { eye.disconnect(); on.clear(); const w = plain(q.value).trim(); let n = 0; list.replaceChildren(...groups.flatMap(([name, l]) => { const s = l.filter(x => !w || plain(`${x.n} ${x.w} ${name}`).includes(w)); if (!s.length) return []; n += s.length; const e = el("section"), g = el("div", "gl-g"); e.append(el("h3", "", name), g); g.append(...s.map(x => { const b = btn("gl-1", "", () => { shut(); x.f(); }), c = el("canvas"); c.width = W; c.height = H; c.item = x; b.append(c, el("b", "", x.n)); eye.observe(c); return b; })); return [e]; })); if (!n) list.append(el("p", "inn-p", `ما ثمّاش بالاسم هذا.`), btn("cta", "خلّي المساعد يصمّمها", () => { const t = q.value.trim(); shut(); say(`صمّم موشن ${t}`); })); };
    q.oninput = draw; box.replaceChildren(q, list); draw(); if (!calm) requestAnimationFrame(loop); return () => { live = false; eye.disconnect(); };
  });
}

// ------------------------------------------------------------------ the free makers that speak MCP: who they are, one more, one less
const KIND = { picture: "تصاور", edit: "تبديل في تصويرة", music: "موسيقى", video: "تصويرة تتحرّك" };
export const makersPage = (S, toast) => page("المحترفين المجانيين (MCP)", async box => {
  let live = true; const load = async () => {
    let r; try { r = await S.makers(); } catch (e) { if (live) box.replaceChildren(el("p", "inn-p", e.message || "السرفار ما جاوبش")); return; } if (!live) return; const l = el("div", "mk-l"), f = el("form", "mk-f"), i = el("input"), go = el("button", "cta", "زيد");
    for (const m of r.l) { const d = el("div", "mk-1" + (m.rest ? " off" : "")), t = el("span"), b = el("b", "", m.name); b.dir = "ltr"; t.append(b, el("small", "", `${m.kinds.map(k => KIND[k]).filter(Boolean).join("، ")}${m.rest ? ` · يرتاح، يرجع بعد ${m.rest < 90 ? m.rest + " ث" : m.rest < 5400 ? Math.round(m.rest / 60) + " دقيقة" : Math.round(m.rest / 3600) + " ساعات"}` : m.way ? " · خدم وعطى" : ""}`)); d.append(t); if (m.own) d.append(btn("lnk", "نحّيه", async () => { try { await S.makersDo("drop", m.at); await load(); } catch (e) { toast(e.message); } })); l.append(d); }
    i.placeholder = "owner/space ولا رابط MCP"; i.dir = "ltr"; i.setAttribute("aria-label", "MCP جديد"); go.type = "submit"; f.append(i, go); f.onsubmit = async e => { e.preventDefault(); const w = i.value.trim(); if (!w) return; go.disabled = true; go.textContent = "نجرّبوه..."; try { const q = await S.makersDo("add", w); toast(q.ok ? "تزاد، وولّى هو الأول" : q.why || "ما تزادش"); if (q.ok) await load(); } catch (x) { toast(x.message || "ما تزادش"); } finally { go.disabled = false; go.textContent = "زيد"; } };
    box.replaceChildren(el("p", "inn-p", "هاذم يصنعو التصاور والموسيقى بلاش. واحد يوقف، اللي بعدو يكمّل، وفي اللخر الرسّام متاع سرفارك."), l, el("h3", "", "زيد واحد"), f, el("p", "inn-n", r.key ? "الحساب المجاني متاع Hugging Face مربوط: تقريب 5 دقايق خدمة كل يوم." : "من غير مفتاح Hugging Face ثمّا زوز ولا ثلاثة دقايق خدمة كل يوم. المفتاح المجاني يتحطّ في السرفار باسم HF_TOKEN."));
  }; box.append(el("p", "inn-p", "نشوفوهم...")); load(); return () => { live = false; };
});

// ------------------------------------------------------------------ the projects, and how this one was before
export const when = at => { const s = (Date.now() - at) / 1000; return s < 60 ? "توّا" : s < 3600 ? `قبل ${Math.round(s / 60)} دقيقة` : s < 86400 && new Date(at).getDate() === new Date().getDate() ? `اليوم ${new Date(at).toLocaleTimeString("fr", { hour: "2-digit", minute: "2-digit" })}` : new Date(at).toLocaleDateString("fr", { day: "2-digit", month: "2-digit" }) + " " + new Date(at).toLocaleTimeString("fr", { hour: "2-digit", minute: "2-digit" }); };
const secs = d => d >= 60 ? `${Math.floor(d / 60)}:${String(Math.round(d % 60)).padStart(2, "0")}` : `${Math.round(d || 0)} ث`;
// D: { Proj, Cloud, now: the open project's id, name, rename(n), openP(id), fresh(), back(version), far: [...], bring(id) }
export const projects = D => page("مشاريعي", async box => {
  const draw = async () => {
    const l = await D.Proj.list().catch(() => []), me = l.find(x => x.id === D.now()), vs = me ? await D.Proj.versions(me.id) : [], out = [];
    out.push(btn("cta wide", "مشروع جديد", () => { shut(); D.fresh(); }));
    if (me) {
      const c = el("section", "pr-me"), i = el("input"), p = el("span"); if (me.pic) { const g = el("img"); g.src = me.pic; g.alt = ""; c.append(g); } i.value = me.n || ""; i.placeholder = "سمّي المشروع"; i.maxLength = 60; i.setAttribute("aria-label", "اسم المشروع"); i.onchange = () => { D.rename(i.value.trim()); }; p.append(el("small", "", "المشروع المحلول توّا"), i, el("small", "ok", `محفوظ وحدو · ${secs(me.d)} · ${when(me.at)}`)); c.append(p); out.push(c);
      if (vs.length) { const v = el("section", "pr-v"); v.append(el("h3", "", "ارجع كيما كان")); for (const q of vs) { const b = btn("pr-1", "", async () => { shut(); await D.back(q); }), t = el("span"); if (q.pic) { const g = el("img"); g.src = q.pic; g.alt = ""; b.append(g); } t.append(el("b", "", q.why), el("small", "", `${when(q.at)} · ${secs(q.d)}`)); b.append(t, el("em", "", "ارجعلها")); v.append(b); } v.append(el("p", "inn-n", "كي ترجع، اللي عندك توّا يتحفظ هو زادة في القايمة هذي.")); out.push(v); }
    }
    const o = l.filter(x => x.id !== D.now()); if (o.length || D.far().length) { const s = el("section"), g = el("div", "pr-g"); s.append(el("h3", "", "مشاريع أخرين")); for (const x of [...o.slice(0, 60), ...D.far().map(x => ({ ...x, far: true }))]) { const b = btn("pr-p", "", async () => { shut(); x.far ? await D.bring(x.id) : await D.openP(x.id); }), n = el(x.pic ? "img" : "i"); if (x.pic) { n.src = x.pic; n.alt = ""; } b.append(n, el("b", "", x.n || (x.k === "copy" ? "نسخة من فيديو" : "مونتاج")), el("small", "", `${secs(x.d)} · ${x.far ? "في Telegram" : when(x.at)}`)); g.append(b); } s.append(g); out.push(s); } box.replaceChildren(...out);
  }; await draw();
});
