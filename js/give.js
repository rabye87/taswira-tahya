// 📥 5.9 a finished file really reaches the phone. Telegram's window saves nothing that a page made by itself, and says nothing about it: there the
// file goes up to the server once, Rabyebot puts it in the chat, and Telegram itself downloads it from the address that the server lends. In a browser
// it is a plain download; on an iPhone, its own sheet («Save video»). Whoever calls gets one plain sentence: where the file is now, or why it isn't.
import * as S from "./server.js";
const W = () => window.Telegram?.WebApp, apple = /iPhone|iPad|iPod/.test(navigator.userAgent), wait = ms => new Promise(r => setTimeout(r, ms));
export const inTg = () => { const w = W(); return !!(w?.platform && w.platform !== "unknown"); };
export const BIG = 49e6;                          // what a bot may send

// the server sleeps when nobody used it for two days: the first call wakes it up, and that takes a minute or two
async function wake(say) { for (let i = 0, t0 = Date.now(); Date.now() - t0 < 170000; i++) { if (await S.check(i ? 25000 : 9000, true)) return true; if (!navigator.onLine) return false; say("السرفار كان راقد، نصحّيو فيه (دقيقة ولا زوز)"); await wait(4000); } return false; }
// one file goes up once, however many times its buttons are pressed: { link, chat }
const lent = new Map(), mark = async b => { let h = 7; for (const a of [0, b.size >> 1, Math.max(0, b.size - 4096)]) for (const v of new Uint8Array(await b.slice(a, a + 4096).arrayBuffer())) h = h * 31 + v | 0; return b.size + "|" + h; };
export async function lend(blob, caption = "", say = () => {}) {
  const k = await mark(blob), was = lent.get(k); if (was && Date.now() - was.at < 5 * 3600e3) { was.say = say; return was.job; } const me = { at: Date.now(), say }, tell = t => me.say(t);
  me.job = (async () => {
    if (blob.size > BIG) throw new Error("الفيديو فوق 50 ميغا، وTelegram ما ياخوش أكثر. خرّجو أقصر ولا بجودة أقل"); if (!(await wake(tell))) throw new Error(navigator.onLine ? "السرفار ما جاوبش توّا" : "ما ثماش كونكسيون");
    let r; for (let i = 0; ; i++) try { r = await S.sendTg(blob, caption, p => tell(`نطلّعو فيه ${Math.round(p * 100)}%`)); break; } catch (e) { if (i || e.status) throw e; await wait(2500); } tell("نحضّرو التنزيل"); let link = ""; try { const s = r?.id && await S.status(r.id); if (s?.dl) link = S.base_() + s.dl; } catch {} if (!link && r?.queued === false) throw new Error("الجسر بين السرفار وTelegram ما يخدمش توّا"); return { link, chat: r?.queued !== false };
  })(); lent.set(k, me); me.job.catch(() => lent.delete(k)); return me.job;
}
const alive = async u => { try { const r = await fetch(u, { headers: { Range: "bytes=0-1" }, cache: "no-store", signal: AbortSignal.timeout(12000) }); return r.ok; } catch { return false; } };
const plain = (href, name) => { const a = document.createElement("a"); a.href = href; a.download = name; a.rel = "noopener"; document.body.append(a); a.click(); a.remove(); };
// Telegram asks the person first; an old Telegram gives the address to the browser instead. -> true when it goes on
const telegram = (url, name) => new Promise(ok => { const w = W(); try { if (w.isVersionAtLeast?.("8.0") && w.downloadFile) return w.downloadFile({ url, file_name: name }, yes => ok(yes !== false)); } catch {} try { w.openLink(url); ok(true); } catch { window.open(url, "_blank"); ok(true); } });

// { blob, url: an address of the server that it already has, name, caption, say } -> the sentence for the person ("" when they changed their mind)
export async function save({ blob = null, url = "", name = "taswira.mp4", caption = "", say = () => {} }) {
  if (!inTg()) {
    if (apple && blob) { const f = new File([blob], name, { type: blob.type }); if (navigator.canShare?.({ files: [f] })) try { await navigator.share({ files: [f] }); return "اخترت وين يمشي."; } catch (e) { if (e.name === "AbortError") return ""; } }
    if (!blob) { plain(url, name); return "قاعد ينزل. تلقاه في «التنزيلات»."; } const u = URL.createObjectURL(blob); plain(u, name); setTimeout(() => URL.revokeObjectURL(u), 90000); return "نزل في التلفون. تلقاه في «التنزيلات» (Downloads) وفي الغاليري.";
  }
  let link = url && await alive(url) ? url : "", chat = false; if (!link) { if (!blob) throw new Error("الملف ما عادش في السرفار"); ({ link, chat } = await lend(blob, caption, say)); }
  if (!link) return "وصلك في الشات مع Rabyebot. حلّو من غادي واضغط «Save to Gallery».";
  return await telegram(link, name) ? `قاعد ينزل. تلقاه في «التنزيلات»${chat ? "، ونسخة منّو في الشات مع Rabyebot" : ""}.` : chat ? "تلقاه في الشات مع Rabyebot كي تحب." : "";
}
// to somebody else: the phone's own sheet when the window has one
export async function share({ blob = null, url = "", name = "taswira.mp4" }) {
  const f = blob && new File([blob], name, { type: blob.type }); try { if (f && navigator.canShare?.({ files: [f] })) { await navigator.share({ files: [f], title: "تصويرة تحيا" }); return ""; } } catch (e) { if (e?.name === "AbortError") return ""; }
  if (inTg() && blob && (await lend(blob)).chat) { W().openTelegramLink?.("https://t.me/humanorbit360_bot"); return "الفيديو في الشات مع Rabyebot: اضغط عليه طويل ومبعد «Forward»."; } return "البارتاج موش متوفّر هوني. نزّلو ومبعد ابعثو من الغاليري.";
}
export const chat = () => { try { W().openTelegramLink("https://t.me/humanorbit360_bot"); } catch { window.open("https://t.me/humanorbit360_bot", "_blank"); } };
