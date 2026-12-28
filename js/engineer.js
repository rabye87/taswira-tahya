// 👷 8.2 the engineer's sheet, for its owner: what waits for his word (what was broken, what changes, how it was proved, the code itself), what it is doing,
// the errors that the server met, and what was published, with the way back. The work is the server's (server/coder.py): nothing goes out without his tap here or in Telegram.
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };
const icon = n => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), u = document.createElementNS("http://www.w3.org/2000/svg", "use"); s.setAttribute("class", "ico"); s.setAttribute("aria-hidden", "true"); u.setAttribute("href", "#i-" + n); s.append(u); return s; };
const quote = t => { const s = el("span"); s.dir = "rtl"; s.append(el("bdi", "", `«${t}»`)); return s; };
const bare = t => String(t || "").replace(/^[^\p{L}\p{N}«]+/u, "");
const ago = t => { const m = Math.max(0, Math.round((Date.now() / 1000 - t) / 60)); return m < 2 ? "توّا" : m < 60 ? `قبل ${m} دقيقة` : m < 2880 ? `قبل ${Math.round(m / 60)} ساعة` : `قبل ${Math.round(m / 1440)} يوم`; };
const STATE = { new: "جديدة", back: "عاودت", work: "نخدمو فيها", ready: "تستنّاك", hard: "تلزمها Claude", repaired: "تصلّحت", gone: "سامحت فيها" };

