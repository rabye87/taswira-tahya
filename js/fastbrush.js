// ⚡ 9.8 the quick free painter of the owner: the GPU that their own free Cloudflare account already has, reached through the bridge that brings the bot's messages (server/telegram-bridge.js 3,
// server/cloud.py). This sheet says whether it is there and how many pictures are left today; when it isn't, the few taps that put it there, once, with the code ready to copy.
import { open } from "./mate.js";
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
const btn = (c, t, f) => { const b = el("button", c, t); b.type = "button"; b.onclick = f; return b; };
const DASH = "https://dash.cloudflare.com/?to=/:account/workers-and-pages", TRY = "قطّوس برتقالي فوق سطح في مدينة تونس وقت الغروب";
// 9.9.1 pictures, not days: the number never stands without what it counts
const pics = n => n === 1 ? "تصويرة وحدة" : n === 2 ? "زوز تصاور" : `${n} ${n < 11 ? "تصاور" : "تصويرة"}`;
// what is said in one line on the home page: "" when there is nothing to say yet
export const line = me => { const c = me?.server?.cloud; return !c ? "" : c.ai ? c.left ? `باقي ${pics(c.left)} لليوم` : "يرجعو غدوة" : "مازالت ما تركّبتش"; };
// Cloudflare's own buttons, one after the other: ["a", "b"] is tap a, then b; a line of words stays words, with «...» for what is written there as it is
const words = t => { const p = el("p"); for (const [i, x] of t.split(/«([^»]+)»/).entries()) if (i % 2) { const b = el("bdi", "cf-k", x); b.dir = "ltr"; p.append(b); } else p.append(x); return p; };
const taps = l => { const p = el("p", "cf-w"); l.forEach((x, i) => { const s = el("span"), b = el("bdi", "cf-k", x); b.dir = "ltr"; if (i) s.append(el("i", "", "←")); s.append(b); p.append(s); }); return p; };

