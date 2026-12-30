// 📐 5.5 things on the picture don't sit on top of each other: what was just added finds a free place, and «نظّم المونتاج» puts the whole edit in order.
const N = { top: .15, mid: .5, low: .8 }, WH = { "9:16": [9, 16], "16:9": [16, 9], "1:1": [1, 1], "4:5": [4, 5] };
const name = x => x.text ? `«${String(x.text).replace(/\*/g, "").slice(0, 24)}»` : x.e || (x.mg ? "الأنيميشن" : "التصويرة");
// 10.2 the studio sees where a thing really is; without it (or when it can't say) it is estimated
export const eye = { see: null };
// roughly where a thing is: [left, right, top, bottom], in parts of the picture
export function area(x, ratio) {
  const real = eye.see?.(x, ratio); if (real) return real;
  const [W, H] = WH[ratio] || WH["9:16"], m = Math.min(W, H); if (x.mg) { if (/^(intro|outro|wipe|progress|film|life|dust|rays|memories|pages|ages|years|dreams|closing)$/.test(x.mg)) return null; if (/^(chapter|keyword)$/.test(x.mg)) { const y = x.at2 ?? .75; return [.05, .95, y - .09, y + .06]; } if (x.sq) { const s = .82 * (x.s || 1), w = s * m / W, h = s * m / H; return [x.x - w / 2, x.x + w / 2, x.y - h / 2, x.y + h / 2]; } const s = x.s || 1, h = .17 * s * m / H * 1.4, y = x.y ?? .5; return [.08, .92, y - h / 2, y + h / 2]; }
  if ("text" in x) { const s = x.size || 1, per = Math.max(6, 17 / s * (W / m)), n = Math.min(4, Math.ceil(x.text.length / per)), h = .1 * s * n * m / H, w = Math.min(.94, x.text.length / per + .1), y = x.py ?? N[x.pos] ?? .8, c = x.px ?? .5; return [c - w / 2, c + w / 2, y - h / 2, y + h / 2]; }
  const s = (x.s || .2) * (x.e ? 1 : .95), w = s * m / W, h = s * m / H; return [x.x - w / 2, x.x + w / 2, x.y - h / 2, x.y + h / 2];
}
const things = P => [...P.texts.filter(x => !x.off && !x.behind), ...P.over.filter(x => !x.fx && !x.behind && x.mg !== "pen")];      // what the finger drew was put there on purpose
const cross = (a, b) => Math.max(0, Math.min(a[1], b[1]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[2], b[2]));
const share = (x, y) => Math.min(x.at + x.d, y.at + y.d) - Math.max(x.at, y.at);
const hits = (x, P, l, r = area(x, P.ratio)) => !r ? 0 : l.reduce((t, y) => { if (y === x || share(x, y) < .2 || x.cap && y.cap) return t; const q = area(y, P.ratio); return q ? t + cross(r, q) : t; }, 0);
// ids: what may move, in this order; the others stay. -> what was moved
export function free(P, ids, total) {
  const all = things(P), moved = []; for (const id of ids) {
    const x = all.find(q => q.id === id); if (!x || x.cap || x.mv?.fix || x.kf?.length) continue; const others = all.filter(y => y !== x && (!ids.includes(y.id) || ids.indexOf(y.id) < ids.indexOf(id))), now = hits(x, P, others); if (now < .003) continue;
    const by = others.filter(y => share(x, y) >= .2 && hits(x, P, [y]) > 0)[0], word = "text" in x && !x.mg, was = { pos: x.pos, px: x.px, py: x.py, x: x.x, y: x.y }; let best = [now, null];
    for (const s of eye.see && x.mg && eye.see(x, P.ratio) ? [1, .8, .64] : [1]) for (const y of [.15, .8, .5, .3, .66, .42, ...(x.mg ? [.22, .36, .74] : [])]) for (const c of word || x.mg ? [null] : [x.x, .22, .78]) { if (best[1] && best[0] === 0) break; const t = { ...x, ...(word ? { py: y } : { y, ...(s < 1 && { s: Math.round((x.s || 1) * s * 100) / 100 }), ...(c != null && { x: c }) }) }, r = area(t, P.ratio); if (r[2] < .02 || r[3] > .97) continue; const v = hits(t, P, others, r); if (v < best[0] - .002) best = [v, { y, c, s: t.s }]; if (v === 0) break; }
    if (best[1]) { const { y, c } = best[1], p = Object.keys(N).find(k => N[k] === y); if (word) { if (p) { x.pos = p; delete x.py; delete x.px; } else { x.py = y; x.px ??= .5; } } else { x.y = y; if (best[1].s != null) x.s = best[1].s; if (c != null) x.x = c; } }
    if (best[0] > .003 && word && by && !by.cap) { const t = by.at + by.d + .05; if (t + Math.min(x.d, 1.5) <= total) { Object.assign(x, was); if (was.py == null) delete x.py, delete x.px; delete x.x; delete x.y; x.at = t; x.d = Math.min(x.d, total - t); best = [0, { t }]; } }      // no room beside it: right after it
    if (best[1]) moved.push([name(x), by ? by.cap ? "الكلام المكتوب" : name(by) : "الأخرى", !!best[1].t]);
  } return moved;
}
// 8.1 do these two get in each other's way? A page that fills the screen does with everything; a thread at the edge with nothing
const full = x => /^(intro|outro|wipe)$/.test(x.mg || ""), thread = x => /^(progress|film|life|dust|rays|memories|pages|ages|years|dreams|closing)$/.test(x.mg || ""), need = x => x.text ? Math.min(3, .7 + x.text.split(/\s+/).length * .28) : 1;
export const clash = (x, y, P) => { if (x === y || thread(x) || thread(y) || share(x, y) < .2 || x.cap && y.cap || x.cp != null && y.cp != null) return false; if (full(x) || full(y)) return true; const a = area(x, P.ratio), b = area(y, P.ratio); return !!a && !!b && cross(a, b) > .003; };
// one after the other: the first stops when the second comes, or the second waits, or each has its half. A caption never moves
export function turns(x, y, total) {
  if (x.cap && y.cap) return false; const [a, b] = x.at < y.at || x.at === y.at && (full(x) || y.cap) ? [x, y] : [y, x]; if (!a.cap && b.at - a.at - .04 >= need(a)) { a.d = b.at - a.at - .04; return true; } if (!b.cap) { const t = a.at + a.d + .04; if (t + Math.min(b.d, need(b)) <= total) { b.at = t; b.d = Math.min(b.d, total - t); return true; } }
  const from = a.at, L = Math.min(total, Math.max(a.at + a.d, b.at + b.d)) - from; if (!a.cap && !b.cap && L >= 1.2) { a.d = L / 2 - .02; b.at = from + L / 2 + .02; b.d = L / 2 - .02; return true; } const m = a.cap ? b : a, c = a.cap ? a : b; if (c.at - m.at > .5) { m.d = c.at - m.at - .02; return true; } const e = c.at + c.d + .02; if (e + .5 < total) { const d = m.at + m.d; m.at = e; m.d = clamp1(d - e, .5, total - e); return true; } return false;
}
const clamp1 = (v, a, b) => Math.min(b, Math.max(a, v));
// what is on top of something else gets a place of its own: elsewhere on the picture, else its own time, else smaller -> was it done
export function apart(P, id, total) {
  const x = things(P).find(q => q.id === id), hit = () => things(P).filter(y => clash(x, y, P)); if (!x) return false; if (!full(x) && !hit().some(full)) free(P, [id], total);
  for (let n = 0, y; n < 6 && (y = hit()[0]); n++) if (!turns(x, y, total)) break; for (let n = 0; n < 3 && hit().length && !full(x); n++) { if ("text" in x && !x.mg) x.size = (x.size || 1) * .8; else x.s = (x.s || .5) * .8; free(P, [id], total); } return !hit().length;
}
const most = l => { const n = {}; l.forEach(v => { n[v] = (n[v] || 0) + 1; }); return Object.entries(n).sort((a, b) => b[1] - a[1])[0]?.[0]; };
// the whole edit put in order -> what was done, in words
export function order(P, total) {
  const did = [], all = things(P), late = all.filter(x => x.at > total - .3), long = all.filter(x => x.at <= total - .3 && x.at + x.d > total + .02); if (late.length) { P.texts = P.texts.filter(x => !late.includes(x)); P.over = P.over.filter(x => !late.includes(x)); did.push(`نحّيت ${late.length} حاجات كانت بعد آخر الفيديو`); } long.forEach(x => { x.d = total - x.at; });
  const own = P.texts.filter(x => !x.cap && !x.off).sort((a, b) => a.at - b.at); if (own.length > 1) { const k = x => JSON.stringify([x.style || "bold", x.color || "", x.size || 1]); if (new Set(own.map(k)).size > 1) { const [style, color, size] = JSON.parse(most(own.map(k))); own.forEach(x => { x.style = style; x.size = size; color ? x.color = color : delete x.color; }); did.push("وحّدت شكل الكتابات"); } }
  let slow = 0; for (const x of own) { const need = Math.min(3, .7 + x.text.split(/\s+/).length * .28); if (x.d < need - .05 && x.at + need <= total) { x.d = need; slow++; } } if (slow) did.push("طوّلت الكتابات اللي كانت تتعدّى بالزربة");
  const m = free(P, things(P).filter(x => !x.cap).sort((a, b) => a.at - b.at).map(x => x.id), total); if (m.length) did.push(m.length === 1 ? `بعّدت ${m[0][0]} على ${m[0][1]}` : `بعّدت ${m.length} حاجات كانت فوق بعضها`);
  const looks = P.clips.map(c => c.look || "none"); if (new Set(looks).size > 1) { const l = most(looks.filter(x => x !== "none")); P.clips.forEach(c => { c.look = l; }); did.push("وحّدت الألوان بين المقاطع"); } return did;
}
export const count = P => { const l = things(P); let n = 0; l.forEach((x, i) => l.slice(i + 1).forEach(y => { if (share(x, y) >= .2 && !(x.cap && y.cap)) { const a = area(x, P.ratio), b = area(y, P.ratio); if (a && b && cross(a, b) > .003) n++; } })); return n; };
