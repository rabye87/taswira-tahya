// 🎬 10.0 the director's sheet, for its owner: one sentence or a whole page of wishes, in any language. It shows where the work is, then the scenes with every wish
// of the order and what became of it; he changes, or makes the film, or opens it in the editor in its layers.
// The work is the server's (server/makhrej.py): the sheet can be closed, what is ready comes to Telegram.
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };
const TRY = [["حكاية مرسومة", "حكاية بالون أحمر ضاع من طفل وشاف العالم، دقيقتين بصوت دافي"], ["فيلم طويل 🎞️", "حكاية 10 دقايق على طفلة تلقى فنار قديم وتحبّ ترجّعلو الضوّ، فيها سرّ ونهاية تبكّي"], ["نيوز محترف", "نيوز 30 ثانية على هذا الخبر:\n"], ["إعلان", "إعلان 20 ثانية لقهوة، ألوان بني وذهبي، وفي اللخر «نستنّاوك»"], ["معلومة", "علاش السماء زرقة؟ فيديو 30 ثانية يشرح بالصور والأرقام"]];
// 11.0 how long the film is: by itself (the server gives a story the time that it needs to be understood), or so many minutes
const LONG = [["", "طول الفيلم: وحدو"], ["دقيقة", "دقيقة"], ["دقيقتين", "دقيقتين"], ["3 دقايق", "3 دقايق"], ["5 دقايق", "5 دقايق"], ["10 دقايق", "10 دقايق"], ["20 دقيقة", "20 دقيقة"]];
const rtl = t => /[؀-ۿ]/.test(t || ""), line = (n, c, t) => { const e = el(n, c); const b = el("bdi", "", t); e.append(b); e.dir = rtl(t) ? "rtl" : "ltr"; return e; };
const HOW = { 1: "تطبّقت", .5: "نصّها", 0: "ناقصة" }, count = n => n === 1 ? "تفصيلة" : n === 2 ? "زوز تفاصيل" : n < 11 ? n + " تفاصيل" : n + " تفصيلة";

