// 🧲 9.0 the band of the montage under the fingers: two fingers stretch it (the whole video at a glance, or every picture of it), what is moved sticks to what is
// near, one picture more or less, and two fingers on the picture itself: bigger, smaller, turned.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const MIN = 4, MAX = 420, USUAL = 56;
// how many seconds between two numbers of the ruler, and between two marks
export function steps(px) { const l = [1 / 30, .1, .2, .5, 1, 2, 5, 10, 20, 30, 60, 120, 300], big = l.find(s => s * px >= (s < 1 ? 58 : 50)) || 600, i = l.indexOf(big); return [big, big === 2 ? 1 : big <= 1 ? big / 2 : l[Math.max(0, i - 1)]]; }
// v sticks to the nearest of l when it is a finger's width from it -> [where it goes, what held it or null]
export function snap(v, l, px, reach = 8) { let best = null, w = reach / px; for (const q of l) { const d = Math.abs(q - v); if (d < w) { w = d; best = q; } } return best == null ? [v, null] : [best, best]; }
// the beats of the music that is under everything
export function beats(P) { const a = P.audio.find(x => x.music && x.bpm); if (!a) return []; const b = 60 / a.bpm, z = a.at + (a.first ? (a.first - a.in) % b : 0), n = Math.min(900, Math.floor((a.at + a.out - a.in - z) / b)); return Array.from({ length: Math.max(0, n + 1) }, (_, i) => z + i * b); }

const span = t => Math.max(24, Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY)), turn = t => Math.atan2(t[1].clientY - t[0].clientY, t[1].clientX - t[0].clientX) * 180 / Math.PI, mid = t => [(t[0].clientX + t[1].clientX) / 2, (t[0].clientY + t[1].clientY) / 2];
// two fingers on box: start() says whether it is wanted, move({ k: times wider, r: degrees, x, y: how far their middle went }), end()
export function two(box, { start, move, end }) {
  let on = null, frame = 0, last = null; const stop = () => { if (!on) return; on = null; cancelAnimationFrame(frame); if (last) { move(last); last = null; } end?.(); };
  box.addEventListener("touchstart", e => { if (e.touches.length !== 2 || on) return; const t = [...e.touches]; if (start(e) === false) return; e.preventDefault(); on = { d: span(t), r: turn(t), m: mid(t), was: 0 }; }, { passive: false, capture: true });
  box.addEventListener("touchmove", e => { if (!on || e.touches.length < 2) return; e.preventDefault(); const t = [...e.touches], m = mid(t); let r = turn(t) - on.r; r = ((r + 180) % 360 + 360) % 360 - 180; last = { k: span(t) / on.d, r, x: m[0] - on.m[0], y: m[1] - on.m[1] }; cancelAnimationFrame(frame); frame = requestAnimationFrame(() => { if (on && last) { move(last); last = null; } }); }, { passive: false, capture: true });
  for (const n of ["touchend", "touchcancel"]) box.addEventListener(n, e => { if (e.touches.length < 2) stop(); }, { capture: true });
}
export const fitted = (all, w) => clamp((w - 24) / Math.max(.5, all), MIN, 160);
// the button: as usual, then close to see every picture, then the whole of it
export function next(px, all, w) { const whole = fitted(all, w); if (Math.abs(px - whole) < 1) return USUAL; if (px >= 170) return whole; return px < 40 && Math.abs(px - USUAL) > 2 ? USUAL : 190; }
