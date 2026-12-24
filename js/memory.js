// 🧠 5.5 what the agent remembers: the talk (it stays when the app is closed), and what the person told it to remember («ديما الكتابة صفرا»,
// «ما تزيدش موسيقى أبدا», «اسمي ...»). Kept on the phone, and in the person's own Telegram cloud so another phone knows it too. The
// person sees all of it («شنوّة تتفكّر؟») and takes out what they want.
import { plain } from "./library.js";
const KEY = "agent_memory", TALK = "ag_talk", MOST = 24;
const get = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };

// ------------------------------------------------------------------ the talk
let past = null;
const all = () => past ??= (() => { let l = get(TALK, null); if (!l) try { l = JSON.parse(sessionStorage.getItem(TALK) || "[]"); } catch {} return Array.isArray(l) ? l.filter(m => m?.t) : []; })();
export const talk = n => all().slice(-n);
export function keep(t, a) { if (!t) return; all().push({ a: a ? 1 : 0, t: String(t).slice(0, 300), at: Date.now() }); past.splice(0, past.length - 40); put(TALK, past); }

// ------------------------------------------------------------------ what is remembered
const store = () => { const s = get(KEY, null); return s && Array.isArray(s.facts) ? s : { at: 0, facts: [] }; };
export const facts = () => store().facts, told = () => facts().map(f => f.t);
function write(l) { const s = { at: Date.now(), facts: l.slice(0, MOST) }; put(KEY, s); cloud()?.setItem(KEY, JSON.stringify({ ...s, facts: s.facts.slice(0, 14) }), () => {}); }
const cloud = () => { const w = window.Telegram?.WebApp; return w?.initData && w.isVersionAtLeast?.("6.9") ? w.CloudStorage : null; };
export function wake() { try { cloud()?.getItem(KEY, (e, v) => { if (e || !v) return; try { const s = JSON.parse(v); if (Array.isArray(s.facts) && s.at > store().at) put(KEY, s); } catch {} }); } catch {} }      // another phone may know more

