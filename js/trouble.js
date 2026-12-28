// 🧯 8.0 when something doesn't work the app understands why, says it in plain words, and does what can be done by itself: it waits for the connection or
// for the server that wakes up and goes on, makes the video lighter for a tired phone, and remembers what this phone can't carry.
import * as S from "./server.js";
const KEY = "trouble_v1", load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } }, keep = o => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch {} };
const count = k => { const o = load(), q = o[k] ??= { n: 0 }; q.n++; q.at = Date.now(); keep(o); }; export const often = (k, days = 30) => { const q = load()[k]; return q && Date.now() - q.at < days * 864e5 ? q.n : 0; };

// what it is -> [the reason, what is done about it, whether waiting helps]
const KIND = {
  stop: ["بطّلتها", "", 0], off: ["الإنترنت مقصوصة", "كي ترجع، نكمّلها وحدي.", 1], sleep: ["السرفار راقد ويفيق توّا", "نستنّاه ونعاود وحدي.", 1], busy: ["برشا خدمة على السرفار توّا", "نستنّى شويّة ونعاود وحدي.", 1],
  day: ["كمّلت الحصّة البلاش متاع اليوم", "ترجع غدوة. اللي يخدم في التلفون مازال يخدم عادي.", 0], old: ["السرفار يلزمو آخر نسخة", "صاحب التطبيق يبعث /update لـ Rabyebot، دقيقة ويولّي حاضر.", 0], big: ["الملف كبير برشا", "قصّ منّو شويّة ولا صغّرو، وعاود.", 0],
  mem: ["التلفون تعب من الحجم الكبير", "نعاودها أخفّ.", 0], full: ["التلفون معبّي، ما عندوش بلاصة", "امسح شويّة فيديوات قدم من «خدماتي» وعاود.", 0], codec: ["التلفون هذا ما يعرفش يقرا الملف", "حلّو في التلفون، احفظو MP4 ولا JPG، وعاود زيدو.", 0], file: ["الملف خاسر ولا ناقص", "جرّب ملف آخر.", 0],
  face: ["ما لقيتش وجه واضح", "خوذ تصويرة الوجه فيها يبان قدّام وفيه ضوّ.", 0], mic: ["التلفون ما عطاش الإذن للميكرو", "افتح إذن الميكرو للتطبيق، ولا حطّ ملف صوت.", 0],
};
// the kind of a failure, from what the browser and the server say
export function kind(e) {
  const m = String(e?.message || e || ""), s = +e?.status || 0, n = e?.name || ""; if (e?.cancelled || e?.quit || n === "AbortError" || /^بطّل/.test(m)) return "stop";
  if (n === "QuotaExceededError" || /quota.{0,12}exceed|no space|disk/i.test(m)) return "full"; if (n === "NotAllowedError") return "mic"; if (s === 413 || /كبير برشا|فوق \d+ MB/.test(m)) return "big"; if (s === 429) return /دقيقة|many people|busy/.test(m) ? "busy" : "day"; if (/حصّة|كمّلت .*اليوم|for today/.test(m)) return "day"; if (s === 404 || s === 405 || /آخر نسخة/.test(m)) return "old";
  if (/برشا خدمة|busy/.test(m)) return "busy"; if (n === "EncodingError") return "codec"; if (n === "RangeError" || /memory|allocation|Array buffer|context lost|out of|OperationError|encoder|Encoding/i.test(m + n)) return "mem"; if (n === "NotSupportedError" || /ما يتقراش|ما تحلّش|ما يتحلّش|unsupported|decode|codec|format/i.test(m)) return "codec"; if (/وجه/.test(m) && /ما لقي|واضح/.test(m)) return "face";
  if (!navigator.onLine) return "off"; if (s >= 500 || /كونكسيون/.test(m) || n === "TimeoutError" || /ما جاوبش|طوّل برشا|timed? ?out|Failed to fetch|NetworkError|Load failed|network/i.test(m)) return "sleep"; return "";
}
// -> { k, text, wait }: what to say. A failure it doesn't know keeps its own words
export function read(e, what = "") {
  const k = kind(e), q = KIND[k]; if (k && k !== "stop") count(k); if (!q) return { k: "", wait: 0, text: `${what ? what + ": " : ""}${String(e?.message || e).slice(0, 160)}` }; if (k === "stop") return { k, wait: 0, text: "بطّلتها." };
  const own = String(e?.message || ""), known = /^(day|busy|face|codec)$/.test(k) && /[ء-ي]{3}/.test(own) && own.length < 160; return { k, wait: q[2], text: `${what ? what + ": " : ""}${known ? own.replace(/[.،]\s*$/, "") : q[0]}. ${q[1]}`.trim() };
}

// ------------------------------------------------------------------ waiting until it can go on
const naps = new Map(); export const waiting = key => naps.has(key), drop = key => { const n = naps.get(key); n?.stop(); naps.delete(key); };
// does f when the connection and the server are back. key: the thing that waits (once each); at most 3 tries for one thing, then the person is told
export function again(key, f, more = {}) {
  drop(key); const o = more.tries || 0; if (o >= 3) return false; let on = true, t = null; const stop = () => { on = false; clearTimeout(t); removeEventListener("online", soon); }, soon = () => { clearTimeout(t); t = setTimeout(go, 1200); };
  const go = async () => { if (!on) return; if (!navigator.onLine) return; if (await S.check(45000, true).catch(() => false)) { if (!on) return; stop(); naps.delete(key); f(o + 1); } else if (on) t = setTimeout(go, more.every || 15000); };
  naps.set(key, { stop }); addEventListener("online", soon); t = setTimeout(go, more.first ?? [5000, 25000, 60000][o]); return true;
}

// ------------------------------------------------------------------ what this phone can carry when it makes a video
const MARK = "making_now", SIZE = "out_max"; const max = (ask = 1080) => { try { const o = JSON.parse(localStorage.getItem(SIZE)); return o && Date.now() - o.at < 30 * 864e5 ? Math.min(ask, o.v) : ask; } catch { return ask; } };
export const most = max, lighter = v => { try { localStorage.setItem(SIZE, JSON.stringify({ v, at: Date.now() })); } catch {} };
export const begins = o => { try { localStorage.setItem(MARK, JSON.stringify({ ...o, at: Date.now() })); } catch {} }, ends = () => { try { localStorage.removeItem(MARK); } catch {} };
// the page was closed by the phone in the middle of making a video: known the next time it opens
export function died() { try { const o = JSON.parse(localStorage.getItem(MARK)); localStorage.removeItem(MARK); if (!o || Date.now() - o.at > 6 * 36e5) return null; count("died"); lighter(o.size > 1080 ? 1080 : o.size > 720 ? 720 : 540); return o; } catch { return null; } }