// box: where it is written; S: js/server.js; toast: a short line; renew: the server is an old one; edit(film): opens its layers in the editor; first: words to begin with
export function sheet(box, S, toast, renew, edit, first = "", go1 = false) {
  let live = true, timer = 0, view = null, open = null, was = "", waits = "", changing = false, all = false, bringing = false; const urls = new Map();
  const form = el("form", "dr-f"), say = el("textarea"), foot0 = el("div", "dr-n"), size = el("small"), go = el("button", "btn", "اعمل الفيديو"), long = el("select", "dr-t"), tries = el("div", "pt-i"), top = el("div"), body = el("div"), rest = el("section", "tl"), lev = el("div"), rules = el("section", "tl");
  say.rows = 4; say.maxLength = 6000; say.dir = "rtl"; say.value = first || localStorage.getItem("director_say") || ""; say.placeholder = "جملة وحدة ولا برومبت كامل، بأي لغة: شنوّة نشوفو، الستيل، الوقت، الصوت، الكتابة..."; say.setAttribute("aria-label", "الطلب متاع الفيديو");
  const grow = () => { say.dir = say.value ? "auto" : "rtl"; say.style.height = "auto"; say.style.height = Math.min(320, Math.max(112, say.scrollHeight + 2)) + "px"; size.textContent = say.value.length > 300 ? `${say.value.length} من 6000 حرف` : ""; localStorage.setItem("director_say", say.value); }; say.oninput = grow;
  go.type = "submit"; for (const [v, t] of LONG) long.append(new Option(t, v)); long.setAttribute("aria-label", "طول الفيلم"); foot0.append(long, go); form.append(say, size, foot0);
  for (const [n, t] of TRY) tries.append(btn("", n, () => { say.value = t; grow(); say.focus(); say.setSelectionRange(t.length, t.length); }));
  form.onsubmit = e => { e.preventDefault(); const t = say.value.trim(); if (t.length < 3) return say.focus(); say.blur(); act("make", "", long.value ? `الوقت: ${long.value}. ${t}`.slice(0, 6000) : t).then(ok => { if (ok) { say.value = long.value = ""; grow(); } }); };
  box.replaceChildren(el("p", "tl-n", "نشوفو المخرج وين..."));

  const again = ms => { clearTimeout(timer); if (live) timer = setTimeout(turn, ms); };
  async function turn() {
    if (!live || !box.isConnected) return; if (document.hidden) return again(3000);
    let j; if (go1 && first) { go1 = false; try { await S.directorDo("make", "", first); say.value = ""; grow(); } catch (e) { toast(e.message || "السرفار ما جاوبش"); } } try { j = await S.director(); } catch (e) { if (!live) return; if (!view) off(e.status); return again(e.status === 404 || e.status === 405 ? 30000 : 8000); }
    if (!live) return; const before = view?.now; view = j; if (before && !j.now) { open = before.film || j.films[0]?.id; if (before.id[0] === "l" && j.films.find(f => f.id === before.film)?.layers) setTimeout(() => lay(before.film)); }
    draw(); again(j.now ? 2500 : 20000);
  }
  function off(status) {
    const old = status === 404 || status === 405, l = [el("p", "tl-n", old ? "السرفار متاعك مازال بالنسخة القديمة، والمخرج في الجديدة." : status === 403 ? "المخرج للمالك برك." : status === 503 ? "المخرج موقّف في السرفار." : "السرفار ما جاوبش. نعاودو وحدنا.")];
    if (old) l.push(btn("btn", "حدّث السرفار", renew)); box.replaceChildren(...l);
  }
  async function act(a, id = "", text = "") {
    if (waits) return false; waits = a + id; draw(true);
    try { const r = await S.directorDo(a, id, text); if (r.say) toast(r.say.split("\n")[0]); if (r.ok && /^(make|change|again)$/.test(a)) { open = null; changing = false; } return r.ok !== false; }
    catch (e) { toast(e.message || "السرفار ما جاوبش"); return false; }
    finally { waits = ""; if (live) { was = ""; await turn(); } }
  }
  // the layers go to the editor: the pictures, the signs over them, the voice, the music, the effects, the words
  async function lay(id) {
    const f = view.films.find(x => x.id === id); if (!f?.layers || bringing) return; bringing = true; draw(true);
    try { const files = {}; for (const n of f.layers.files) files[n.split(".")[0]] = await S.directorFile(id, n); if (live) await edit({ ...f.layers, files }); }
    catch (e) { toast(e.message || "الطبقات ما وصلوش. عاود اضغط."); } finally { bringing = false; if (live) draw(true); }
  }
  function bring(id, what, node, done) {
    const k = id + what, put = u => { node.src = u; done?.(); }; if (urls.has(k)) return put(urls.get(k));
    S.directorFile(id, what).then(b => { if (!live) return; const u = URL.createObjectURL(b); urls.set(k, u); put(u); }).catch(() => { node.closest?.(".pt-c")?.classList.add("none"); });
  }
  const pic = (id, alt) => { const f = el("span", "pt-c"), i = el("img"); i.alt = alt; i.decoding = "async"; f.append(i); bring(id, "jpg", i, () => f.classList.add("in")); return f; };

  function working(n) {
    const s = el("section", "pt-w"), done = el("ol", "dr-s"), p = el("div", "gy-now"); p.setAttribute("role", "status"); p.append(el("span", "gy-s"), el("span", "", n.say)); for (const t of n.steps) done.append(el("li", "", t));
    s.append(line("p", "tl-n dr-o", n.order), ...(n.steps.length ? [done] : []), p); if (n.pic) { const f = el("span", "pt-c in"), i = el("img"); i.alt = "المشاهد كيما واقفين توّا"; f.append(i); s.append(f); S.directorFile(n.id, "jpg").then(b => { if (!live) return; const u = URL.createObjectURL(b); i.onload = i.onerror = () => URL.revokeObjectURL(u); i.src = u; }).catch(() => f.remove()); }
    s.append(el("p", "tl-n", "ياخو وقتو. تنجّم تسكّر التطبيق، ونبعثهولك في Telegram.")); return s;
  }
  function wishes(x) {
    const s = el("section", "dr-w"), h = el("div", "dr-h"), [a, b] = x.done, miss = x.list.filter(q => q.ok < 1), show = all ? x.list : miss; const num = el("b", "", `${+a.toFixed(1)} / ${b}`); num.dir = "ltr"; h.append(num, el("span", "", miss.length ? `التفاصيل اللي تطبّقو من طلبك. باقي ${count(miss.length)}` : "كل اللي طلبتو تطبّق")); s.append(h);
    const l = el("ul"); for (const q of show) { const i = el("li", q.ok === 1 ? "ok" : q.ok ? "half" : "no"), t = el("span"); t.append(line("b", "", q.q || q.t)); if (q.ok < 1 && q.why) t.append(line("small", "", q.why)); i.append(el("i", "", HOW[q.ok]), t); l.append(i); } if (show.length) s.append(l);
    s.append(btn("tl-m", all ? "خبّي القايمة" : "وريني القايمة الكل", () => { all = !all; was = ""; draw(); })); return s;
  }
  // 10.3 what was measured in a film, in percent: the mark, and each thing that it is made of
  const bars = l => { const s = el("div", "dr-m"); for (const q of l) { const r = el("div", "gy-b"), b = el("span"), i = el("i"), n = el("b", "", q.v + "%"); n.dir = "ltr"; i.style.width = q.v + "%"; b.append(i); r.append(el("small", "", q.t), b, n); s.append(r); } return s; };
  function mark(x) {
    const s = el("section", "dr-w"), h = el("div", "dr-h"), n = el("b", "", x.marks.all + "%"); n.dir = "ltr"; h.append(n, el("span", "", "علامة الفيلم هذا، مقيوسة على كل لقطة")); s.append(h, bars(x.marks.parts)); return s;
  }
  const points = n => n === 2 ? "زوز نقاط" : n < 11 ? n + " نقاط" : n + " نقطة";
  function level(v) {
    const s = el("section", "dr-w dr-l"), h = el("div", "dr-h"), n = el("b", "", v.now + "%"), up = v.before == null ? 0 : v.now - v.before; n.dir = "ltr";
    h.append(n, el("span", "", (v.n < 2 ? "مستوى المخرج في أول فيلم" : `مستوى المخرج في آخر ${v.n < 5 ? "الأفلام" : "5 أفلام"}`) + (up > 1 ? `. طلع ${points(up)}` : up < -1 ? `. هبط ${points(-up)}` : "") + `. الهدف \u2066${v.goal}%\u2069`)); s.append(h);
    if (v.weak) s.append(el("p", "tl-n", "توّا يخدم على أضعف حاجة عندو: " + v.weak)); return s;
  }
  function one(x) {
    const s = el("section", "pt-1"), busy = !!view.now || !!waits || bringing; s.append(line("h3", "", x.title)); if (x.why) s.append(line("p", "dr-i", x.why));
    if (x.film) { const v = el("video", "pt-v"); v.controls = v.playsInline = true; v.preload = "metadata"; bring(x.id, "mp4", v); s.append(v, el("p", "tl-n", "الفيديو بعثناهولك في Telegram زادة.")); } else if (x.live) s.append(pic(x.id, "المشاهد متاع الفيديو: " + x.title));
    if (x.live && !x.film) { const b = btn("btn", waits === "film" + x.id ? "يبدا..." : "ركّب الفيديو", () => act("film", x.id)); b.disabled = busy; s.append(b); }
    if (x.live) { s.append(((b) => (b.disabled = busy, b))(btn("btn ghost", "فكرة أخرى لنفس الطلب", () => act("again", x.id)))); const two = el("div", "pt-2"); two.append(btn("btn ghost sm", "بدّل حاجة", () => { changing = !changing; was = ""; draw(); }), btn("btn ghost sm", bringing ? "نحلّو فيه..." : "افتحو في المونتاج", () => x.layers ? lay(x.id) : act("layers", x.id))); for (const b of two.children) b.disabled = busy; s.append(two); }
    if (changing && !busy) { const f = el("form", "gy-f"), i = el("input"), b = el("button", "", "بدّل"); i.placeholder = "مثلاً: المشهد الثاني في الليل، والعنوان بالأصفر"; i.maxLength = 600; i.dir = "auto"; i.setAttribute("aria-label", "شنوّة نبدّلو في الفيديو"); b.type = "submit"; f.append(i, b); f.onsubmit = e => { e.preventDefault(); const t = i.value.trim(); if (t) { i.blur(); act("change", x.id, t); } }; s.append(f); setTimeout(() => i.focus(), 60); }
    for (const t of x.notes) s.append(el("p", "tl-n", t)); if (x.done[1] > 2) s.append(wishes(x)); if (x.marks?.parts?.length) s.append(mark(x));
    const r = el("div", "pt-r"); for (const [k, t, v] of [["up", "عجبني", 1], ["down", "ما عجبنيش", -1]]) { const b = btn(x.rate === v ? "on " + k : "", t, () => { if (x.rate !== v) act(k, x.id).then(ok => { if (ok && k === "down" && x.live) { changing = true; was = ""; draw(); } }); }); b.setAttribute("aria-pressed", x.rate === v); b.disabled = !!waits; r.append(b); } s.append(r);
    return s;
  }
  function draw(force) {
    if (!live || !view) return; const j = view, x = j.films.find(f => f.id === open) || j.films[0], a = document.activeElement, typing = body.contains(a) && a.value;
    const key = JSON.stringify([j.now?.id, j.now?.say, x, j.films.map(d => d.id + d.rate), waits, changing, all, bringing, j.bad?.id, j.rules.length]); if (!force && (key === was || typing)) return; was = key;
    if (!form.isConnected) { box.replaceChildren(form, tries, top, body, lev, rest, rules); grow(); } go.disabled = !!j.now || !!waits; tries.classList.toggle("hidden", !!j.now || !!j.films.length && !say.value);
    const bad = j.bad && !j.now ? [el("p", "tl-n pt-bad", j.bad.say)] : []; if (bad.length && !say.value && j.bad.id[0] === "j") bad.push(btn("tl-m", "رجّع الطلب متاعي", () => { say.value = j.bad.order; grow(); say.focus(); })); top.replaceChildren(...(j.now ? [working(j.now)] : bad));
    const v = body.querySelector("video"); if (!(v && !v.paused && body.dataset.id === x?.id)) { body.replaceChildren(...(x && !(j.now && !j.now.film) ? [one(x)] : [])); body.dataset.id = x?.id || ""; }
    lev.replaceChildren(...(j.level && !j.now ? [level(j.level)] : []));
    const more = j.films.filter(d => d !== x); rest.classList.toggle("hidden", !more.length); if (more.length) rest.replaceChildren(el("h3", "", "فيديوات قبل"), ...more.map(d => { const r = el("div", "tl-r"), s = el("span"); s.append(line("bdi", "", d.title)); r.append(s, btn("tl-m", d.live || d.film ? "حلّو" : "التفاصيل", () => { open = d.id; changing = false; was = ""; draw(); box.closest(".panel")?.scrollTo({ top: 0, behavior: "smooth" }); })); return r; }));
    rules.classList.toggle("hidden", !j.rules.length); if (j.rules.length) rules.replaceChildren(el("h3", "", "قواعد تعلّمهم من غلطاتو ومن كلامك"), ...j.rules.map(q => { const r = el("div", "tl-r"); r.append(line("span", "", q.t), btn("tl-m", "نحّيها", () => act("unrule", String(q.id)))); return r; }));
  }
  turn(); return () => { live = false; clearTimeout(timer); for (const u of urls.values()) URL.revokeObjectURL(u); };
}
