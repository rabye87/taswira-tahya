// 🎬 5.9 one screen for a finished video, the same on the two pages: the video itself, where it is now, the button that brings it into the phone, and
// (in the montage) what the reviewer found in it. Nothing else is written over it.
import * as Give from "./give.js";
const I = { x: "M6 6l12 12M18 6 6 18", down: "M12 4v11M7 10.500l5 5 5-5M5 20h14", chat: "M12 4c5 0 9 3.100 9 7.200s-4 7.200-9 7.200c-.9 0-1.800-.1-2.600-.3L5 20.500l.7-3.600C4 15.600 3 13.500 3 11.200 3 7.100 7 4 12 4Z", out: "M12 15V4M7.500 8.500 12 4l4.500 4.500M5 12.500V19a1.500 1.500 0 0 0 1.500 1.500h11A1.500 1.500 0 0 0 19 19v-6.500", ok: "m5 12.500 4.500 4.500L19.500 7", no: "M12 7v6.500M12 17v.2" };
const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`, el = (t, c = "", s = "") => { const e = document.createElement(t); e.className = c; if (s) e.textContent = s; return e; };
let now = null;
export const isOpen = () => !!now;
export const close = () => now?.close();

// { blob or url, poster, ratio: [w, h], name, caption, sub: "0:12 · 8 MB", auto: bring it out at once, more: [[text, f]...], onClose, kind }
export function show({ blob = null, url = "", ratio = null, name = "taswira.mp4", caption = "", title = "الفيديو حاضر", sub = "", auto = true, more = [], onClose = null }) {
  now?.close(true); const box = el("section"), src = blob ? URL.createObjectURL(blob) : url, film = document.createElement("video"), st = el("p", "fi-s"), acts = el("div", "fi-a"), chk = el("div", "fi-c"), foot = el("div", "fi-f"), tg = Give.inTg(); box.id = "fin"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", title);
  const head = el("header"), h = el("div"), x = el("button", "ib"); x.innerHTML = svg(I.x); x.setAttribute("aria-label", "سكّر"); h.append(el("b", "", title), el("small", "", sub)); head.append(h, x); Object.assign(film, { src, controls: true, playsInline: true, loop: true, preload: "auto" }); if (ratio) film.style.aspectRatio = ratio.join(" / "); st.setAttribute("aria-live", "polite");
  const btn = (t, ic, f, cl) => { const b = el("button", cl); b.type = "button"; b.innerHTML = (ic ? svg(ic) : "") + "<span></span>"; b.lastChild.textContent = t; b.onclick = () => f(b); return b; };
  const say = (t, c = "") => { st.className = "fi-s " + c; st.replaceChildren(el("i"), el("span", "", t)); if (c === "ok" || c === "no") st.firstChild.innerHTML = svg(I[c]); };
  let going = null; const put = f => going ??= (async () => { save.disabled = true; say("نحضّرو...", "on"); try { const t = await f(); t ? say(t, "ok") : say("محفوظ في «خدماتي». نزّلو كي تحب."); } catch (e) { say(`ما وصلش: ${e.message || e}. الفيديو محفوظ في «خدماتي»، عاود اضغط على الزر.`, "no"); } finally { save.disabled = false; going = null; } })();
  const bring = () => put(() => Give.save({ blob, url, name, caption, say: t => say(t, "on") })), save = btn("نزّلو في التلفون", I.down, bring, "cta"); acts.append(save, tg ? btn("حلّ الشات", I.chat, () => Give.chat(), "soft") : btn("بارتاجيه", I.out, () => put(() => Give.share({ blob, url, name })), "soft"));
  for (const [t, f] of more) foot.append(btn(t, "", () => f(me), "soft")); const body = el("div", "fi-b"); body.append(film, st, acts, chk, foot); box.append(head, body); document.body.append(box); document.body.classList.add("fin");
  // Telegram's own back button closes it, like any page of the phone
  const back = window.Telegram?.WebApp?.BackButton, me = { el: box, film, say, bring, close(quiet) { if (now !== me) return; now = null; film.pause(); film.removeAttribute("src"); film.load(); if (blob) URL.revokeObjectURL(src); box.remove(); document.body.classList.remove("fin"); removeEventListener("keydown", esc); if (tg) try { back?.offClick(shut); back?.hide(); } catch {} if (!quiet) onClose?.(); },
    // what the reviewer says stays in one place under the video (js/studio.js inspect)
    log(who, t) { const p = el("p", "", t); chk.append(p); return p; }, keep() {}, put(e) { chk.append(e); }, wait(v, stop) { clearInterval(tick); chk.querySelector(".fi-w")?.remove(); if (!v) return; const w = el("p", "fi-w"), t0 = Date.now(), s = el("span"); w.append(el("i"), s); chk.append(w); tick = setInterval(() => { s.textContent = `${w.dataset.t || "نثبّتو فيه"} · ${Math.round((Date.now() - t0) / 1000)} ث`; }, 500); s.textContent = "نثبّتو فيه"; },
    step(t) { const w = chk.querySelector(".fi-w"); if (w) { w.dataset.t = t; w.lastChild.textContent = t; } }, buttons(l) { const r = el("div", "fi-r"); r.append(...l.map(([t, f, soft]) => btn(t, "", b => f(b, r), soft ? "soft" : "cta"))); chk.append(r); return r; }, clear() { clearInterval(tick); chk.replaceChildren(); }, dot() {}, get isOpen() { return true; } };
  let tick = 0; const shut = () => me.close(), esc = e => e.key === "Escape" && shut(); x.onclick = shut; addEventListener("keydown", esc); if (tg) try { back?.onClick(shut); back?.show(); } catch {}
  now = me; const quiet = localStorage.getItem("auto_save") === "0"; if (!auto || quiet || !blob) say("محفوظ في «خدماتي».", "ok"); else if (tg) put(async () => (await Give.lend(blob, caption, t => say(t, "on"))).chat ? "وصلك في الشات مع Rabyebot. اضغط «نزّلو» باش يدخل للتلفون." : "حاضر. اضغط «نزّلو في التلفون»."); else if (/iPhone|iPad/.test(navigator.userAgent)) say("حاضر. اضغط «نزّلو في التلفون»."); else bring();
  return me;
}