export const HUES = { "#ff4d4d": "احمر|حمرا|حمراء", "#ffd23f": "اصفر|صفرا|صفراء", "#4da3ff": "ازرق|زرقا|زرقاء", "#3ddc84": "اخضر|خضرا|خضراء", "#ff8ad1": "وردي|ورديه|روز", "#b07cff": "بنفسجي|بنفسجيه|موف", "#ff9a3d": "برتقالي|برتقاليه", "#ffffff": "ابيض|بيضا|بيضاء", "#151515": "اكحل|كحله|كحلا|كحلاء|اسود|سودا|سوداء" };
export const hue = w => Object.keys(HUES).find(c => new RegExp(`^و?(?:بال|لل|ال|ب|ل)?(?:${HUES[c]})$`).test(w));
const TXT = /(^| )(ال|لل|بال|ب|ل)?(كتابه|كتابات|كلام|سوتيتر|نص|عنوان|عناوين)( |$)/, ST = { box: /خانه|مربع|صندوق/, neon: /نيون/, gold: /ذهبي/, clean: /بسيط/ };
const MU = { calm: /هادي|رايق/, hype: /حماس|سريع/, trap: /راب|تراب/, darb: /دربوك|تونسي|شعبي|مزود/, cinema: /سينما|ملحمي/ }, LK = { cinema: /سينما/, warm: /دافي/, cool: /بارد/, vivid: /حي( |$)|حيه|فاتح/, bw: /ابيض و ?اكحل|ابيض و ?اسود/ };
const THING = { music: /موسيق|موزيك|غناي|اغني|مزيك/, fx: /موثر|مطر|ثلج|اهتزاز/, zoom: /زوم/, trans: /انتقال|ترانزي/, sticker: /ملصق|ايمو/, sfx: /صوت|اصوات/, motion: /موشن|انيمي/ };
export const place = k => /(^| )و?(ل|ال)?فوق( |$)/.test(k) ? "top" : /(^| )و?(ل)?(لوطي|لوطا|لوطه|تحت|وطا)( |$)/.test(k) ? "low" : /(^| )و?(ال|في ال|ل)?وسط( |$)/.test(k) ? "mid" : "";
const never = k => /^(ما|بلا|من غير|بلاش)( |$)/.test(k), named = (o, k) => Object.entries(o).find(([, r]) => r.test(k))?.[0];
// words -> what they change by themselves in every edit
export function pref(t) {
  const k = plain(t), p = {}, w = k.split(" "); if (never(k)) { const n = Object.keys(THING).filter(x => THING[x].test(k)); if (n.length) p.no = n; return p; }
  if (TXT.test(k)) { const c = w.map(hue).find(Boolean), pos = place(k), s = named(ST, k); if (c) p.color = c; if (pos) p.pos = pos; if (s) p.style = s; if (/(^| )و?(ال)?(كبيره?|كبار)( |$)/.test(k)) p.size = 1.35; if (/(^| )و?(ال)?(صغيره?|صغار)( |$)/.test(k)) p.size = .8; }
  else if (THING.music.test(k)) { const m = named(MU, k); if (m) p.music = m; } else if (/(^| )(ال)?(لون|الوان|فلتر|فيلتر)( |$)/.test(k)) { const l = named(LK, k); if (l) p.look = l; } return p;
}
export const prefs = () => { const p = { no: [] }; for (const f of [...facts()].reverse()) { const { no, ...x } = f.p || {}; Object.assign(p, x); if (no) p.no.push(...no); } return p; };
// a newer wish about the same thing takes the place of the old one
export function add(t) {
  t = String(t).replace(/\s+/g, " ").replace(/^[\s:،.]+|[\s،.]+$/g, "").slice(0, 160); if (t.length < 3) return null; const p = pref(t), f = { t, at: Date.now(), ...(Object.keys(p).length && { p }) }, name = /^اسمي /.test(plain(t)), l = [];
  for (const x of facts()) { if (plain(x.t) === plain(t) || (name && /^اسمي /.test(plain(x.t)))) continue; const q = { ...x.p }; let hit = false; for (const k of Object.keys(p)) { if (k === "no") { for (const n of p.no) if (n === "music" && q.music) { delete q.music; hit = true; } } else if (k in q) { delete q[k]; hit = true; } if (k === "music" && q.no?.includes("music")) { q.no = q.no.filter(n => n !== "music"); if (!q.no.length) delete q.no; hit = true; } } if (hit && !Object.keys(q).length) continue; l.push(hit ? { ...x, p: q } : x); }
  write([f, ...l]); return f;
}
export const drop = t => write(facts().filter(f => f.t !== t)), back = l => write(l), clear = () => { const l = facts(); write([]); return l; };

