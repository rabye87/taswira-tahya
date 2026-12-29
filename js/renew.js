// 🔄 5.8 the server is brought up to date by one tap of its owner, from any page. A server older than 5.8 can't be asked by the app: the message
// for the bot is then written ready in its chat, and only has to be sent. Nobody else ever sees this.
import * as S from "./server.js";
let box = null, busy = false; const wait = ms => new Promise(r => setTimeout(r, ms)), el = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; };
// at the top of the home page; over any other screen
function show(title, small, buttons = []) {
  if (!box) { box = el("div", "", "renew"); box.setAttribute("role", "status"); const at = document.getElementById("home"); if (at?.offsetParent) { box.classList.add("in"); at.prepend(box); } else document.body.append(box); } const t = el("div"), row = el("p"); t.append(el("b", title), el("small", small)); for (const [n, f, soft] of buttons) { const b = el("button", n, soft ? "soft" : ""); b.type = "button"; b.onclick = f; row.append(b); } box.replaceChildren(t, ...(buttons.length ? [row] : [])); return box;
}
const away = () => { box?.remove(); box = null; };
// 9.5 over the editor it goes as soon as there is work on the table: it would lie on the picture
export const rest = () => { if (!busy && box && !box.classList.contains("in") && !told) away(); }; let told = false;
// asked: the person wanted something that needs it; else it is offered at most every six hours. now: it was tapped where it was told
export function offer(asked = false, now = false) {
  if (!S.isOwner() || busy) return; if (now) return go(); if (box) return; told = asked; if (!asked && Date.now() - +(localStorage.getItem("renew_no") || 0) < 216e5) return;
  show("السرفار متاعك على نسخة قديمة", "نحدّثوه بضغطة وحدة، دقيقتين برك.", [["حدّث السرفار", go], ["مبعد", () => { localStorage.setItem("renew_no", Date.now()); away(); }, true]]);
}
async function go() {
  if (busy) return; busy = true; try {
    show("نطلبو من السرفار يتحدّث...", "ما تسكّرش التطبيق."); const how = await S.renew(); if (how === "busy") { show("السرفار يخدم في فيديو توّا", "كي يكمّل عاود اضغط.", [["عاود", () => { busy = false; go(); }], ["مبعد", away, true]]); return; } if (how === "off") { show("السرفار ما جاوبش", "ثبّت في الكونكسيون وعاود.", [["عاود", () => { busy = false; go(); }], ["مبعد", away, true]]); return; }
    if (how === "chat") show("حلّينا Rabyebot", "ابعثلو /update (كان ما لقيتهاش مكتوبة وحدها، اكتبها). ومبعد ارجع هوني، نستنّاو فيه.", [["عاود حلّو", () => S.chat(), true], ["سكّر", away, true]]); const t0 = Date.now(); let down = how === "chat" ? null : 0;
    while (Date.now() - t0 < 42e4) { if (!box) return; if (down != null) show("السرفار يتحدّث", `${Math.round((Date.now() - t0) / 1000)} ثانية. تنجّم تكمّل خدمتك.`); await wait(5000); if (await S.check(9000, true) && !S.late()) { show("السرفار تحدّث", "كل شي حاضر."); dispatchEvent(new Event("server-new")); setTimeout(away, 4000); return; } }
    show("السرفار مازال ما كمّلش", "استنّى شويّة وعاود حلّ التطبيق.", [["سكّر", away, true]]);
  } finally { busy = false; }
}
addEventListener("server-old", () => offer(true));
