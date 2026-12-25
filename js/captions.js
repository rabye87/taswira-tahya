// ✍️ 4.6 the words on the video: drawn in the direction they are read, each lit at the moment it is said, and tied to the sound they
// came from (cut, move or slow the video down: they follow it)
const AR = /[\u0590-\u08ff\ufb1d-\ufefc]/, LETTER = /\p{L}/u, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const pale = c => { const v = [1, 3, 5].map(i => parseInt(String(c).slice(i, i + 2), 16) || 0); return v[0] * .3 + v[1] * .59 + v[2] * .11 > 140; };
const way = w => AR.test(w) ? 1 : LETTER.test(w) ? -1 : 0;
// Arabic goes from the right, English and French from the left; a mixed text goes from the right when it begins in Arabic or is at least half Arabic
export function dirOf(text) { const k = text.split(" ").map(way).filter(Boolean); return !k.length || k[0] === 1 || k.reduce((a, b) => a + b, 0) >= 0 ? "rtl" : "ltr"; }
// the numbers of a line's words, from left to right on the screen (the same rule as visual() in server/captions.py)
export function visual(ws, dir = dirOf(ws.join(" "))) {
  const base = dir === "rtl" ? 1 : -1, runs = []; ws.forEach((w, i) => { const k = way(w) || base; runs.at(-1)?.k === k ? runs.at(-1).l.push(i) : runs.push({ k, l: [i] }); });
  return (base === 1 ? runs.reverse() : runs).flatMap(r => r.k === 1 ? r.l.reverse() : r.l);
}
export const CAPS = { hit: "خانة تمشي", gold: "ذهبي", box: "شريط", neon: "نيون", one: "كلمة كبيرة", clean: "بسيط" };

