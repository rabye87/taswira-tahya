// 🎨 7.0 the painter's sheet, for its owner: an order in his words, the three moments of the film, his word on it, a change, and only then the film.
// The work is the server's (server/painter.py): the sheet can be closed, what is ready comes to Telegram.
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };
const IDEAS = ["جمل ماشي في الصحراء وقت الغروب", "حوت ملوّن يعوم تحت البحر", "طيارة تطلع فوق السحاب", "تاكسي في شارع بالليل"];
const quote = t => { const s = el("span"); s.dir = "rtl"; s.append(el("bdi", "", `«${t}»`)); return s; };

// box: where it is written; S: js/server.js; toast: a short line; renew: the server is an old one, its owner brings it up to date
export function sheet(box, S, toast, renew) {
  let want = "", live = true, timer = 0, view = null, open = null, was = "", waits = "", changing = false; const urls = new Map(), films = new Map();
  const form = el("form", "gy-f"), say = el("input"), go = el("button", "", "ارسم"), ideas = el("div", "pt-i"), looks = el("div", "pt-s"), top = el("div"), body = el("div"), rest = el("section", "tl"), school = el("section", "tl pt-o"), foot = el("p", "tl-n");
  say.placeholder = "شنوّة نرسملك؟"; say.maxLength = 300; say.dir = "rtl"; say.enterKeyHint = "go"; say.setAttribute("aria-label", "شنوّة نرسملك؟"); go.type = "submit"; form.append(say, go);
  for (const t of IDEAS) ideas.append(btn("", t, () => { say.value = t; say.focus(); }));
  form.onsubmit = e => { e.preventDefault(); const t = say.value.trim(); if (!t) return say.focus(); say.blur(); act("draw", "", t).then(ok => { if (ok) say.value = ""; }); };
  looks.setAttribute("role", "group"); looks.setAttribute("aria-label", "الستيل متاع الفيلم");
  // 9.5 the look of the next film: he picks one, or the painter does (another one each time); a picture that he likes teaches it a new one
  const pick = el("input"); pick.type = "file"; pick.accept = "image/*"; pick.hidden = true;
  pick.onchange = async () => {
    const f = pick.files[0]; pick.value = ""; if (!f || waits) return; waits = "look"; styles();
    try {
      const im = await createImageBitmap(f), k = Math.min(1, 900 / Math.max(im.width, im.height)), c = document.createElement("canvas"); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); c.getContext("2d").drawImage(im, 0, 0, c.width, c.height); im.close?.();
      const r = await S.painterDo("look", "", "", JSON.stringify({ pics: [c.toDataURL("image/jpeg", .85).split(",")[1]] })); if (r.say) toast(r.say); if (r.ok) want = r.id;
    } catch (e) { toast(e.status ? e.message : "التصويرة هذي ما نجّمناش نقراوها"); }
    finally { waits = ""; if (live) { was = ""; await turn(); } }
  };
  function styles() {
    const j = view; if (!j?.looks) return looks.replaceChildren(); if (want && !j.looks.some(l => l[0] === want) && !j.styles.some(s => s.id === want)) want = "";
    const chip = (id, t, cols) => { const b = btn(want === id ? "on" : "", t, () => { want = want === id ? "" : id; styles(); }); b.setAttribute("aria-pressed", want === id); if (cols) { const i = el("i"); i.append(...cols.map(c => { const s = el("s"); s.style.background = c; return s; })); b.prepend(i); } return b; };
    const at = looks.scrollLeft, add = btn("add", waits === "look" ? "نتعلّم فيه..." : "ستيل من تصويرة", () => pick.click()); add.disabled = !!waits;
    looks.replaceChildren(chip("", "الرسّام يختار"), add, ...j.styles.map(s => chip(s.id, s.name, s.cols)), ...j.looks.map(l => chip(l[0], l[1])), pick); looks.scrollLeft = at;
  }
  box.replaceChildren(el("p", "tl-n", "نشوفو الرسّام وين..."));

  const again = ms => { clearTimeout(timer); if (live) timer = setTimeout(turn, ms); };
  async function turn() {
    if (!live || !box.isConnected) return; if (document.hidden) return again(3000);
    let j; try { j = await S.painter(); } catch (e) { if (!live) return; if (!view) off(e.status); return again(e.status === 404 || e.status === 405 ? 30000 : 8000); }
    if (!live) return; const before = view?.now; view = j;
    if (before && !j.now) { const x = j.drawn.find(x => before.drawing ? x.id === before.drawing : true); if (x && !(j.bad && j.bad.id === before.id)) open = x.id; }      // what was being made is ready: it is the one to look at
    draw(); again(j.now ? 2500 : 20000);
  }
  function off(status) {
    const old = status === 404 || status === 405, l = [el("p", "tl-n", old ? "السرفار متاعك مازال بالنسخة القديمة، والرسّام في الجديدة." : status === 403 ? "الرسّام للمالك برك." : status === 503 ? "الرسّام موقّف في السرفار." : "السرفار ما جاوبش. نعاودو وحدنا.")];
    if (old) l.push(btn("btn", "حدّث السرفار", renew)); box.replaceChildren(...l);
  }
  async function act(a, id = "", text = "") {
    if (waits) return false; waits = a + id; draw(true);
    try { const r = await S.painterDo(a, id, text, "", a === "draw" ? want : ""); if (r.say) toast(r.say.replace(/^[^\p{L}]+/u, "").split("\n")[0]); if (r.ok && (a === "draw" || a === "change" || a === "again")) open = null; return r.ok !== false; }
    catch (e) { toast(e.message || "السرفار ما جاوبش"); return false; }
    finally { waits = ""; if (live) { was = ""; await turn(); } }
  }
  // the bytes of a picture or a film, brought once
  function bring(map, id, what, node, done) {
    const put = u => { node.src = u; done?.(); }; if (map.has(id)) return put(map.get(id));
    S.painterFile(id, what).then(b => { if (!live) return; const u = URL.createObjectURL(b); map.set(id, u); put(u); }).catch(() => { node.closest?.(".pt-c")?.classList.add("none"); });
  }
  const pic = (id, alt, small) => { const f = el("span", small ? "pt-c small" : "pt-c"), i = el("img"); i.alt = alt; i.decoding = "async"; f.append(i); bring(urls, id, "jpg", i, () => f.classList.add("in")); return f; };

  function working(n) {
    const s = el("section", "pt-w"), p = el("div", "gy-now"); p.setAttribute("role", "status"); p.append(el("span", "gy-s"), el("span", "", n.say.replace(/^[^\p{L}]+/u, ""))); s.append(p, el("p", "tl-n", "")); s.lastChild.append(quote(n.order));
    if (n.pic && n.state !== "film") { const f = el("span", "pt-c in"), i = el("img"); i.alt = "أول محاولة"; f.append(i); s.append(f); S.painterFile(n.id, "jpg").then(b => { if (!live) return; const u = URL.createObjectURL(b); i.onload = i.onerror = () => URL.revokeObjectURL(u); i.src = u; }).catch(() => f.remove()); }
    s.append(el("p", "tl-n", "ياخو وقتو: يخطّط، يرسم كل مشهد ويراجعو. تنجّم تسكّر التطبيق، ونبعثهولك في Telegram.")); return s;
  }
  function one(x) {
    const s = el("section", "pt-1"), busy = !!view.now || !!waits, h = el("h3"); h.append(quote(x.order)); s.append(h); const lk = j_look(x.look); if (lk) s.append(el("p", "tl-n", "الستيل: " + lk));
    if (x.film) { const v = el("video", "pt-v"); v.controls = v.loop = v.playsInline = true; v.preload = "metadata"; s.append(v); bring(films, x.id, "mp4", v); s.append(el("p", "tl-n", "الفيديو بعثناهولك في Telegram زادة. مرسوم بالكود، بلا صوت.")); }
    else s.append(pic(x.id, "لقطات من الفيلم: " + x.order));
    const r = el("div", "pt-r"); for (const [k, t, v] of [["up", "عجبتني", 1], ["down", "ما عجبتنيش", -1]]) { const b = btn(x.rate === v ? "on " + k : "", t, () => { if (x.rate !== v) act(k, x.id).then(ok => { if (ok && k === "down") { changing = true; was = ""; draw(); } }); }); b.setAttribute("aria-pressed", x.rate === v); b.disabled = !!waits; r.append(b); } s.append(r);
    if (!x.film) { const b = btn("btn", waits === "film" + x.id ? "يبدا..." : "اعملها فيديو", () => act("film", x.id)); b.disabled = busy; s.append(b); }
    const two = el("div", "pt-2"); two.append(btn("btn ghost sm", "بدّل فيها حاجة", () => { changing = !changing; was = ""; draw(); }), btn("btn ghost sm", "عاود ارسمها", () => act("again", x.id))); for (const b of two.children) b.disabled = busy; s.append(two);
    if (changing && !busy) { const f = el("form", "gy-f"), i = el("input"), b = el("button", "", "بدّل"); i.placeholder = "مثلاً: كبّر الجمل وزيد نجوم"; i.maxLength = 300; i.dir = "rtl"; i.setAttribute("aria-label", "شنوّة نبدّلو فيها"); b.type = "submit"; f.append(i, b); f.onsubmit = e => { e.preventDefault(); const t = i.value.trim(); if (!t) return i.focus(); changing = false; i.value = ""; act("change", x.id, t); }; s.append(f); }
    return s;
  }
  const j_look = k => k && (view.looks?.find(l => l[0] === k)?.[1] || view.styles?.find(s => s.id === k)?.name) || "";
  function draw(force) {
    if (!live || !view) return; const j = view, x = j.drawn.find(x => x.id === open) || j.drawn[0], typing = body.contains(document.activeElement) && document.activeElement.value;
    const key = JSON.stringify([j.now?.id, j.now?.say, j.now?.pic, x, j.drawn.map(d => d.id + d.rate), waits, changing, j.on, j.bad?.id, j.styles?.length, j.out, j.school?.last?.[0]?.at]); if (!force && (key === was || typing)) return; was = key;
    if (!form.isConnected) box.replaceChildren(form, looks, ideas, top, body, rest, school, foot); go.disabled = !!j.now || !!waits || !j.on; ideas.classList.toggle("hidden", !!j.drawn.length || !!j.now);
    styles(); top.replaceChildren(...(!j.on ? [el("p", "tl-n", j.why === "soon" ? "الرسّام يحضّر في روحو في السرفار. عاود بعد دقيقة." : "الرسّام موقّف: البلاصة المسكّرة اللي يخدم فيها الكود ما تحلّتش في السرفار هذا.")] : []), ...(j.now ? [working(j.now)] : j.bad ? [el("p", "tl-n pt-bad", j.bad.say)] : []));
    const playing = body.querySelector("video"); if (!(playing && !playing.paused && body.dataset.id === x?.id + x?.rate)) { body.replaceChildren(...(x && !(j.now && j.now.state !== "film") ? [one(x)] : [])); body.dataset.id = x ? x.id + x.rate : ""; }
    const more = j.drawn.filter(d => d !== x || j.now && j.now.state !== "film"); rest.classList.toggle("hidden", !more.length); if (more.length) { const g = el("div", "pt-g"); for (const d of more.slice(0, 8)) { const b = btn("", null, () => { open = d.id; changing = false; was = ""; draw(); box.closest(".panel")?.scrollTo({ top: 0, behavior: "smooth" }); }); b.append(pic(d.id, "", true), el("b", "", d.order)); if (d.self) b.append(el("small", "", "تدرّب وحدو")); g.append(b); } rest.replaceChildren(el("h3", "", "رسوم قبل"), g); }
    if (j.school) {                                                    // 9.5 it goes to open museums and films by itself; where each thing was learned is one tap away
      const q = j.school, b = btn("", j.out ? "خارج يتعلّم..." : "خلّيه يخرج يتعلّم توّا", async () => { b.disabled = true; try { const r = await S.painterDo("learn"); if (r.say) toast(r.say); if (r.ok) j.out = "خارج يتعلّم"; } catch { toast("ما وصلتش للسرفار. عاود."); } was = ""; turn(); }); b.disabled = !!j.out || !!j.now || !!waits || !j.on;
      const l = el("ul"); for (const x of q.last.slice(0, 4)) { const i = el("li"), a = el(/^https:\/\//.test(x.page) ? "a" : "span", "", x.title || x.where); if (a.tagName === "A") { a.href = x.page; a.target = "_blank"; a.rel = "noopener noreferrer"; a.dir = "auto"; } if (x.cols) { const c = el("i"); c.append(...x.cols.map(v => { const s = el("s"); s.style.background = v; return s; })); i.append(c); } i.append(a, el("small", "", `${x.kind === "film" ? "حركة" : "ستيل"} · ${x.where}`)); l.append(i); }
      school.replaceChildren(el("h3", "", "يتعلّم من المواقع المفتوحة"), el("p", "tl-n", j.out || (q.pics || q.films ? `تفرّج في ${q.pics} لوحة و${q.films} فيلم. ياخو الألوان والضو والحركة، وما يعاودش يرسمهم.` : "يدخل وحدو لمتاحف وأفلام مفتوحة كي السرفار يكون فارغ، ياخو منها الألوان والضو والحركة.")), l, b);
    }
    const e = j.exam.at(-1); foot.textContent = `في المكتبة ${j.lib} قطعة${j.own ? `، منهم ${j.own} تعلّمهم وحدو` : ""}. ${j.liked ? `عجبوك ${j.liked}. ` : ""}كلمتك «عجبتني» ولا لا هي اللي تعلّمو.${e ? ` الامتحان: الرسم ${e.mark}${e.move == null ? "" : `، الحركة ${e.move}`}، على 100.` : ""}`;
  }
  turn(); return () => { live = false; clearTimeout(timer); for (const m of [urls, films]) for (const u of m.values()) URL.revokeObjectURL(u); };
}
