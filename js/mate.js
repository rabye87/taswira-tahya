// 🧑‍🚀 6.9 the owner's own agent, on the phone (the mind is on the server: server/mate.py, its browser: server/surf.py). It has the name that its
// person gave it; while it looks something up, the page it is on is seen here, live, with what it is doing; the sites that it read come under the answer.
import { plain } from "./library.js";
const el = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; }, wait = ms => new Promise(r => setTimeout(r, ms));
const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`, GLOBE = "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18";
const js = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, put = (k, v) => { try { localStorage.setItem(k, typeof v === "string" ? v : JSON.stringify(v)); } catch {} };
export const able = () => !!js("me", {}).owner && localStorage.getItem("server_mate") === "1", name = () => localStorage.getItem("mate_name") || "", notes = () => js("mate_notes", []).filter(x => typeof x === "string");
export const open = url => { const t = window.Telegram?.WebApp; t?.openLink && t.initData ? t.openLink(url) : window.open(url, "_blank", "noopener"); };

// what the server knows of itself: its name and what it remembers, kept here too so that they are seen at once
export async function sync(S) { const d = await S.mateMe(), n = localStorage.getItem("mate_named"); if (n && n !== d.name) { d.name = n; tell(async () => S, n); } put("mate_name", d.name || name()); put("mate_notes", d.notes || []); put("mate_surf", d.surf?.browser || ""); return d; }
export function drop(t) { put("mate_notes", notes().filter(x => x !== t)); import("./server.js").then(async S => { if (await S.ensureId()) await S.mateSet("forget", t); }).catch(() => {}); }
export function forget(of) { const k = plain(of).split(" ").filter(x => x.length > 2), hit = notes().filter(n => { const t = plain(n); return k.length && k.every(x => t.includes(x.replace(/^ال/, "").slice(0, 4))); }); hit.forEach(drop); return hit; }

// «نسمّيك زيزو», «اسمك زيزو», «بدّل اسمك زيزو»
export function called(text) { const m = plain(text).match(/^(?:باش |نحب )?(?:(?:ن|ا)?سمي(?:تك|ك)|(?:بدل )?اسمك(?: (?:يولي|هو|توا|ولي))?|يولي اسمك) (\S+(?: \S+)?)$/); if (!m || /[؟?]/.test(text) || /^(شنو|شنيه|اش|علاش|كيفاش|موش|مش)/.test(m[1])) return ""; return text.trim().split(/\s+/).slice(-m[1].split(" ").length).join(" ").slice(0, 24); }
// the name is here at once; the server is told behind it, and again the next time when it doesn't answer («mate_named»: not told yet)
const tell = (S, n) => S().then(s => s.mateSet("name", n)).then(() => { if (localStorage.getItem("mate_named") === n) localStorage.removeItem("mate_named"); }).catch(() => {});
export function rename(ag, S, n) { n = n.replace(/[^\p{L}\p{N}_ '-]/gu, "").trim().slice(0, 24); if (!n) return name(); put("mate_name", n); put("mate_named", n); ag.title(n); tell(S, n); return n; }
// asked once, when it is met for the first time; later by a tap on its name
export function baptise(ag, S, first) {
  const f = el("form", "", "brief nm"), i = el("input"), b = el("button", "هاذا اسمك", "cta"); i.maxLength = 24; i.placeholder = "مثلاً: زيزو"; i.value = name(); i.setAttribute("aria-label", "اسم الوكيل"); f.append(el("b", first ? "شنوّة تحب تسمّيني؟" : "بدّل اسمي"), i, b); put("mate_met", "1");
  f.onsubmit = e => { e.preventDefault(); if (!i.value.trim()) return i.focus(); rename(ag, S, i.value); f.remove(); ag.log("", `باهي، من توّا اسمي ${name()}.`); }; ag.put(f); if (!first) i.focus(); return f;
}

// the window of its browser in the talk: the address, the page as it sees it, and what it does now
function window_() {
  const box = el("div", "", "web"), bar = el("div", "", "web-b"), at = el("span", "يحلّ المتصفّح"), im = el("img"), now = el("p", "", "web-n"); bar.innerHTML = svg(GLOBE); bar.append(at); im.alt = ""; im.hidden = true; box.append(bar, im, now); let shot = 0, url = "", getting = false;
  im.onclick = () => box.classList.toggle("big");
  return { box, async show(S, v) {
    const s = v.steps.at(-1); if (s && now.textContent !== s.t) now.textContent = s.t; if (v.url) { let h = ""; try { h = new URL(v.url).hostname.replace(/^www\./, ""); } catch {} at.textContent = h || "يلوّج"; } else if (v.steps.length) at.textContent = v.title || "يلوّج";
    if (v.shot > shot && !getting) { getting = true; const n = v.shot; try { const b = await S.mateShot(v.id), u = URL.createObjectURL(b); await new Promise(r => { im.onload = im.onerror = r; im.src = u; }); if (url) URL.revokeObjectURL(url); url = u; shot = n; im.hidden = false; im.alt = `الصفحة: ${v.title || at.textContent}`; } catch {} getting = false; }
  }, end(v) { const n = v.steps.length; box.classList.add("done"); now.textContent = n === 1 ? "خطوة وحدة" : n === 2 ? "زوز خطوات" : `${n} خطوات`; now.textContent += ` في ${Math.round(v.sec)} ث`; now.onclick = () => { const l = el("ol"); l.append(...v.steps.map(s => el("li", s.t))); now.replaceWith(l); }; } };
}

// one thing said to it -> what helper.js does with the answer ({ say, do, prompt, heard, by, sec, links, choices })
export async function run(ag, S, text, state, voice) {
  let id, stop = false; ag.wait(true, () => { stop = true; ag.step("نوقّف"); if (id) S.mateStop(id).catch(() => {}); }); id = (await S.mateAsk(text, state, ag.talk, voice)).id; if (stop) S.mateStop(id).catch(() => {}); return follow(ag, S, id);
}
export async function follow(ag, S, id) {
  let w = null, lost = 0; const t0 = Date.now();
  for (;;) {
    let v = null; try { v = await S.mateLook(id); lost = 0; } catch (e) { if (e.status === 404) throw new Error("السرفار عاود بدا في وسط الخدمة. عاود قولها"); if (e.status === 401 || e.status === 403 || ++lost > 10) throw e.status ? e : new Error("تقطعت الكونكسيون مع السرفار"); }
    if (v) {
      if (v.steps.length && !w) { w = window_(); const d = document.querySelector("#aiLog .dots"); ag.put(w.box); if (d) ag.put(d); }
      if (w) { const n = w.show(S, v); if (v.state !== "work") await n; } if (v.state !== "work") { w?.end(v); return v.out; }
    }
    if (Date.now() - t0 > 3e5) throw new Error("طوّلت برشا. عاود قولها"); await wait(Date.now() - t0 < 4000 ? 350 : 800);
  }
}
// what comes under its answer: the sites that were read, the ready answers, what it learned
export function under(ag, r, ask) {
  if (r.links?.length) { const d = el("div", "", "src"); for (const x of r.links) { if (!/^https?:\/\//.test(x.u)) continue; const b = el("button"); b.type = "button"; b.innerHTML = svg(GLOBE); b.append(el("span", x.t || x.u)); let h = ""; try { h = new URL(x.u).hostname.replace(/^www\./, ""); } catch {} b.append(el("small", h)); b.onclick = () => open(x.u); d.append(b); } if (d.children.length) ag.put(d); }
  if (r.remembered?.length) { put("mate_notes", [...r.remembered, ...notes()]); ag.log("", `حفظت: ${r.remembered.join("، ")}`).className = "by"; } if (r.forgot?.length) { put("mate_notes", notes().filter(x => !r.forgot.includes(x))); ag.log("", `نسيت: ${r.forgot.join("، ")}`).className = "by"; }
  if (r.choices?.length > 1) ag.buttons(r.choices.map(c => [c, (b, row) => { row.remove(); ask(c); }, true]));
}
export const CHIPS = ["لوّجلي 3 أفكار فيديوات لليوم", "هبّطلي skills جدد للمونتاج", "شنوّة أخبار تونس اليوم؟", "شنوّة تعرف تعمل؟"];
// said in the editor, but it has to be looked up first: «لوّج في النات على أسوام القهوة واكتبهم»
export const web = t => { const k = plain(t); return /(?:^| )(?:ال)?(?:نات|انترنات|انترنت|قوقل|جوجل|غوغل|google|internet)(?: |$)/.test(k) && !/تصويره|تصاور|صوره|موسيقي|صوت|مؤثر|موثر/.test(k) || /https?:\/\//.test(t) && /^(?:لوج|شوف|اقرا|ادخل|حل|خوذ)/.test(k); };
// a whole brief for the editor goes to the studio; a long question or something to look up is for the agent
export const brief = t => { const k = plain(t); return !/^(?:لوج|شوفلي|ابحث|فركس|قلي|علاش|كيفاش|شنو|قداش|وقتاش|وين)/.test(k) && !/https?:\/\//.test(t) && (/مشهد|ثانيه|ثواني|scene|seconds|9:16|16:9|بالطول/.test(k) || t.length > 700); };
