// 📋 5.2 a long brief: the agent reads all of it, writes a checklist, works step by step (cut, sound, picture, words), then looks at the result,
// repairs it, and says honestly what is there and what isn't. What it learned of the person's taste helps with the next brief.
// 6.4 after the cut (it moves all the times) the others work at the same moment, each on their own part, and what they give is laid down together
import { wish } from "./forgedesk.js";
const STEPS = { cut: "القصّ والترتيب", sound: "الصوت والموسيقى", picture: "الصورة والألوان", words: "الكتابة والموشن" }, WHO = { cut: "المونتير", sound: "متاع الصوت", picture: "المصوّر", words: "الكاتب" };
// what the one who understood the order gives to the team -> a job for runBrief
export const teamJob = (text, l, say) => ({ text, title: "الفريق", team: true, say, items: ["cut", "sound", "picture", "words"].flatMap(s => l.filter(x => x.step === s)), facts: {}, style: "", cannot: [], done: [] });
const KEY = "studio_briefs"; export const briefs = () => { try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; } };
export const keepBrief = b => { try { localStorage.setItem(KEY, JSON.stringify([b, ...briefs().filter(x => x.text !== b.text)].slice(0, 12))); } catch {} };
export const dropBrief = text => { try { localStorage.setItem(KEY, JSON.stringify(briefs().filter(x => x.text !== text))); } catch {} };
// long, or written in several lines: a brief, not an order. One text to write or to read aloud isn't one
export const isBrief = (t, r) => !(r?.ops?.length === 1 && /^(text|read)$/.test(r.ops[0].op) && !/\n/.test(t)) && (t.length > 170 || t.split("\n").filter(l => l.trim().length > 3).length > 3);

// what can be measured is measured, not guessed
export function checks(P, total, facts, media) {
  const out = [], t = total(), f = facts || {}; const add = (k, en, ar, id, need) => out.push({ k, en, ar, id, need });
  if (f.secs && Math.abs(t - f.secs) > Math.max(1, f.secs * .08)) add("secs", `the video is ${t.toFixed(1)} s, the brief asks ${f.secs} s`, `الطول ${Math.round(t)} ثانية، وإنت طلبت ${Math.round(f.secs)}`);
  if (f.ratio && P.ratio !== f.ratio) add("ratio", `the format is ${P.ratio}, the brief asks ${f.ratio}`, `القياس ${P.ratio} موش ${f.ratio}`); if (f.captions && !P.texts.some(x => x.cap)) add("captions", "there are no captions", "الكلام المكتوب موش موجود"); if (f.music && !P.audio.some(a => a.music)) add("music", "there is no music", "الموسيقى موش موجودة");
  const place = x => x.mg ? /intro|outro|wipe/.test(x.mg) ? "all" : /^(progress|film)$/.test(x.mg) ? "none" : x.y < .34 ? "top" : x.y > .64 ? "low" : "mid" : x.py != null ? x.py < .34 ? "top" : x.py > .64 ? "low" : "mid" : x.pos || "low", l = [...P.texts.filter(x => !x.off), ...P.over.filter(x => x.mg)]; let n = 0;
  for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i], b = l[j], o = Math.min(a.at + a.d, b.at + b.d) - Math.max(a.at, b.at), pa = place(a), pb = place(b); if (o > .3 && pa !== "none" && pb !== "none" && (pa === pb || pa === "all" || pb === "all") && !(a.cap && b.cap) && !(a.cp != null && b.cp != null) && n++ < 4) add("over", `«${a.text || a.name || a.mg}» (id ${a.id}) and «${b.text || b.name || b.mg}» (id ${b.id}) are on top of each other at ${Math.max(a.at, b.at).toFixed(1)} s`, `«${a.text || a.name || "أنيميشن"}» و«${b.text || b.name || "أنيميشن"}» فوق بعضهم`, b.id); }
  for (const x of l) if (!x.cap && x.cp == null && x.text && x.d < Math.min(3, .7 + x.text.split(/\s+/).length * .28)) add("short", `«${x.text}» (id ${x.id}) is only ${x.d.toFixed(1)} s on the screen`, `«${x.text}» تتعدّى بالزربة`, x.id, Math.min(3, .7 + x.text.split(/\s+/).length * .28));
  for (const a of P.audio) if (a.music && a.at + (a.out - a.in) < t - 1 && !P.audio.some(b => b !== a && b.music && b.at > a.at)) add("gap", "the music stops before the end", "الموسيقى توفى قبل الفيديو"); return out.slice(0, 10);
}
// the person's song: as long as the video, begun again when it is shorter
export function fitMusic(P, total, media, uid) {
  const l = P.audio.filter(a => a.music).sort((a, b) => a.at - b.at), a = l[0], m = a && media.get(a.m), t = total(); if (!m || !t || l.some(x => x.m !== a.m)) return; P.audio = P.audio.filter(x => !x.music || x === a); a.out = Math.min(m.dur, a.in + t - a.at); if (m.dur - a.in < 3) return;
  for (let at = a.at + a.out - a.in; at < t - .3; at += m.dur) P.audio.push({ ...a, id: uid(), at, in: 0, out: Math.min(m.dur, t - at) });
  const fade = l.find(x => x.fade)?.fade, all = P.audio.filter(x => x.music); if (fade) all.forEach((x, i) => { if (i === all.length - 1) x.fade = fade; else delete x.fade; });
}