// box: where it is written; S: js/server.js; toast: a short line; ask: a yes or no; renew: the server is an old one
export function sheet(box, S, toast, ask, renew) {
  let live = true, timer = 0, view = null, was = "", waits = "", open = 0, key = false;
  const form = el("form", "gy-f"), say = el("input"), go = el("button", "", "ابعث"), top = el("div"), list = el("div"), rest = el("section", "tl"), done = el("section", "tl"), foot = el("p", "tl-n");
  say.placeholder = "شنوّة خاسر؟ ولا زيد..."; say.maxLength = 500; say.dir = "rtl"; say.enterKeyHint = "send"; say.setAttribute("aria-label", "قول للمهندس شنوّة خاسر ولا شنوّة تحب تزيد"); go.type = "submit"; form.append(say, go);
  form.onsubmit = e => { e.preventDefault(); const t = say.value.trim(); if (t.length < 6) return say.focus(); say.blur(); act("order", "", t).then(ok => { if (ok) say.value = ""; }); };
  box.replaceChildren(el("p", "tl-n", "نشوفو المهندس وين..."));

  const again = ms => { clearTimeout(timer); if (live) timer = setTimeout(turn, ms); };
  async function turn() {
    if (!live || !box.isConnected) return; if (document.hidden) return again(3000);
    let j; try { j = await S.engineer(); } catch (e) { if (!live) return; if (!view) off(e.status); return again(e.status === 404 || e.status === 405 ? 30000 : 8000); }
    if (!live) return; view = j; draw(); again(j.now ? 3000 : 20000);
  }
  function off(status) {
    const old = status === 404 || status === 405, l = [el("p", "tl-n", old ? "السرفار متاعك مازال بالنسخة القديمة، والمهندس في الجديدة." : status === 403 ? "المهندس للمالك برك." : status === 503 ? "المهندس موقّف في السرفار." : "السرفار ما جاوبش. نعاودو وحدنا.")];
    if (old) l.push(btn("btn", "حدّث السرفار", renew)); box.replaceChildren(...l);
  }
  async function act(a, id = "", text = "") {
    if (waits) return false; waits = a + id; draw(true);
    try { const r = await S.engineerDo(a, id, text); if (r.key) key = true; if (r.say) toast(bare(r.say).split("\n")[0]); return r.ok !== false; }
    catch (e) { toast(e.message || "السرفار ما جاوبش"); return false; }
    finally { waits = ""; if (live) { was = ""; await turn(); } }
  }
  function code(diff) {
    const p = el("pre", "en-code"); p.dir = "ltr"; p.tabIndex = 0;
    for (const l of diff.trimEnd().split("\n")) { if (/^(---|\+\+\+) /.test(l)) { if (l[0] === "+") p.append(el("b", "", l.replace(/^\+\+\+ b?\//, ""))); continue; } p.append(el("span", l[0] === "+" ? "add" : l[0] === "-" ? "out" : l[0] === "@" ? "at" : "", l || " ")); }
    return p;
  }
  // one repair that waits: the two sentences, the proofs, his word
  function one(j) {
    const s = el("section", "en-1"), h = el("h3", "", (j.kind === "build" ? "حاجة جديدة" : "تصليحة") + " " + j.id), busy = !!waits; h.append(el("i", "", "تستنّى كلمتك")); s.append(h);
    const say = (t, x) => { const d = el("div", "en-s"); d.append(el("small", "", t), el("p", "", x)); return d; };
    s.append(say(j.kind === "build" ? "شنوّة طلبت" : "شنوّة كان خاسر" + (j.part ? ` · ${j.part}` : ""), j.broke), say("شنوّة يتبدّل", j.change));
    const l = el("ul", "en-p"); for (const p of j.proofs) { const i = el("li"); i.append(icon("check"), el("span", "", p)); l.append(i); } s.append(l);
    if (j.second?.seen && !j.second.good) s.append(el("p", "en-w", "المراجعة الثانية موش مقتنعة بيها. الأحسن Claude يشوفها قبل ما تنشرها."));
    const two = el("div", "pt-2"), yes = btn("btn", waits === "publish" + j.id ? "ننشرو..." : "انشرها", async () => { if (await ask(`ننشرو التصليحة ${j.id} في السرفار؟ يعاود يحلّ في دقيقتين، وتنجّم ترجّعها.`)) act("publish", j.id); }), no = btn("btn ghost", "لا", () => act("no", j.id)); yes.disabled = no.disabled = busy; two.append(yes, no); s.append(two);
    if (key && !view.key) { const k = el("div", "en-k"); k.append(el("b", "", "ناقص مفتاح GitHub، تعملو إنت مرّة وحدة"), el("p", "", "الخطوات بعثناهملك في Telegram. تحطّو في الـ Space وحدك، وما تبعثوش في شات.")); s.append(k); }
    const [a, b] = j.size || [0, 0], see = btn("en-see", open === j.id ? "خبّي الكود" : `شوف الكود: ${a} سطر جديد، ${b} قديم`, () => { open = open === j.id ? 0 : j.id; was = ""; draw(); }); see.setAttribute("aria-expanded", open === j.id); s.append(see); if (open === j.id) { s.append(code(j.diff), btn("btn ghost sm", "ابعثهولي في Telegram", () => act("code", j.id))); }
    return s;
  }
  function draw(force) {
    if (!live || !view) return; const j = view, typing = box.contains(document.activeElement) && document.activeElement === say && say.value;
    const k = JSON.stringify([j.jobs, j.faults, j.on, j.queue, waits, open, key]); if (!force && k === was) return; was = k; if (!form.isConnected) box.replaceChildren(form, top, list, rest, done, foot); if (typing) say.focus();
    go.disabled = !!waits || !j.on; const now = j.jobs.find(x => x.id === j.now), wait = j.jobs.filter(x => x.state === "ready" || x.state === "going"), out = j.jobs.filter(x => x.state === "live"), sad = j.jobs.filter(x => x.state === "failed" || x.state === "wait").slice(0, 3);
    const t = []; if (!j.on) t.push(el("p", "tl-n pt-bad", "المهندس موقّف: البلاصة المسكّرة اللي يجرّب فيها ما تحلّتش في السرفار هذا."));
    if (now) { const s = el("section", "pt-w"), p = el("div", "gy-now"); p.setAttribute("role", "status"); p.append(el("span", "gy-s"), el("span", "", now.say)); s.append(p); if (now.words) { const q = el("p", "tl-n"); q.append(quote(now.words)); s.append(q); } if (j.queue) s.append(el("p", "tl-n", `وراها ${j.queue} في الصف.`)); t.push(s); }
    top.replaceChildren(...t); list.replaceChildren(...wait.map(x => x.state === "going" ? el("p", "tl-n", `التصليحة ${x.id} تتنشر توّا، والسرفار يعاود يحلّ.`) : one(x)));
    const f = j.faults.filter(x => x.state !== "repaired" && x.state !== "gone"), row = (a, b, c) => { const r = el("div", "en-r"), s = el("span"); s.append(el("b", "", a), el("small", "", b)); r.append(s); if (c) r.append(c); return r; };
    rest.classList.toggle("hidden", !f.length && !sad.length); rest.replaceChildren(...(f.length ? [el("h3", "", "أخطاء سمعها في السرفار"), ...f.map(x => { const b = ["new", "back", "hard"].includes(x.state) && j.on ? btn("en-b", "صلّحها", () => act("try", x.id)) : null; if (b) b.disabled = !!waits || !!j.now; return row(x.plain, `${x.n === 1 ? "مرّة" : x.n + " مرّات"} · ${ago(x.last)} · ${STATE[x.state] || ""}`, b); })] : []),
      ...(sad.length ? [el("h3", "", "ما نجّمش عليها"), ...sad.map(x => { const b = btn("en-b", "عاود", () => act("again", x.id)); b.disabled = !!waits || !!j.now; return row(x.words || "غلطة في السرفار", x.say, b); })] : []));
    done.classList.toggle("hidden", !out.length); done.replaceChildren(...(out.length ? [el("h3", "", "تنشرو"), ...out.map(x => { const b = btn("en-b", "رجّعها", async () => { if (await ask(`نرجّعو الكود كيف ما كان قبل التصليحة ${x.id}؟`)) act("undo", x.id); }); b.disabled = !!waits; return row(x.change, `تصليحة ${x.id} · ${ago(x.at || x.t)}`, b); })] : []));
    foot.textContent = (!f.length && !wait.length && !now ? "ما سمع حتى غلطة مازال. " : "") + "يخدم بموديلات بلاش: يصلّح الأخطاء الصغار، والكبار يخلّيهم لـ Claude. ما ينشر شي بلا كلمتك.";
  }
  turn(); return () => { live = false; clearTimeout(timer); };
}
