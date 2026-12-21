// «يتعلّم»: the app keeps a small record, on the phone, of how each model and each fix did
// for you, and uses it next time: the model that did best goes first, a fix that never helped
// is skipped, a model that keeps failing waits, and the AI agent is told these lessons.
const KEY = "learn_v1";
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || { models: {}, fixes: {}, jobs: 0 }; } catch { return { models: {}, fixes: {}, jobs: 0 }; } };
const save = d => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };

export function recordModel(space, { score = null, failed = false, quota = false }) {
  const d = load(), m = d.models[space] ??= { tries: 0, sum: 0, n: 0, fails: 0, lastFail: 0 };
  m.tries++;
  if (failed) { m.fails++; m.lastFail = Date.now(); if (quota) m.lastQuota = Date.now(); }
  else if (score != null) { m.sum += score; m.n++; m.fails = Math.max(0, m.fails - 1); }
  save(d);
}
export function recordFix(kind, gain) {
  const d = load(), f = d.fixes[kind] ??= { n: 0, sum: 0 };
  f.n++; f.sum += gain; save(d);
}
export function recordJob() { const d = load(); d.jobs++; save(d); }

const avg = m => m && m.n ? m.sum / m.n : null;

// best first: learned average (with a neutral start of 65), models that failed 3+ times lately go last
export function orderModels(list, key = x => x.p.space) {
  const d = load();
  const rank = x => {
    const m = d.models[key(x)];
    const a = m && m.n ? (m.sum + 65 * 2) / (m.n + 2) : 65;
    const recentFails = m && m.fails >= 3 && Date.now() - m.lastFail < 6 * 3600e3;
    return recentFails ? a - 100 : a;
  };
  return list.map((x, i) => ({ x, i, r: rank(x) })).sort((a, b) => b.r - a.r || a.i - b.i).map(o => o.x);
}

// should this fix be tried? (skip it once it has clearly not helped)
export function fixHelps(kind) {
  const f = load().fixes[kind];
  return !f || f.n < 3 || f.sum / f.n > -3;
}

export function lessons(labels = {}) {
  const d = load(), out = [];
  for (const [space, m] of Object.entries(d.models)) {
    const a = avg(m);
    if (m.tries) out.push(`${labels[space] || space}: ${m.tries} tries, avg score ${a == null ? "n/a" : Math.round(a)}, ${m.fails} recent failures`);
  }
  for (const [k, f] of Object.entries(d.fixes)) if (f.n) out.push(`fix "${k}": used ${f.n} times, average change ${f.sum / f.n > 0 ? "+" : ""}${Math.round(f.sum / f.n)} points`);
  return out.length ? "Lessons from earlier jobs on this phone: " + out.join("; ") + "." : "";
}

export function summary() {
  const d = load();
  return { jobs: d.jobs, models: Object.keys(d.models).length };
}
export function reset() { localStorage.removeItem(KEY); }
