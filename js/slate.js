// 🎬 6.11 the written side of a video that is made from one sentence (js/maker.js): ten designs, one for each scene, all of the same family.
// They are drawn over a picture or over a moving page. o = { text (*the word that matters*), sub, kick, v, n, of, to, unit, color }. The same moment always gives the same drawing.
import { set as fit, setFace, font, box, on, out, back, io, clamp, TAU } from "./motion.js";
const DARK = "#10131a", lum = c => { const v = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return v[0] * .3 + v[1] * .59 + v[2] * .11; }, inkOn = c => lum(c) > 140 ? DARK : "#ffffff";
export const SLATES = ["cover", "hero", "low", "panel", "num", "tags", "frame", "say", "stat", "end"];

// how big the writing is, and how far from its place: «كبّر الكتابة», «طلّع الكتابة»
let Z = 1, DY = 0, SH = 0; const set = (g, t, size, w, most, weight) => fit(g, t, size * Z, w, Z > 1 ? most + 1 : most, weight);
// the light goes down where the writing sits, so that it is read over any picture
function dusk(g, W, H, all, low, top = 0) {
  if (DY) { g.save(); g.translate(0, -DY); const y = DY; DY = 0; dusk(g, W, H, Math.max(all, .3), low, top); DY = y; g.restore(); return; }
  if (all) { g.fillStyle = `rgba(8,10,16,${all})`; g.fillRect(0, 0, W, H); }
  if (low) { const v = g.createLinearGradient(0, H * .35, 0, H); v.addColorStop(0, "rgba(8,10,16,0)"); v.addColorStop(1, `rgba(8,10,16,${low})`); g.fillStyle = v; g.fillRect(0, H * .35, W, H * .65); }
  if (top) { const v = g.createLinearGradient(0, 0, 0, H * .5); v.addColorStop(0, `rgba(8,10,16,${top})`); v.addColorStop(1, "rgba(8,10,16,0)"); g.fillStyle = v; g.fillRect(0, 0, W, H * .5); }
}
// words that come one after the other. y: the top of the block; al: c, r or l (x is that edge); way: rise, pop, side or drop; pill: a box of colour behind the word that matters
function words(g, m, x, y, al, u, k, { col = "#fff", hot = "#ffb52e", way = "rise", pill = false, gap = .07, soft = .55 } = {}) {
  font(g, m.size, m.w); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = m.dir; const e = 1 - k;
  m.lines.forEach(({ l, w }, i) => {
    const cy = y + (i + .5) * m.lh, cx = al === "c" ? x : al === "r" ? x - w / 2 : x + w / 2; g.save(); if (way === "rise") { g.beginPath(); g.rect(cx - w / 2 - m.size, cy - m.lh * .66, w + m.size * 2, m.lh * 1.32); g.clip(); }
    if (pill) for (let a = 0; a < l.length; a++) if (l[a].hot) { let b = a; while (l[b + 1]?.hot) b++; const run = l.slice(a, b + 1), x0 = Math.min(...run.map(q => q.x - q.w / 2)) - m.size * .13, x1 = Math.max(...run.map(q => q.x + q.w / 2)) + m.size * .13, p = on(u, Math.min(...run.map(q => q.n)) * gap + .05, .45) * k; if (p > 0) { const L = (x1 - x0) * p; g.fillStyle = hot; box(g, cx + (m.dir === "rtl" ? x1 - L : x0), cy - m.lh * .47, L, m.lh * .94, m.size * .2); g.fill(); } a = b; }
    for (const q of l) {
      const p = on(u, q.n * gap, soft, way === "pop" || way === "drop" ? back : out); if (p <= 0) continue; g.save(); let X = cx + q.x, Y = cy, s = 1; if (way === "rise") Y += (1 - p) * m.lh * 1.3 - e * e * m.lh * 1.3; else { g.globalAlpha *= clamp((u - q.n * gap) / .2) * k; if (way === "pop") s = Math.max(.01, p); if (way === "side") X += (1 - p) * m.size * 1.6 * (m.dir === "rtl" ? 1 : -1); if (way === "drop") Y -= (1 - p) * m.size * 1.1; }
      g.translate(X, Y); g.scale(s, s); if (!pill && (SH || lum(col) > 140)) { g.shadowColor = SH ? lum(col) > 140 ? "rgba(0,0,0,.9)" : "rgba(255,255,255,.75)" : "rgba(0,0,0,.45)"; g.shadowBlur = m.size * (SH ? .28 : .2); g.shadowOffsetY = m.size * (SH ? .07 : .04); } g.fillStyle = q.hot ? pill ? inkOn(hot) : hot : col; g.fillText(q.t, 0, 0); g.restore();
    } g.restore();
  });
}
const high = m => m.lines.length * m.lh, wide = m => Math.max(...m.lines.map(l => l.w), 0);
// how far a video made of parts has gone: one small line for each part, at the top
function parts(g, W, S, o, u, d, k) { if (!(o.of > 1) || !o.bar) return; const n = o.of, x0 = S * .05, w = (W - x0 * 2) / n, z = S * .008; g.globalAlpha *= k > .99 ? 1 : 1; for (let i = 0; i < n; i++) { const j = n - 1 - i; g.fillStyle = "rgba(255,255,255,.32)"; box(g, x0 + j * w + z * .6, S * .055, w - z * 1.2, z, 9); g.fill(); const p = i + 1 < o.n ? 1 : i + 1 === o.n ? clamp(u / d) : 0; if (p > 0) { g.fillStyle = "#fff"; box(g, x0 + j * w + z * .6 + (w - z * 1.2) * (1 - p), S * .055, (w - z * 1.2) * p, z, 9); g.fill(); } } }
const BIG = (W, H) => H >= W && H < W * 1.2 ? .165 : .2;      // 9.2.2 the title of a square film leaves room for the line over it
const small = (g, W, S, t, size = .046) => set(g, t, S * size, W * .78, 2, 600);

