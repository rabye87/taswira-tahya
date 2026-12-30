// 🎭 10.2 a thing cut out of its photo moves by itself, the way a studio animates one: it breathes, sways from its foot, floats, jumps and lands, turns like a card in
// space, walks in and leaves, with its own shadow on the floor and a light that passes over it. Everything is computed from the moment alone, so the preview is the export.
// x.pup = { k: how it lives, in, out: how it comes and goes, a: how strong (0..1.6), sh: "floor" | "drop" | "", edge: 1 = the white line of a sticker, shine: 1, v: how fast, tint: the light of the place on it }
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), { sin, cos, PI, abs, exp } = Math, TAU = PI * 2;
const out3 = u => 1 - (1 - clamp(u)) ** 3, io = u => { u = clamp(u); return u < .5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2; }, back = u => { u = clamp(u) - 1; return 1 + 2.7 * u ** 3 + 1.7 * u * u; }, spring = (u, z = 5, w = 11) => u <= 0 ? 0 : 1 - exp(-z * u) * cos(w * u);

// what a moment does to it: X, Y (shares of its height), r (degrees), sx, sy, turn (radians, like a card), bend (its head from its foot), wave (wind), wide (its foot spreads), up (how far from the floor)
const Z = () => ({ X: 0, Y: 0, r: 0, sx: 1, sy: 1, turn: 0, bend: 0, wave: 0, wide: 0, o: 1, blur: 0 });
const swing = (t, s) => sin(t * TAU / s) * .75 + sin(t * TAU / (s * 1.73) + 1.3) * .25;      // two slow waves: it never repeats exactly
export const LIVES = {
  still: { n: "واقفة", f: () => {} },
  breathe: { n: "تتنفّس", f: (z, t, a) => { const b = sin(t * TAU / 3.4); z.sy += .018 * a * b; z.sx -= .010 * a * b; z.bend += .012 * a * swing(t, 5); } },
  sway: { n: "تتمايل", f: (z, t, a) => { z.bend += .085 * a * swing(t, 3.2); z.sy += .008 * a * cos(t * TAU / 1.6); } },
  float: { n: "تعوم في الهوا", up: 1, f: (z, t, a) => { z.Y -= .045 * a * (1 + sin(t * TAU / 3.8)) + .02; z.X += .02 * a * swing(t + 2, 5.2); z.r += 2.6 * a * swing(t, 4.6); } },
  jump: { n: "تنطّ", f: (z, t, a) => { const p = 1.05, u = (t % p) / p, h = u > .2 && u < .74 ? (u - .2) / .54 : -1; if (h >= 0) { const y = 4 * h * (1 - h); z.Y -= .2 * a * y; const v = abs(1 - 2 * h); z.sy += .09 * a * v; z.sx -= .06 * a * v; z.r += 3 * a * (Math.floor(t / p) % 2 ? 1 : -1) * y; } else { const q = u < .2 ? sin(u / .2 * PI) * .8 : exp(-(u - .74) * 17) * cos((u - .74) * 30); z.sy -= .13 * a * q; z.sx += .10 * a * q; } } },
  jelly: { n: "جيلي", f: (z, t, a) => { const p = 1.7, u = t % p, q = exp(-u * 3.2) * sin(u * 17); z.sy += .12 * a * q; z.sx -= .10 * a * q; z.bend += .05 * a * exp(-u * 2.6) * cos(u * 13); } },
  turn: { n: "تدور كيف ثلاثي الأبعاد", f: (z, t, a) => { z.turn = .62 * a * sin(t * TAU / 4.4); z.Y -= .012; } },
  spin: { n: "تدور كاملة", f: (z, t) => { const p = 3.2, u = t % p; z.turn = TAU * io(u / 1.5); z.Y -= .03 * sin(clamp(u / 1.5) * PI); } },
  wind: { n: "الريح تحرّكها", f: (z, t, a) => { z.wave = .030 * a * (.7 + .3 * sin(t * 1.1)); z.bend += .05 * a * (.55 + .45 * swing(t, 2.7)); } },
  walk: { n: "تمشي", f: (z, t, a) => { const s = t * TAU / .92; z.Y -= .028 * a * abs(sin(s)); z.r += 2.5 * a * sin(s); z.bend += .018 * a * sin(s + .8); z.sy += .012 * a * cos(2 * s); } },
  dance: { n: "تشطح", f: (z, t, a) => { const b = t * 2, u = b % 1, n = Math.floor(b) % 4, d = [1, -1, 1, -1][n], q = out3(u * 2.2); z.bend += .10 * a * d * (q * 2 - 1); z.X += .035 * a * d * (q * 2 - 1); z.sy -= .06 * a * exp(-u * 7); z.sx += .045 * a * exp(-u * 7); z.r += 2 * a * (n < 2 ? 1 : -1) * sin(u * PI); } },
  pulse: { n: "نبضة", f: (z, t, a) => { const u = t % 1, q = exp(-u * 7) + .5 * exp(-abs(u - .3) * 16); z.sx += .055 * a * q; z.sy += .055 * a * q; } },
  hang: { n: "معلّقة تتمرجح", top: 1, up: 1, f: (z, t, a) => { z.r += 9 * a * swing(t, 2.6); z.Y -= .03; } },
  shake: { n: "ترعش", f: (z, t, a) => { const k = Math.floor(t * 24); z.X += .008 * a * (sin(k * 12.9) * 43758.5 % 1); z.r += 1.6 * a * (sin(k * 78.2) * 24634.6 % 1); } },
  hero: { n: "بطل الإشهار", shine: 1, f: (z, t, a) => { const k = 1 + .02 * a * t; z.sx *= k; z.sy *= k; z.turn = .16 * a * sin(t * TAU / 7 - .6); z.Y -= .01 * a * sin(t * TAU / 5); } },
};
const COMES = {
  none: { n: "بلا", d: 0 },
  pop: { n: "تطلع", d: .62, f: (z, u) => { const s = Math.max(.001, spring(u * 1.15, 6.6, 8.6)); z.sx *= s; z.sy *= s; z.o *= clamp(u * 7); } },
  drop: { n: "تطيح من فوق", d: .85, f: (z, u) => { const f = u < .46 ? (u / .46) ** 2 : 1; z.Y -= 1.25 * (1 - f); if (u < .46) { z.sy *= 1.08; z.sx *= .95; } else { const q = exp(-(u - .46) * 11) * cos((u - .46) * 34); z.sy *= 1 - .2 * q; z.sx *= 1 + .15 * q; } } },
  left: { n: "من اليسار", d: .7, f: (z, u) => { const e = back(u); z.X -= 1.5 * (1 - e); z.bend += .16 * (1 - e) * (u < .6 ? 1 : 0) + .05 * exp(-u * 6) * sin(u * 22); z.blur = (1 - out3(u)) * .6; } },
  right: { n: "من اليمين", d: .7, f: (z, u) => { const e = back(u); z.X += 1.5 * (1 - e); z.bend -= .16 * (1 - e) * (u < .6 ? 1 : 0) + .05 * exp(-u * 6) * sin(u * 22); z.blur = (1 - out3(u)) * .6; } },
  rise: { n: "من لوطى", d: .75, f: (z, u) => { z.Y += 1.1 * (1 - back(u)); z.sy *= 1 + .06 * exp(-u * 5) * sin(u * 18); } },
  flip: { n: "تتقلب كي الكارت", d: .8, f: (z, u) => { z.turn += (1 - back(u)) * PI * .98; const s = .7 + .3 * out3(u); z.sx *= s; z.sy *= s; z.o *= clamp(u * 6); } },
  zoom: { n: "تجي من بعيد", d: .7, f: (z, u) => { const s = .35 + .65 * out3(u); z.sx *= s; z.sy *= s; z.o *= clamp(u * 2.4); z.blur = (1 - out3(u)) * .8; } },
  fade: { n: "تظهر بالشويّة", d: .6, f: (z, u) => { z.o *= io(u); z.Y += .05 * (1 - out3(u)); } },
};
export { COMES };
export const nameOf = p => [LIVES[p?.k]?.n, p?.in && p.in !== "none" && COMES[p.in]?.n].filter(Boolean).join("، ");