// which word is being said at t: by the measured times, else by the length of the words
function turn(x, n, t) {
  if (x.w?.length === n) { let k = -1; x.w.forEach((w, i) => { if (t - x.at >= w[0] - .04) k = i; }); return Math.max(0, k); }
  const l = x.text.split(" ").map(w => w.length + 1), all = l.reduce((a, b) => a + b, 0); let s = clamp((t - x.at) / (x.d * .9), 0, .999) * all; for (let i = 0; i < l.length; i++) { if ((s -= l[i]) < 0) return i; } return l.length - 1;
}
import * as Ink from "./ink.js";
export function drawText(g, W, H, x, t) {
  const an = x.anim || "pop", k = an === "none" ? 1 : clamp((t - x.at) / .18, 0, 1), pop = an !== "pop" ? 1 : .8 + .2 * (1 - (1 - k) ** 3), text = x.text.trim() || " ", dir = dirOf(text), all = text.split(" ");
  let size = Math.min(W, H) * .075 * (x.size || 1); const font = () => Ink.font(g, x, size), wordy = an === "drop" || an === "wave";
  g.save(); g.direction = dir; g.textAlign = "center"; g.textBaseline = "middle"; g.lineJoin = "round"; font();
  const long = Math.max(...all.map(w => g.measureText(w).width)); if (long > W * .9) { size *= W * .9 / long; font(); }        // one word wider than the picture
  const cur = an === "words" || an === "one" ? turn({ ...x, text }, all.length, t) : -1, lh = size * 1.4;
  const y = H * ({ top: .15, mid: .5, low: .8 }[x.pos] ?? .8); g.translate(W * (x.px ?? .5), x.py != null ? x.py * H : y); if (x.style === "comic" || x.style === "tape") g.rotate(x.style === "comic" ? -.055 : -.03); g.scale(pop, pop); g.globalAlpha = Math.min(1, k * 2); Ink.comes(g, an, t - x.at, x.at + x.d - t, size); const full = g.globalAlpha;
  const col = x.color || "", edge = col === "#151515" ? "rgba(255,255,255,.92)" : "rgba(0,0,0,.85)", ink = (w, cx, cy, fill) => { g.lineWidth = size * .2; g.strokeStyle = edge; g.strokeText(w, cx, cy); g.fillStyle = fill; g.fillText(w, cx, cy); };
  if (an === "one") {                                      // one big word at a time
    const w = all[cur], from = x.w?.length === all.length ? x.w[cur][0] + x.at : x.at, p = clamp((t - from) / .12, 0, 1); size *= 1.7; font(); const ww = g.measureText(w).width; if (ww > W * .88) { size *= W * .88 / ww; font(); }
    g.scale(.75 + .25 * p, .75 + .25 * p); ink(w, 0, 0, col || (x.style === "bold" || x.style === "clean" ? "#fff" : "#ffcf5c")); g.restore(); return;
  }
  const lines = []; let line = []; for (const w of all) { if (line.length && g.measureText([...line, w].join(" ")).width > W * .84) { lines.push(line); line = [w]; } else line.push(w); } lines.push(line);
  if (lines.length > 1 && lines.at(-1).length === 1 && lines.at(-2).length > 2) lines.at(-1).unshift(lines.at(-2).pop());      // no word left alone under the others
  let n = 0, left = an === "type" ? Math.ceil(text.length * clamp((t - x.at) / (x.d * .85), 0, 1)) : Infinity;
  if (cur >= 0 && x.style === "box") { const w = Math.max(...lines.map(l => g.measureText(l.join(" ")).width)) + size, h = lines.length * lh + size * .3; g.fillStyle = "rgba(14,14,16,.72)"; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, size * .4); g.fill(); }
  lines.forEach((ws, i) => {
    const y0 = (i - (lines.length - 1) / 2) * lh, yy = y0;
    if (cur >= 0 || wordy) {
      const sp = g.measureText(" ").width * 1.15, wd = ws.map(w => g.measureText(w).width), n0 = n; n += ws.length; let lx = -(wd.reduce((a, b) => a + b, 0) + sp * (ws.length - 1)) / 2;
      for (const q of visual(ws, dir)) {
        const on = n0 + q === cur, w = ws[q], cx = lx + wd[q] / 2; lx += wd[q] + sp; let yy = y0; if (wordy) { const m = Ink.word(an, n0 + q, all.length, t - x.at, x.d, size); yy += m.y; g.globalAlpha = full * m.a; } if (Ink.write(g, x.style, w, cx, yy, size, lh, col, { on, part: true })) continue;
        if (x.style === "box") { g.fillStyle = on ? "#f2b33d" : col || "#fff"; g.fillText(w, cx, yy); }
        else if (x.style === "clean") { g.shadowColor = "rgba(0,0,0,.9)"; g.shadowBlur = size * .3; g.globalAlpha *= on || !col ? 1 : .72; g.fillStyle = on ? col || "#fff" : col || "rgba(255,255,255,.72)"; g.fillText(w, cx, yy); g.shadowBlur = 0; g.globalAlpha = Math.min(1, k * 2); }
        else if (x.style === "neon") { g.shadowColor = on ? "#ff4fd8" : col || "#38e8ff"; g.shadowBlur = size * (on ? .8 : .45); g.fillStyle = on ? "#ffe3f8" : "#e9fdff"; g.fillText(w, cx, yy); g.fillText(w, cx, yy); g.shadowBlur = 0; }
        else if (x.style === "gold") ink(w, cx, yy, on ? "#ffcf5c" : col || "#fff");
        else if (on) { g.fillStyle = "#f2b33d"; g.beginPath(); g.roundRect(cx - wd[q] / 2 - size * .16, yy - lh * .45, wd[q] + size * .32, lh * .9, size * .2); g.fill(); g.fillStyle = "#1c1200"; g.fillText(w, cx, yy); }
        else ink(w, cx, yy, col || "#fff");
      }
      return;
    }
    let l = ws.join(" "); if (left !== Infinity) { const m = l.length; l = l.slice(0, Math.max(0, left)); left -= m + 1; } if (!l) return; if (Ink.write(g, x.style, l, 0, yy, size, lh, col)) return;
    if (x.style === "box") { const w = g.measureText(l).width + size * .8; g.fillStyle = x.box || col || "#f2b33d"; g.beginPath(); g.roundRect(-w / 2, yy - lh * .47, w, lh * .94, size * .25); g.fill(); g.fillStyle = x.box ? col || (pale(x.box) ? "#15171c" : "#fff") : "#1c1200"; g.fillText(l, 0, yy); return; }      // x.box: the box has a colour of its own (a copied caption)
    if (x.style === "neon") { g.shadowColor = col || "#38e8ff"; g.shadowBlur = size * .5; g.fillStyle = "#e9fdff"; g.fillText(l, 0, yy); g.fillText(l, 0, yy); g.shadowBlur = 0; return; }
    if (x.style === "clean") { g.shadowColor = "rgba(0,0,0,.9)"; g.shadowBlur = size * .3; g.fillStyle = col || "#fff"; g.fillText(l, 0, yy); g.shadowBlur = 0; return; }
    ink(l, 0, yy, col || (x.style === "gold" ? "#ffcf5c" : "#fff"));
  });
  g.restore();
}

// ------------------------------------------------------------------ tied to the sound
// what is heard at t: a voice added on top, else the video itself -> { m, s: the second inside that file }
import { sec } from "./pace.js";
const when = (c, s) => { let a = 0, b = (c.out - c.in) / (c.speed || 1); if (!c.curve) return (s - c.in) / (c.speed || 1); for (let i = 0; i < 24; i++) { const m = (a + b) / 2; sec(c, m) < s ? a = m : b = m; } return (a + b) / 2; };      // 6.7 with a speed that changes: looked for
const pieces = (P, media) => { let t = 0; const v = P.clips.map(c => { const l = (c.out - c.in) / (c.speed || 1), r = { m: c.m, a: t, b: t + l, in: c.in, out: c.out, ...(c.curve && { c }), k: c.speed || 1, v: c.vol !== 0 && media.get(c.m)?.kind === "video" }; t += l; return r; });
  return [...P.audio.filter(a => !a.fx).map(a => ({ m: a.m0 || a.m, a: a.at, b: a.at + a.out - a.in, in: a.in, k: 1, v: a.vol !== 0, bg: a.music })), ...v]; };
