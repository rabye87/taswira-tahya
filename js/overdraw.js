// 🎨 7.1 the painter in the editor, for its owner: he stops the video where he wants something drawn, says it (or takes one of three ideas), sees it laid on
// his own pictures, and only then it becomes a film on the timeline. Two ways: see-through over the video, or a scene of its own between two pictures.
// The work is the server's (server/painter.py place()): the desk can be closed, its order waits in the project (P.paint).
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };
const X = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>', bare = t => String(t || "").replace(/^[^\p{L}]+/u, "");
let box = null, end = null;
export const isOpen = () => !!end;
export function close() { end?.(); end = null; box?.remove(); box = null; }

// d: { S, P(), now(), total(), ratio(), grab(ts) -> [JPEG in base64], said(a, b) -> the words, put(blob, order), toast, renew(), save() }
export function open(d, from = null) {
  close(); let live = true, timer = 0, view = null, ideas = null, busy = "", changing = false, was = "", src = "", srcId = ""; const S = d.S;
  const P = d.P(), all = d.total(), q = P.paint ??= {}; if (from) Object.assign(q, { id: from.id, from: from.id, film: false, order: from.order, as: "over", at: from.at, secs: from.d, job: "", put: true }); else if (!q.job && !q.id || q.put) { P.paint = { at: Math.min(d.now(), Math.max(0, all - 1)), secs: 4, as: "over" }; }
  const cur = () => d.P().paint ??= { at: d.now(), secs: 4, as: "over" };
  box = el("section"); box.id = "pdesk"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "الرسّام");
  const head = el("header"), x = btn("ib", "", close), at = el("small"), way = el("div", "pd-seg"), long = el("div", "pd-seg n"), form = el("form", "pd-f"), say = el("input"), go = el("button", "", "ارسم"), hints = el("div", "pd-h"), body = el("div", "pd-b"); x.innerHTML = X; x.setAttribute("aria-label", "سكّر"); head.append(el("b", "", "الرسّام"), at, x);
  say.maxLength = 300; say.dir = "rtl"; say.enterKeyHint = "go"; say.placeholder = "شنوّة نرسم هوني؟ مثلاً: سهم على الفنجان"; say.setAttribute("aria-label", "شنوّة نرسم هوني؟"); go.type = "submit"; form.append(say, go);
  form.onsubmit = e => { e.preventDefault(); const t = say.value.trim(); if (!t) return say.focus(); say.blur(); act("draw", t); };
  box.append(head, way, long, form, hints, body); document.body.append(box);

  const again = ms => { clearTimeout(timer); if (live) timer = setTimeout(turn, ms); };
  const secs = () => Math.min(cur().secs, Math.max(1, cur().as === "over" ? d.total() - cur().at : 12));
  async function place() { const c = cur(), n = secs(), ts = [0, 1, 2].map(i => Math.min(d.total() - .05, c.at + (c.as === "over" ? n * (i + .62) / 3 : (i - 1) * .4))).map(t => Math.max(0, t)); return JSON.stringify({ as: c.as, secs: n, ratio: d.ratio(), words: d.said(c.at - 1, c.at + n + 1), pics: await d.grab(ts), at: c.at, all: d.total(), about: "" }); }
  async function turn() {
    if (!live) return; if (document.hidden) return again(3000); let j; try { j = await S.painter(); } catch (e) { if (live && !view) off(e.status); return again(e.status === 404 || e.status === 405 ? 30000 : 8000); }
    if (!live) return; view = j; if (!("place" in j)) return off(404); const c = cur(); if (j.place && c.job && j.place.job === c.job && c.id !== j.place.id) { c.id = j.place.id; c.job = ""; c.put = false; d.save(); }
    if (j.bad && !j.now && (j.bad.id === c.job || c.film && j.bad.id === "v" + c.id)) { c.bad = bare(j.bad.say); if (j.bad.id === c.job) c.job = ""; c.film = false; d.save(); }
    draw(); if (c.film && j.place?.id === c.id && j.place.film && !busy) return lay(); again(j.now ? 2500 : 15000);
  }
  function off(status) { const old = status === 404 || status === 405; body.replaceChildren(el("p", "", old ? "السرفار متاعك مازال بالنسخة القديمة. حدّثو باش الرسّام يرسم في الفيديو." : status === 503 ? "الرسّام موقّف في السرفار." : status === 403 ? "الرسّام للمالك برك." : "السرفار ما جاوبش. نعاودو وحدنا."), ...(old ? [btn("cta", "حدّث السرفار", () => { close(); d.renew(); })] : [])); }
  async function act(a, text = "", id = "") {
    if (busy) return; const c = cur(); busy = a; delete c.bad; draw(true);
    try {
      const r = await S.painterDo(a, id, text, a === "film" || a === "up" || a === "down" ? "" : await place()); if (r.say) d.toast(bare(r.say).split("\n")[0]);
      if (a === "ideas") ideas = r.ideas || []; else if (r.ok && /^(draw|change|again)$/.test(a)) { Object.assign(c, { job: r.job, id: "", put: false, film: false, order: a === "draw" ? text : c.order }); if (a === "draw") say.value = ""; ideas = null; changing = false; src = ""; srcId = ""; d.save(); } else if (r.ok && a === "film") { c.film = true; d.save(); } else if (r.ok && a === "down") changing = true;
    } catch (e) { d.toast(e.message || "السرفار ما جاوبش"); } finally { busy = ""; if (live) { was = ""; await turn(); } }
  }
  async function lay() { const c = cur(); busy = "lay"; draw(true); try { const b = await S.painterFile(c.id, "mp4"); if (!live) return; c.film = false; await d.put(b, { ...c, secs: secs() }); cur().put = true; d.save(); close(); } catch { d.toast("الفيديو ما وصلش. عاود اضغط."); c.film = false; } finally { busy = ""; if (live) { was = ""; draw(); again(8000); } } }
  function pic(id, key) { const f = el("span", "pd-p"), i = el("img"); i.alt = "ثلاثة لقطات من الفيديو والرسمة فوقو"; f.append(i); if (src && srcId === key) i.src = src; else S.painterFile(id, "jpg").then(b => { if (!live) return; if (src) URL.revokeObjectURL(src); src = URL.createObjectURL(b); srcId = key; i.src = src; }).catch(() => f.remove()); return f; }
  const fmt = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
  function draw(force) {
    if (!live) return; const c = cur(), j = view, now = j?.now, mine = j?.place && c.id && j.place.id === c.id ? j.place : null, typing = document.activeElement?.tagName === "INPUT" && body.contains(document.activeElement) && document.activeElement.value;
    const key = JSON.stringify([c, now?.id, now?.say, now?.pic, mine, j?.on, j?.bad?.id, ideas, busy, changing]); if (!force && (key === was || typing)) return; was = key; at.textContent = `في ${fmt(c.at)}`;
    const free = !now && !busy && !c.job; go.disabled = !free || j && !j.on;
    way.replaceChildren(...[["over", "فوق الفيديو"], ["scene", "مشهد وحدو"]].map(([k, n]) => { const b = btn(c.as === k ? "on" : "", n, () => { c.as = k; ideas = null; draw(); }); b.setAttribute("aria-pressed", c.as === k); b.disabled = !free || !!mine; return b; }));
    long.replaceChildren(...[3, 4, 6, 8].map(n => { const b = btn(c.secs === n ? "on" : "", `${n} ث`, () => { c.secs = n; draw(); }); b.setAttribute("aria-pressed", c.secs === n); b.disabled = !free || !!mine; return b; }));
    hints.replaceChildren(...(mine || now || c.job ? [] : ideas ? ideas.map(t => btn("", t, () => { say.value = t; say.focus(); })) : [btn("ag", busy === "ideas" ? "يتفرّج في الفيديو..." : "عطيني أفكار", () => act("ideas"))])); for (const b of hints.children) b.disabled = !!busy || !free;
    const l = []; if (j && !j.on) l.push(el("p", "", j.why === "soon" ? "الرسّام يحضّر في روحو. عاود بعد دقيقة." : "الرسّام موقّف في السرفار هذا."));
    if (busy === "draw" || busy === "change" || busy === "again" || now || c.job && !j?.bad || busy === "lay") { const s = el("div", "pd-w"); s.setAttribute("role", "status"); s.append(el("i"), el("span", "", busy === "lay" ? "نحطّوها في الفيديو..." : now ? bare(now.say) : "نشوفو لقطات الفيديو...")); l.push(s); if (now?.pic && now.state !== "film") l.push(pic(now.id, now.id + now.say)); if (now) l.push(el("p", "", "ياخذ دقايق. تنجّم تسكّر، تلقاها هوني كي تكمل.")); }
    else if (c.bad) l.push(el("p", "pd-bad", c.bad));
    if (mine && !(now && now.state !== "film") && busy !== "lay") {
      l.push(pic(mine.id, mine.id)); if (!now) {
        const r = el("div", "pd-2"); for (const [k, t, v] of [["up", "عجبتني", 1], ["down", "ما عجبتنيش", -1]]) { const b = btn(mine.rate === v ? "on " + k : "", t, () => mine.rate !== v && act(k, "", mine.id)); b.setAttribute("aria-pressed", mine.rate === v); r.append(b); }
        const go2 = btn("cta", c.put ? "حطّها مرّة أخرى" : "حطّها في الفيديو", () => act("film", "", mine.id)), two = el("div", "pd-2"); two.append(btn("", "بدّل فيها حاجة", () => { changing = !changing; draw(); }), btn("", "رسمة أخرى", () => { d.P().paint = { at: Math.min(d.now(), Math.max(0, d.total() - 1)), secs: c.secs, as: c.as }; changing = false; draw(); say.focus(); })); l.push(go2, r, two);
        if (changing) { const f = el("form", "pd-f"), i = el("input"), b = el("button", "", "بدّل"); i.placeholder = "مثلاً: صغّر السهم وحطّو ليسار"; i.maxLength = 300; i.dir = "rtl"; i.setAttribute("aria-label", "شنوّة نبدّلو فيها"); b.type = "submit"; f.append(i, b); f.onsubmit = e => { e.preventDefault(); const t = i.value.trim(); if (!t) return i.focus(); i.blur(); act("change", t, mine.id); }; l.push(f); }
      }
    }
    body.replaceChildren(...l); for (const b of body.querySelectorAll("button")) b.disabled = !!busy;
  }
  end = () => { live = false; clearTimeout(timer); if (src) URL.revokeObjectURL(src); }; draw(); turn();
}
