// 📚 4.3 the library's screen: sounds, effects, music and the AI's skills. Hear it, add it to the video, or save it on the phone.
import { CATS, sounds, look4, grab, skills, learn, forget } from "./library.js";
import { MUSIC, SFX, music, sfx } from "./sounds.js";
import { FX, effect } from "./effects.js";
import { saveFile } from "./media.js";

const S = { play: '<path d="M8 5v14l11-7z" fill="currentColor"/>', stop: '<path d="M8 7v10M16 7v10" stroke-width="4"/>', down: '<path d="M12 4v11M7 10.500l5 5 5-5M5 20h14"/>', add: '<path d="M12 5v14M5 12h14"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', del: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>' };
const svg = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${S[k]}</svg>`, el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; };
let box, o, tab = "sound", cat = "", au, now, raf, shown = 0;
const $ = id => document.getElementById(id);
const tell = t => { $("shBar").textContent = t; clearTimeout(tell.t); tell.t = setTimeout(() => { $("shBar").textContent = ""; }, 3500); };
function quiet() { au?.pause(); now?.classList.remove("on"); if (now) now.innerHTML = svg("play"); now = null; }
export function closeShelf() { if (!box || box.classList.contains("hide")) return false; quiet(); cancelAnimationFrame(raf); box.classList.add("hide"); o.closed?.(); return true; }
// opt: { sound(blob, name, isMusic), fx(kind), skill(s), closed(), frame() -> canvas or null }
export function openShelf(opt, t = tab, q = "") {
  o = opt; tab = t;
  if (!box) {
    box = el("section", "hide"); box.id = "shelf"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "المكتبة");
    box.innerHTML = `<header><b>المكتبة</b><button class="ib" id="shX" aria-label="سكّر">${svg("x")}</button></header><div id="shTabs" role="tablist"></div><input id="shQ" autocomplete="off" enterkeyhint="search"><div id="shCats"></div><div id="shList"></div><div id="shBar" role="status"></div>`; document.body.append(box);
    $("shX").onclick = closeShelf; let w; $("shQ").oninput = () => { clearTimeout(w); w = setTimeout(fill, 220); }; $("shList").onscroll = () => { const L = $("shList"); if (more && L.scrollTop + L.clientHeight > L.scrollHeight - 500) more(); };
    for (const [k, n] of [["sound", "أصوات"], ["fx", "مؤثرات"], ["music", "موسيقى"], ["skill", "مهارات AI"]]) { const b = el("button", "", n); b.dataset.k = k; b.setAttribute("role", "tab"); b.onclick = () => { tab = k; cat = ""; $("shQ").value = ""; fill(); }; $("shTabs").append(b); }
  }
  $("shQ").value = q; cat = ""; box.classList.remove("hide"); fill();
}
let more = null;
async function fill() {
  quiet(); cancelAnimationFrame(raf); more = null; const L = $("shList"), mineNow = ++shown, q = $("shQ").value; L.replaceChildren(); L.scrollTop = 0;
  for (const b of $("shTabs").children) { b.classList.toggle("on", b.dataset.k === tab); b.setAttribute("aria-selected", b.dataset.k === tab); }
  $("shQ").hidden = tab === "fx" || tab === "skill"; $("shQ").placeholder = tab === "music" ? "لوّج على موسيقى" : "لوّج: تصفيق، رعد، كرهبة، ضحكة...";
  const C = $("shCats"); C.hidden = tab !== "sound"; C.style.display = C.hidden ? "none" : ""; $("shQ").style.display = $("shQ").hidden ? "none" : "";
  if (tab === "sound" && !C.children.length) for (const [k, n] of [["", "الكل"], ...Object.entries(CATS).filter(([k]) => k !== "music")]) { const b = el("button", "", n); b.dataset.k = k; b.onclick = () => { cat = k; fill(); }; C.append(b); }
  for (const b of C.children) b.classList.toggle("on", b.dataset.k === cat);
  if (tab === "fx") return tiles(L); if (tab === "skill") return cards(L, mineNow);
  const own = tab === "music" ? Object.entries(MUSIC).map(([k, v]) => ({ name: "موسيقى " + v[0], note: "تتصنع في التلفون، قدّ الفيديو", make: () => music(k, 30), add: () => o.music(k) })) : cat || q ? [] : Object.entries(SFX).map(([k, n]) => ({ name: n, note: "تتصنع في التلفون", make: () => sfx(k), add: null }));
  if (!q) L.append(...own.map(row)); let all; const w = el("p", "no", "نحلّو في المكتبة..."); L.append(w);
  try { await sounds(); all = look4(q, tab === "music" ? "music" : cat).filter(s => tab === "music" || cat || s.cat !== "music"); } catch { if (mineNow === shown) w.textContent = "المكتبة ما تحلّتش. ثبّت الكونكسيون وعاود."; return; }
  if (mineNow !== shown) return; w.remove(); if (!all.length) return L.append(el("p", "no", "ما لقيناش. جرّب كلمة أخرى."));
  let i = 0; more = () => { L.append(...all.slice(i, i += 40).map(s => row({ name: s.name, note: `${s.dur < 10 ? s.dur.toFixed(1) : Math.round(s.dur)} s · ${s.path.split("/").pop().replace(/\.\w+$/, "").replace(/[-_]+/g, " ").slice(0, 34)}`, make: () => grab(s), file: s.path.split("/").pop(), s }))); if (i >= all.length) more = null; }; more();
}
function row(x) {
  const r = el("div", "rw"), p = el("button", "ib pl", svg("play")), t = el("div"), b = el("b"), n = el("small"), d = el("button", "ib", svg("down")), a = el("button", "ib ad", svg("add")); b.textContent = x.name; n.textContent = x.note; t.append(b, n);
  p.setAttribute("aria-label", "اسمع " + x.name); d.setAttribute("aria-label", "نزّل " + x.name); a.setAttribute("aria-label", "زيد " + x.name + " للفيديو");
  const get = async (btn, f) => { btn.classList.add("wt"); try { const v = await x.make(); await f(v instanceof Blob ? v : new Blob([v], { type: "audio/wav" })); } catch (e) { tell(e.message || String(e)); } finally { btn.classList.remove("wt"); } };
  p.onclick = () => { if (now === p) return quiet(); quiet(); au ??= new Audio(); au.onended = quiet; get(p, async v => { quiet(); au.src = URL.createObjectURL(v); now = p; p.classList.add("on"); p.innerHTML = svg("stop"); await au.play(); }); };
  d.onclick = () => get(d, v => saveFile(v, x.file || x.name + ".wav")); a.onclick = () => { quiet(); if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); if (x.add) { closeShelf(); return x.add(); } get(a, async v => { await o.sound(v, x.name, x.s?.cat === "music"); closeShelf(); }); };
  r.append(p, t, d, a); return r;
}
function tiles(L) {                               // every effect moves on a small picture of the video itself
  const g = el("div", "gr"), pic = o.frame?.(), W = 108, H = 144, list = Object.entries(FX).map(([k, v]) => { const b = el("button"), c = el("canvas"); c.width = W; c.height = H; b.append(c, v.n); b.onclick = () => { if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); closeShelf(); o.fx(k); }; g.append(b); return { k, c, g: c.getContext("2d"), d: v.d || 4 }; }); L.append(g);
  const t0 = performance.now(); let last = 0;
  const go = n => { raf = requestAnimationFrame(go); if (n - last < 50) return; last = n; const top = L.scrollTop - H * 1.500, end = L.scrollTop + L.clientHeight;
    for (const x of list) { const y = x.c.offsetTop - L.offsetTop; if (y < top || y > end) continue; const q = x.g; if (pic) { const s = Math.max(W / pic.width, H / pic.height); q.drawImage(pic, (W - pic.width * s) / 2, (H - pic.height * s) / 2, pic.width * s, pic.height * s); } else { const v = q.createLinearGradient(0, 0, W, H); v.addColorStop(0, "#3c5a78"); v.addColorStop(1, "#a0654a"); q.fillStyle = v; q.fillRect(0, 0, W, H); q.fillStyle = "#e7c9a5"; q.beginPath(); q.arc(W / 2, H * .42, W * .17, 0, 7); q.fill(); q.fillStyle = "#26313c"; q.beginPath(); q.ellipse(W / 2, H * .92, W * .32, H * .3, 0, 0, 7); q.fill(); } const d = Math.max(x.d, 1.200), t = ((n - t0) / 1000) % (d + .3); if (t < x.d) effect(q, W, H, { fx: x.k, at: 0, d: x.d, s: .7 }, t); } };
  raf = requestAnimationFrame(go);
}
async function cards(L, mineNow) {
  const all = await skills(); if (mineNow !== shown) return;
  for (const s of all) { const r = el("div", "sk"), t = el("div"), b = el("b"), p = el("p"), go = el("button", "cta", "طبّق"); b.textContent = s.n; p.textContent = s.d; t.append(b, p); go.onclick = () => { if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); closeShelf(); o.skill(s); }; r.append(t); if (s.own) { const x = el("button", "ib", svg("del")); x.setAttribute("aria-label", "فسّخ " + s.n); x.onclick = () => { forget(s.id); fill(); }; r.append(x); } r.append(go); L.append(r); }
  if (!all.length) L.append(el("p", "no", "المهارات ما تحلّوش. ثبّت الكونكسيون."));
  const f = el("form", "", `<b>علّم الـ agent مهارة جديدة</b><input name="n" maxlength="40" placeholder="اسمها، مثلاً: ستيلي أنا"><textarea name="a" rows="3" maxlength="400" placeholder="شنوّة يعمل؟ مثلاً: نحّي السكوت، لون دافي، موسيقى هادية، واكتب اسمي في اللخر"></textarea><button class="cta" style="align-self:flex-start">احفظها</button>`);
  f.onsubmit = e => { e.preventDefault(); if (!learn(f.n.value, f.a.value)) return tell("اكتب الاسم وشنوّة يعمل"); tell("تحفظت. قول اسمها للـ agent وهو يطبّقها."); fill(); }; L.append(f);
}
