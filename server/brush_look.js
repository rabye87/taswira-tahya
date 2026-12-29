// 🎞️ 9.5 From a drawing to a film: a camera that moves among things that stand near and far, light that falls on each of them, air, cuts between the shots, and a look.
// film({look:"..."}) turns it on; a film without a look is painted as before (brush.js). What is said here is painted by brush_look.py.
"use strict";
// ---------------------------------------------------------------- the light of a moment: sky from top to bottom, the air far away, the lamp and the shadow, where the sun stands
const MOOD = {
  sunset: { sky: ["#1d1a4d", "#6d2d6e", "#d5505a", "#ff9350", "#ffd08a"], air: "#f59a6a", key: "#ffc27a", dark: "#2a1238", sun: [.66, .42], back: .62, air_: "dust", cloud: ["#ffb08a", "#6b3a7c", .46] },
  dawn: { sky: ["#25346b", "#6c6ba3", "#e0979c", "#ffc99a", "#ffeccb"], air: "#f3c3a8", key: "#ffe0b0", dark: "#2f2f5c", sun: [.3, .46], back: .42, air_: "dust", cloud: ["#ffe2c4", "#8f7fb0", .42] },
  day: { sky: ["#1c5fae", "#4b93d6", "#8cc3ea", "#cfe8f5", "#f7efdc"], air: "#c4dff0", key: "#fff3d2", dark: "#24406b", sun: [.78, .17], back: .12, air_: "", cloud: ["#ffffff", "#8fb2d6", .40] },
  golden: { sky: ["#5c7fa3", "#a9b7ab", "#efc98a", "#ffd890", "#fff0c4"], air: "#f4d199", key: "#ffe3a0", dark: "#4a2f1e", sun: [.24, .33], back: .4, air_: "dust", cloud: ["#fff1cf", "#c79f79", .36] },
  night: { sky: ["#040818", "#0a1638", "#14285c", "#24427c", "#3c5f94"], air: "#2b4a80", key: "#bcd4ff", dark: "#040a1e", sun: [.70, .22], back: .55, air_: "stars", cloud: ["#5f7db4", "#101d44", .34] },
  storm: { sky: ["#161c28", "#2b3546", "#4b5868", "#76828c", "#a3aaa8"], air: "#6d7a86", key: "#d6e0e6", dark: "#0e131d", sun: [.4, .3], back: .4, air_: "rain", cloud: ["#aab4bd", "#28313f", .8] },
  sea: { sky: ["#7fe0dc", "#2fb0bd", "#127f9b", "#0a5277", "#062c4c"], air: "#1b8fa8", key: "#c8fff2", dark: "#04243f", sun: [.45, .02], back: .3, air_: "bubbles", cloud: null },
  space: { sky: ["#02030b", "#070920", "#120f36", "#241a52", "#3a2466"], air: "#2a1f58", key: "#dfe6ff", dark: "#02030c", sun: [.8, .2], back: .5, air_: "stars", cloud: ["#7a3f8f", "#0e0a2c", .42] },
  studio: { sky: ["#e9b98a", "#eec59a", "#f2d2ac", "#eec396", "#d49a6a"], air: "#f0cfa8", key: "#fff2dc", dark: "#4a2412", sun: [.2, .12], back: .15, air_: "motes", cloud: null },
  room: { sky: ["#150d0b", "#2b1812", "#4a2818", "#5f3620", "#2a1610"], air: "#5a3320", key: "#ffc98a", dark: "#0e0605", sun: [.16, .16], back: .38, air_: "motes", cloud: null }
};
// ---------------------------------------------------------------- the looks. step: pictures a second (paper and ink are moved by hand); pals: colours, dark to light, or as brush_look.py takes them
const LOOK = {
  cinema: { step: 0, blur: 1, haze: .85, shade: .55, rim: .9, cast: .42, clouds: 1, post: { grain: 6, vig: .34, bloom: .7 }, pals: [["#10203a", "#ffd9a0"], ["#0b2b2f", "#ffc58f"], ["#1d1433", "#ffb9a0"]] },
  layers: { step: 0, blur: .8, flat: .30, haze: 0, shade: .25, rim: .55, cast: 0, clouds: .7, post: { grain: 9, vig: .22, bloom: .5 }, pals: [["#1b0f2e", "#4a1f55", "#93305f", "#e2604f", "#ffa257", "#ffe0a0"], ["#071a2c", "#0f3a52", "#1f6576", "#4f9a95", "#a5cfae", "#f3efc9"], ["#20120f", "#542418", "#97431f", "#d77a2c", "#f3b45a", "#ffeab8"], ["#0c0f2b", "#23265f", "#4a4a9b", "#8478c4", "#c9aedd", "#ffe3e3"], ["#0d1f17", "#1d4532", "#3f7450", "#7fa66d", "#c4cf93", "#fbf3cf"]] },
  gouache: { step: 12, blur: 0, haze: .75, shade: .6, rim: .5, cast: .4, clouds: 1, post: { grain: 7, vig: .12, k: .42, gfps: 6 }, pals: [["#22273f", "#3c5a72", "#7d9a86", "#d9a55c", "#f0cf92", "#fbf0d6"], ["#2b1b2e", "#6b3350", "#b9574f", "#e3935a", "#f1c88a", "#fbeed3"], ["#15302f", "#2f6358", "#7a9f63", "#d3bf62", "#efdf9c", "#fdf7de"]] },
  papercut: { step: 12, blur: 0, flat: .75, haze: .28, shade: .12, rim: 0, cast: 0, clouds: 0, drop: [15, 13, "#1a0d18", .46], post: { grain: 5, vig: .14, k: .25, gfps: 6 }, pals: [["#2b1a3d", "#7a2f55", "#d5553f", "#f2953f", "#f8c866", "#fdf0cd"], ["#0f2a43", "#1d5a72", "#3f9a8f", "#8fcaa0", "#f4d98a", "#fdf5dc"], ["#3a1420", "#8c2a32", "#d9603b", "#efa14a", "#a9c3a0", "#f8ecd2"]] },
  riso: { step: 12, blur: 0, haze: .55, shade: .75, rim: .3, cast: .5, clouds: 1, post: { grain: 6, vig: 0, gfps: 6 }, pals: [["#f4ecd8", "#1f3a8a", "#ff5a4e"], ["#f3efe2", "#0f5c4c", "#ff8a1f"], ["#f5eee6", "#3b2a78", "#ff4f8b"], ["#f2ead3", "#1c2024", "#e9a800"]] },
  ink: { step: 10, blur: 0, haze: 1.05, shade: .5, rim: .2, cast: .3, clouds: .8, post: { grain: 6, vig: .16, gfps: 5 }, pals: [["#efe4cb", "#17161c", "#c8321f"], ["#e9e4d6", "#16233f", "#d2562a"], ["#f1e7cf", "#23150f", "#1f6f78"]] },
  neon: { step: 0, blur: 0, haze: .2, shade: .3, rim: 1, cast: 0, clouds: .5, post: { grain: 7, vig: .4 }, pals: [["#ff4fa3", "#35e0ff", "#9a5bff", "#0b0726"], ["#ffb23f", "#ff3f6e", "#5a4bff", "#120518"], ["#7dff9a", "#22d3ee", "#facc15", "#03131a"]] },
  poster: { step: 0, blur: 0, haze: .8, shade: .7, rim: .7, cast: .5, clouds: 1, post: { grain: 5, vig: 0, line: .5 }, pals: [["#132a3e", "#1f5f73", "#c9533a", "#ec9a4a", "#f5cf86", "#f8ecd0"], ["#2a1733", "#6d2c56", "#d14f4a", "#f08f52", "#f9ca80", "#fbf0d8"], ["#10312b", "#2b6e55", "#8aa95a", "#e3b34c", "#f3db98", "#faf3da"], ["#0e1530", "#27407f", "#4f86c0", "#e2784b", "#f6c98f", "#f9efd9"]] },
  watercolor: { step: 8, blur: 0, haze: .8, shade: .55, rim: .3, cast: .35, clouds: 1, post: { grain: 4, vig: 0, k: .22, gfps: 4 }, pals: [["#2c3e63", "#4f82a3", "#9cbfae", "#f0c58d", "#faf5ea"], ["#4a2b4f", "#a4567a", "#e59a83", "#f6d3a0", "#fbf6ec"], ["#2d4a3b", "#6d9a6c", "#bccf8d", "#f2dc9d", "#fbf8ec"]] },
  chalk: { step: 10, blur: 0, haze: .3, shade: .35, rim: .8, cast: 0, clouds: .5, post: { grain: 5, vig: .3, gfps: 5 }, pals: [["#1f3b34", "#f1efe2", "#ffc26b"], ["#20242c", "#eef1f4", "#ff9d7a"], ["#123a7a", "#eaf3ff", "#ffe08a"]] },
  clay: { step: 12, blur: .5, haze: .25, shade: .12, rim: 0, cast: 0, clouds: 0, clay: [1, 9], drop: [20, 18, "#3a1c2a", .34], post: { grain: 5, vig: .12, k: .16 }, pals: [["#3b2350", "#a4507c", "#f08a7a", "#ffc48c", "#fff0dc"], ["#1f3550", "#3f8b99", "#8fd0b5", "#f7dfa0", "#fffaf0"], ["#4a2432", "#c0504d", "#f29f58", "#f8d98f", "#fff6e3"]] }
};
// how far a thing stands: 0 the sky, 1 the subject, over 1.2 it is before the camera
const DEEP = { stars: .02, sun: .05, moon: .05, inksun: .05, rays: .06, cloud: .16, globe: .3, mountains: .26, hills: .34, skyline: .36, contrail: .7, houses: .55, mosque: .5, street: .8, lighthouse: .6, bubbles: 1.1, palmleaf: 1.7, grass: 1.5, crowd: 1.35, window: 1.6, runway: .8, beam: .62, glow: .9 };
const WIDE = new Set(["dune", "sea", "hills", "street", "mountains", "skyline", "crowd", "runway", "grass", "stars", "bubbles", "window", "table"]);
const STANDS = { animal: .93, person: .965, car: .9, horse: .9, rider: .9, palm: .965, tree: .965, lighthouse: .97, motorbike: .93, house: .97, ball: .97, coffee: .93, cup: .93, boat: .80, rock: .93, rocket: .97, football: .97, windmill: .97 };        // where its feet are, on its own canvas
const SHINES = new Set(["dust", "sun", "moon", "stars", "glow", "fire", "beam", "rays", "steam", "inksun", "splash", "contrail", "bubbles", "bars", "soundring", "counter", "slash"]), SIGNS = new Set(["label", "badge", "steps", "notice", "bubble", "chart", "trend", "card", "strip", "stamp", "counter", "arrow", "ring", "underline", "burst"]);
const deep = l => { if (Number.isFinite(+l.z) && l.z !== null && l.z !== "") return clamp(+l.z, 0, 2.4); const n = l.n; if (DEEP[n] !== undefined && !(PARTS[n] || {}).own) return DEEP[n]; const y = +l.y || .5, w = +l.w || .5; if (GROUND.has(n) || n === "table") return y < .66 ? .45 : y < .8 ? .85 : y < .9 ? 1.12 : 1.4; return w > 1.5 ? 1.25 : 1; };
const pal = () => F.pal?.cols && Array.isArray(F.pal.cols) && F.pal.cols.length > 1 ? F.pal.cols.map(full) : (LOOK[F.look].pals[Math.abs((+F.pal?.pal || 0) | 0) % LOOK[F.look].pals.length]);
const tone = k => { const p = pal(), u = clamp(k) * (p.length - 1), i = Math.min(p.length - 2, Math.floor(u)); return mixc(p[i], p[i + 1], u - i); };
// ---------------------------------------------------------------- the camera
const CAMS = { hold: [1.03, 1.055, 0, .02, 0, 0], push: [1, 1.2, 0, 0, .0, -.012], pull: [1.24, 1, 0, 0, -.01, 0], left: [1.05, 1.07, .10, -.10, 0, 0], right: [1.05, 1.07, -.10, .10, 0, 0], rise: [1.06, 1.03, 0, 0, .13, -.02], drop: [1.04, 1.07, 0, 0, -.13, .01], follow: [1.04, 1.1, -.17, .17, 0, 0], orbit: [1.1, 1.16, -.13, .13, .012, -.012], shake: [1.08, 1.12, 0, .02, 0, 0] };
function view(s, u) {
  const q = u / s.d, e = .5 - Math.cos(clamp(q) * Math.PI) / 2, k = mix(q, e, .7), c = CAMS[s.cam] || CAMS.hold, by = s.by == null ? 1 : clamp(+s.by || 0, 0, 2), h = s.cam === "shake" ? 5 : 1;
  return { s: 1 + (mix(c[0], c[1], k) - 1) * by, x: mix(c[2], c[3], k) * by + (Math.sin(u * 1.7) * .0016 + Math.sin(u * 3.1 + 1) * .001) * h, y: mix(c[4], c[5], k) * by + (Math.sin(u * 1.3 + 2) * .0016 + Math.sin(u * 2.9) * .001) * h };
}
const dim = m => m === MOOD.night || m === MOOD.space || m === MOOD.storm || m === MOOD.room ? .62 : 1;        // the same colours, for a dark hour
// ---------------------------------------------------------------- the place behind everything
function heaven(g, s, m, L, u, cam) {
  const h = Math.round(H * 1.24), sun = s.sun || m.sun, name = F.look, sky = Array.isArray(s.bg) && s.bg.length > 1 ? s.bg.map(full) : name === "layers" ? [.42, .58, .74, .88, 1].map(k => tone(k * dim(m) - (dim(m) < 1 ? .12 : 0))) : name === "papercut" ? [.2, .42, .62, .8, .94].map(k => dim(m) < 1 ? mixc(tone(k * .42), m.sky[2], .45) : tone(k)) : m.sky, key = "sky:" + JSON.stringify([sky, sun, name, h, pal()]);
  const c = still(key, () => art(1300, h, (q, w) => {
    if (name === "papercut" && !m.flat) {                          // rings of cut paper around the light
      const n = 7; q.fillStyle = sky[0]; q.fillRect(0, 0, w, h); const r = rng(5);
      for (let i = 0; i < n; i++) { const R = (n - i) / n * h * .82, cx = sun[0] * w, cy = sun[1] * h, p = [], a0 = r() * TAU; for (let j = 0; j < 22; j++) { const a = j / 22 * TAU, z = R * (1 + .06 * Math.sin(a * 3 + a0) + .045 * Math.sin(a * 5 + a0 * 2)); p.push([cx + Math.cos(a) * z, cy + Math.sin(a) * z]); } q.save(); q.shadowColor = "rgba(20,8,20,.42)"; q.shadowBlur = 34; q.shadowOffsetY = 12; const k = (i + 1) / n * (sky.length - 1), b = Math.min(sky.length - 2, Math.floor(k)); blob(q, p, mixc(sky[b], sky[b + 1], k - b)); q.restore(); }
      return;
    }
    q.fillStyle = lin(q, 0, 0, 0, h * .86, ...sky.map((c, i) => [i / (sky.length - 1), c])); q.fillRect(0, 0, w, h);
    const x = sun[0] * w, y = sun[1] * h; q.globalCompositeOperation = "screen"; q.fillStyle = rad(q, x, y, 0, h * .62, [0, hexa(name === "layers" ? tone(1) : m.key, .62)], [.25, hexa(name === "layers" ? tone(.92) : m.key, .26)], [1, hexa(m.key, 0)]); q.fillRect(0, 0, w, h); q.globalCompositeOperation = "source-over";
  }, 7, 3));
  const dx = -cam.x * W * .05, dy = -cam.y * H * .05, z = 1.02 + (cam.s - 1) * .08, w = W * 1.16 * z, hh = w * c.height / c.width; g.drawImage(c, W / 2 - w / 2 + dx, H * .5 - hh * .5 + dy, w, hh);
  if ((m.air_ === "stars" || s.stars) && !/watercolor|papercut|clay/.test(name)) { const r = rng(11); for (let i = 0; i < 150; i++) { const x = r() * 1.1 - .05, y = r() ** 1.5 * .72, b = r(), a = (.25 + .75 * b * b) * (.72 + .28 * Math.sin(u * (1.5 + b * 4) + i)); g.globalAlpha = a; g.fillStyle = b > .82 ? "#ffe2b8" : "#f4f7ff"; g.beginPath(); g.arc(x * W + dx, y * H + dy, .9 + b ** 5 * 4.2, 0, TAU); g.fill(); } g.globalAlpha = 1; }
  if (L.clouds && m.cloud && s.clouds !== false && s.clouds !== 0) {
    const q = m.cloud, a = name === "layers" ? [tone(.97 * dim(m)), tone(.55 * dim(m) ** 2)] : q, cover = clamp((Number.isFinite(+s.clouds) && s.clouds !== true && s.clouds != null ? +s.clouds : q[2]) * (.55 + .45 * L.clouds), 0, 1), seed = (+s.seed || F.shots.indexOf(s) + 1) | 0;
    for (const [i, sp, al] of [[0, .010, 1], [1, .022, .7]]) { const c2 = still("cl:" + JSON.stringify([a, cover, seed, sun, i]), () => { const k = createCanvas(860, Math.round(H * .56)); put_(["sky", k.id, full(a[0]), full(a[1]), cover * (i ? .72 : 1), seed + i * 3, sun[0], sun[1] * 1.6, i ? 2.2 : 3.2]); return k; }); const cw = W * (1.42 + i * .2), ch = cw * c2.height / c2.width; g.globalAlpha = al * (s.cl || .95); g.drawImage(c2, W / 2 - cw / 2 + (u - s.d / 2) * sp * W + dx * (2 + i * 2), -H * .05 + dy * (2 + i * 2), cw, ch); } g.globalAlpha = 1;
  }
}
// ---------------------------------------------------------------- the air: what floats, falls or flies
function air(g, s, m, u, cam, front) {
  const kind = s.air === undefined || s.air === null ? m.air_ : s.air; if (!kind || kind === "none" || kind === "stars") return; const r = rng(77 + (front ? 5 : 0)), col = F.look === "layers" ? tone(1) : m.key;
  const each = (n, f) => { for (let i = 0; i < n; i++) f(i, r(), r(), r()); };
  if (kind === "birds") { if (front) return; each(9, (i, a, b, c) => { const z = 9 + c * 16, x = ((a * .5 + u * .035 + i * .045) % 1.2 - .1) * W, y = (.14 + b * .2) * H + Math.sin(u * 1.2 + i) * 8, f = Math.sin(u * (6 + c * 3) + i * 2) * .6; g.strokeStyle = F.look === "layers" ? tone(.12) : m.dark; g.lineWidth = z * .2; g.lineCap = "round"; g.globalAlpha = .85; g.beginPath(); g.moveTo(x - z, y - z * f); g.quadraticCurveTo(x - z * .4, y - z * .35, x, y); g.quadraticCurveTo(x + z * .4, y - z * .35, x + z, y - z * f); g.stroke(); }); g.globalAlpha = 1; return; }
  if (kind === "rain") { each(front ? 46 : 90, (i, a, b, c) => { const l = front ? 130 : 60, v = (front ? 2.6 : 1.7) + c, y = ((b + u * v) % 1.2 - .1) * H, x = (a * 1.2 - .1) * W - y * .12; g.strokeStyle = "#dbe8f2"; g.globalAlpha = front ? .28 : .2; g.lineWidth = front ? 3 : 1.6; g.beginPath(); g.moveTo(x, y); g.lineTo(x - l * .12, y + l); g.stroke(); }); g.globalAlpha = 1; return; }
  if (kind === "bubbles") { each(front ? 9 : 26, (i, a, b, c) => { const z = (front ? 16 : 5) * (1 + c * 1.6), y = (1.1 - (b + u * (.07 + c * .08)) % 1.25) * H, x = (a + Math.sin(u * 1.4 + i) * .012) * W; g.globalAlpha = .55; g.strokeStyle = "#e8fffb"; g.lineWidth = z * .14; g.beginPath(); g.arc(x, y, z, 0, TAU); g.stroke(); g.fillStyle = "#ffffff"; g.beginPath(); g.arc(x - z * .35, y - z * .35, z * .2, 0, TAU); g.fill(); }); g.globalAlpha = 1; return; }
  const F1 = { dust: [30, 8, -.012, .02, col], motes: [34, 9, -.02, .008, col], snow: [70, 16, .10, .02, "#ffffff"], sparks: [40, 8, -.28, .04, "#ffb347"], leaves: [16, 5, .10, .07, "#c9772e"], petals: [18, 5, .08, .05, "#ffb3c4"], sand: [60, 14, .01, .42, col], fireflies: [18, 6, -.01, .01, "#ffe58a"] }[kind]; if (!F1) return;
  const [n, nf, vy, vx, c0] = F1; each(front ? nf : n, (i, a, b, c) => { const d = front ? 2.4 : 1, y = (((b + u * vy * d * (.6 + c * .8)) % 1.15 + 1.15) % 1.15 - .07) * H - cam.y * H * d * .5, x = (((a + u * vx * d * (.6 + c * .8) + Math.sin(u * .9 + i * 2) * .012) % 1.15 + 1.15) % 1.15 - .07) * W - cam.x * W * d * .5, z = (front ? 13 : 3.2) * (.5 + c), tw = kind === "fireflies" ? Math.max(0, Math.sin(u * 2 + i * 1.7)) : .6 + .4 * Math.sin(u * 2.2 + i);
    if (kind === "leaves" || kind === "petals") { g.save(); g.translate(x, y); g.rotate(u * (1 + c) + i); g.scale(1, .35 + .6 * Math.abs(Math.sin(u * 2 + i))); g.globalAlpha = .9; blob(g, [[-z * 2.2, 0], [0, -z * 1.1], [z * 2.4, 0], [0, z * 1.1]], mixc(c0, "#ffffff", c * .25)); g.restore(); return; }
    if (kind === "sand") { g.globalAlpha = (front ? .16 : .3) * tw; g.fillStyle = c0; g.fillRect(x, y, z * (front ? 14 : 7), Math.max(1, z * .35)); return; }
    g.globalAlpha = (front ? .16 : .62) * tw; g.fillStyle = rad(g, x, y, 0, z * 1.6, [0, c0], [.4, hexa(c0, .7)], [1, hexa(c0, 0)]); g.beginPath(); g.arc(x, y, z * 1.6, 0, TAU); g.fill(); }); g.globalAlpha = 1;
}
const shafts = (g, s, m, u) => { const x = (s.sun || m.sun)[0] * W, y = (s.sun || m.sun)[1] * H, r = rng(21); g._w(["soft", 16, .9]); g.save(); for (let i = 0; i < 9; i++) { const a = i / 11 * TAU + Math.sin(u * .22 + i) * .05 + r() * .3, w = .04 + r() * .09, l = H * (.6 + r() * .5); g.globalAlpha = (.05 + r() * .07) * (.75 + .25 * Math.sin(u * .7 + i * 2)); g.fillStyle = rad(g, x, y, 30, l, [0, m.key], [1, hexa(m.key, 0)]); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a - w) * l, y + Math.sin(a - w) * l); g.lineTo(x + Math.cos(a + w) * l, y + Math.sin(a + w) * l); g.fill(); } g.restore(); g._w(["r"]); };
// the path of light that the sun or the moon draws on the water
function glitter(g, l, q, s, sunat, m, u) { const [sx, sy] = sunat, y0 = q.y * H - q.h * .43, r = rng(31), n = 95; g.save(); g.globalCompositeOperation = F.look === "ink" || F.look === "watercolor" ? "source-over" : "screen"; g.fillStyle = F.look === "layers" ? tone(1) : m.key; for (let i = 0; i < n; i++) { const k = r(), y = y0 + 8 + k * k * H * .4, w = (14 + k * 105) * (.4 + r()), sp = 12 + k * 150, x = sx * W + (r() - .5) * 2 * sp * r() + Math.sin(u * (1.2 + r()) + i) * (4 + k * 14); g.globalAlpha = clamp((.85 - k * .55) * (.45 + .55 * Math.sin(u * (2 + r() * 2.5) + i * 1.9))); g.beginPath(); g.ellipse(x, y, w, 1.6 + k * 5.5, 0, 0, TAU); g.fill(); } g.restore(); }
// where the ground is, at a place of its width (0-1), on its own canvas (0-1 from the top): who stands on it stands on it, whatever was written
const RIDGE = [[[0, 330], [420, 120], [900, 360], [1500, 220]], [[0, 240], [380, 330], [900, 90], [1500, 380]], [[0, 120], [560, 300], [1050, 210], [1500, 60]]];
function crest(l, u) { if (l.n === "dune") { const p = RIDGE[(clamp(+l.seed || 1, 1, 3) | 0) - 1], x = clamp(u) * 1500; let i = 0; while (i < 2 && x > p[i + 1][0]) i++; const k = clamp((x - p[i][0]) / (p[i + 1][0] - p[i][0])); return mix(p[i][1], p[i + 1][1], k * k * (3 - 2 * k)) / 660; } return { hills: .56, street: .83, sea: .06, table: .10, runway: .62, rock: .3 }[l.n] ?? 0; }
// ---------------------------------------------------------------- one shot
function scene(g, s, u, clean) {
  const L = LOOK[F.look], m = MOOD[s.mood] || MOOD[F.mood] || MOOD.sunset, cam = view(s, u), sun = (s.l.find(l => (l.n === "sun" || l.n === "moon" || l.n === "inksun") && !PARTS[l.n].own)), sunat = sun ? [+sun.x || .5, +sun.y || .3] : s.sun || m.sun, back = clamp(s.back == null ? m.back : +s.back), name = F.look;
  if (sun) s.sun = sunat; heaven(g, s, m, L, u, cam); if (!/papercut|clay|chalk|neon/.test(name) && back > .3 && s.shafts !== false) shafts(g, s, m, u); air(g, s, m, u, cam, false);
  const lay = s.l.map((l, i) => ({ l, i, z: l.say ? 9 : deep(l) })), words = [], after = [], land = [];
  // the one that the shot is about is never a dot; dust belongs behind the feet that raise it
  const tower = s.l.find(l => l.n === "lighthouse" && !PARTS.lighthouse.own);                       // it brings its own rock
  if (tower) for (let i = lay.length - 1; i >= 0; i--) if (lay[i].l.n === "rock" && lay[i].z < 1.25 && Math.abs((+lay[i].l.x || .5) - (+tower.x || .5)) < .2) lay.splice(i, 1);
  if (tower) {                                                                  // the light comes out of its lamp, wherever the beam and the glow were written
    const lit = lay.filter(k => /^(?:beam|glow)$/.test(k.l.n) && !(PARTS[k.l.n] || {}).own && Math.abs((+k.l.x || .5) - (+tower.x || .5)) < .3); for (const k of lit) { lay.splice(lay.indexOf(k), 1); k.lamp = true; }
    if (!lit.some(k => k.l.n === "glow") && dim(m) < 1 && name === "layers") lit.push({ l: { n: "glow", w: clamp((+tower.w || .5) * .9, .3, 1), blend: "screen", c: { main: "#ffd978" } }, lamp: true, z: 1 });
    lay.splice(lay.findIndex(k => k.l === tower) + 1, 0, ...lit.map(k => ({ ...k, z: deep(tower) })));
  }
  const who = s.l.filter(l => STANDS[l.n] && !/^(?:palm|tree|rock|lighthouse|house)$/.test(l.n) && deep(l) > .5), most = Math.max(0, ...who.map(l => +l.w || .5)), up_ = most && most < .24 ? .24 / most : 1;
  for (const { l, z, lamp } of lay) {
    if (u < (+l.t || 0) || (l.for && u > (+l.t || 0) + +l.for)) continue; const q = pose(l, u, s.d); if (q.a <= .003 || q.s <= .002) continue;
    if (l.say) { words.push([l, q]); continue; }
    const p = PARTS[l.n], sign = SIGNS.has(l.n) && !p.own, ground = WIDE.has(l.n) && !p.own, S = sign ? 1 : 1 + (cam.s - 1) * Math.min(1.7, .08 + z * .92); if (sign) { after.push([l, q]); continue; }
    if (l.n === "dust" && !p.own && who.length) { const m2 = who.reduce((a, b) => Math.abs((+b.x || .5) - (+l.x || .5)) < Math.abs((+a.x || .5) - (+l.x || .5)) ? b : a), e = pose(m2, u, s.d), mw = (+m2.w || .5) * up_ * e.s, X = (Array.isArray(m2.keys) ? m2.keys : []).filter(k => k && Number.isFinite(+k.x)), dir = m2.flip || X.length > 1 && +X.at(-1).x < +X[0].x ? -1 : 1, c = PARTS[m2.n]; q.x = e.x - dir * mw * .55; q.y = ((Number.isFinite(m2._y) ? m2._y : e.y) + mw * W * c.h / c.w * ((STANDS[m2.n] || .9) - .5) / H - .014 + cam.y * z - .5) / S + .5; l.c = { main: mixc(m.air, "#fff3e0", .4) }; l.flip = dir < 0; l.w = Math.min(+l.w || .5, mw * 1.3); }
    let w = clamp(+l.w || .5, .01, 5) * W * q.s * (who.includes(l) ? up_ : 1); const fine = clamp(w * S / p.w, 1, 2.2), c = paintFine(p, l.n, l.speed ? q.v * +l.speed : q.v, l, fine);
    let x = (.5 + (q.x - .5) * S - cam.x * z) * W, y = (.5 + (q.y - .5) * S - cam.y * z) * H;
    if (ground) { w = Math.max(w, W * 1.12 + Math.abs(cam.x) * z * 2 * W); }  w *= S; let h = w * c.height / c.width;
    if (GROUND.has(l.n) && !p.own) y = Math.min(y, H * .86 + h / 2);
    if (/^(?:dune|hills|street|sea|table|runway)$/.test(l.n) && !p.own) land.push({ l, x, y, w, h }); else {
      const f = p.own ? (l.on ? .97 : 0) : STANDS[l.n], q2 = land.at(-1);
      const up = Array.isArray(l.keys) && l.keys.some(k => k && Number.isFinite(+k.y)) && Math.max(...l.keys.map(k => +k?.y || +l.y || .5)) - Math.min(...l.keys.map(k => Number.isFinite(+k?.y) ? +k.y : +l.y || .5)) > .06;             // who flies away is left to fly
      if (f && q2 && !l.air && !up && !(l.in === "down" && q.v < .6)) { const fy = y - h / 2 + h * f, u2 = (x - q2.x) / q2.w + .5, top = q2.y - q2.h / 2 + q2.h * crest(q2.l, u2) + H * (q2.l.n === "table" ? .035 : .012), high = q2.l.n === "sea" ? H * .02 : 0; if (fy < top + high) y += top + high - fy; else if (q2.l.n === "sea" && l.n === "boat" && fy > top + H * .3) y -= fy - top - H * .3; else if (fy > H * .985 && w < W * 1.05 && z < 1.25) y -= fy - H * .985; }
      // the head is what one looks at: a big animal that stands with its face cut by the edge steps back until it is on the page
      if (/^(?:animal|horse|bird|fish)$/.test(l.n) && (+l.w || .5) > .8 && (+l.w || .5) < 2.3 && !(Array.isArray(l.keys) && l.keys.some(k => k && Math.abs((+k.x || +l.x) - (+l.keys[0].x || +l.x)) > .25))) { const d_ = l.flip ? -1 : 1, nose = x + d_ * w * .47, over = d_ > 0 ? nose - W * .95 : W * .05 - nose; if (over > 0 && over < W * .8) x -= d_ * over; }
      if (lamp && tower._at) { x = tower._at[0]; y = tower._at[1]; if (l.n === "beam") w = Math.max(w, W * 1.1), h = w * c.height / c.width; }
      l._y = y / H; if (l === tower) l._at = [x, y - h * .37];
    }
    if (ground && x - w / 2 > -4) x = w / 2 - 4; if (ground && x + w / 2 < W + 4) x = W + 4 - w / 2;
    if (l.n === "contrail") { const a = s.l.find(k => k.n === "plane" && !PARTS.plane.own); if (a) { const e = pose(a, u, s.d), k = (a.flip ? 1 : -1) * ((+a.w || .5) * e.s * .47 + (+l.w || .5) * q.s * .5) * S, r = e.r * Math.PI / 180; x = (.5 + (e.x - .5) * S - cam.x) * W + Math.cos(r) * k * W; y = (.5 + (e.y - .5) * S - cam.y) * H + Math.sin(r) * k * W; q.r = e.r; l.flip = a.flip; } }
    const shine = SHINES.has(l.n) && !p.own, sx = (sunat[0] * W - x) / W, sy = (sunat[1] * H - y) / H, d = Math.hypot(sx, sy) || 1, lx = sx / d, ly = sy / d, sp = { };
    if (l.tint) sp.tint = full(String(l.tint));
    const air_ = clamp((1 - z / 1.02) * L.haze), hz = name === "papercut" ? tone(.9) : mixc(m.air, m.sky[3], .3);
    if (L.flat && !shine) { const zz = clamp(z / 1.45), k = name === "layers" ? (.74 - .74 * zz ** .8) * (dim(m) < 1 ? .55 : 1) : null; if (name === "layers") sp.flat = [tone(k * .92 + (l.lift || 0)), L.flat]; else if (!p.own || true) sp.tone = [1.04, 1.15]; }
    else if (name === "layers" && l.n === "sun") sp.flat = [tone(1), .25]; else if (name === "layers" && l.n === "moon") sp.flat = [tone(1), .2];
    if (!shine && dim(m) < 1 && name !== "layers" && !l.plain) { const e = { cinema: 1, papercut: .8, gouache: .8, watercolor: .6 }[name] ?? .5, k = m === MOOD.night ? .44 : m === MOOD.room ? .14 : .28; sp.tone = [1 - k * e, 1 - k * .5 * e]; }        // at night nothing keeps its daylight colours
    if (!shine && air_ > .02 && name !== "layers") sp.haze = [hz, Math.min(.86, air_)];
    if (!shine && !l.plain) { const k = L.shade * (.30 + back) * (z > 1.25 ? 1.35 : 1) * (l.shade == null ? 1 : +l.shade); if (k > .02) sp.shade = [name === "layers" ? tone(0) : m.dark, Math.min(.93, k), lx, ly]; if (L.rim && !ground && z > .5 && z < 1.3) { const e = 5 + w * .008; sp.rim = [name === "layers" ? tone(.95) : m.key, Math.min(1, L.rim * (.35 + back)) * (l.n === "rock" ? .4 : 1), (l.flip ? -lx : lx) * e, ly * e]; } }
    const foot = p.own ? (l.on ? .97 : 0) : STANDS[l.n], wet = foot && s.l.some(k => k.n === "sea" && !PARTS.sea.own) && (l.n === "boat" || l.wet || (l.n === "rock" || l.n === "lighthouse") && z < 1.25);
    if (foot && wet) sp.water = [.42, foot, u, l.n === "rock" || l.n === "lighthouse" ? 1 : 0]; else if (foot && L.cast && l.cast !== false && !s.l.some(k => k.n === "sea" && !k.own)) { const low = clamp(1.25 - Math.abs(ly) * .9, .25, 1); sp.cast = [name === "layers" ? tone(0) : m.dark, L.cast * (.6 + back * .6), clamp((l.flip ? -1 : 1) * lx * -1.5, -1.6, 1.6), .30 + low * .42, foot, 5 + w * .006]; }
    if (L.blur && !shine) { const f = s.focus == null ? 1 : +s.focus, e = z > f + .3 ? (z - f - .22) * 17 : z < f - .55 ? (f - .55 - z) * 7 : 0; if (e > .5) sp.blur = Math.min(20, e * L.blur); } if (l.blur != null) sp.blur = clamp(+l.blur || 0, 0, 40);
    if (L.drop && !shine && !l.blend) sp.drop = [L.drop[0] * (.5 + z * .7), L.drop[1] * (.5 + z * .7), L.drop[2], L.drop[3]]; if (L.clay && !shine) sp.clay = [L.clay[0], clamp(w * .016, 5, 16)];
    if ((GROUND.has(l.n) || l.n === "mountains" || l.n === "hills") && !p.own && y + h / 2 < H + 6) sp.down = H + 30 - y - h / 2;                    // the ground goes on to the bottom of the page
    if (l.edge) sp.edge = [clamp(+l.edge || 8, 1, 24), full(String(l.edgec || "#fbf8ef"))];
    g.save(); g.translate(x, y); g.rotate(q.r * Math.PI / 180); if (l.flip) g.scale(-1, 1);
    const ox = l.n === "beam" && !p.own ? w / 2 : 0; if (ox) g.translate(ox, 0);
    g._w(["it", c.id, g._m, num(w), num(h), num(q.a), String(l.blend || (shine && /glow|beam|fire/.test(l.n) && !/ink|watercolor|chalk/.test(name) ? "screen" : "source-over")), sp]); g.restore();
    if (l.n === "sea" && !p.own && !l.quiet && !s._g && (sun || back > .5)) { s._g = 1; glitter(g, l, { y: y / H, h }, s, [(.5 + (sunat[0] - .5) * S), sunat[1]], m, u); }
  }
  s._g = 0; air(g, s, m, u, cam, true);
  return { words, after, m };
}
// a thing that is seen from near is drawn finer, not stretched
function paintFine(p, name, t, o, k) {
  k = k > 1.25 ? (k > 1.7 ? 2 : 1.5) : 1; if (k === 1 || Math.max(p.w, p.h) * k > 2500) return paintPart(p, name, t, o);
  const q = { ...o, c: o.c && typeof o.c === "object" ? o.c : {} }, make = u => { const c = createCanvas(p.w * k, p.h * k), g = c.getContext("2d"); g.save(); g.scale(k, k); const r = p.draw(g, u, q, p.w, p.h); if (r instanceof Canvas) g.drawImage(r, 0, 0, p.w, p.h); g.restore(); return c; };
  return p.moves ? make(t) : still("fine:" + k + name + JSON.stringify([q.c, o.seed, o.kind, o.text]), () => make(0));
}
// ---------------------------------------------------------------- the film: which moment of which shot, the way from one to the next, the look over it, the words
let HELD = null; const CUT = .45, soft_ = s => ({ cut: 0, fade: CUT, whip: .3, iris: .55, wipe: .5, zoom: .4, flash: .3, ink: .7, up: .45 }[s.tr] ?? .45);
function plan() { let a = 0; return F.shots.map((s, i) => { const k = i ? Math.min(soft_(s), s.d * .4, F.shots[i - 1].d * .4) : 0; a -= k; const r = { s, a, b: a + s.d, k }; a += s.d; return r; }); }
function cine(t) {
  if (LOOK[F.look].step) t = Math.floor(t * LOOK[F.look].step + 1e-6) / LOOK[F.look].step; if (HELD && HELD[0] === t && LOOK[F.look].step) return HELD[1];                                          // paper and ink are moved by hand: some pictures a second, each of them held
  if (!BEGUN) { BEGUN = true; for (let i = 1; i <= IDS; i++) KEEP.push(i); } CALLS = 0; if (!F.shots.length) throw new Error("nothing was put in the film: use film(), put() and say()");
  const L = LOOK[F.look], P = plan(), g = PAGE.getContext("2d"); PAGE.height = H; g._s = []; g._m = [1, 0, 0, 1, 0, 0]; Object.assign(g, FIRST); g._w(["s"]); g._w(["r"]);
  const on = P.filter(p => t >= p.a && t < p.b + 1e-6), now = on.length ? on : [P.at(-1)], st = u => L.step ? Math.floor(u * L.step + 1e-6) / L.step : u, res = [];
  now.forEach((p, i) => {
    const u = clamp(t - p.a, 0, p.s.d - .001), k = i ? ease(clamp((t - p.a) / Math.max(.01, p.k))) : 1, tr = p.s.tr || "fade"; g.save(); let lay = null;
    const nx = !i && now[1] ? { k: ease(clamp((t - now[1].a) / now[1].k)), tr: now[1].s.tr } : null;
    if (nx && nx.tr === "whip") { g.translate(-nx.k * W, 0); } else if (nx && nx.tr === "up") g.translate(0, -nx.k * H * .5); else if (nx && nx.tr === "zoom") { const z = 1 + nx.k * 1.1; g.translate(W / 2, H / 2); g.scale(z, z); g.translate(-W / 2, -H / 2); }
    if (i) {
      if (tr === "whip") { g.translate((1 - k) * W, 0); g.beginPath(); g.rect(-2, 0, W + 4, H); g.clip(); } else if (tr === "up") { g.translate(0, (1 - k) * H); g.beginPath(); g.rect(0, 0, W, H); g.clip(); }
      else if (tr === "iris") { const at = p.s.sun || [.5, .45]; g.beginPath(); g.arc(at[0] * W, at[1] * H, k * H * 1.15, 0, TAU); g.clip(); } else if (tr === "wipe") { g.beginPath(); g.moveTo(-10, -10); g.lineTo(k * W * 1.4, -10); g.lineTo(k * W * 1.4 - W * .4, H + 10); g.lineTo(-10, H + 10); g.closePath(); g.clip(); }
      else if (tr === "ink") { const r = rng(9), q = new Path2D(); for (let j = 0; j < 15; j++) { const x = r() * W, y = r() * H, z = clamp(k * 1.7 - r() * .55) * H * .62; if (z > 1) { q.moveTo(x + z, y); q.arc(x, y, z, 0, TAU); } } g.beginPath(); g.clip(q); } else if (tr !== "cut") lay = tr === "zoom" ? clamp(k * 1.6 - .4) : tr === "flash" ? clamp(k * 2) : k;
    }
    if (lay !== null) g._w(["fade", num(lay)]); const r = scene(g, p.s, st(u)); if (lay !== null) g._w(["r"]);
    if (i && tr === "flash") { g.globalAlpha = Math.sin(clamp((t - p.a) / p.k) * Math.PI) * .9; g.fillStyle = "#fff8ea"; g.fillRect(0, 0, W, H); g.globalAlpha = 1; } g.restore(); res.push([r, p, u, i ? k : 1]);
  });
  const o = { ...L.post, cols: pal(), run: t }; if (F.look === "cinema") { o.dark = pal()[0]; o.light = pal()[1]; } if (F.pal?.post && typeof F.pal.post === "object") for (const k of ["grain", "vig", "k", "cell", "bloom", "line", "frame"]) if (Number.isFinite(+F.pal.post[k])) o[k] = +F.pal.post[k];
  g._w(["post", F.look, o, st(t)]);
  const [r, p, u] = res.at(-1), light = /riso|ink|watercolor|poster|gouache|clay|papercut/.test(F.look);
  for (const [l, q] of r.after) { const e = PARTS[l.n], c = paintPart(e, l.n, q.v, l), w = clamp(+l.w || .5, .01, 4) * W * q.s, h = w * c.height / c.width; g.save(); g.translate(q.x * W, q.y * H); g.rotate(q.r * Math.PI / 180); g.globalAlpha = q.a; g.drawImage(c, -w / 2, -h / 2, w, h); g.restore(); }
  for (const [l, q] of r.words) { const a = q.a, ink = String(l.c || F.pal?.ink || "#fff8ec"), z = clamp(+l.size || .1, .03, .5) * W * q.s; if (l.back !== false) { g.save(); g.globalAlpha = a * .5 * clamp(q.v / .5); const R = Math.min(W * .62, z * 4.2); g.translate(q.x * W, q.y * H); g.scale(1, .42); g.fillStyle = rad(g, 0, 0, 0, R, [0, hexa(MOOD[p.s.mood]?.dark || "#120a18", .75)], [1, hexa(MOOD[p.s.mood]?.dark || "#120a18", 0)]); g.fillRect(-R, -R, R * 2, R * 2); g.restore(); } g._w(["say", l.say, num(q.x * W), num(q.y * H), num(z), num(clamp(+l.w || .86, .1, 1) * W), ink, String(l.c2 || F.pal?.accent || "#ffc36b"), clamp(+l.weight || 900, 200, 1000), String(l.how || "rise"), num(q.v), a, num(q.r), [1, 0, 0, 1, 0, 0]]); }
  g._w(["last", { grain: o.grain, vig: o.vig, gfps: o.gfps || 24 }, t]);
  const z = JSON.stringify([OUT, KEEP]); OUT = []; KEEP = []; ON = -1; HELD = [t, z]; return z;
}
// ---------------------------------------------------------------- the doors: film() and shot() take the new words, frame() and length() the new way
{
  const film0 = film, frame0 = frame, length0 = length, shot0 = shot;
  film = function (o = {}) { F.look = o && LOOK[o.look] ? o.look : ""; F.mood = o?.mood; if (!F.look) return film0(o); F.ratio = RATIO[o.ratio] ? o.ratio : "9:16"; H = RATIO[F.ratio]; F.shots = []; F.pal = o; S = null; };
  shot = function (o = {}) { if (!F.look) return shot0(o); S = { ...o, d: clamp(+o.d || 3.4, 1, 12), l: [], cam: typeof o.cam === "string" ? o.cam : "hold", bg: o.bg }; F.shots.push(S); if (F.shots.length > 8) throw new Error("8 shots at most"); };
  frame = t => F.look && !CLEAR ? cine(t) : frame0(t); length = () => F.look && !CLEAR && F.shots.length ? plan().at(-1).b : length0();
}
