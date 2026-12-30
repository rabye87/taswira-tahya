// 💬 4.3 the agent's popup: a round button that floats over the page, and the small window that comes out of it. Written
// or spoken; the page gives what to do with it. The same one on the home page and in the studio.
const I = { face: "M12 4c5 0 9 3.100 9 7.200s-4 7.200-9 7.200c-.9 0-1.800-.1-2.600-.3L5 20.500l.7-3.600C4 15.600 3 13.500 3 11.200 3 7.100 7 4 12 4ZM9.200 10.300v1.700M14.800 10.300v1.700", x: "M6 6l12 12M18 6 6 18", mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3M5 11a7 7 0 0 0 14 0M12 18v3", send: "M20 4 4 11l6 2.500M20 4l-7 16-3-6.500M20 4 10 13.500", stop: "M8 8h8v8H8z", add: "M12 5v14M5 12h14" };
const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`, $ = id => document.getElementById(id);
import { keep as keepAll, talk as talkAll, wake } from "./memory.js";

export function popup({ title, hello, hint, chips = [], onSay, onOpen, onClose, onFiles, host = document.body, bar = null }) {
  // 10.2 bar: { hint, lines(), kept(t, a) }: the talk stays in view under the video, with what the AI said last and what can be picked; the window is its whole length
  const talk = n => bar ? bar.lines().slice(-n) : talkAll(n), keep = (t, a) => { keepAll(t, a); if (bar && t) bar.kept(String(t), a); };
  if (bar) host.insertAdjacentHTML("beforeend", `<div id="barT"><button id="agFab" type="button" aria-label="الديسكسيون الكل" aria-expanded="false">${svg(I.face)}<i></i></button><p id="barSay" aria-live="polite"></p><button id="barFold" type="button" aria-label="صغّر البار">${svg("m7 10 5 5 5-5")}</button></div><div id="barB"></div><form id="barF"><textarea id="barI" rows="1" maxlength="6000" enterkeyhint="send" autocomplete="off" aria-label="احكي مع المساعد" placeholder="${bar.hint}"></textarea><button type="button" id="barM" aria-label="احكي بصوتك">${svg(I.mic)}</button><button id="barS" aria-label="ابعث">${svg(I.send)}</button></form>`);
  else host.insertAdjacentHTML("beforeend", `<button id="agFab" aria-label="كلّم المساعد" aria-expanded="false">${svg(I.face)}<i></i></button>`);
  document.body.insertAdjacentHTML("beforeend", `<section id="ai" class="hide" role="dialog" aria-label="${title}"><header><span class="ag-f">${svg(I.face)}</span><div><b>${title}</b><small id="aiSub"></small></div><button id="aiX" aria-label="سكّر">${svg(I.x)}</button></header>
    <div id="aiLog" aria-live="polite"></div><div id="aiChips"></div><form id="aiForm">${onFiles ? `<button type="button" id="aiAdd" aria-label="زيد فيديوات، تصاور وموسيقى">${svg(I.add)}</button><input type="file" id="aiFiles" accept="video/*,image/*,audio/*" multiple hidden>` : ""}<textarea id="aiSay" rows="1" maxlength="6000" enterkeyhint="send" autocomplete="off" placeholder="${hint}"></textarea><button type="button" id="aiMic" aria-label="احكي بصوتك">${svg(I.mic)}</button><button id="aiGo" aria-label="ابعث">${svg(I.send)}</button></form></section>`);
  const box = $("ai"), L = $("aiLog"), fab = $("agFab"), say = $("aiSay"), on = () => !box.classList.contains("hide");
  // held: something that stays in view (two videos side by side) while lines come under it, until the person goes on to something else
  let ticks = 0, held = null, was = -1, hand = false; const end = () => { if (held && !held.isConnected) return me.hold(null); if (!held) { L.scrollTop = L.scrollHeight; return; } if (hand && was >= 0 && Math.abs(L.scrollTop - was) > 14) return; hand = false; L.scrollTop += held.getBoundingClientRect().top - L.getBoundingClientRect().top - 2; was = L.scrollTop; };
  for (const n of ["wheel", "touchmove"]) L.addEventListener(n, () => { hand = true; }, { passive: true });      // only the person's own finger moves it away
  new MutationObserver(() => { if (held) end(); }).observe(L, { childList: true, subtree: true });      // something above it went away, a line came under it
  const me = {
    get isOpen() { return on(); }, get talk() { return talk(16).map(({ a, t }) => ({ a, t })); },
    hold(el) { if (el && bar) me.open(); held = el; was = -1; box.classList.toggle("two", !!el); end(); },
    open(soft) { if (on()) return; if (bar && soft) { me.fold(false); return; } held = null; box.classList.remove("hide", "mini", "two"); fab.classList.add("on"); fab.setAttribute("aria-expanded", "true"); me.dot(false); if (!L.children.length) { me.log("", hello); const l = talk(4); if (l.length) { if (Date.now() - (l.at(-1).at || Date.now()) > 18e5) me.log("", "نتفكّر وين وقفنا:").className = "by"; for (const m of l) me.log("", m.t, !m.a); } } end(); onOpen?.(); },
    close() { if (!on()) return; box.classList.add("hide"); box.classList.remove("mini"); fab.classList.remove("on"); fab.setAttribute("aria-expanded", "false"); say.blur(); onClose?.(); },
    mini(v) { box.classList.toggle("mini", v); end(); },           // one line only, so the work behind it is seen
    dot(v) { fab.classList.toggle("new", v); },
    sub(t) { $("aiSub").textContent = t; }, title(t, f) { const b = box.querySelector("header b"); b.textContent = t || title; box.setAttribute("aria-label", b.textContent); const l = fab.querySelector("span"); if (l) l.textContent = b.textContent; if (f) { b.parentNode.classList.add("tap"); b.parentNode.onclick = f; } },
    log(who, t, mine) { if (mine && held) me.hold(null); const p = document.createElement("p"); if (mine) p.className = "me"; else if (who) p.className = "did"; if (who) { const b = document.createElement("b"); b.textContent = who + ": "; p.append(b); } p.append(t); p.at0 = performance.now(); L.append(p); while (L.children.length > 60) L.firstChild.remove(); end(); return p; },
    put(el, soft) { if (bar && !soft) me.open(); L.append(el); end(); },
    keep,
    // 5.4 the seconds are counted, and a long wait can be stopped (stop); step(text) says what is being done
    wait(v, stop) { clearInterval(ticks); box.querySelector(".dots")?.remove(); if (v) { const d = document.createElement("p"), t0 = Date.now(), s = document.createElement("span"); d.className = "dots"; d.setAttribute("aria-label", "يخمّم"); d.innerHTML = "<i></i><i></i><i></i>"; d.append(s); L.append(d); end();
      ticks = setInterval(() => { const n = Math.round((Date.now() - t0) / 1000); if (n < 2) return; s.textContent = `${d.dataset.t || ""} · ${n} ث`.replace(/^ · /, ""); if (stop && !d.querySelector("button")) { const b = document.createElement("button"); b.type = "button"; b.textContent = "بطّل"; b.onclick = () => { b.remove(); stop(); }; d.append(b); end(); } }, 500); } fab.classList.toggle("busy", !!v); },
    step(t, p) { const d = box.querySelector(".dots"); if (!d) return; d.dataset.t = t; const s = d.querySelector("span"); s.textContent = t + (s.textContent.match(/ · \d+ ث$/)?.[0] || ""); if (p != null) { d.classList.add("far"); d.style.setProperty("--p", p); } },
    buttons(list) { const r = document.createElement("div"); r.className = "ag-b"; r.append(...list.map(([n, f, soft]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = n; b.className = soft ? "soft" : "cta"; b.onclick = () => { bar?.tap?.(); if (held) me.hold(null); f(b, r); }; return b; })); L.append(r); end(); return r; },
    chips(list) { $("aiChips").replaceChildren(...list.map(c => { const [n, f] = Array.isArray(c) ? c : [c, null], b = document.createElement("button"); b.type = "button"; b.textContent = n; b.onclick = () => f ? f() : onSay(n); return b; })); },
    fab,
    // the talk of another project: its lines, each with what it changed (tools(m) gives the button of a line, or nothing)
    load(list, tools) { held = null; L.replaceChildren(); for (const m of list) { const p = me.log("", m.t, !m.a), b = m.a && tools?.(m); p.m = m; if (b) p.append(b); } if (!list.length) me.log("", hello).className = "hi"; show(); },
    last() { return [...L.children].filter(p => p.tagName === "P" && !/\b(?:me|by|dots|hi)\b/.test(p.className)).at(-1); },
    idle(t, l, plain) { rest = { t, l, plain }; show(); }, fold(v) { if (bar) { host.classList.toggle("fold", v); show(); } }, focus() { (bar && !on() ? $("barI") : say).focus(); },
  };
  // what the bar shows is read from the window: the last words of the AI, what it waits for, what can be picked
  let rest = { t: "", l: [] }, drawn = 0; const paint = () => {
    drawn = 0; const all = [...L.children], from = all.findLastIndex(p => p.classList.contains("me")), now = all.slice(from + 1), dots = L.querySelector(".dots"), row = now.filter(x => x.classList.contains("ag-b") && x.children.length).at(-1), said = now.filter(p => p.tagName === "P" && !/\b(?:by|dots|hi)\b/.test(p.className)), text = p => [...p.childNodes].filter(n => !n.classList?.contains("ln-u")).map(n => n.textContent).join("");
    const t = dots ? dots.querySelector("span")?.textContent || "نخمّم..." : said.filter(p => said.at(-1).at0 - (p.at0 || 0) < 2500).slice(-3).map(text).join(" ") || rest.t; $("barSay").textContent = t; $("barSay").classList.toggle("wait", !!dots); const own = dots ? [...dots.querySelectorAll("button")] : row ? [...row.children] : [], b = (n, f, c) => { const x = document.createElement("button"); x.type = "button"; x.textContent = n; x.className = c || ""; x.onclick = f; return x; };
    $("barB").replaceChildren(...own.map(x => b(x.textContent, () => x.click(), x.classList.contains("cta") ? "hot" : "")), ...(dots ? [] : !row ? rest.l.map(([n, f], i) => b(n, f, i || rest.plain ? "" : "hot")) : [])); $("barB").scrollTo?.({ left: 0 }); host.classList.toggle("quiet", !t && !$("barB").children.length);
  }, show = () => { if (bar && !drawn) drawn = requestAnimationFrame(paint); };
  if (bar) {
    new MutationObserver(show).observe(L, { childList: true, subtree: true, characterData: true }); $("barSay").onclick = () => me.open(); $("barFold").onclick = () => me.fold(!host.classList.contains("fold"));
    const I2 = $("barI"), grow = () => { host.classList.toggle("typed", !!I2.value.trim()); I2.style.height = ""; if (I2.value) I2.style.height = Math.min(I2.scrollHeight + 2, innerHeight * .24) + "px"; }; I2.oninput = grow; I2.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !I2.value.includes("\n")) { e.preventDefault(); $("barF").requestSubmit(); } };
    $("barF").onsubmit = e => { e.preventDefault(); const t = I2.value.trim(); if (!t) return; I2.value = ""; grow(); I2.blur(); me.fold(false); onSay(t); }; $("barM").onclick = () => $("aiMic").click();
  }
  setTimeout(wake, 1500); fab.onclick = () => on() ? me.close() : me.open(); $("aiX").onclick = () => me.close(); me.chips(chips);
  $("aiForm").onsubmit = e => { e.preventDefault(); if (rec) return rec.stop(); const t = say.value.trim(); if (!t) return; say.value = ""; tall(); box.classList.remove("typed"); say.blur(); onSay(t); };
  // a long brief has room: the field grows with it. One line: the keyboard's button sends; several lines: it goes to the next line
  const tall = () => { say.style.height = ""; if (say.value) say.style.height = Math.min(say.scrollHeight + 2, innerHeight * .3) + "px"; };
  say.oninput = () => { box.classList.toggle("typed", !!say.value.trim()); tall(); };
  say.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !say.value.includes("\n")) { e.preventDefault(); $("aiForm").requestSubmit(); } };
  if (onFiles) { $("aiAdd").onclick = () => $("aiFiles").click(); $("aiFiles").onchange = e => { const l = [...e.target.files]; e.target.value = ""; if (l.length) onFiles(l); }; }

  // the voice: a tap starts it, a silence ends it
  let rec = null;
  $("aiMic").onclick = async () => {
    if (rec) return rec.stop(); let st; try { st = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); } catch { return me.log("", "التلفون ما عطاش الإذن للميكرو. اكتبلي لوطى."); }
    const parts = [], r = rec = new MediaRecorder(st), ac = new (window.AudioContext || window.webkitAudioContext)(), an = ac.createAnalyser(), b = new Uint8Array(an.fftSize = 512), t0 = Date.now(); ac.createMediaStreamSource(st).connect(an); let spoke = 0, last = t0;
    box.classList.add("rec"); host.classList.toggle("rec", !!bar); if (bar) { $("barM").innerHTML = svg(I.stop); me.idle("نسمع فيك... احكي", []); } $("aiMic").innerHTML = svg(I.stop); const old = say.placeholder; say.placeholder = "نسمع فيك... احكي";
    const T = setInterval(() => { an.getByteTimeDomainData(b); let m = 0; for (const v of b) m = Math.max(m, Math.abs(v - 128)); box.style.setProperty("--lv", Math.min(1, m / 60)); const n = Date.now(); if (m > 14) { spoke += 1; last = n; } if (n - t0 > 25000 || (spoke > 2 && n - last > 1400) || (spoke <= 2 && n - t0 > 8000)) r.state === "recording" && r.stop(); }, 80);
    r.ondataavailable = e => e.data.size && parts.push(e.data);
    r.onstop = async () => { clearInterval(T); st.getTracks().forEach(t => t.stop()); ac.close(); rec = null; box.classList.remove("rec"); if (bar) { host.classList.remove("rec"); $("barM").innerHTML = svg(I.mic); bar.woke?.(); } $("aiMic").innerHTML = svg(I.mic); say.placeholder = old; if (spoke <= 2) return me.log("", "ما سمعت شي. عاود قرّب من التلفون.");
      try { const { toWav } = await import("./media.js"), { wav } = await toWav(new Blob(parts, { type: r.mimeType || "audio/webm" }), 28); onSay("", wav); } catch { me.log("", "الصوت ما تقراش. اكتبلي لوطى."); } };
    r.start(250);
  };
  // A button that is pressed while the keyboard is open: the field lets go after the press, not before it. Otherwise the page moves under the finger and the
  // press falls beside the button
  const field = () => { const f = document.activeElement; return f?.matches?.('textarea,[contenteditable],input:not([type=range],[type=checkbox],[type=radio],[type=file],[type=color])') ? f : null; }; let typed = null;
  document.addEventListener("pointerdown", e => { const f = field(), b = f && e.target.closest?.("button,a,label,[role=button],[role=radio],[role=tab]"); typed = b && !b.contains(f) && !b.disabled ? f : null; if (typed) e.preventDefault(); }, true);
  addEventListener("click", () => { const f = typed; typed = null; if (f) setTimeout(() => { if (document.activeElement === f) f.blur(); }, 60); });
  // the keyboard pushes the window up instead of covering it
  const vv = window.visualViewport; if (vv) vv.addEventListener("resize", () => { document.documentElement.style.setProperty("--kb", Math.max(0, innerHeight - vv.height - vv.offsetTop) + "px"); end(); });
  return me;
}