// box: where it is written; S: js/server.js; toast: a short line; renew: the server is an old one
export function sheet(box, S, toast, renew) {
  let live = true, timer = 0, was = "", code = "", told = false;
  const get = async () => { if (code) return code; const r = await fetch(new URL("../server/telegram-bridge.js", import.meta.url), { cache: "no-cache" }), t = r.ok ? await r.text() : ""; if (!/const VERSION = "\d+";/.test(t)) throw new Error("no code"); return code = t; };
  get().catch(() => {});
  async function copy(b) {
    let ok = false, t = ""; try { t = await get(); } catch { return toast("ما نجّمناش نجيبو الكود. ثبّت الكونكسيون وعاود."); }
    try { await navigator.clipboard.writeText(t); ok = true; } catch { const a = el("textarea"); a.value = t; a.style.cssText = "position:fixed;opacity:0"; document.body.append(a); a.select(); ok = document.execCommand("copy"); a.remove(); }
    toast(ok ? "الكود تنسخ" : "ما تنسخش. عاود اضغط."); if (ok) b.textContent = "تنسخ. عاود انسخو";
  }
  const step = (n, ...rest) => { const l = el("li"); l.append(el("b", "", n), ...rest.map(x => Array.isArray(x) ? taps(x) : typeof x === "string" ? words(x) : x)); return l; };
  function setup(c) {
    const o = el("ol", "cf-l"), late = S.late("9.8"), name = /^https:\/\/([a-z0-9-]+)\./.exec(c?.at || "")?.[1];
    if (late) o.append(step("حدّث السرفار", "ضغطة وحدة، واستنّى دقيقتين.", btn("btn", "حدّث السرفار", renew)));
    if (!c?.ai) o.append(step("شعّل الرسّام في Cloudflare", "حلّ Cloudflare واضغط بالترتيب:", [name || "الجسر متاعك", "Bindings", "Add binding", "Workers AI"], "في «Variable name» اكتب «AI»، ومبعد اضغط «Add binding».", btn("btn ghost", "حلّ Cloudflare", () => open(DASH))));
    if (!(c?.bridge >= 3)) o.append(step("حطّ الكود الجديد", btn("btn ghost", "انسخ الكود", e => copy(e.currentTarget)), "ارجع لـ Cloudflare واضغط:", [name || "الجسر متاعك", "Edit code"], "فسّخ المكتوب الكل، ألصق الكود، واضغط «Deploy»."));
    o.append(step("ثبّت", "استنّى دقيقة، ومبعد:", btn("btn ghost", "ثبّت", async e => { const b = e.currentTarget; b.disabled = true; told = true; await turn(true); if (b.isConnected) b.disabled = false; })));
    return o;
  }
  function trial() {
    const s = el("div", "cf-t"), b = btn("btn", "جرّبو توّا", async () => {
      b.disabled = true; const t0 = Date.now(); try { const p = await S.draw(TRY, "1:1", q => { b.textContent = q.ahead ? `في الصف، قدّامك ${q.ahead}` : q.stage || "يرسم"; }); if (!live) return; const i = el("img"); i.alt = TRY; i.src = URL.createObjectURL(p); i.onload = () => URL.revokeObjectURL(i.src); s.querySelector("figure")?.remove(); const f = el("figure"); f.append(i, el("figcaption", "", `ترسمت في ${Math.round((Date.now() - t0) / 1000)} ثانية`)); s.prepend(f); }
      catch (e) { if (live) toast(e.message); } if (live) { b.disabled = false; b.textContent = "عاود جرّب"; } }); s.append(el("p", "tl-n", `«${TRY}»`), b); return s;
  }
  function draw(me) {
    const c = me?.server?.cloud, k = JSON.stringify([c?.bridge, c?.at, c?.ai, c?.left, c?.rests, c?.why, S.late("9.8")]);
    if (told && c && !c.ai) { told = false; toast(c.bridge >= 3 ? "الكود في بلاصتو. ناقص كان Workers AI باسم AI." : "مازال: الكود الجديد ما وصلش للجسر."); }
    if (k === was) return; was = k;
    const top = el("div", "en-1"), h = el("h3", "", c?.ai ? "تخدم" : "بلاش، ومرّة وحدة"), p = el("p", "cf-p"), low = c?.ai && c.rests && c.left ? el("p", "tl-n", `الرسّام السريع مرتاح شويّة، ويرجع وحدو في دقيقة.${c.why ? ` (${c.why})` : ""}`) : "";
    if (c?.ai) { p.textContent = c.left ? `باقي ${pics(c.left)} سريعة لليوم. كل ليلة يرجعو ${pics(c.of)}، ديما وبلاش. كي يوفاو، السرفار يكمّل يرسم وحدو بلا حدّ.` : "التصاور السراع متاع اليوم كمّلو، ويرجعو وحدهم غدوة. السرفار يرسم توّا وحدو، أبطى شويّة وبلا حدّ."; top.append(h, p, low, trial()); }
    else { p.textContent = "حسابك المجاني في Cloudflare فيه رسّام قويّ: قريب 90 تصويرة كل نهار، ونفس الوجه يبقى في الفيلم الكل. كي يوفاو، السرفار يكمّل وحدو."; top.append(h, p, setup(c)); }
    box.replaceChildren(top);
  }
  async function turn(now = false) {
    clearTimeout(timer); if (!live || !box.isConnected) return; if (!document.hidden || now) { const me = await S.me().catch(() => null); if (!live) return; if (me?.owner) draw(me); else if (!was) box.replaceChildren(el("p", "tl-n", "السرفار ما جاوبش. نعاودو وحدنا.")); else if (told) { told = false; toast("السرفار ما جاوبش. عاود بعد دقيقة."); } }
    timer = setTimeout(turn, 9000);
  }
  box.replaceChildren(el("p", "tl-n", "نشوفو...")); turn(true);
  return () => { live = false; clearTimeout(timer); };
}