export function tie(x, P, media) {
  const l = pieces(P, media), w = x.w?.length ? x.w : [[0, x.d]], t = x.at + w[0][0] + .01, on = l.filter(p => p.v && t >= p.a && t < p.b), p = on.find(p => !p.bg) || on[0]; if (!p) { delete x.src; return; }
  x.src = { m: p.m, bg: !!p.bg, w: w.map(q => q.map(s => p.c ? sec(p.c, x.at + s - p.a) : p.in + (x.at + s - p.a) * p.k)), tail: Math.max(0, x.d - w.at(-1)[1]), text: x.text };
}
// after any change of the timeline: every caption goes back over its own words; one whose words were cut out waits, hidden
export function follow(P, media) {
  const caps = P.texts.filter(x => x.src); if (!caps.length) return; const l = pieces(P, media);
  for (const x of caps) {
    const s = x.src, mine = l.filter(p => p.m === s.m && !!p.bg === s.bg), put = s.w.map(([a, b]) => { const c = (a + b) / 2, ok = mine.filter(p => c >= p.in && c < p.in + (p.b - p.a) * p.k); if (!ok.length) return null; const T = p => p.c ? p.a + when(p.c, a) : p.a + (a - p.in) / p.k, p = ok.sort((p, q) => Math.abs(T(p) - x.at) - Math.abs(T(q) - x.at))[0]; return [Math.max(p.a, T(p)), Math.min(p.b, p.c ? p.a + when(p.c, b) : p.a + (b - p.in) / p.k)]; });
    const have = put.filter(Boolean); if (!have.length) { x.off = true; continue; } delete x.off;
    const at0 = Math.min(...have.map(q => q[0])), at = Math.max(0, at0 + (s.lag || 0)), end = Math.max(...have.map(q => q[1])), whole = s.text.split(" "); x.at = at; x.d = Math.max(.25, end - at0 + s.tail);
    if (whole.length === put.length && x.text === (x.cutText ?? s.text)) { x.text = x.cutText = whole.filter((w, i) => put[i]).join(" "); x.w = have.map(q => [q[0] - at0, q[1] - at0]); if (x.text === s.text) delete x.cutText; }
    else x.w = have.length === x.text.split(" ").length ? have.map(q => [q[0] - at0, q[1] - at0]) : null;
  }
  const on = caps.filter(x => !x.off && x.cap).sort((a, b) => a.at - b.at); on.forEach((x, i) => { const n = on[i + 1]; if (n && x.at + x.d > n.at) x.d = Math.max(.2, n.at - x.at); });
}
// the person wrote other words: the times stay with them when the count is the same, else they are shared out by length
export function reword(x, text) {
  text = text.replace(/\s+/g, " ").trim(); if (!text || text === x.text) return; const n = text.split(" "), s = x.src;
  const share = (a, b) => { const all = n.reduce((k, w) => k + w.length + 1, 0); let t = a; return n.map(w => { const d = (b - a) * (w.length + 1) / all; return [t, t += d]; }); };
  if (x.w && x.w.length !== n.length) x.w = share(x.w[0][0], x.w.at(-1)[1]);
  if (s) { if (s.w.length !== n.length) s.w = share(s.w[0][0], s.w.at(-1)[1]); s.text = text; } x.text = text; delete x.cutText;
}

// ------------------------------------------------------------------ the page where all the lines are corrected
export function linesPage({ list, seek, set, drop, close }) {
  const box = document.createElement("div"); box.className = "lines"; const top = document.createElement("header"), h = document.createElement("b"), ok = document.createElement("button"), body = document.createElement("div");
  h.textContent = "صلّح الكلام"; ok.textContent = "تمّ"; ok.onclick = () => { document.activeElement?.blur(); box.remove(); close(); }; top.append(h, ok); body.className = "body";
  for (const x of list) {
    const row = document.createElement("div"), t = document.createElement("button"), i = document.createElement("input"), d = document.createElement("button"); row.className = "row"; t.className = "t"; t.textContent = `${Math.floor(x.at / 60)}:${String(Math.floor(x.at % 60)).padStart(2, "0")}`; t.dir = "ltr"; t.onclick = () => seek(x);
    i.type = "text"; i.dir = "auto"; i.value = x.text; i.maxLength = 120; i.onfocus = () => seek(x); i.onchange = () => { if (i.value.trim()) set(x, i.value); else i.value = x.text; }; i.onkeydown = e => { if (e.key === "Enter") row.nextElementSibling?.querySelector("input")?.focus() ?? i.blur(); };
    d.className = "x"; d.textContent = "✕"; d.setAttribute("aria-label", "فسّخ"); d.onclick = () => { drop(x); row.remove(); }; row.append(t, i, d); body.append(row);
  }
  box.append(top, body); document.body.append(box); return box;
}