const DO = {
  cover(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, .46 * on(u, 0, .4), .45); const r = on(u, .05, 1.1); if (r < 1) { g.save(); g.globalAlpha *= 1 - r; g.strokeStyle = c; g.lineWidth = S * .05 * (1 - r) + 1; g.beginPath(); g.arc(W / 2, H * .47, S * .8 * r, 0, TAU); g.stroke(); g.restore(); }
    const m = set(g, o.text || " ", S * BIG(W, H), W * .86, 3), hh = high(m), y = H * .47 - hh / 2; const all = m.lines.every(l => l.l.every(q => q.hot)); words(g, m, W / 2, y, "c", u - .15, k, { hot: all ? "#ffffff" : c, way: "rise", gap: .1 }); if (all && !o.sub) { const z = Math.min(wide(m), S * .5) * on(u, .5, .6) * k; g.fillStyle = c; box(g, W / 2 - z / 2, y + hh + S * .02, z, S * .018, 9); g.fill(); }
    if (o.kick) { const q = small(g, W, S, o.kick, .05), p = on(u, .1, .5) * k, yy = y - q.lh * .9, w = wide(q), L = S * .11 * p; words(g, q, W / 2, yy - q.lh / 2, "c", u - .1, k, { col: "#fff", hot: c, way: "side" }); g.fillStyle = c; box(g, W / 2 - w / 2 - S * .035 - L, yy - S * .004, L, S * .008, 9); g.fill(); box(g, W / 2 + w / 2 + S * .035, yy - S * .004, L, S * .008, 9); g.fill(); }
    if (o.sub) { const q = small(g, W, S, o.sub, .056); words(g, q, W / 2, y + hh + S * .03, "c", u - .6, k, { way: "side", hot: c }); }
  },
  hero(g, W, H, o, u, k, S, c) { dusk(g, W, H, .36 * on(u, 0, .4), .35); const m = set(g, o.text, S * .145, W * .84, 4), hh = high(m), y = H * .48 - hh / 2; words(g, m, W / 2, y, "c", u - .1, k, { hot: c, way: "pop", pill: true, gap: .09 }); if (o.sub) { const q = small(g, W, S, o.sub, .052); words(g, q, W / 2, y + hh + S * .035, "c", u - .5, k, { way: "side", hot: c }); } },
  low(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, 0, .86); const m = set(g, o.text, S * .125, W * .76, 4), q = o.sub && small(g, W, S, o.sub, .05), rtl = m.dir === "rtl", M = W * .08, hh = high(m) + (q ? high(q) + S * .02 : 0), y = Math.min(H * .82, H - S * .2) - hh, p = on(u, 0, .5) * k; g.fillStyle = c; box(g, rtl ? W - M - S * .014 : M, y + hh * (1 - p) / 2, S * .014, hh * p, 9); g.fill();
    const x = rtl ? W - M - S * .05 : M + S * .05, al = rtl ? "r" : "l"; words(g, m, x, y, al, u - .1, k, { hot: c, way: "side" }); if (q) words(g, q, x, y + high(m) + S * .02, al, u - .5, k, { hot: c, way: "side", col: "#e9ecf2" }); if (o.kick) { const z = small(g, W, S, o.kick, .042), w = wide(z) + S * .06, a = on(u, .05, .4) * k; g.save(); g.globalAlpha *= a; g.fillStyle = c; const X = rtl ? x - w : x; box(g, X, y - S * .1, w, S * .07, S * .02); g.fill(); words(g, z, X + w / 2, y - S * .065 - z.lh / 2, "c", 9, 1, { col: inkOn(c), way: "side" }); g.restore(); }
  },
  panel(g, W, H, o, u, k, S, c) {
    const bg = o.n % 2 ? c : DARK, ink = inkOn(bg), hot = o.n % 2 ? ink : c, m = set(g, o.text, S * .115, W * .82, 4), q = o.sub && small(g, W, S, o.sub, .048), hh = high(m) + (q ? high(q) + S * .02 : 0) + S * .24, p = on(u, 0, .55) * io(k), y = H - hh * p, t = S * .07, side = o.n % 2 ? 1 : -1; g.save(); g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = S * .06; g.fillStyle = bg; g.beginPath(); g.moveTo(0, y + (side > 0 ? t : 0)); g.lineTo(W, y + (side > 0 ? 0 : t)); g.lineTo(W, H + 9); g.lineTo(0, H + 9); g.closePath(); g.fill(); g.restore();
    g.fillStyle = o.n % 2 ? DARK : c; g.beginPath(); const z = S * .012; g.moveTo(0, y + (side > 0 ? t : 0)); g.lineTo(W, y + (side > 0 ? 0 : t)); g.lineTo(W, y + (side > 0 ? 0 : t) + z); g.lineTo(0, y + (side > 0 ? t : 0) + z); g.closePath(); g.fill();
    words(g, m, W / 2, y + S * .12, "c", u - .25, k, { col: ink, hot, way: "rise" }); if (q) words(g, q, W / 2, y + S * .14 + high(m), "c", u - .55, k, { col: ink, hot, way: "side" });
  },
  num(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, .4 * on(u, 0, .4), .5); const p = on(u, 0, .6, back), big = S * .46, m = set(g, o.text, S * .125, W * .82, 4), hh = high(m), y = H * .55 - hh / 2 + S * .06; g.save(); g.translate(W / 2, y - S * .2); g.scale(p, p); g.rotate((1 - p) * -.3); g.globalAlpha *= k; font(g, big, 900); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = "ltr"; g.lineWidth = S * .012; g.strokeStyle = c; g.strokeText(String(o.n || 1), S * .014, S * .014); g.fillStyle = "#fff"; g.fillText(String(o.n || 1), 0, 0); g.restore();
    words(g, m, W / 2, y, "c", u - .2, k, { hot: c, way: "rise" }); if (o.sub) { const q = small(g, W, S, o.sub, .05); words(g, q, W / 2, y + hh + S * .025, "c", u - .55, k, { way: "side", hot: c, col: "#e9ecf2" }); }
  },
  tags(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, .1, .45); const m = set(g, o.text, S * .115, W * .78, 4), lh = m.lh * 1.16, y = H * .68 - m.lines.length * lh / 2; g.save(); g.translate(W / 2, y + m.lines.length * lh / 2); g.rotate(-.035);
    m.lines.forEach((l, i) => { const a = on(u, .08 + i * .14, .5, back) * k; if (a <= 0) return; const hotLine = l.l.some(q => q.hot) || (!m.lines.some(z => z.l.some(q => q.hot)) && i % 2 === 1), bg = hotLine ? c : "#ffffff", cy = (i + .5 - m.lines.length / 2) * lh, w = l.w + m.size * .6; g.save(); g.translate(0, cy); g.scale(a, a); g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = S * .04; g.shadowOffsetY = S * .01; g.fillStyle = bg; box(g, -w / 2, -lh * .47, w, lh * .94, S * .022); g.fill(); g.shadowColor = "transparent"; font(g, m.size, m.w); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = m.dir; g.fillStyle = inkOn(bg); for (const q of l.l) g.fillText(q.t, q.x, 0); g.restore(); });
    g.restore(); if (o.sub) { const q = small(g, W, S, o.sub, .05); words(g, q, W / 2, y + m.lines.length * lh + S * .035, "c", u - .5, k, { way: "side", hot: c }); }
  },
  frame(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, .42 * on(u, 0, .4), 0); const M = S * .07, w = W - M * 2, hh = H - M * 2, L = (w + hh) * 2, p = on(u, 0, 1.1, io) * io(k); g.save(); g.strokeStyle = c; g.lineWidth = S * .009; g.setLineDash([L, L]); g.lineDashOffset = L * (1 - p); g.beginPath(); g.rect(M, M, w, hh); g.stroke(); g.restore();
    const m = set(g, o.text, S * .13, W * .74, 5), y = H * .5 - high(m) / 2; words(g, m, W / 2, y, "c", u - .3, k, { hot: c, way: "rise", gap: .09 }); const z = S * .16 * on(u, .7, .5) * k; g.fillStyle = c; box(g, W / 2 - z / 2, y + high(m) + S * .03, z, S * .009, 9); g.fill(); if (o.sub) { const q = small(g, W, S, o.sub, .05); words(g, q, W / 2, y + high(m) + S * .065, "c", u - .7, k, { way: "side", hot: c }); }
  },
  say(g, W, H, o, u, k, S, c) {
    dusk(g, W, H, .5 * on(u, 0, .4), 0); const m = set(g, o.text, S * .125, W * .8, 5), hh = high(m), y = H * .49 - hh / 2, p = on(u, 0, .5, back) * k; g.save(); g.translate(W / 2, y - S * .1); g.scale(p, p); g.fillStyle = c; for (const x of [-.06, .06]) { g.beginPath(); g.arc(x * S, S * .02, S * .04, 0, TAU); g.fill(); g.beginPath(); g.moveTo(x * S - S * .04, S * .02); g.quadraticCurveTo(x * S - S * .04, -S * .05, x * S + S * .025, -S * .06); g.lineTo(x * S + S * .025, -S * .03); g.quadraticCurveTo(x * S - S * .005, -S * .02, x * S, S * .02); g.closePath(); g.fill(); } g.restore();
    words(g, m, W / 2, y, "c", u - .2, k, { hot: c, way: "drop", gap: .08 }); if (o.sub) { const q = small(g, W, S, o.sub, .05); words(g, q, W / 2, y + hh + S * .04, "c", u - .7, k, { way: "side", col: c, hot: c }); }
  },
  stat(g, W, H, o, u, k, S, c, d) {
    dusk(g, W, H, .45 * on(u, 0, .4), .3); const z = +o.to || 0, p = on(u, .1, Math.min(d * .5, 1.6), t => 1 - (1 - t) ** 3), v = z * p, dec = (String(o.to).split(".")[1] || "").length, txt = (o.from ? "" : "") + v.toFixed(dec).replace(/\B(?=(\d{3})+(?!\d))/g, dec ? "" : " ") + (o.unit || ""), r = S * .27, y = H * .4; g.save(); g.globalAlpha *= k; g.lineCap = "round"; g.lineWidth = S * .024; g.strokeStyle = "rgba(255,255,255,.2)"; g.beginPath(); g.arc(W / 2, y, r, 0, TAU); g.stroke(); g.strokeStyle = c; g.beginPath(); g.arc(W / 2, y, r, -TAU / 4, -TAU / 4 + TAU * (o.unit === "%" ? clamp(v / 100) : p)); g.stroke();
    let f = S * .19; font(g, f, 900); while (g.measureText(txt).width > r * 1.6 && f > 20) font(g, f *= .92, 900); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = "ltr"; g.fillStyle = "#fff"; g.fillText(txt, W / 2, y + f * .04); g.restore(); const m = set(g, o.text, S * .105, W * .8, 3); words(g, m, W / 2, y + r + S * .07, "c", u - .3, k, { hot: c, way: "rise" });
  },
  end(g, W, H, o, u, k, S, c) {
    const a = on(u, 0, .6, io), R = Math.hypot(W, H) / 2 * a, ink = inkOn(c); g.save(); g.beginPath(); g.arc(W / 2, H / 2, R, 0, TAU); g.fillStyle = c; g.globalAlpha *= .94; g.fill(); g.restore(); g.save(); g.globalAlpha *= .12; g.strokeStyle = ink; g.lineWidth = S * .05; for (let i = 0; i < 3; i++) { const z = (u * .22 + i / 3) % 1; g.globalAlpha = .14 * (1 - z) * a; g.beginPath(); g.arc(W / 2, H * .44, S * (.2 + z * .75), 0, TAU); g.stroke(); } g.restore();
    const m = set(g, o.text || "شكراً", S * .15, W * .82, 4), y = H * .43 - high(m) / 2; words(g, m, W / 2, y, "c", u - .35, 1, { col: ink, hot: ink, way: "rise", gap: .08 }); const q = set(g, o.sub || "تابعني", S * .066, W * .6, 1), tap = 1.5, p = o.sub === "-" ? 0 : on(u, .8, .55, back), pr = 1 - .1 * Math.sin(clamp((u - tap) / .3) * Math.PI), w = wide(q) + S * .16, yb = y + high(m) + S * .15; if (p > 0) { g.save(); g.translate(W / 2, yb); g.scale(p * pr, p * pr); g.shadowColor = "rgba(0,0,0,.3)"; g.shadowBlur = S * .05; g.shadowOffsetY = S * .012; g.fillStyle = ink; box(g, -w / 2, -S * .072, w, S * .144, S * .072); g.fill(); g.restore(); g.save(); g.globalAlpha *= clamp((u - .85) / .2); words(g, q, W / 2, yb - q.lh / 2, "c", 9, 1, { col: inkOn(ink === DARK ? DARK : "#ffffff"), way: "side" }); g.restore(); }
    for (let i = 0; i < 14; i++) { const z = p ? on(u, tap + .1, .7) : 0, t = i / 14 * TAU; if (z <= 0 || z >= 1) continue; g.globalAlpha = 1 - z; g.fillStyle = ink; g.beginPath(); g.arc(W / 2 + Math.cos(t) * (w * .5 + z * S * .14), yb + Math.sin(t) * (S * .08 + z * S * .14), S * .012 * (1 - z * .5), 0, TAU); g.fill(); }
  },
};
// 9.2.2 where the writing of a design begins (0 = the top of the picture, 1 = the bottom): a sign that stands over it takes only the room that is left
let pen = null;
export function roof(o, W, H) {
  const S = Math.min(W, H), v = SLATES[o.v ?? 1] || "hero", g = pen ??= document.createElement("canvas").getContext("2d"); Z = o.z || 1; setFace(o.font); try {
    const t = o.text || " ", q = o.sub ? high(small(g, W, S, o.sub, .05)) + S * .02 : 0, of = (size, w, most) => high(set(g, t, S * size, W * w, most)); let y;
    if (v === "cover") { y = H * .47 - of(BIG(W, H), .86, 3) / 2; if (o.kick) y -= small(g, W, S, o.kick, .05).lh * 1.4; } else if (v === "frame") y = H * .5 - of(.13, .74, 5) / 2; else if (v === "say") y = H * .49 - of(.125, .8, 5) / 2 - S * .17; else if (v === "tags") y = H * .68 - of(.115, .78, 4) * .58 - S * .03; else if (v === "low") y = Math.min(H * .82, H - S * .2) - of(.125, .76, 4) - q - (o.kick ? S * .1 : 0); else if (v === "panel") y = H - of(.115, .82, 4) - q - S * .24; else y = H * .48 - of(.145, .84, 4) / 2; return y / H;
  } finally { Z = 1; setFace(null); }
}
export function slate(g, W, H, o, u, k, S, c, d) {
  let v = SLATES[o.v ?? 1] || "hero"; if (o.dy && /panel|tags/.test(v)) v = "low"; if (o.dy && v === "frame") v = "hero"; Z = o.z || 1; SH = o.sh; DY = o.dy && v !== "end" ? v === "low" ? o.dy < 0 ? -H * .5 : 0 : o.dy * H * (/num|stat/.test(v) && o.dy < 0 ? .1 : .22) : 0; if (DY && v === "num") Z = Math.min(Z, 1.15); setFace(o.font); g.save(); g.translate(0, DY); try { DO[v](g, W, H, o, u, k, S, c, d); } finally { g.restore(); Z = 1; DY = 0; setFace(null); } g.save(); parts(g, W, S, o, u, d, k); g.restore(); }
