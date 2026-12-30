// 💬 10.2 the talk of a project: what was said, what it is for, and what every line changed. A change can be taken back alone, also when others came after it, and put again.
// No screen and no network here.
const ARR = ["clips", "over", "texts", "audio"], SKIP = new Set([...ARR, "id", "name", "jobs", "asks", "talk"]), S = JSON.stringify, copy = x => x === undefined ? undefined : JSON.parse(S(x));
export const blank = () => ({ l: [], goal: {} });
export const sane = c => ({ l: (Array.isArray(c?.l) ? c.l : []).filter(m => m && typeof m.t === "string").slice(-60), goal: c?.goal && typeof c.goal === "object" ? c.goal : {} });

// what is different between two moments of a project, thing by thing -> { add, del, set, top, row } or null
export function diff(a, b) {
  const d = { add: [], del: [], set: [], top: [] };
  for (const k of ARR) {
    const A = a[k] || [], B = b[k] || [], inA = new Map(A.map(x => [x.id, x])), inB = new Map(B.map(x => [x.id, x]));
    A.forEach((x, i) => { if (!inB.has(x.id)) d.del.push({ k, i, x: copy(x) }); }); B.forEach((x, i) => { if (!inA.has(x.id)) d.add.push({ k, i, x: copy(x) }); });
    for (const [id, x] of inA) { const y = inB.get(id); if (y) for (const q of new Set([...Object.keys(x), ...Object.keys(y)])) if (S(x[q]) !== S(y[q])) d.set.push({ k, id, q, was: copy(x[q]), now: copy(y[q]) }); }
    const both = A.filter(x => inB.has(x.id)).map(x => x.id), then = B.filter(x => inA.has(x.id)).map(x => x.id); if (S(both) !== S(then)) (d.row ??= []).push({ k, was: both, now: then });
  }
  for (const q of new Set([...Object.keys(a), ...Object.keys(b)])) if (!SKIP.has(q) && S(a[q]) !== S(b[q])) d.top.push({ q, was: copy(a[q]), now: copy(b[q]) });
  return d.add.length || d.del.length || d.set.length || d.top.length || d.row ? d : null;
}
// the same change, the other way round
export const turned = d => ({ add: d.del, del: d.add, set: d.set.map(x => ({ ...x, was: x.now, now: x.was })), top: d.top.map(x => ({ ...x, was: x.now, now: x.was })), ...(d.row && { row: d.row.map(x => ({ ...x, was: x.now, now: x.was })) }) });
// takes one change back out of the project as it is now; what was changed again since stays as it is. can(x): is the file of this thing still here? -> how many things it did, how many it left
export function back(P, d, can = () => true) {
  let done = 0, left = 0; const put = (o, q, v) => { v === undefined ? delete o[q] : o[q] = copy(v); };
  for (const { k, x } of d.add) { const l = P[k] || [], i = l.findIndex(y => y.id === x.id); if (i < 0) continue; l.splice(i, 1); done++; }
  for (const { k, i, x } of [...d.del].sort((p, q) => p.i - q.i)) { const l = P[k] ??= []; if (l.some(y => y.id === x.id)) continue; if (!can(x)) { left++; continue; } l.splice(Math.min(i, l.length), 0, copy(x)); done++; }
  for (const { k, id, q, was, now } of d.set) { const x = (P[k] || []).find(y => y.id === id); if (!x) continue; if (S(x[q]) !== S(now)) { left++; continue; } if (q === "m" && !can({ m: was })) { left++; continue; } put(x, q, was); done++; }
  for (const { q, was, now } of d.top) { if (S(P[q]) !== S(now)) { left++; continue; } put(P, q, was); done++; }
  for (const { k, was, now } of d.row || []) { const l = P[k] || [], here = l.filter(x => was.includes(x.id)).map(x => x.id); if (S(here) !== S(now.filter(id => here.includes(id)))) { left++; continue; } const o = was.filter(id => here.includes(id)).map(id => l.find(x => x.id === id)); let n = 0; P[k] = l.map(x => was.includes(x.id) ? o[n++] : x); done++; }
  return { done, left };
}
// one more line. Old changes are let go when the talk gets heavy: what was said stays
const HEAVY = 120000;
export function line(c, t, a, d) { const m = { a: a ? 1 : 0, t: String(t).slice(0, 400), at: Date.now(), ...(d && { d }) }; c.l.push(m); if (c.l.length > 60) c.l.splice(0, c.l.length - 60); light(c); return m; }
export function light(c) { let n = 0; for (let i = c.l.length - 1; i >= 0; i--) { const m = c.l[i]; if (!m.d) continue; n += S(m.d).length; if (n > HEAVY) { delete m.d; delete m.off; } } }
