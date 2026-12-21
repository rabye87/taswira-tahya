// «يتعلّم من أخطاءو»: the app keeps a small record, on the phone, of what happened before and
// uses it next time.
//  - each model: how well it did, how it failed (quota, busy, broken, bad input), and when it
//    can be tried again after a quota error
//  - each problem the reviewer saw (mouth, blur, face changed, shaking) and which fix really
//    raised the score for it, so the same mistake gets the fix that worked
//  - the AI agent is told these lessons before it decides
const KEY = "learn_v1";
const blank = () => ({ models: {}, fixes: {}, problems: {}, rewards: {}, prompts: [], jobs: 0 });
const load = () => { try { return { ...blank(), ...JSON.parse(localStorage.getItem(KEY)) }; } catch { return blank(); } };
const save = d => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} backup(d); };
// what the app learned is also kept in IndexedDB: Telegram can clear localStorage, and the lessons must not be lost
const IDB = "taswira-learn";
function idb() { return new Promise((res, rej) => { const r = indexedDB.open(IDB, 1); r.onupgradeneeded = () => r.result.createObjectStore("kv"); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }); }
let backupTimer = null;
function backup(d) {
  clearTimeout(backupTimer);
  backupTimer = setTimeout(async () => { try { const db = await idb(); db.transaction("kv", "readwrite").objectStore("kv").put(JSON.stringify(d), KEY); } catch {} }, 500);
}
// at start: if localStorage lost the lessons, bring them back from IndexedDB
export async function restore() {
  if (localStorage.getItem(KEY)) return false;
  try {
    const db = await idb();
    const v = await new Promise((res, rej) => { const r = db.transaction("kv").objectStore("kv").get(KEY); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
    if (v) { localStorage.setItem(KEY, v); return true; }
  } catch {}
  return false;
}
const model = (d, space) => {
  const m = d.models[space] ??= { tries: 0, sum: 0, n: 0, fails: 0, lastFail: 0 };
  m.errors ??= {}; m.cooldownUntil ??= 0; return m;
};

// ---------- what kind of mistake was it ----------
export function errorKind(msg = "") {
  if (/quota|exceeded|create a free account|sign.?in to|log.?in to|\b429\b/i.test(msg)) return "quota";
  if (/no gpu was available|busy|queue is full|out of memory|timed? ?out|gpu task aborted|ما رجّع حتى نتيجة: \[null\]/i.test(msg)) return "busy";
  if (/failed to fetch|network|connection|metadata could not be loaded|offline/i.test(msg)) return "network";
  if (/endpoint missing|validation|field required|invalid|unsupported|duration|too long|too short|format/i.test(msg)) return "input";
  return "other";
}
// "... Retry in 0:12:34" / "try again in 600s" -> ms to wait
function retryAfter(msg = "") {
  const hms = msg.match(/(\d+):(\d{2}):(\d{2})/); if (hms) return ((+hms[1] * 60 + +hms[2]) * 60 + +hms[3]) * 1000;
  const sec = msg.match(/(?:retry|again)[^0-9]{0,15}(\d+)\s*s/i); if (sec) return +sec[1] * 1000;
  return 0;
}

export function recordModel(space, { score = null, failed = false, quota = false, msg = "", token = false }) {
  const d = load(), m = model(d, space);
  m.tries++;
  if (failed) {
    const kind = quota ? "quota" : errorKind(msg);
    m.fails++; m.lastFail = Date.now();
    m.errors[kind] = (m.errors[kind] || 0) + 1;
    // ZeroGPU quota comes back with time: wait what the Space said, or 1 hour
    if (kind === "quota") {
      m.cooldownUntil = Date.now() + (retryAfter(msg) || 3600e3); m.cooldownTok = token;
      // the free GPU is one budget for all the Spaces: remember when it comes back, so the app can say it and not try for nothing
      try { localStorage.setItem("gpu_back", JSON.stringify({ t: m.cooldownUntil, tok: token, sure: !!retryAfter(msg) })); } catch {}
    }
    // a model that keeps refusing our inputs waits longer (its API probably changed)
    if (kind === "input" && m.errors.input >= 2) m.cooldownUntil = Date.now() + 6 * 3600e3;
  } else if (score != null) { m.sum += score; m.n++; m.fails = Math.max(0, m.fails - 1); if (!/^(phone|server)\//.test(space)) try { localStorage.removeItem("gpu_back"); } catch {} }
  save(d);
}

export function recordFix(kind, gain) {
  const d = load(), f = d.fixes[kind] ??= { n: 0, sum: 0 };
  f.n++; f.sum += gain; save(d);
}
export function recordJob() { const d = load(); d.jobs++; save(d); }

// ---------- rewards («مكافأة»): each model and each fix earns points for what it achieved ----------
// model: score/100, +0.5 bonus for a good result (75+), -0.5 when it breaks, -0.1 for a quota stop
// fix:   score change / 25, +0.5 bonus when the fixed video is good
const clampR = x => Math.max(-1, Math.min(1.5, x));
export function reward(name, r, won = false) {
  const d = load(), w = d.rewards[name] ??= { points: 0, plays: 0, wins: 0 };
  w.points += clampR(r); w.plays++; if (won) w.wins++; save(d);
}
export const modelReward = score => clampR(score / 100 + (score >= 75 ? 0.5 : 0));
export const fixReward = (gain, score) => clampR(gain / 25 + (score >= 75 ? 0.5 : 0));
// the teacher's instructions and the reward each one earned
export function recordPrompt(text, r, extra = {}) {
  if (!text) return;
  const d = load(); let p = d.prompts.find(x => x.text === text);
  if (!p) { p = { text, points: 0, plays: 0 }; d.prompts.push(p); }
  if (extra.steps) p.steps = extra.steps; if (extra.cfg) p.cfg = extra.cfg;
  p.points += clampR(r); p.plays++;
  d.prompts = d.prompts.sort((a, b) => b.points / b.plays - a.points / a.plays).slice(0, 12);
  save(d);
}
export function bestPrompts(n = 3) {
  return load().prompts.filter(p => p.plays).map(p => ({ text: p.text, avg: p.points / p.plays, plays: p.plays, steps: p.steps, cfg: p.cfg })).sort((a, b) => b.avg - a.avg).slice(0, n);
}
export function board() {
  return Object.entries(load().rewards).map(([name, w]) => ({ name, ...w, avg: w.plays ? w.points / w.plays : 0 }))
    .sort((a, b) => b.points - a.points);
}

// ---------- problems -> fixes ----------
const BUCKETS = [
  ["mouth", /فم|شفا|سنين|lip|mouth|teeth|sync/i],
  ["blur", /غبش|ضباب|blur|sharp|مغبّش/i],
  ["identity", /ما يشبه|تبدّل|identity|different person|شخص آخر/i],
  ["shake", /رعش|ترعش|flicker|jitter|shak|يرجف/i],
  ["broken", /مكسّر|مشوّه|artifact|melt|distort|warp|ذاب/i],
];
export function problemBuckets(texts = [], parts = {}) {
  const t = texts.join(" "), out = new Set();
  for (const [k, re] of BUCKETS) if (re.test(t)) out.add(k);
  if ((parts.sync ?? 1) < 0.55 || (parts.motion ?? 1) < 0.3) out.add("mouth");
  if ((parts.sharp ?? 1) < 0.5) out.add("blur");
  if ((parts.ident ?? 1) < 0.5) out.add("identity");
  if ((parts.stable ?? 1) < 0.5) out.add("shake");
  return [...out];
}
export function recordProblemFix(buckets, action, gain) {
  if (!buckets?.length || !action) return;
  const d = load();
  for (const b of buckets) { const p = (d.problems[b] ??= {}); const a = (p[action] ??= { n: 0, sum: 0 }); a.n++; a.sum += gain; }
  save(d);
}
const tally = (d, buckets, act) => {
  let n = 0, sum = 0;
  for (const b of buckets) { const a = d.problems[b]?.[act]; if (a) { n += a.n; sum += a.sum; } }
  return { n, gain: n ? sum / n : 0 };
};
// the fix that raised the score most for these problems (needs 2+ tries to trust it)
export function bestFixFor(buckets, allowed) {
  const d = load(); let best = null;
  for (const act of allowed) { const t = tally(d, buckets, act); if (t.n >= 2 && t.gain > 0 && (!best || t.gain > best.gain)) best = { action: act, ...t }; }
  return best;
}
// a fix that made things worse 2+ times for these problems
export function fixFailedBefore(buckets, act) { const t = tally(load(), buckets, act); return t.n >= 2 && t.gain <= 0; }

const avg = m => m && m.n ? m.sum / m.n : null;

// best first: learned average (neutral start 65); models resting after a quota error or
// repeated failures go last
// the model with the most reward per try goes first, but one that was tried less still gets
// its chance (a small "curiosity" bonus, the UCB rule), so the app keeps learning
export function orderModels(list, key = x => x.p.space) {
  const d = load();
  const total = list.reduce((n, x) => n + (d.rewards[key(x)]?.plays || 0), 0);
  const rank = x => {
    const m = d.models[key(x)], w = d.rewards[key(x)];
    const mean = w && w.plays ? w.points / w.plays : 0.65;
    const ucb = mean + 0.35 * Math.sqrt(Math.log(total + 1) / ((w?.plays || 0) + 1));
    const rest = m && ((m.cooldownUntil || 0) > Date.now() || (m.fails >= 3 && Date.now() - m.lastFail < 6 * 3600e3));
    return rest ? ucb - 100 : ucb;
  };
  return list.map((x, i) => ({ x, i, r: rank(x) })).sort((a, b) => b.r - a.r || a.i - b.i).map(o => o.x);
}
// resting after its quota ran out; a key added since then gives new quota, so it may go again
export function restUntil(space) { const m = load().models[space]; return m?.cooldownUntil || 0; }
// after waiting for the quota, let a resting model try again
export function wake(space) { const d = load(); const m = d.models[space]; if (m) { m.cooldownUntil = 0; m.fails = 0; save(d); } }
// when the free GPU comes back (0 = it's there, or we don't know)
export function gpuBackAt(hasToken = false) {
  try { const g = JSON.parse(localStorage.getItem("gpu_back") || "null"); if (!g || g.t <= Date.now() || (hasToken && !g.tok)) return 0; return g.t; } catch { return 0; }
}
export function resting(space, hasToken = false) {
  const m = load().models[space];
  return !!m && (m.cooldownUntil || 0) > Date.now() && !(hasToken && !m.cooldownTok);
}

export function fixHelps(kind) {
  const f = load().fixes[kind];
  return !f || f.n < 3 || f.sum / f.n > -3;
}

// lessons for the AI agent (English, short)
export function lessons() {
  const d = load(), out = [];
  for (const [space, m] of Object.entries(d.models)) {
    const a = avg(m), errs = Object.entries(m.errors || {}).map(([k, v]) => `${v} ${k}`).join(", ");
    out.push(`${space}: ${m.tries} tries, avg score ${a == null ? "n/a" : Math.round(a)}${errs ? ", errors: " + errs : ""}`);
  }
  for (const [b, acts] of Object.entries(d.problems)) {
    const s = Object.entries(acts).filter(([, a]) => a.n).map(([k, a]) => `${k} ${a.sum / a.n >= 0 ? "+" : ""}${Math.round(a.sum / a.n)} (${a.n}x)`).join(", ");
    if (s) out.push(`when the problem was "${b}": ${s}`);
  }
  return out.length ? "Lessons from earlier jobs on this phone (learn from these mistakes; prefer fixes that raised the score): " + out.join("; ") + "." : "";
}

// lessons for the person (Tunisian Arabic)
const BUCKET_AR = { mouth: "الفم", blur: "الغبشة", identity: "الوجه يتبدّل", shake: "الرعشة", broken: "التشويه" };
const ACT_AR = { fix_lips: "تصليح الفم", more_steps: "خطوات أكثر", other_model: "موديل آخر" };
const ERR_AR = { quota: "الكوطة", busy: "مشغول", network: "الكونكسيون", input: "الملفات", other: "غلطة" };
export function lessonsAr() {
  const d = load(), out = [];
  for (const [space, m] of Object.entries(d.models)) {
    const a = avg(m), errs = Object.entries(m.errors || {}).map(([k, v]) => `${ERR_AR[k] || k} ×${v}`).join("، ");
    let line = `${NAMES_AR[space] || space.split("/")[1]}: ${m.tries} مرّات${a != null ? `، معدّل ${Math.round(a)}/100` : ""}${errs ? ` · أخطاء: ${errs}` : ""}`;
    if ((m.cooldownUntil || 0) > Date.now()) line += ` · يرتاح حتى ${new Date(m.cooldownUntil).toLocaleTimeString("ar-TN", { hour: "2-digit", minute: "2-digit" })}`;
    out.push(line);
  }
  for (const [b, acts] of Object.entries(d.problems)) for (const [k, a] of Object.entries(acts)) if (a.n)
    out.push(`كي يكون المشكل ${BUCKET_AR[b] || b}: ${ACT_AR[k] || k} ${a.sum / a.n >= 0 ? "يزيد" : "ينقّص"} ${Math.abs(Math.round(a.sum / a.n))} نقطة (${a.n} مرّات)`);
  return out;
}

export function summary() { const d = load(); return { jobs: d.jobs, models: Object.keys(d.models).length }; }
export const NAMES_AR = { "phone/talkinghead": "🎮 GPU التلفون", "server/talkinghead": "🖥️ سرفارك", fix_lips: "تصليح الفم (LatentSync)", more_steps: "خطوات أكثر", other_model: "تبديل الموديل", teacher: "👨‍🏫 الأستاذ" };
export function reset() { localStorage.removeItem(KEY); localStorage.removeItem("gpu_back"); idb().then(db => db.transaction("kv", "readwrite").objectStore("kv").delete(KEY)).catch(() => {}); }
