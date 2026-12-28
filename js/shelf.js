// 📚 4.3 the library's screen: sounds, effects, music and the AI's skills. Hear it, add it to the video, or save it on the phone.
import { CATS, sounds, look4, grab, skills, learn, forget, news, latest, refresh, drop, total, pictures } from "./library.js";
import { base_, isOwner, libraryAdd, configured } from "./server.js";
import { MUSIC, SFX, music, sfx } from "./sounds.js";
import { FX, effect } from "./effects.js";
import * as Give from "./give.js";
import * as Forge from "./forgedesk.js";
import { draw as sketch } from "./forge.js";

const S = { play: '<path d="M8 5v14l11-7z" fill="currentColor"/>', stop: '<path d="M8 7v10M16 7v10" stroke-width="4"/>', down: '<path d="M12 4v11M7 10.500l5 5 5-5M5 20h14"/>', add: '<path d="M12 5v14M5 12h14"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', del: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>' };
const svg = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${S[k]}</svg>`, el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; };
let box, o, tab = "sound", cat = "", au, now, raf, shown = 0;
const $ = id => document.getElementById(id);
const tell = t => { $("shBar").textContent = t; clearTimeout(tell.t); tell.t = setTimeout(() => { $("shBar").textContent = ""; }, 3500); };
function quiet() { au?.pause(); now?.classList.remove("on"); if (now) now.innerHTML = svg("play"); now = null; }
export function closeShelf() { if (!box || box.classList.contains("hide")) return false; quiet(); cancelAnimationFrame(raf); box.classList.add("hide"); o.closed?.(); return true; }
// opt: { media(blob, name, about), sound(blob, name, isMusic), fx(kind), skill(s), closed(), frame() -> canvas or null }
export function openShelf(opt, t = tab, q = "") {
  o = opt; tab = t;
  if (!box) {
    box = el("section", "hide"); box.id = "shelf"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "المكتبة");
    box.innerHTML = `<header><b>المكتبة</b><button class="ib" id="shX" aria-label="سكّر">${svg("x")}</button></header><div id="shTabs" role="tablist"></div><input id="shQ" autocomplete="off" enterkeyhint="search"><div id="shCats"></div><div id="shList"></div><div id="shBar" role="status"></div>`; document.body.append(box);
    $("shX").onclick = closeShelf; let w; $("shQ").oninput = () => { clearTimeout(w); w = setTimeout(fill, 220); }; $("shList").onscroll = () => { const L = $("shList"); if (more && L.scrollTop + L.clientHeight > L.scrollHeight - 500) more(); };
    for (const [k, n] of [["sound", "أصوات"], ["fx", "مؤثرات"], ["music", "موسيقى"], ["pic", "تصاور"], ["skill", "مهارات AI"], ["new", "الجديد"]]) { const b = el("button", "", n); b.dataset.k = k; b.setAttribute("role", "tab"); b.onclick = () => { tab = k; cat = ""; $("shQ").value = ""; fill(); }; $("shTabs").append(b); }
  }
  $("shQ").value = q; cat = ""; box.classList.remove("hide"); fill();
}
let more = null;
async function fill() {
  quiet(); cancelAnimationFrame(raf); more = null; const L = $("shList"), mineNow = ++shown, q = $("shQ").value; L.replaceChildren(); L.scrollTop = 0;
  for (const b of $("shTabs").children) { b.classList.toggle("on", b.dataset.k === tab); b.setAttribute("aria-selected", b.dataset.k === tab); }
  $("shQ").hidden = tab === "fx" || tab === "skill" || tab === "new"; $("shQ").placeholder = tab === "pic" ? "لوّج: بحر، قهوة، مدينة..." : tab === "music" ? "لوّج على موسيقى" : "لوّج: تصفيق، رعد، كرهبة، ضحكة...";
  const C = $("shCats"); C.hidden = tab !== "sound"; C.style.display = C.hidden ? "none" : ""; $("shQ").style.display = $("shQ").hidden ? "none" : "";
  if (tab === "sound" && !C.children.length) for (const [k, n] of [["", "الكل"], ...Object.entries(CATS).filter(([k]) => k !== "music")]) { const b = el("button", "", n); b.dataset.k = k; b.onclick = () => { cat = k; fill(); }; C.append(b); }
  for (const b of C.children) b.classList.toggle("on", b.dataset.k === cat);
  if (tab === "fx") return tiles(L); if (tab === "skill") return cards(L, mineNow); if (tab === "new") return fresh(L, mineNow); if (tab === "pic") return wall(L, mineNow, q);
  const own = tab === "music" ? Object.entries(MUSIC).map(([k, v]) => ({ name: "موسيقى " + v[0], note: "تتصنع في التلفون، قدّ الفيديو", make: () => music(k, 30), add: () => o.music(k) })) : cat || q ? [] : Object.entries(SFX).map(([k, n]) => ({ name: n, note: "تتصنع في التلفون", make: () => sfx(k), add: null }));
  if (!q) L.append(...own.map(row)); let all; const w = el("p", "no", "نحلّو في المكتبة..."); L.append(w);
  try { await sounds(); all = look4(q, tab === "music" ? "music" : cat).filter(s => tab === "music" || cat || s.cat !== "music"); } catch { if (mineNow === shown) w.textContent = "المكتبة ما تحلّتش. ثبّت الكونكسيون وعاود."; return; }
  if (mineNow !== shown) return; w.remove(); if (!all.length) return L.append(el("p", "no", "ما لقيناش. جرّب كلمة أخرى."));
  let i = 0; more = () => { L.append(...all.slice(i, i += 40).map(s => row({ name: s.name, note: `${s.dur < 10 ? s.dur.toFixed(1) : Math.round(s.dur)} s · ${(s.note ?? s.path.split("/").pop().replace(/\.\w+$/, "").replace(/[-_]+/g, " ")).slice(0, 34)}`, make: () => grab(s), file: s.path.split("/").pop().replace(/^\d+$/, "$&.wav"), s }))); if (i >= all.length) more = null; }; more();
}
function row(x) {
  const r = el("div", "rw"), p = el("button", "ib pl", svg("play")), t = el("div"), b = el("b"), n = el("small"), d = el("button", "ib", svg("down")), a = el("button", "ib ad", svg("add")); b.textContent = x.name; n.textContent = x.note; t.append(b, n);
  p.setAttribute("aria-label", "اسمع " + x.name); d.setAttribute("aria-label", "نزّل " + x.name); a.setAttribute("aria-label", "زيد " + x.name + " للفيديو");
  const get = async (btn, f) => { btn.classList.add("wt"); try { const v = await x.make(); await f(v instanceof Blob ? v : new Blob([v], { type: "audio/wav" })); } catch (e) { tell(e.message || String(e)); } finally { btn.classList.remove("wt"); } };
  p.onclick = () => { if (now === p) return quiet(); quiet(); au ??= new Audio(); au.onended = quiet; get(p, async v => { quiet(); au.src = URL.createObjectURL(v); now = p; p.classList.add("on"); p.innerHTML = svg("stop"); await au.play(); }); };
  d.onclick = () => get(d, async v => { const t = await Give.save({ blob: v, name: x.file || x.name + ".wav", caption: "🎵 " + x.name, say: tell }); if (t) tell(t); }); a.onclick = () => { quiet(); if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); if (x.add) { closeShelf(); return x.add(); } get(a, async v => { await (x.put ? x.put(v) : o.sound(v, x.name, x.s?.cat === "music")); closeShelf(); }); };
  r.append(p, t, d, a); return r;
}
// 🌱 what came in lately: by itself every day, and what the person put there
async function fresh(L, mineNow) {
  const w = el("p", "no", "نشوفو الجديد..."); L.append(w); try { await sounds(); await refresh(true); } catch {} if (mineNow !== shown) return; w.remove();
  const d = news(), own = isOwner(), h = el("div", "nw"), g = d?.grew, t = d?.telegram, add = (k, s) => { const p = el(k); p.textContent = s; h.append(p); };
  add("b", `${total().toLocaleString("en")} حاجة في المكتبة`); if (g?.day) add("p", `آخر مرّة كبرت وحدها: ${g.n} أصوات${d.pics?.day ? `، ${(d.pics.n || 0) + (d.pics.clips || 0)} تصاور وفيديوات` : ""}${g.skill ? ` ومهارة «${g.skill}»` : ""}`);
  if (t) { add("p", t.part >= 1 ? "المكتبة الكل محفوظة في Telegram متاعك" : `نحفظو فيها في Telegram متاعك: ${Math.round(t.part * 100)}%`); const b = el("i", "bar"); b.style.setProperty("--p", t.part); h.append(b); }
  if (own) { const b = el("button", "cta", "زيد من تلفونك"), f = el("input"); f.type = "file"; f.multiple = true; f.accept = "audio/*,image/*,video/*"; f.hidden = true; b.onclick = () => f.click(); h.append(b, f);
    f.onchange = async () => { let n = 0, bad = ""; b.disabled = true; for (const x of f.files) { b.textContent = `نزيدو ${n + 1} من ${f.files.length}...`; try { await libraryAdd(x, x.name.replace(/\.\w+$/, "")); n++; } catch (e) { bad = e.message; } } if (box && tab === "new") { await fill(); } tell(bad || (n > 1 ? `زدنا ${n} للمكتبة` : "زدناه للمكتبة")); }; }
  L.append(h); if (!d) return L.append(el("p", "no", configured() ? "السرفار ما جاوبش توّا. عاود بعد شويّة." : "ثبّت الكونكسيون وعاود."));
  const items = d.items.filter(x => x.by !== "back"); if (!items.length) return L.append(el("p", "no", own ? "مازال ما ثمّا شي جديد. كل ليلة المكتبة تزيد وحدها، وانت تنجّم تزيد من تلفونك." : "مازال ما ثمّا شي جديد. ارجع غدوة."));
  let i = 0; more = () => { for (const x of items.slice(i, i += 40)) L.append(piece(x, own)); if (i >= items.length) more = null; }; more();
}
// 🖼️ 8.2 the pictures and the short clips: a tap puts one in the video (or begins the video with it); the ones that came today are marked
async function wall(L, mineNow, q) {
  const w = el("p", "no", "نشوفو التصاور..."); L.append(w); try { await sounds(); await refresh(!q); } catch {} if (mineNow !== shown) return; w.remove(); const l = pictures(q), today = news()?.day;
  if (!l.length) { L.append(el("p", "no", q ? "ما ثمّاش منّها في المكتبة توّا." : configured() ? "مازال ما ثمّا حتى تصويرة. كل ليلة يجيو وحدهم." : "ثبّت الكونكسيون وعاود.")); if (o.find) { const b = el("button", "cta", ""); b.textContent = q ? `لوّج على «${q}» في الإنترنت` : "لوّج على تصويرة في الإنترنت"; b.onclick = () => { closeShelf(); o.find(q); }; L.append(b); } return; }
  const g = el("div", "gr wl"); L.append(g); let i = 0; more = () => { for (const x of l.slice(i, i += 30)) g.append(frame_(x, today)); if (i >= l.length) more = null; }; more();
}
function frame_(x, today) {
  const b = el("button"), v = el(x.kind === "photo" ? "img" : "video"), n = el("span"); n.textContent = x.name; if (x.kind === "photo") { v.loading = "lazy"; v.alt = ""; } else { v.muted = v.loop = v.playsInline = true; v.preload = "metadata"; b.classList.add("mv"); }
  let again = 0; v.onerror = async () => { if (again++) return; const u = await latest(x.id); if (u && u !== x.url) { x.url = u; v.src = base_() + u; } }; v.src = base_() + x.url; if (today && x.by === "auto" && new Date((x.t + 3600) * 1000).toISOString().slice(0, 10) === today) b.classList.add("new"); b.setAttribute("aria-label", `زيد ${KIND[x.kind]} «${x.name}» للفيديو`); b.append(v, n);
  b.onclick = async () => { if (b.classList.contains("wt")) return; b.classList.add("wt"); try { await o.media(await bytes(x), x.name, x); closeShelf(); } catch (e) { tell(e.message || String(e)); } finally { b.classList.remove("wt"); } }; return b;
}
async function bytes(x) { const ask = () => fetch(base_() + x.url, { signal: AbortSignal.timeout(60000) }); let r = await ask(); if (!r.ok) { const u = await latest(x.id); if (u && u !== x.url) { x.url = u; r = await ask(); } } if (!r.ok) throw new Error("ما تحلّتش، عاود"); return r.blob(); }
const KIND = { sound: "صوت", photo: "تصويرة", video: "فيديو" }, FROM = { auto: "جات وحدها", me: "انت زدتها", found: "لقيناها لفيديو متاعك" };
function piece(x, own) {
  const get = () => bytes(x);
  const r = row({ name: x.name, note: `${KIND[x.kind]}${x.dur ? ` · ${x.dur < 10 ? x.dur.toFixed(1) : Math.round(x.dur)} ث` : ""} · ${FROM[x.by] || ""}`, make: x.kind === "sound" ? () => grab({ path: "new/" + x.id + ".mp3", urls: [x.url] }) : get, file: `${x.name}.${{ sound: "mp3", photo: "jpg", video: "mp4" }[x.kind]}`, s: { cat: x.cat }, put: x.kind === "sound" ? null : b => o.media(b, x.name, x) });
  if (x.kind !== "sound") { const p = r.querySelector(".pl"), v = el(x.kind === "photo" ? "img" : "video", "th"); if (x.kind === "photo") { v.loading = "lazy"; v.alt = ""; } else { v.muted = true; v.playsInline = true; v.preload = "metadata"; v.onclick = () => v.paused ? v.play() : v.pause(); } v.src = base_() + x.url; p.replaceWith(v); }
  if (own) { const b = el("button", "ib", svg("del")); b.setAttribute("aria-label", "نحّي " + x.name); let sure = 0; b.onclick = async () => { if (Date.now() - sure > 4000) { sure = Date.now(); return tell(`اضغط مرّة أخرى باش ننحّيو «${x.name}»`); } b.classList.add("wt"); if (await drop(x.id).catch(() => false)) r.remove(); else { b.classList.remove("wt"); tell("ما تنحّاتش، عاود"); } }; r.append(b); }
  return r;
}
function tiles(L) {                               // every effect moves on a small picture of the video itself
  // 8.0 the ones that were invented come first, with the one that was made today by itself; ✕ takes one away
  const pic = o.frame?.(), W = 108, H = 144, tile = (g, k, n, f, x) => { const b = el("button"), c = el("canvas"); c.width = W; c.height = H; b.append(c, n); b.onclick = f; g.append(b); return { k, x, b, c, g: c.getContext("2d"), d: FX[k]?.d || 4 }; }, head = t => L.append(el("b", "gh", t)), use = x => { if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); closeShelf(); o.made(x); };
  let list = []; if (Forge.can()) { const g0 = el("div", "gr"), had = Forge.mine().filter(x => !x.pass), x = Forge.today(); head("اختراعاتك"); L.append(g0); const t = tile(g0, "", x.n, () => use(x), x); t.b.classList.add("new"); list.push(t); for (const x of had) { const t = tile(g0, x.id, x.n, () => use(x)), q = el("i"); q.setAttribute("role", "button"); q.setAttribute("aria-label", "نحّي " + x.n); q.onclick = e => { e.stopPropagation(); Forge.drop(x.id); t.b.remove(); o.gone?.(); tell(`نحّيت «${x.n}»`); }; t.b.append(q); list.push(t); }
    const a = el("button", "cta", "اخترعلي واحد جديد"); a.style.marginTop = "10px"; a.onclick = () => { closeShelf(); o.invent(); }; L.append(a); head("الحاضرين"); }
  const g = el("div", "gr"); list = list.concat(Object.entries(FX).filter(([, v]) => !v.made).map(([k, v]) => tile(g, k, v.n, () => { if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); closeShelf(); o.fx(k); }))); L.append(g);
  const t0 = performance.now(); let last = 0;
  const go = n => { raf = requestAnimationFrame(go); if (n - last < 50) return; last = n; const top = L.scrollTop - H * 1.500, end = L.scrollTop + L.clientHeight; if (!L.isConnected) return;
    for (const x of list) { const y = x.c.offsetTop - L.offsetTop; if (y < top || y > end) continue; const q = x.g; if (pic) { const s = Math.max(W / pic.width, H / pic.height); q.drawImage(pic, (W - pic.width * s) / 2, (H - pic.height * s) / 2, pic.width * s, pic.height * s); } else { const v = q.createLinearGradient(0, 0, W, H); v.addColorStop(0, "#3c5a78"); v.addColorStop(1, "#a0654a"); q.fillStyle = v; q.fillRect(0, 0, W, H); q.fillStyle = "#e7c9a5"; q.beginPath(); q.arc(W / 2, H * .42, W * .17, 0, 7); q.fill(); q.fillStyle = "#26313c"; q.beginPath(); q.ellipse(W / 2, H * .92, W * .32, H * .3, 0, 0, 7); q.fill(); } const d = Math.max(x.d, 1.200), t = ((n - t0) / 1000) % (d + .3); if (x.x) { const r = sketch(x.x, x.c, null, W, H, t, .7); if (r) q.drawImage(r, 0, 0, W, H); } else if (t < x.d) effect(q, W, H, { fx: x.k, at: 0, d: x.d, s: .7 }, t); } };
  raf = requestAnimationFrame(go);
}
async function cards(L, mineNow) {
  const all = await skills(); if (mineNow !== shown) return;
  for (const s of all) { const r = el("div", "sk"), t = el("div"), b = el("b"), p = el("p"), go = el("button", "cta", "طبّق"); b.textContent = s.n; p.textContent = s.d; t.append(b, p); go.onclick = () => { if (!o.ready()) return tell("حطّ فيديو ولا تصويرة في المونتاج قبل"); closeShelf(); o.skill(s); }; r.append(t); if (s.own) { const x = el("button", "ib", svg("del")); x.setAttribute("aria-label", "فسّخ " + s.n); x.onclick = () => { forget(s.id); fill(); }; r.append(x); } r.append(go); L.append(r); }
  if (!all.length) L.append(el("p", "no", "المهارات ما تحلّوش. ثبّت الكونكسيون."));
  const f = el("form", "", `<b>علّم المساعد مهارة جديدة</b><input name="n" maxlength="40" placeholder="اسمها، مثلاً: ستيلي أنا"><textarea name="a" rows="3" maxlength="400" placeholder="شنوّة يعمل؟ مثلاً: نحّي السكوت، لون دافي، موسيقى هادية، واكتب اسمي في اللخر"></textarea><button class="cta" style="align-self:flex-start">احفظها</button>`);
  f.onsubmit = e => { e.preventDefault(); if (!learn(f.n.value, f.a.value)) return tell("اكتب الاسم وشنوّة يعمل"); tell("تحفظت. قول اسمها للـ agent وهو يطبّقها."); fill(); }; L.append(f);
}