export function pose(p, u, d) {
  const z = Z(), a = p.a ?? 1, L = LIVES[p.k] || LIVES.breathe, i = COMES[p.in], o = COMES[p.out], di = i?.d || 0, soft = di ? clamp((u - di * .7) / .8) : 1; L.f(z, u * (p.v || 1), a * soft);
  if (di && u < di * 1.6) i.f(z, u / di); if (o?.d && d - u < o.d) o.f(z, clamp((d - u) / o.d)); return z;
}

// ------------------------------------------------------------------ the paint
const K = new Map(); const sheet = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
// what is made once from its picture: its dark shape for the shadow, its white line. The last few are kept
function made(id, img, w, edge, tint) { const W = Math.max(8, Math.round(w / 16) * 16), k = id + "|" + W + (edge ? "e" : "") + (tint || ""); let q = K.get(k); if (q) { K.delete(k); K.set(k, q); return q; } const H = Math.round(W * img.height / img.width), pad = edge ? Math.max(2, Math.round(W * .028)) : 0, b = sheet(W + 2 * pad, H + 2 * pad), g = b.getContext("2d");
  if (edge) { const s = sheet(W, H), h = s.getContext("2d"); h.drawImage(img, 0, 0, W, H); h.globalCompositeOperation = "source-in"; h.fillStyle = "#fff"; h.fillRect(0, 0, W, H); for (let i = 0; i < 28; i++) g.drawImage(s, pad + cos(i / 28 * TAU) * pad * .92, pad + sin(i / 28 * TAU) * pad * .92); } g.imageSmoothingQuality = "high"; if (tint) { const s = sheet(W, H), h = s.getContext("2d"); h.imageSmoothingQuality = "high"; h.drawImage(img, 0, 0, W, H); h.globalCompositeOperation = "multiply"; h.fillStyle = tint; h.fillRect(0, 0, W, H); h.globalCompositeOperation = "destination-in"; h.drawImage(img, 0, 0, W, H); g.drawImage(s, pad, pad); } else g.drawImage(img, pad, pad, W, H);
  const sw = Math.min(160, W), dark = sheet(sw, sw * b.height / b.width), e = dark.getContext("2d"); e.drawImage(b, 0, 0, dark.width, dark.height); e.globalCompositeOperation = "source-in"; e.fillStyle = "#000"; e.fillRect(0, 0, dark.width, dark.height);
  q = { b, dark, pad, W, H }; if (K.size > 7) K.delete(K.keys().next().value); K.set(k, q); return q; }
