// 👂 words -> what to do, on the phone, with no AI. Until 6.12 this was a part of studio.js; 6.13 it is by itself, so the daily exam (daily.js) asks the very same thing that the editor does.
// c, the project around the words: { st: () => what is in it, focus: () => what was touched last, names: skills, lastAct, one: the last thing that was found, undo: can something be taken back?, asked, ops: the order before this one }
import * as Lib from "./library.js";
import { lessons, understand } from "./orders.js";
import { follow as goOn, spread, together } from "./follow.js";
import * as Hear from "./hear.js";
import * as Known from "./known.js";
import { along, living } from "./alivewords.js";

function plain0(text, c, st) {
  const u = t => understand(t, st, c.names), k = Lib.plain(text);
  const q = goOn(text, st, c.focus(), c.lastAct); if (q?.say2) return u(q.say2); if (q?.other) { if (c.one && q.f.ids.includes(c.one)) return { runs: ["another"] }; if (q.f.what === "text" && /^(?:بدل|غير)/.test(k)) return { runs: ["retext"] }; } else if (q && !(q.runs?.[0] === "undo" && !c.undo)) return q;
  const r = together(text, st, u) || u(spread(text)); if (r) return r; if (/^(?:ال)(?:كتابه|كلام|موسيقي|موزيك|صوت|الوان|لون)(?: |$)/.test(k)) { const x = u(`خلي ${text}`); if (x?.ops && !x.picks) return x; } return null;
}
// 6.6 the strict rules stand between two ears (hear.js): one for what they take the wrong way, one for the everyday sentences they don't know
// 6.13 and a memory of whole sentences (known.js): those of the app and of this phone before the rules, those that the server found after them
function one(text, c) {
  const st = c.st(), k = Lib.plain(text); if (lessons().some(l => l.k === k)) return understand(text, st, c.names); const sh = Hear.still(text, st); if (sh) return sh; const lv = living(text, st) || !c.inside && along(text, st, x => one(x, { ...c, inside: true })); if (lv) return lv; const f = c.focus(), w = (t, s = st) => Hear.doubt(plain0(t, c, s), t, s), go = t => Hear.first(t, st, f, w) || w(t), by = x => { const r = x && one(x.c, { ...c, known: false }); return r ? { ...r, known: { said: text, c: x.c, from: x.from } } : null; };
  const s = c.known === false ? null : Known.same(text), first = s && s.from !== "far" && by(s); if (first) return first; let r = go(text); if (r) return r;
  const q = Hear.clear(text); if (q !== text) r = go(q); return r || by(s) || Hear.later(q, st, f, w, { asked: c.asked, ops: c.ops });
}
// left: the AI didn't answer, so the half that is understood is done
export function grasp(text, c, left) {
  const g = t => one(t, c), r = Hear.several(text, g(text), g, left); if (r || c.known === false) return r;
  const x = Known.like(text, left); const a = x && one(x.c, { ...c, known: false }); return a ? { ...a, known: { said: text, c: x.c, from: "like" } } : null;
}