// ------------------------------------------------------------------ «remember this»: what is a lasting wish, and what is only for now
const EVER = "(?:ديما|دايما|دايمن|دوما|كل مره|كل فيديو|في كل فيديو|من توا فصاعدا|من اليوم|من هنا لقدام|toujours|always|dima|daima)";
export function wish(text) {
  const k = plain(text), w = text.trim().split(/\s+/), last = s => w.slice(-s.trim().split(" ").length).join(" "); let m; if (/ستيل|مهاره|skill/.test(k) || /[؟?]\s*$/.test(text)) return null;
  if ((m = k.match(/^(?:نحبك |لازم |باش )?(?:(?:ت|ا)?تفكر|تذكر|ما تنساش|ما تنسي?ش|tfaker|retiens|remember)(?: (?:عندك|مليح|زاده))?(?: (?:الي|اللي|انو|اني|بلي|that|que))? (.+)$/)) || (m = k.match(/^(?:احفظ|سجل|احفظلي)(?: عندك)? (?:الي|اللي|انو|اني) (.+)$/))) return wish(last(m[1])) || { fact: last(m[1]), now: "" };
  if ((m = k.match(/^(?:انا )?(?:اسمي|ismi|esmi) (\S+(?: \S+)?)$/))) return { fact: `اسمي ${last(m[1])}`, now: "" };
  if ((m = k.match(new RegExp(`^((?:ال)?(?:كتابه|كتابات|كلام|سوتيتر|عنوان|موسيقي|موزيك|الوان|لون)) ${EVER} (.+)$`)))) { const n = w[0], r = last(m[2]); return { fact: `ديما ${n} ${r}`, now: `خلي ${n} ${r}` }; }
  if ((m = k.match(new RegExp(`^(?:نحبك |نحب |لازم |خلي )?${EVER} (.+)$`)))) return never(m[1]) ? { fact: last(m[1]), now: "" } : { fact: `ديما ${last(m[1])}`, now: last(m[1]) };
  if ((m = k.match(new RegExp(`^(.+) ${EVER}$`)))) { const n = m[1].split(" ").length, s = w.slice(0, n).join(" "); return never(m[1]) ? { fact: s, now: "" } : { fact: `ديما ${s}`, now: s }; }
  if ((m = k.match(new RegExp(`^(?:نحب|نحبك|خلي) (.+?) ${EVER} (.+)$`)))) { const i = w.findIndex(x => new RegExp(`^${EVER}$`).test(plain(x))), s = (i > 0 ? w.filter((_, j) => j !== i) : w).join(" "); const b = s.replace(/^نحبّ?ك?\s+/, ""), v = /^خل/.test(b); return { fact: `ديما ${b.replace(/^خلّ?ي\s+/, "")}`, now: v ? b : `خلي ${b}` }; }
  if (/^ما (?!عندي|ثما|فهم|عجب|نحب)\S+ش? .*(?:ابدا|جمله|نهاييا|نهائيا|بكل)$/.test(k) || /^ما عادش (?:ت)\S+ .+$/.test(k)) return { fact: text.trim(), now: "" };
  return null;
}
// a wish that is said now is also done now, on what is already in the video
export function atOnce(p, st) {
  const l = st.texts.filter((x, i, a) => !x.cap || a.findIndex(y => y.cap) === i), f = Object.fromEntries(["color", "pos", "style", "size"].filter(k => p[k]).map(k => [k, p[k]])), out = []; if (Object.keys(f).length) out.push(...l.map(x => ({ op: "set", id: x.id, ...f, why: "الكتابة" })));
  if (p.music && st.audio.some(a => a.music)) out.push({ op: "music", kind: p.music, why: "" }); if (p.look && st.clips.length) out.push({ op: "look", clip: "all", look: p.look, why: "" }); return out;
}
const HAVE = { music: s => s.audio.some(a => a.music), fx: s => s.effects.length, sticker: s => s.stickers.length, sfx: s => s.audio.some(a => a.fx), motion: s => s.motions.length }, GONE = { sticker: "stickers" };
export const unwanted = (p, st) => (p.no || []).filter(k => HAVE[k]?.(st)).map(k => ({ op: "remove", what: GONE[k] || k }));
// «شنوّة تتفكّر؟», «انسى ...», «شنوّة عملت؟»
export function about(text) {
  const k = plain(text), w = text.trim().split(/\s+/); let m; if (/^(?:(?:شنوه|شنوا|اش|شني|قلي(?: شنوه)?|وريني(?: شنوه)?) )?(?:اللي )?(?:تعرف|تتفكر|تفكرت|حافظ|حفظت|تذكر)(?: (?:علي|عليا|عني|عليه|مني|فيا|الكل|كل شي))?$|^(?:ال)?ذاكره?(?:تك)?$|^(?:حل|وريني) (?:ال)?ذاكره?(?:تك)?$/.test(k)) return { what: "card" };
  if (/^(?:انسي|انسا|فرغ|امسح|فسخ) (?:(?:كل شي|الكل|كلشي)(?: (?:علي|عليا|عني|تعرفو|حفظتو))?|(?:ال)?ذاكره?(?:تك)?)$/.test(k) && !/^(?:فرغ|امسح|فسخ) (?:كل شي|الكل|كلشي)$/.test(k)) return { what: "clear" };
  if ((m = k.match(/^(?:انسي|انسا)(?: (?:الي|اللي|انو))? (.+)$/))) return { what: "drop", of: w.slice(-m[1].split(" ").length).join(" ") };
  if (/^(?:قلي )?(?:شنوه|شنوا|اش|شني) (?:اللي )?(?:عملت|عملتلي|عملنا|بدلت|خدمت|زدت|طلبت|طلبت منك|قلتلك|قلت لك)(?: (?:توا|قبل|اليوم|الكل|في الفيديو))*$|^وين وصلنا$/.test(k)) return { what: "done" }; return null;
}
export function forget(of) { const k = plain(of).split(" ").filter(x => x.length > 2 && !/^(ديما|نحب|خلي)$/.test(x)), hit = facts().filter(f => { const t = plain(f.t); return k.length && k.every(x => t.includes(x.replace(/^ال/, "").slice(0, 4))); }); hit.forEach(f => drop(f.t)); return hit; }
// the list, with an ✕ on each one
export function card(ag) {
  const l = facts(); if (!l.length) { ag.log("", "مازلت ما حفظت شي عليك. قلّي مثلاً: «ديما الكتابة صفرا»، «ما تزيدش موسيقى أبدا»، «اسمي ...»."); return; } const box = document.createElement("div"), h = document.createElement("b"); box.className = "brief mem"; h.textContent = "هذا اللي نتفكّرو عليك"; box.append(h);
  for (const f of l) { const p = document.createElement("p"), t = document.createElement("span"), b = document.createElement("button"); t.textContent = f.t; b.type = "button"; b.textContent = "✕"; b.setAttribute("aria-label", `انسى ${f.t}`); b.onclick = () => { drop(f.t); p.remove(); if (!box.querySelector("p")) { box.remove(); ag.log("", "نسيتهم الكل."); } }; p.append(t, b); box.append(p); } ag.put(box);
}
export function wipe(ag) { const l = clear(); ag.log("", l.length ? "نسيت كل شي حفظتو عليك." : "ما كنت حافظ شي."); if (l.length) ag.buttons([["لا، رجّعهم", (b, r) => { r.remove(); back(l); ag.log("", "رجّعتهم."); }, true]]); }
export function saved(ag, f) { ag.log("", `حفظتها: «${f.t}». نتفكّرها في كل مرّة.`); }
// what is remembered shapes what is added, unless this very order says otherwise
export function shape(ops, said, P) {
  const k = plain(said || ""), p = prefs(), at = place(k), words = k.split(" "), saysHue = words.some(hue), saysStyle = named(ST, k) || /عريض|عادي/.test(k), mate = P.texts.filter(x => !x.cap && !x.off).at(-1);
  return ops.filter(o => !p.no.includes(o.op) || THING[o.op].test(k)).map(o => {
    if (o.op === "text" || o.op === "captions") {
      const q = { ...o }; if (p.pos && !at) q.pos = p.pos; if (p.size && !q.size) q.size = p.size; if (p.style && !saysStyle) q.style = p.style; if (p.color && !saysHue && !q.color) q.color = p.color;
      if (o.op === "text" && mate && o.anim !== "words") { if (!saysStyle && !p.style && (q.style || "bold") === "bold") q.style = mate.style; if (!saysHue && !q.color && !saysStyle && mate.color) q.color = mate.color; if (!q.size && mate.size) q.size = mate.size; }      // the words of one video go together
      return q;
    }
    if (o.op === "music" && p.music && !named(MU, k)) return { ...o, kind: p.music, why: "" }; return o;
  });
}