export const forget = id => { for (const k of K.keys()) if (k.startsWith(id + "|")) K.delete(k); };
let tmpA, tmpB; const temp = (c, w, h) => { w = Math.ceil(w); h = Math.ceil(h); if (c.width < w || c.height < h) { c.width = Math.max(c.width, w); c.height = Math.max(c.height, h); } else c.getContext("2d").clearRect(0, 0, c.width, c.height); return c.getContext("2d"); };

// img: its picture; cx, cy: its middle on the page; w, h: its size there; u: seconds since it came; d: how long it stays; id: a name that stays the same for the same picture
export function draw(g, img, p, u, d, cx, cy, w, h, id = "") {
  const z = pose(p, u, d), L = LIVES[p.k] || LIVES.breathe, q = made(id, img, w, p.edge, p.tint), k = w / q.W, bw = q.b.width * k, bh = q.b.height * k, foot = cy + h / 2, up = -z.Y + (L.up ? .05 : 0); if (z.o < .004) return; const card = cos(z.turn), slim = Math.max(.03, abs(card));
  // the shadow first: on the floor it is flat and leaves the foot when the thing goes up; behind it, it is a soft copy
  if (p.sh === "floor" || p.sh === "drop") { g.save(); g.globalAlpha *= z.o; if (p.sh === "drop") { g.globalAlpha *= .34; g.filter = `blur(${(w * .03).toFixed(1)}px)`; g.translate(cx + z.X * h + w * .03, cy + z.Y * h + h * .035); g.rotate(z.r * PI / 180); g.drawImage(q.dark, -bw / 2 * z.sx * slim, -bh / 2 * z.sy, bw * z.sx * slim, bh * z.sy); }
    else { const far = clamp(up * 2.2), fw = bw * z.sx * slim * (1 - .28 * far); g.globalAlpha *= .52 * (1 - .62 * far) * clamp(1 + z.Y * .6) * clamp(1 - z.Y * 4); g.filter = `blur(${(w * (.018 + .03 * far)).toFixed(1)}px)`; g.translate(cx + z.X * h, foot + h * .004); g.transform(1, 0, -.32, 1, 0, 0); g.drawImage(q.dark, -fw / 2, -h * .10, fw, h * .13); g.globalAlpha *= .8; g.filter = `blur(${(w * .012).toFixed(1)}px)`; g.beginPath(); g.ellipse(0, 0, fw * .36, h * .013, 0, 0, TAU); g.fillStyle = "#000"; g.fill(); } g.restore(); }
  tmpA ??= sheet(8, 8); tmpB ??= sheet(8, 8); let src = q.b, sw = q.b.width, sh = q.b.height, ox = 0;
  // rows: the head goes further than the foot, the wind runs through it. Whole rows of points, so nothing is seen between them
  if (abs(z.bend) > .0006 || z.wave > .0006) { const m = Math.ceil((abs(z.bend) * 1.15 + z.wave) * sh) + 3, c = temp(tmpA, sw + 2 * m, sh), n = Math.max(1, Math.round(sh / 180)); for (let y = 0; y < sh; y += n) { const v = 1 - y / sh, hh = Math.min(n, sh - y), dx = z.bend * sh * v ** 1.7 + z.wave * sh * v * sin(v * 7 - u * 6.2) * .6; c.drawImage(q.b, 0, y, sw, hh, m + dx, y, sw, hh); } src = tmpA; ox = m; sw += 2 * m; }
  // columns: a card that turns in space, one side nearer than the other, darker as it leaves the light
  const wide0 = sw; if (abs(sin(z.turn)) > .01) { const s = sin(z.turn), P1 = .34, half = sw / 2, W1 = Math.ceil(sw * slim / (1 - abs(s) * P1)) + 4, tall = Math.ceil(sh / (1 - abs(s) * P1)) + 2, c = temp(tmpB, W1, tall); for (let X = 0; X < W1; X++) { const X0 = (X - W1 / 2 + .5) / half, den = card - X0 * s * P1, f = den ? X0 / den : 9; if (f < -1 || f > 1) continue; const zz = 1 / (1 + f * s * P1), hh = sh * zz; c.drawImage(src, clamp((f + 1) * half, 0, sw - 1), 0, 1, sh, X, (tall - hh) / 2, 1, hh); } c.save(); c.globalCompositeOperation = "source-atop"; c.fillStyle = `rgba(0,0,0,${(.30 * abs(s)).toFixed(3)})`; c.fillRect(0, 0, W1, tall); c.restore(); src = tmpB; sw = W1; sh = tall; }
  else if (p.shine || L.shine) { const c = temp(tmpB, sw, sh); c.drawImage(src, 0, 0, sw, sh, 0, 0, sw, sh); src = tmpB; }
  if (p.shine || L.shine) { const c = src.getContext("2d"), v = (u % 3.4) / 1.1 - .25; if (v < 1.3) { const x = v * sw, a = c.createLinearGradient(x - sw * .2, 0, x + sw * .2, sh * .28); a.addColorStop(0, "rgba(255,255,255,0)"); a.addColorStop(.5, "rgba(255,255,255,.42)"); a.addColorStop(1, "rgba(255,255,255,0)"); c.save(); c.globalCompositeOperation = "source-atop"; c.fillStyle = a; c.fillRect(0, 0, sw, sh); c.restore(); } }
  g.save(); g.globalAlpha *= z.o; const py = L.top ? cy - h / 2 : foot; g.translate(cx + z.X * h, py + z.Y * h); g.rotate(z.r * PI / 180); g.scale(z.sx, z.sy); if (z.blur > .02) g.filter = `blur(${(w * .02 * z.blur).toFixed(1)}px)`; const dw = sw * k, dh = sh * k; g.imageSmoothingQuality = "high"; g.drawImage(src, 0, 0, sw, sh, -dw / 2, L.top ? -q.pad * k - (dh - bh) / 2 : -dh + q.pad * k + (dh - bh) / 2, dw, dh); g.restore();
}

