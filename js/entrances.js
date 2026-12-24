// 🎓 5.4 the app learns movements from open animation libraries on the web (npm packages whose licence lets anyone use them). Only the numbers of
// their CSS @keyframes are read, never a program: where a thing comes from, how it turns and grows. They become the entrances, exits and living
// moves of titles, captions and animations here. The person is told what was learnt and from where, sees each one moving, and chooses.
const KEY = "studio_moves", FREE = /^(mit|isc|0bsd|bsd-[23]-clause|apache-2\.0|unlicense|cc0-1\.0)$/i, CDN = "https://cdn.jsdelivr.net/npm/", NPM = "https://registry.npmjs.org/-/v1/search?text=";
const SEEDS = [["animate.css", "3.7.2", "animate.css"], ["magic.css", "1.4.8", "dist/magic.css"], ["csshake", "1.7.0", "dist/csshake.css"], ["woah.css", "1.3.1", "woah.css"], ["tachyons-animate", "7.0.1-1", "src/tachyons-animate.css"]];
const ASK = ["keywords:css-animations", "keywords:keyframes css", "css animation library keyframes", "text animation css keyframes", "keywords:animate css"];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), ONE = { x: 0, y: 0, sx: 1, sy: 1, r: 0, k: 0, a: 1, b: 0 }, NS = Object.keys(ONE);
const get = () => { try { return { liked: [], seen: [], used: {}, wait: [], at: 0, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch { return { liked: [], seen: [], used: {}, wait: [], at: 0 }; } };
const put = s => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch {} };
export const liked = () => get().liked, since = () => Date.now() - get().at, waiting = () => get().wait;
export function like(m, yes = true) { const s = get(); s.liked = s.liked.filter(x => x.n !== m.n); if (yes) s.liked = [m, ...s.liked].slice(0, 40); s.wait = s.wait.filter(x => x.n !== m.n); put(s); }

// ------------------------------------------------------------------ reading
const dist = v => { const m = String(v).trim().match(/^(-?[\d.]+)(px|%|vw|vh|em|rem|)$/); if (!m) return NaN; const n = +m[1]; return clamp({ px: n / 300, "%": n * .003, vw: n / 100, vh: n / 100, em: n / 19, rem: n / 19, "": n ? NaN : 0 }[m[2]], -1.5, 1.5); };
const turn = v => { const m = String(v).trim().match(/^(-?[\d.]+)(deg|rad|turn|)$/); return m ? +m[1] * { deg: 1, rad: 57.2958, turn: 360, "": +m[1] ? NaN : 1 }[m[2]] : NaN; }, cos = d => Math.cos(d * Math.PI / 180);
function state(body) {
  const o = {}, p = {}; for (const d of body.split(";")) { const i = d.indexOf(":"); if (i > 0) p[d.slice(0, i).trim().toLowerCase().replace(/^-(webkit|moz|ms|o)-/, "")] = d.slice(i + 1).replace(/!important/, "").trim(); }
  if (/var\(|calc\(|attr\(/.test(Object.values(p).join())) return null; if (p.opacity != null) o.a = clamp(parseFloat(p.opacity), 0, 1); const bl = p.filter?.match(/blur\(([\d.]+)px\)/); if (bl) o.b = clamp(bl[1] / 300, 0, .1);
  if (p.transform) { Object.assign(o, { x: 0, y: 0, sx: 1, sy: 1, r: 0, k: 0 }); if (p.transform !== "none") for (const [, f, q] of p.transform.matchAll(/([a-z0-9]+)\(([^)]*)\)/gi)) { const v = q.split(","), n = f.toLowerCase();
    if (n === "translate" || n === "translate3d") { o.x += dist(v[0]); o.y += dist(v[1] ?? "0"); } else if (n === "translatex") o.x += dist(v[0]); else if (n === "translatey") o.y += dist(v[0]); else if (n === "scale" || n === "scale3d") { o.sx *= +v[0]; o.sy *= +(v[1] ?? v[0]); } else if (n === "scalex") o.sx *= +v[0]; else if (n === "scaley") o.sy *= +v[0];
    else if (n === "rotate" || n === "rotatez") o.r += turn(v[0]); else if (n === "rotatex") o.sy *= cos(turn(v[0])); else if (n === "rotatey") o.sx *= cos(turn(v[0])); else if (n === "rotate3d") { const t = turn(v[3]), [a, b, c] = v.map(Number); if (c) o.r += t * Math.sign(c); else if (a) o.sy *= cos(t); else if (b) o.sx *= cos(t); }
    else if (n === "skewx" || n === "skew") o.k += turn(v[0]); else if (!/^(perspective|translatez|scalez|skewy)$/.test(n)) return null; } }
  for (const k in o) if (!Number.isFinite(o[k])) return null; return o;
}
function blocks(css) {                            // [name, inside] of each @keyframes, whatever is nested in it
  const out = [], re = /@(?:-webkit-|-moz-|-o-)?keyframes\s+["']?([\w-]+)["']?\s*\{/g; css = css.replace(/\/\*[\s\S]*?\*\//g, ""); let m; while ((m = re.exec(css))) { let i = re.lastIndex, n = 1; for (; i < css.length && n; i++) n += css[i] === "{" ? 1 : css[i] === "}" ? -1 : 0; out.push([m[1], css.slice(re.lastIndex, i - 1)]); re.lastIndex = i; } return out;
}
const near = (a, b, e = .03) => Math.abs(a.x - b.x) < e && Math.abs(a.y - b.y) < e && Math.abs(a.sx - b.sx) < e && Math.abs(a.sy - b.sy) < e && Math.abs(((a.r - b.r) % 360 + 540) % 360 - 180) < 3 && Math.abs(a.k - b.k) < 3 && Math.abs(a.a - b.a) < .06 && Math.abs(a.b - b.b) < .004;
export function parse(css, src, lic) {
  const out = [], names = new Set(); for (const [name, body] of blocks(css)) {
    if (names.has(name)) continue; const f = []; let bad = false; for (const [, sel, inner] of body.matchAll(/([^{}]+)\{([^{}]*)\}/g)) { const s = state(inner); if (!s) { bad = true; break; } for (const q of sel.split(",")) { const t = q.trim(), p = t === "from" ? 0 : t === "to" ? 1 : parseFloat(t) / 100; if (p >= 0 && p <= 1) { const w = f.find(z => z.p === p); w ? Object.assign(w, s) : f.push({ p, ...s }); } } }
    if (bad || !f.length || f.length > 40) continue; f.sort((a, b) => a.p - b.p); if (f[0].p) f.unshift({ p: 0 }); if (f.at(-1).p < 1) f.push({ p: 1 });
    for (const n of NS) { f[0][n] ??= ONE[n]; f.at(-1)[n] ??= ONE[n]; for (let i = 1; i < f.length - 1; i++) if (f[i][n] == null) { const a = f[i - 1], j = f.findIndex((z, q) => q > i && z[n] != null), b = f[j]; f[i][n] = a[n] + (b[n] - a[n]) * (f[i].p - a.p) / (b.p - a.p); } }
    const A = f[0], Z = f.at(-1), kind = near(Z, ONE) && !near(A, ONE) ? "in" : near(A, ONE) && !near(Z, ONE) && (Z.a < .1 || Math.abs(Z.sx * Z.sy) < .05 || Math.abs(Z.x) > .8 || Math.abs(Z.y) > .8) ? "out" : near(A, Z) ? "loop" : null; if (!kind) continue;
    for (const z of f) { z.sx = clamp(z.sx, -5, 5); z.sy = clamp(z.sy, -5, 5); z.r = clamp(z.r, -1080, 1080); for (const n of NS) z[n] = +z[n].toFixed(4); if (kind === "loop") { z.x = clamp(z.x, -.12, .12); z.y = clamp(z.y, -.12, .12); } }
    const size = Math.max(...NS.map(n => (Math.max(...f.map(z => z[n])) - Math.min(...f.map(z => z[n]))) * ({ r: .01, k: .01, b: 10 }[n] || 1))); if (size < (kind === "loop" ? .03 : .1) || (kind !== "loop" && f.every(z => near({ ...z, a: 1 }, ONE)))) continue;
    names.add(name); out.push({ key: name, src, lic, kind, d: clamp(.55 + f.length * .07, .6, 1.3), f }); }
  return out;
}
// the same movement under another name isn't a new one
const sig = m => { const l = []; for (let i = 0; i <= 8; i++) { const z = pose(m, i / 8); l.push(z.x, z.y, z.sx * .5, z.sy * .5, z.r / 180, z.k / 60, z.a * .4); } return l; }, gap = (a, b) => Math.sqrt(a.reduce((s, v, i) => s + (v - b[i]) ** 2, 0) / a.length);
function called(m) {                              // a name in Tunisian made from what it does
  const e = m.kind === "out" ? m.f.at(-1) : m.f[0], big = n => Math.max(...m.f.map(z => z[n])) - Math.min(...m.f.map(z => z[n])), l = [m.kind === "in" ? "دخلة" : m.kind === "out" ? "خرجة" : big("x") > .015 && big("y") < .01 ? "هزّة يمين يسار" : big("y") > .015 && big("x") < .01 ? "نطّة في بلاصتو" : big("r") > 4 ? "تمايل" : big("sx") > .03 || big("sy") > .03 ? "نبضة" : big("a") > .3 ? "يشعل ويطفى" : "رعشة"];
  if (m.kind !== "loop") { if (Math.abs(e.x) > .06) l.push(m.kind === "out" ? e.x < 0 ? "لليسار" : "لليمين" : e.x < 0 ? "من اليسار" : "من اليمين"); if (Math.abs(e.y) > .06) l.push(m.kind === "out" ? e.y < 0 ? "للفوق" : "للوطا" : e.y < 0 ? "من الفوق" : "من اللوطا"); if (big("r") > 40) l.push("تدور"); if (e.sx > 1.3 || e.sy > 1.3) l.push(m.kind === "out" ? "تكبر" : "من كبيرة"); else if (Math.abs(e.sx) < .15 && Math.abs(e.sy) > .5) l.push("تتقلب بالعرض"); else if (Math.abs(e.sy) < .15 && Math.abs(e.sx) > .5) l.push("تتقلب بالطول"); else if (Math.abs(e.sx) < .75) l.push(m.kind === "out" ? "تصغر" : "تكبر"); if (big("k") > 10) l.push("مايلة"); if (big("b") > .008) l.push("بضباب"); if (m.f.length > 5) l.push("وتنطّ"); if (l.length === 1) l.push("بشويّة"); }
  return l.join(" ");
}
export const places = l => [...new Map(l.map(m => [m.src, `${m.src} (${m.lic})`])).values()];
const load = async (u, ms = 9000, most = 1.5e6) => { const r = await fetch(u, { signal: AbortSignal.timeout(ms) }); if (!r.ok) throw new Error("HTTP " + r.status); const t = await r.text(); if (t.length > most) throw new Error("too big"); return t; };
async function read(p, v, file) {                  // one package: its licence first, then its CSS
  const j = JSON.parse(await load(`${CDN}${p}@${v}/package.json`, 9000, 2e5)), lic = typeof j.license === "string" ? j.license : j.license?.type || j.licenses?.[0]?.type || ""; if (!FREE.test(lic)) return [];
  const own = p.split("/").pop().replace(/\.css$/, ""), css = s => typeof s === "string" && /\.css$/.test(s) ? s.replace(/^\.?\//, "") : null; for (const f of new Set([file, css(j.style), css(j.main), css(j.jsdelivr), css(j.unpkg), `dist/${own}.css`, `dist/${own}.min.css`, `${own}.css`, "dist/index.css", "dist/style.css"].filter(Boolean))) try { const l = parse(await load(`${CDN}${p}@${v}/${f}`), p, lic); if (l.length) return l; } catch {} return [];
}
// goes and learns: new movements that aren't like any known one, of different kinds -> { moves, from: [names of the places], looked }
export async function learn(n = 4, on = () => {}) {
  const s = get(), got = [], from = new Set(), sigs = [...s.seen, ...s.liked.map(sig)]; let looked = 0;
  const pickFrom = (l, p) => { const by = { in: [], loop: [], out: [] }; for (const m of l) by[m.kind].push(m); for (let turn = 0; got.length < n && turn < 90; turn++) { const k = ["in", "loop", "in", "out"][turn % 4], m = by[k].shift(); if (!m) { if (!by.in.length && !by.loop.length && !by.out.length) break; continue; } const g = sig(m); if (sigs.some(q => gap(q, g) < .1)) continue; sigs.push(g); let c = called(m), i = 2; const all = [...got, ...s.liked, ...s.wait]; while (all.some(q => q.n === c)) c = `${called(m)} ${i++}`; got.push({ n: c, ...m }); from.add(p); } return by.in.length + by.loop.length + by.out.length; };
  const go = async (p, v, f) => { looked++; on(p); let l = []; try { l = await read(p, v, f); } catch (e) { if (!/^HTTP 4/.test(e.message)) return; } const left = pickFrom(l, p); s.used[p] = left ? 1 : 2; (s.last ??= {})[p] = s.n = (s.n || 0) + 1; };
  const seeds = SEEDS.filter(([p]) => s.used[p] !== 2).sort((a, b) => (s.last?.[a[0]] || 0) - (s.last?.[b[0]] || 0)); for (const [p, v, f] of seeds) { if (got.length >= n) break; await go(p, v, f); }
  const end = Date.now() + 14000;                 // then the whole web's list of packages: five are read at the same time, and it stops when it takes long
  for (let q = 0; got.length < n && q < 3 && Date.now() < end; q++) {
    const at = s.q || 0; let l = []; try { l = JSON.parse(await load(`${NPM}${encodeURIComponent(ASK[at % ASK.length])}&size=40&from=${40 * Math.floor(at / ASK.length)}`, 9000, 3e6)).objects.map(o => o.package); } catch { break; }
    l = l.filter(k => !s.used[k.name] && FREE.test(k.license || "") && /^(@[\w.-]+\/)?[\w.-]+$/.test(k.name) && /^[\w.+-]+$/.test(k.version)); let i = 0;
    for (; i < l.length && got.length < n && Date.now() < end; i += 5) { const five = l.slice(i, i + 5); on(five[0].name); looked += five.length; const r = await Promise.all(five.map(k => read(k.name, k.version).catch(() => []))); five.forEach((k, j) => { s.used[k.name] = pickFrom(r[j], k.name) && got.length >= n ? 0 : 2; }); }
    if (i >= l.length) s.q = at + 1;
  }
  s.seen = sigs.slice(-400).map(g => g.map(v => +v.toFixed(2))); s.at = Date.now(); s.told = !got.length; s.wait = got.length ? got : s.wait; put(s); return { moves: got, from: [...from].map(p => `${p} (${got.find(m => m.src === p).lic})`), looked };
}
// ------------------------------------------------------------------ moving: where a thing is at the part p (0..1) of a movement, and on the canvas
const ease = x => x < .5 ? 2 * x * x : 1 - (2 - 2 * x) ** 2 / 2;
export function pose(m, p) { const f = m.f; if (p <= 0) return f[0]; if (p >= 1) return f.at(-1); const i = f.findIndex(z => z.p > p), a = f[i - 1], b = f[i], q = ease((p - a.p) / (b.p - a.p || 1)), o = {}; for (const n of NS) o[n] = a[n] + (b[n] - a[n]) * q; return o; }
// paint(g) is drawn moved. l = { in, out, loop }: its movements; u = seconds since it came, left = before it goes; cx, cy = its centre; S = the short side.
// A thing sets its own transparency while it is drawn, so one that is half there is drawn aside first
let side = null;
export function moved(g, l, u, left, cx, cy, S, paint) {
  const all = u + left, D = m => Math.min(m.d, all * .45); let z = null;
  if (l.in && u < D(l.in)) z = pose(l.in, u / D(l.in)); else if (l.out && left < D(l.out)) z = pose(l.out, 1 - left / D(l.out)); else if (l.loop) { const m = l.loop, t = (u - (l.in ? D(l.in) : 0)) % (m.d + 1.1); if (t < m.d) z = pose(m, t / m.d); }
  if (!z) return paint(g); if (z.a < .01 || Math.abs(z.sx) < .004 || Math.abs(z.sy) < .004) return;
  const put = k => { k.translate(cx + z.x * S, cy + z.y * S); k.rotate(z.r * Math.PI / 180); if (z.k) k.transform(1, 0, Math.tan(clamp(z.k, -80, 80) * Math.PI / 180), 1, 0, 0); k.scale(z.sx, z.sy); k.translate(-cx, -cy); paint(k); };
  if (z.a > .99 && z.b < .001) { g.save(); try { put(g); } finally { g.restore(); } return; }
  const c = side ??= document.createElement("canvas"), { width: W, height: H } = g.canvas; if (c.width !== W || c.height !== H) { c.width = W; c.height = H; } const k = c.getContext("2d"); k.setTransform(1, 0, 0, 1, 0, 0); k.clearRect(0, 0, W, H); k.save(); try { put(k); } finally { k.restore(); }
  g.save(); g.globalAlpha = z.a; if (z.b > .001) g.filter = `blur(${(z.b * S).toFixed(1)}px)`; g.drawImage(c, 0, 0); g.restore();
}
export const idOf = m => m.src + "/" + m.key, told = () => { const s = get(); s.told = true; put(s); }, untold = () => { const s = get(); return !s.told && s.wait.length ? s.wait : []; };
export const okMove = m => m && Array.isArray(m.f) && m.f.length > 1 && /^(in|out|loop)$/.test(m.kind);
