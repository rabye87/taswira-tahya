// 📺 6.7 a second video at the same time: small over the first one (square, round corners, a circle, without its background), or half of the screen.
// Each has a player of its own, so that the same file can also be the video under it.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), els = new Map();
export const SHAPES = { rect: "مربّع", round: "مدوّر", circle: "دايرة" };
export const HALVES = { none: "صغير فوق", b: "نصّ لوطى", t: "نصّ لفوق", r: "نصّ يمين", l: "نصّ يسار" };
// where the small one can sit, in parts of the screen
export const CORNERS = { tr: [.76, .17], tl: [.24, .17], br: [.76, .8], bl: [.24, .8], mid: [.5, .5] };
export const time = (o, m, t) => clamp((o.in || 0) + (t - o.at) * (o.speed || 1), 0, Math.max(0, m.dur - .03));
export const longest = (o, m) => m?.kind === "video" ? Math.max(.2, (m.dur - (o.in || 0)) / (o.speed || 1)) : 600;

// the player of one of them, made the first time it is on the screen
export function player(o, m, seen) {
  let q = els.get(o.id); if (q?.m === m.id) return q; if (q) free(o.id);
  const el = document.createElement("video"); el.preload = "auto"; el.playsInline = true; el.src = m.url; for (const e of ["seeked", "loadeddata"]) el.addEventListener(e, () => seen()); q = { id: "pip-" + o.id, m: m.id, el }; els.set(o.id, q); return q;
}
export const players = () => [...els.values()];
function free(id) { const q = els.get(id); if (!q) return; els.delete(id); q.el.pause(); q.el.removeAttribute("src"); q.el.load(); }
export function keep(ids, gone) { for (const [id, q] of [...els]) if (!ids.has(id)) { free(id); gone(q.id); } }

// grown or sent to a corner by a word: it stays whole on the screen. r: width / height of the screen, q: height / width of its picture
export function inside(o, r, q) { const s = o.s || .4, h = (o.shape === "circle" ? 1 : q) * s * r; if (s < .95) o.x = clamp(o.x, s / 2 + .025, 1 - s / 2 - .025); if (h < .95) o.y = clamp(o.y, h / 2 + .015, 1 - h / 2 - .015); return o; }
const zone = (half, W, H) => ({ b: [0, H / 2, W, H / 2], t: [0, 0, W, H / 2], r: [W / 2, 0, W / 2, H], l: [0, 0, W / 2, H] })[half];
const other = { b: "t", t: "b", l: "r", r: "l" };
let tmp; export function squeeze(g, W, H, half) {            // what is under goes to the other half: its middle is what is kept
  tmp ??= document.createElement("canvas"); if (tmp.width !== W || tmp.height !== H) { tmp.width = W; tmp.height = H; } const c = tmp.getContext("2d"); c.globalCompositeOperation = "copy"; c.drawImage(g.canvas, 0, 0, W, H); c.globalCompositeOperation = "source-over";
  const [x, y, w, h] = zone(other[half], W, H), up = h < H ? H * .4 - h / 2 : (H - h) / 2; g.drawImage(tmp, (W - w) / 2, clamp(up, 0, H - h), w, h, x, y, w, h);
}
const cover = (g, f, fw, fh, x, y, w, h, z = 1) => { const s = Math.max(w / fw, h / fh) * z, a = w / s, b = h / s; g.drawImage(f, (fw - a) / 2, clamp((fh - b) * .4, 0, fh - b), a, b, x, y, w, h); };
// 7.1 what the painter drew over the video (js/overdraw.js): its film is twice as wide, the colours on the left, on the right how much of the video stays
// (white: all of it). No point is read: what is under is multiplied by the right half, then the left half is added
export function laid(g, W, H, o, f, fw, fh, a) {
  const half = fw / 2, w = W * (o.s || 1), h = w * fh / half, x = (o.x ?? .5) * W - w / 2, y = (o.y ?? .5) * H - h / 2; g.save(); g.globalAlpha = a;
  g.globalCompositeOperation = "multiply"; g.drawImage(f, half + .5, 0, half - 1, fh, x, y, w, h); g.globalCompositeOperation = "lighter"; g.drawImage(f, .5, 0, half - 1, fh, x, y, w, h); g.restore();
}
// f: its picture now, fw x fh its size; alone: the person cut out of it, when its background is taken away
export function draw(g, W, H, o, f, fw, fh, a, alone) {
  if (!f || !fw) return; g.save(); g.globalAlpha = a;
  if (o.full && !(o.half && o.half !== "none")) { cover(g, f, fw, fh, 0, 0, W, H, o.z || 1); g.restore(); return; }      // 9.5 the whole screen: what is said goes on under it
  if (o.half && o.half !== "none") { const [x, y, w, h] = zone(o.half, W, H); g.beginPath(); g.rect(x, y, w, h); g.clip(); cover(g, f, fw, fh, x, y, w, h); g.globalAlpha = 1; g.fillStyle = "rgba(255,255,255,.92)"; const e = Math.max(2, W * .004); o.half === "b" ? g.fillRect(x, y, w, e) : o.half === "t" ? g.fillRect(x, y + h - e, w, e) : o.half === "r" ? g.fillRect(x, y, e, h) : g.fillRect(x + w - e, y, e, h); g.restore(); return; }
  const w = W * (o.s || .4), h = o.shape === "circle" ? w : w * fh / fw, x = o.x * W - w / 2, y = o.y * H - h / 2; if (alone) { g.drawImage(alone, x, y, w, w * fh / fw); g.restore(); return; }
  const r = o.shape === "circle" ? w / 2 : o.shape === "round" ? w * .09 : 0; if (r) { g.beginPath(); g.roundRect(x, y, w, h, r); g.save(); g.shadowColor = "rgba(0,0,0,.45)"; g.shadowBlur = w * .06; g.fillStyle = "#000"; g.fill(); g.restore(); g.save(); g.clip(); cover(g, f, fw, fh, x, y, w, h); g.restore(); g.lineWidth = Math.max(2, w * .018); g.strokeStyle = "#fff"; g.stroke(); } else g.drawImage(f, x, y, w, h);
  g.restore();
}