// ------------------------------------------------------------------ how it is said
const W = [["jump", /تنط|تنطط|ينط|تقفز|يقفز|bounce|jump/], ["dance", /تشطح|يشطح|ترقص|يرقص|danc/], ["walk", /تمشي|يمشي|walk/], ["float", /تطوف|يطوف|تعوم|يعوم|تطير|يطير|في الهوا|تسبح|float|fly/], ["spin", /تدور كامل|دوره كامل|360|على روحها|على روحو|spin/], ["turn", /تدور|يدور|ثلاثي|3 ?d|turn|rotat/], ["jelly", /جيلي|تتهز كي الجيلي|jelly|wobble/], ["sway", /تتمايل|يتمايل|تميل|sway/], ["wind", /ريح|هوا يحرك|wind/], ["pulse", /نبض|تنبض|pulse|beat/], ["hang", /معلق|تتمرجح|مرجيح|swing|hang/], ["shake", /ترعش|يرعش|تتهز|يتهز|shak/], ["hero", /اشهار|بطل|محترف|احتراف|برو|product|hero|pro/], ["breathe", /تتنفس|يتنفس|breath/], ["still", /واقفه|ما تتحركش|ثابته|بلا حركه|still/]];
const WI = [["drop", /تطيح|من فوق|drop/], ["left", /من اليسار|من ليسار|from left/], ["right", /من اليمين|من ليمين|from right/], ["rise", /من لوطى|من اللوطى|من تحت|rise/], ["flip", /تتقلب|كارت|flip/], ["zoom", /من بعيد|zoom/], ["pop", /تطلع|تخرج|pop/], ["fade", /بالشويه|fade/]];
export const said = t => { const k = W.find(([, r]) => r.test(t))?.[0], i = WI.find(([, r]) => r.test(t))?.[0]; return k || i ? { ...(k && { k }), ...(i && { in: i }), ...(/ملصق|ستيكر|sticker/.test(t) && { edge: 1 }), ...(/لمع|ضو يتعدى|shine/.test(t) && { shine: 1 }) } : null; };