// c: what the studio lends. b: a brief that was stopped, to go on with
export async function runBrief(c, text, b = null) {
  const { ag, log, wait } = c, box = document.createElement("div"), rows = {}; box.className = "brief";
  const row = (k, n) => { const p = document.createElement("p"), i = document.createElement("i"); p.append(i, n); box.append(p); rows[k] = p; return p; }, mark = (k, s) => { if (rows[k]) rows[k].className = s; };
  const pics = async n => { const d = c.total(), ts = [...Array(n)].map((_, i) => +((i + .5) * d / n).toFixed(2)), l = []; for (const t of ts) l.push(await c.shot(t, 400)); return [l, ts]; };
  const stage = async (who, more = {}) => {        // one careful question; a busy server or a dropped line is asked again
    const { sil, snd } = who === "review" ? await c.hearAll() : await c.hear(), d = c.total(), sound = who === "step" && /picture/.test(more.step) ? null : snd, [p, ts] = who === "step" && more.step === "sound" ? [[], []] : await pics(Math.min(16, Math.max(4, Math.ceil(d / 1.5))));
    for (let i = 0; ; i++) try { return await c.S.plan(text, { ...c.describe(sil), brief: { items: b?.items, done: b?.done, ...more } }, p, ts, sound, { who }); } catch (e) { if (i > 1 || /^(404|422|429|413)$/.test(e.status)) throw e; await wait(i ? 9000 : 3000); await c.S.ensureId().catch(() => {}); }
  };
  if (!b) {
    ag.log("المخرج", "نقرا البرومت كلمة بكلمة، ونتفرّج ونسمع. ناخو وقتي..."); ag.wait(true); const past = briefs().map(x => x.style).filter(Boolean).slice(0, 4), r = await stage("brief", { past }); ag.wait(false);
    if (!r.items?.length) throw Object.assign(new Error("السرفار يلزمو آخر نسخة"), { status: 404 });
    b = { text, title: r.title, items: r.items, facts: r.facts, style: r.style, cannot: r.cannot || [], done: [] }; c.P().brief = b; log("", r.say || "فهمت."); ag.keep(r.say, true); if (b.cannot.length) { b.cannot.forEach(x => wish(c.S, x)); log("", `${b.cannot.length === 1 ? "هذي نعملها" : "هاذم نعملهم"} بأقرب حاجة عندي: ${b.cannot.join(" · ")}. وكتبت الأصل في قائمة البناء.`); }
  } else if (b.team && !b.done.length && !b.begun) { b.begun = true; c.P().brief = b; log("", b.say || "فهمتك. نقسّم الخدمة على الفريق."); ag.keep(b.say || "بعثت الخدمة للفريق", true); }
  else log("", `نكمّلو «${b.title || "البرومت"}» منين وقفنا.`);
  const h = document.createElement("b"); h.textContent = b.title || "الخطّة"; box.append(h); b.items.forEach((x, i) => row(i, `${WHO[x.step]}: ${x.do}`)); ag.put(box);
  const todo = Object.keys(STEPS).filter(s => b.items.some(x => x.step === s) && !b.done.includes(s));
  if (b.facts?.ratio && !b.done.length) c.ratio(b.facts.ratio);
  for (const g of [todo.filter(s => s === "cut"), todo.filter(s => s !== "cut")]) {
    if (!g.length) continue; ag.log(g.length > 1 ? "الفريق" : WHO[g[0]], g.length > 1 ? `${g.map(s => WHO[s]).join("، ")} يخدمو في نفس الوقت...` : `${STEPS[g[0]]}...`); b.items.forEach((x, i) => g.includes(x.step) && mark(i, "now")); ag.wait(true);
    const l = await Promise.all(g.map((s, i) => wait(i * 250).then(() => stage("step", { step: s })).then(r => { b.items.forEach((x, k) => x.step === s && mark(k, r.ops?.length ? "ok" : "")); return { s, r }; }, e => { b.items.forEach((x, k) => x.step === s && mark(k, "no")); return { s, e }; }))); ag.wait(false);
    const good = l.filter(x => x.r), ops = good.flatMap(x => x.r.ops || []); if (ops.length) await c.apply(ops); if (g.some(s => s === "cut" || s === "sound")) c.fit(); b.done.push(...good.map(x => x.s)); c.save(); const bad = l.find(x => x.e); if (bad) throw bad.e;
  }
  // the review: looks at what came out, repairs, and looks once more when something was repaired
  let last = null, fixed = 0; for (let i = 0; i < 2; i++) {
    ag.log("المراجع", i ? "نثبّت مرّة أخرى بعد التصليح..." : "نراجع: نتفرّج على النتيجة ونقارن بالبرومت..."); ag.wait(true); c.fit(); let r; try { r = await stage("review", { checks: checks(c.P(), c.total, b.facts).map(x => x.en) }); } catch (e) { ag.wait(false); if (last) break; throw e; } ag.wait(false); last = r;
    b.items.forEach((x, k) => { const q = r.items?.find(z => z.n === k + 1); if (q) { x.ok = q.ok; x.why = q.why || ""; mark(k, q.ok ? "ok" : "no"); } }); if (!r.ops?.length || i) break; fixed = r.ops.length; ag.log("المراجع", `نصلّح ${fixed === 1 ? "حاجة" : fixed + " حاجات"}...`); await c.apply(r.ops);
  }
  c.fit(); const left = checks(c.P(), c.total, b.facts).filter(x => /secs|ratio|captions|music|gap/.test(x.k)), no = b.items.filter(x => x.ok === false), yes = b.items.length - no.length; b.end = true; c.save(); ag.put(box);
  const say = [no.length || left.length ? `كملت. عملت ${yes} من ${b.items.length}.` : `كملت، وراجعت: ${b.items.length} على ${b.items.length}.`, no.length && "ناقص: " + no.map(x => x.do + (x.why ? ` (${x.why})` : "")).join(" · "), left.length && left.map(x => x.ar).join(" · ")].filter(Boolean).join(" ");
  if (!b.team) keepBrief({ text, title: b.title, style: b.style, at: Date.now() }); return { say, ok: !no.length && !left.length };
}
