// 🧪 8.0 the inventor: an effect or a passage that doesn't exist is made. It is written as a small drawing program for the phone's own graphics chip: by the
// phone itself, out of parts that are put together after the person's words, and by the AI when it answers. A program is read before it runs (no endless
// work, nothing but the picture in its hands), tried on the person's own picture, measured, and only then shown. What is kept becomes a button.
import { FX, extra } from "./effects.js";
import { PASS, madeOf } from "./pass.js";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), el = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; };
const plain = s => String(s || "").toLowerCase().replace(/[\u064B-\u0652\u0640]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/[^\p{L}\p{N}\s]/gu, " ").replace(/\s+/g, " ").trim();
const kv = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };

// ------------------------------------------------------------------ reading a program before it runs
const HEAD = `#version 300 es
precision highp float; uniform sampler2D uA, uB; uniform vec2 uR; uniform float uT, uE, uS; in vec2 v; out vec4 o_;
vec2 in_(vec2 u) { return clamp(1. - abs(mod(u, 2.) - 1.), .001, .999); } vec3 tex(vec2 u) { return texture(uA, in_(u)).rgb; } vec3 from(vec2 u) { return texture(uB, in_(u)).rgb; } vec3 to(vec2 u) { return tex(u); }
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * noise(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
float lum(vec3 c) { return dot(c, vec3(.299, .587, .114)); } mat2 rot(float a) { float s = sin(a), c = cos(a); return mat2(c, -s, s, c); }
vec3 hsv(float h, float s, float b) { vec3 p = abs(fract(vec3(h) + vec3(0., 2. / 3., 1. / 3.)) * 6. - 3.); return b * mix(vec3(1.), clamp(p - 1., 0., 1.), s); }
`, FOOT = `
void main() { vec3 a = tex(v), c = fx(v, uT); if (any(isnan(c)) || any(isinf(c))) c = a; o_ = vec4(mix(a, clamp(c, 0., 1.), uE), 1.); }`;
// without its remarks (one pass, as the compiler reads them): what is read is exactly what runs
export const clean = code => String(code || "").replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, " ").trim();
const body = (c, i) => { while (/\s/.test(c[i])) i++; if (c[i] !== "{") { const e = c.indexOf(c.startsWith("for", i) ? ")" : ";", i); return c.startsWith("for", i) ? c.slice(i, e + 1) + body(c, e + 1) : c.slice(i, e + 1); } let n = 0, j = i; for (; j < c.length; j++) { if (c[j] === "{") n++; if (c[j] === "}" && !--n) break; } return c.slice(i, j + 1); };
// -> "" when it may run, else why not
export function check(code) {
  const c = clean(code); if (/\/[*/]/.test(c)) return "remarks"; if (c.length < 30 || c.length > 5000) return "size"; if (!/^[\x20-\x7e\s]*$/.test(c)) return "letters"; if (/[#\\`$@"']/.test(c)) return "signs";
  const w = c.match(/\b(?:while|do|goto|discard|uniform|layout|sampler\w*|texture\w*|texel\w*|image\w*|gl_\w+|out|inout|in|varying|attribute|buffer|struct|main|precision|invariant|uA|uB|o_|asm|atomic\w*)\b/); if (w) return "word " + w[0]; if (!/\bvec3\s+fx\s*\(\s*vec2\s+uv\s*,\s*float\s+[tp]\s*\)\s*\{/.test(c)) return "no fx";
  const all = c.match(/\bfor\b/g)?.length || 0, ok = [...c.matchAll(/\bfor\s*\(\s*int\s+(\w+)\s*=\s*(\d+)\s*;\s*\1\s*<=?\s*(\d+)\s*;\s*(?:\1\s*\+\+|\+\+\s*\1|\1\s*\+=\s*[1-9]\d*)\s*\)/g)]; if (ok.length !== all) return "loop"; if (all > 4 || ok.reduce((n, m) => n * Math.max(1, +m[3]), 1) > 900) return "too much work"; for (const m of ok) if (new RegExp(`\\b${m[1]}\\s*(?:[-+*/%&|^]?=(?!=)|<<=|>>=|--|\\+\\+)|(?:--|\\+\\+)\\s*${m[1]}\\b`).test(body(c, m.index + m[0].length))) return "loop"; let n = 0, deep = 0; for (const x of c) { if (x === "{") deep = Math.max(deep, ++n); if (x === "}") n--; if (n < 0) return "braces"; } return n ? "braces" : "";
}

// ------------------------------------------------------------------ the graphics chip
let G = null; const progs = new Map();
function chip() {
  if (G && !G.gl.isContextLost()) return G; if (G === false) return null; const cv = document.createElement("canvas"), gl = cv.getContext("webgl2", { alpha: false, antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: false }); if (!gl) { G = false; return null; } progs.clear();
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const T = [0, 1].map(i => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; }); return G = { cv, gl, T };
}
export const can = () => !!chip();
function cook(code) {
  const g = chip(); if (!g) return { bad: "no chip" }; if (progs.has(code)) return progs.get(code); const no = check(code); let r; if (no) r = { bad: no }; else {
    const gl = g.gl, sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }, V = sh(gl.VERTEX_SHADER, "#version 300 es\nlayout(location=0) in vec2 p; out vec2 v; void main(){ v = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }"), F = sh(gl.FRAGMENT_SHADER, HEAD + clean(code) + FOOT), p = gl.createProgram(); gl.attachShader(p, V); gl.attachShader(p, F); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { r = { bad: "compile", why: (gl.getShaderInfoLog(F) || gl.getProgramInfoLog(p) || "").replace(/\0/g, "").slice(0, 500) }; gl.deleteProgram(p); } else r = { p, u: Object.fromEntries(["uA", "uB", "uR", "uT", "uE", "uS"].map(n => [n, gl.getUniformLocation(p, n)])) }; gl.deleteShader(V); gl.deleteShader(F); }
  progs.set(code, r); if (progs.size > 24) { const [k, q] = progs.entries().next().value; if (q.p && k !== code) g.gl.deleteProgram(q.p); progs.delete(k); } return r;
}
// src: the picture now; b: the picture before (passages) -> a canvas, or null
function run(code, src, b, W, H, t, e, s) {
  const q = cook(code), g = chip(); if (!q.p) return null; const { gl, cv, T } = g, k = Math.min(1, 1920 / Math.max(W, H)), w = Math.max(2, Math.round(W * k)), h = Math.max(2, Math.round(H * k)); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } gl.viewport(0, 0, w, h); gl.useProgram(q.p); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T[0]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); if (b) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, T[1]); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, b); }
  gl.uniform1i(q.u.uA, 0); gl.uniform1i(q.u.uB, 1); gl.uniform2f(q.u.uR, w, h); gl.uniform1f(q.u.uT, t); gl.uniform1f(q.u.uE, e); gl.uniform1f(q.u.uS, s); gl.drawArrays(gl.TRIANGLES, 0, 3); return cv;
}

// ------------------------------------------------------------------ tried on a picture and measured
const small = document.createElement("canvas"); small.width = 40; small.height = 60; const dots = c => { const g = small.getContext("2d", { willReadFrequently: true }); g.drawImage(c, 0, 0, 40, 60); return g.getImageData(0, 0, 40, 60).data; };
const far = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) if (i % 4 < 3) s += Math.abs(a[i] - b[i]); return s / (a.length * .75); }, spread = a => { let m = 0, n = 0, q = 0; for (let i = 1; i < a.length; i += 4) { m += a[i]; n++; q += a[i] * a[i]; } m /= n; return Math.sqrt(Math.max(0, q / n - m * m)); };
// what the picture looks like after the same way through the chip, untouched: only what the program itself does is measured
const SAME = "vec3 fx(vec2 uv, float t) { return tex(uv); }";
export function trial(x, pic, other = null) {
  const q = cook(x.gl); if (!q.p) return { ok: false, why: q.bad, more: q.why || "" }; const W = 180, H = Math.round(180 * pic.height / pic.width) || 320, a = dots(run(SAME, pic, other || pic, W, H, 0, 1, .6) || pic); let act = 0, live = 0, last = null, flat = 0, some = 0; const ts = x.pass ? [.25, .5, .75] : [.35, .9, 1.7, 2.6];
  for (const t of ts) { const c = run(x.gl, pic, other || pic, W, H, t, 1, x.s ?? .6); if (!c) return { ok: false, why: "run" }; const d = dots(c); act = Math.max(act, far(a, d)); let n = 0; for (let i = 1; i < d.length; i += 4) if (Math.abs(a[i] - d[i]) > 26) n++; some = Math.max(some, n); if (last) live = Math.max(live, far(last, d)); if (spread(d) < 4 && spread(a) > 10) flat++; last = d; }
  if (x.pass) { const a0 = dots(run(x.gl, pic, other || pic, W, H, 0, 1, .6)), a1 = dots(run(x.gl, pic, other || pic, W, H, 1, 1, .6)); if (other && (far(a0, dots(other)) > 16 || far(a1, a) > 16)) return { ok: false, why: "ends" }; }
  const { gl } = chip(), px = new Uint8Array(4), t0 = performance.now(); for (let i = 0; i < 3; i++) { run(x.gl, pic, other || pic, 540, 960, 1 + i * .2, 1, .6); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); } const ms = (performance.now() - t0) / 3;
  if (flat > 1) return { ok: false, why: "flat" }; if (act < 2.2 && some < 7 && !x.pass) return { ok: false, why: "nothing" }; if (ms > 260) return { ok: false, why: "slow", ms }; return { ok: true, act: +act.toFixed(1), live: +live.toFixed(1), ms: Math.round(ms) };
}

// ------------------------------------------------------------------ the parts. n: how it is called, w: the words that bring it, c: the program; K = uS (strength)
const WARP = {
  wave: { n: "موج", w: "موج يتموج بحر رايه علم ريح يرقص", c: "uv.x += sin(uv.y * 14. + t * 3.2) * .022 * K; uv.y += cos(uv.x * 11. + t * 2.6) * .016 * K;" },
  ripple: { n: "دواير", w: "ماء ما مويه قطره بركه دواير حجره صدي", c: "{ vec2 q = (uv - .5) * vec2(A, 1.); float r = length(q); uv += normalize(q + 1e-4) * sin(r * 46. - t * 7.) * .016 * K * smoothstep(.75, .0, r); }" },
  swirl: { n: "زوبعة", w: "دوامه زوبعه يدور دوره اعصار دوخه سحر ساحر سحري", c: "{ vec2 q = uv - .5; q.x *= A; float r = length(q); q = rot(sin(t * 1.1) * 2.1 * K * smoothstep(.5, 0., r)) * q; q.x /= A; uv = q + .5; }" },
  bulge: { n: "كرة", w: "كره عين سمكه منفوخ بالون عدسه يكبر", c: "{ vec2 q = uv - .5; q.x *= A; float r = length(q), z = 1. - (.42 + .1 * sin(t * 2.4)) * K * smoothstep(.46, 0., r); uv = .5 + (uv - .5) * z; }" },
  melt: { n: "ذايب", w: "ذايب يذوب تذوب ذوبان شمع يسيل سايل عسل شكلاطه", c: "{ float k = fbm(vec2(uv.x * 9., 3.)); uv.y -= (.05 + .22 * k * k) * K * (.5 - .5 * cos(t * 1.3)) * smoothstep(0., .7, uv.y + .15); uv.x += (noise(vec2(uv.x * 22., uv.y * 3. - t * .5)) - .5) * .014 * K; }" },
  haze: { n: "سخانة", w: "سخانه حرار صحرا صهد نار لهيب جمر سراب شمس بركان", c: "uv += (vec2(noise(uv * vec2(11., 22.) + vec2(0., t * 3.4)), noise(uv * vec2(13., 19.) + vec2(5., t * 3.))) - .5) * .034 * K;" },
  kaleido: { n: "مرايا", w: "مرايا مرايات مرايه كاليدوسكوب زخرفه زليج هندسي نقش ورده", c: "{ vec2 q = uv - .5; q.x *= A; float r = length(q), a = atan(q.y, q.x) + t * .22, s = 6.2832 / 6.; a = abs(mod(a, s) - s * .5); q = vec2(cos(a), sin(a)) * r; uv = .5 + vec2(q.x / A, q.y) * .95; }" },
  glass: { n: "زجاج", w: "زجاج بلار كريستال مكسر مشقوق شظايا ديامون الماس جوهره", c: "{ vec2 q = uv * vec2(7. * A, 7.), i = floor(q), f = fract(q); float d = 9.; vec2 b = vec2(0.); for (int y = 0; y < 3; y++) for (int x = 0; x < 3; x++) { vec2 g = vec2(float(x) - 1., float(y) - 1.), o = vec2(hash(i + g), hash(i + g + 7.3)); o = .5 + .36 * sin(t * .9 + 6.28 * o); float e = length(g + o - f); if (e < d) { d = e; b = i + g; } } float h = hash(b); uv += (vec2(h, hash(b + 3.1)) - .5) * .085 * K; lit += (h - .5) * .16 + smoothstep(.55, .75, d) * .12; }" },
  slices: { n: "مقصوص", w: "مقصوص شرايح روبو روبوت تشويش خلل سيبر سايبر هاكر مستقبل رقمي ديجيتال الكتروني", c: "{ float q = floor(t * 9.), y = floor(uv.y * 26.); float h = hash(vec2(y, q)); if (h > .72) uv.x += (hash(vec2(y, q + 2.)) - .5) * .22 * K * step(.35, hash(vec2(q, 4.))); }" },
  quake: { n: "زلزال", w: "زلزال يرعش رعشه خوف رعب مرعب خطير انفجار حرب اكشن", c: "{ float q = floor(t * 18.); uv = .5 + (uv - .5) * (1. - .07 * K) + (vec2(hash(vec2(q, 1.)), hash(vec2(q, 2.))) - .5) * .06 * K; uv = (uv - .5) * rot((hash(vec2(q, 3.)) - .5) * .05 * K) + .5; }" },
  breath: { n: "نفس", w: "حلم حالم نوم هادي رومنسي حب يتنفس نفس رقيق ناعم", c: "uv = .5 + (uv - .5) * (1. - .09 * K * (.5 + .5 * sin(t * 1.6)));" },
  tunnel: { n: "نفق", w: "نفق فضا فضاء مجره كوكب نجوم سرعه طيران يطير صاروخ زمن", c: "{ vec2 q = uv - .5; q.x *= A; float r = length(q); float z = .5 + .5 * sin((log(r + .06) * .9 - t * .35) * 6.2832); uv = .5 + (uv - .5) * (1. - .34 * K * z * smoothstep(.06, .5, r)); lit -= .16 * z * smoothstep(.1, .6, r); }" },
  tiles: { n: "مربّعات", w: "مربعات فسيفساء بلاط ليغو لعبه بكسل بيكسل قديمه", c: "{ float n = mix(150., 46., K * (.6 + .4 * sin(t * 1.7))); vec2 g = vec2(n * A, n); uv = (floor(uv * g) + .5) / g; }" },
  bend: { n: "تلفزة", w: "تلفزه تلفزيون شاشه كاسيت قديم ريترو", c: "{ vec2 q = uv * 2. - 1.; q *= 1. + dot(q.yx, q.yx) * .075 * K; uv = q * .5 + .5; uv.x += sin(uv.y * 900. + t * 60.) * .0012 * K; uv.y += .012 * K * step(.985, sin(t * 2.3)); }" },
};
const TAKE = {
  plain: { n: "", w: "", c: "vec3 c = tex(uv);" },
  split: { n: "مقسوم الألوان", w: "تشويش خلل سيبر سايبر هاكر مستقبل نيون دي3 رقمي ثلاثي", c: "float q = .011 * K * (1. + .6 * sin(t * 5.)); vec3 c = vec3(tex(uv + vec2(q, 0.)).r, tex(uv).g, tex(uv - vec2(q, 0.)).b);" },
  rush: { n: "سريع", w: "سرعه سريع طيران يطير صاروخ انفجار فضا فضاء زمن حلم", c: "vec3 c = vec3(0.); for (int i = 0; i < 9; i++) c += tex(.5 + (uv - .5) * (1. - float(i) * .013 * K)); c /= 9.;" },
  neon: { n: "نيون", w: "نيون خطوط حواشي ليزر ضو تران سايبر سيبر مستقبل ليل", c: "vec2 e = 1.6 / uR; float gx = lum(tex(uv + vec2(e.x, 0.))) - lum(tex(uv - vec2(e.x, 0.))), gy = lum(tex(uv + vec2(0., e.y))) - lum(tex(uv - vec2(0., e.y))); float g0 = clamp(length(vec2(gx, gy)) * 5.5, 0., 1.); vec3 c = tex(uv) * mix(1., .3, K) + hsv(uv.y * .35 + t * .08 + HUE, .75, 1.) * g0 * 1.3 * K;" },
  soft: { n: "حالم", w: "حلم حالم رومنسي حب ناعم ملاك جنه غيم سحاب بخور", c: "vec3 c = tex(uv), b0 = vec3(0.); for (int i = 0; i < 12; i++) { float a = float(i) * 2.4; b0 += tex(uv + vec2(cos(a), sin(a) * A) * .0021 * sqrt(float(i) + 1.) * 3.2); } b0 /= 12.; c = mix(c, 1. - (1. - c) * (1. - b0 * .75), .8 * K);" },
  dotsy: { n: "منقّط", w: "منقط نقاط كوميكس مجله جريده بوب ارت", c: "vec3 c; { vec2 q = rot(.5) * (uv * vec2(A, 1.)) * 88.; vec2 f = fract(q) - .5; vec2 m = (rot(-.5) * ((floor(q) + .5) / 88.)) / vec2(A, 1.); vec3 b0 = tex(m); float r = sqrt(1. - lum(b0)) * .72; c = mix(tex(uv), mix(vec3(1., .98, .92), b0 * .8, smoothstep(r + .06, r - .06, length(f))), .85 * K); }" },
  ink: { n: "مرسوم", w: "رسم مرسوم كرتون انيمي قلم حبر لوحه كوميكس مانغا", c: "vec2 e = 1.8 / uR; vec3 c = tex(uv); float g0 = length(vec2(lum(tex(uv + vec2(e.x, 0.))) - lum(tex(uv - vec2(e.x, 0.))), lum(tex(uv + vec2(0., e.y))) - lum(tex(uv - vec2(0., e.y))))); float l0 = lum(c), l1 = floor(l0 * 5. + .5) / 5.; vec3 z = c * (l1 + .06) / (l0 + .06); z = mix(vec3(lum(z)), z, 1.4); c = mix(c, z * (1. - smoothstep(.08, .22, g0 + (noise(uv * 90. + floor(t * 7.)) - .5) * .05)), K);" },
  trail: { n: "أشباح", w: "شبح اشباح ارواح ظل ظلال خيال رعب مرعب ليل زمن", c: "vec3 c = tex(uv); for (int i = 1; i < 6; i++) { float q = float(i); vec2 d = vec2(sin(t * 1.3 + q), cos(t * 1.1 + q)) * .012 * q * K; c = max(c, tex(uv + d) * (1. - q * .16)); }" },
};
const TONE = {
  none: { n: "", w: "", c: "" },
  gold: { n: "ذهبي", w: "ذهب ذهبي فخم ملكي غالي عرس لوكس قصر", c: "{ float l = lum(c); c = mix(c, mix(vec3(.10, .05, .01), mix(vec3(.86, .58, .16), vec3(1., .95, .74), smoothstep(.5, 1., l)), smoothstep(0., .62, l)), .82 * K); }" },
  ice: { n: "ثلجي", w: "ثلج برد بارد جليد شتا قطب ماء بحر ازرق كريستال", c: "{ float l = lum(c); c = mix(c, mix(vec3(.02, .10, .24), vec3(.82, .96, 1.), smoothstep(.02, .9, l)), .7 * K); }" },
  ember: { n: "ناري", w: "نار ناري لهيب جمر بركان شمس غضب احمر جهنم سخانه", c: "{ float l = lum(c); c = mix(c, mix(vec3(.10, .01, .02), mix(vec3(.93, .24, .05), vec3(1., .87, .42), smoothstep(.42, .95, l)), smoothstep(.03, .6, l)), .74 * K); }" },
  violet: { n: "بنفسجي", w: "سحر سحري بنفسجي موف فضا فضاء مجره ليل غموض غامض", c: "{ float l = lum(c); c = mix(c, mix(vec3(.05, .02, .17), mix(vec3(.55, .22, .86), vec3(1., .78, .95), smoothstep(.45, 1., l)), smoothstep(0., .65, l)), .72 * K); }" },
  candy: { n: "حلوى", w: "حلوه حلوي سكر بنات وردي فرحان صغار باربي ربيع", c: "{ float l = lum(c); vec3 q = mix(vec3(1., .42, .68), vec3(.44, .84, 1.), smoothstep(.0, 1., uv.y + .2 * sin(t * .7 + uv.x * 3.))); c = mix(c, 1. - (1. - c) * (1. - q * .55 * (.4 + l)), .8 * K); }" },
  heat: { far: 1, n: "حراري", w: "حراري تيرمال اشعه وحش بريداتور", c: "{ float l = lum(c); c = mix(c, hsv(.72 - .72 * l, 1., .35 + .75 * l), K); }" },
  night: { far: 1, n: "كاميرا ليل", w: "كاميرا ليليه جيش عسكر مراقبه رعب مرعب خوف سري", c: "{ float l = lum(c) * 1.5; c = mix(c, vec3(.12, 1., .32) * l + (hash(uv * uR + t) - .5) * .14, .85 * K); }" },
  rainbow: { far: 1, n: "قوس قزح", w: "قوس قزح الوان ملون فرحان حفله ديسكو ربيع بهجه", c: "{ float l = lum(c); c = mix(c, hsv(uv.x * .35 + uv.y * .5 - t * .22, .62, .3 + .85 * l), .62 * K); }" },
  old: { n: "قديم", w: "قديم زمان ذكريات ريترو فينتاج نوستالجيا كاسيت", c: "{ float l = lum(c); c = mix(c, mix(vec3(.16, .09, .05), vec3(1., .93, .78), l), .7 * K) + (hash(uv * uR + floor(t * 14.)) - .5) * .09 * K; }" },
  noir: { n: "أبيض وأكحل", w: "ابيض اكحل نوار درام حزين حزن سينما مطر", c: "{ float l = smoothstep(.05, .85, lum(c)); c = mix(c, vec3(l), K); }" },
  mint: { n: "طبيعي", w: "طبيعه اخضر غابه شجر زيتون نعناع ربيع", c: "{ float l = lum(c); c = mix(c, mix(vec3(.01, .11, .08), vec3(.93, 1., .8), smoothstep(0., .95, l)), .5 * K); }" },
};
const LIGHT = {
  none: { n: "", w: "", c: "" },
  sparkle: { n: "يلمع", w: "يلمع لمعه بريق جواهر ديامون الماس ذهب فخم عرس نجوم سحر", c: "{ vec2 q = uv0 * vec2(A, 1.) * 11., i = floor(q), f = fract(q) - .5; float h = hash(i); vec2 d = f - (vec2(hash(i + 1.7), hash(i + 5.1)) - .5) * .6; float a = pow(max(0., sin(t * (1.2 + h * 2.4) + h * 40.)), 7.), s = a * step(.42, h); c += vec3(1., .95, .82) * s * K * 1.5 * (exp(-abs(d.x) * 42.) * smoothstep(.42, 0., abs(d.y)) + exp(-abs(d.y) * 42.) * smoothstep(.42, 0., abs(d.x)) + .8 * exp(-length(d) * 17.)); }" },
  rays: { n: "بأشعّة", w: "شمس اشعه شعاع نور ملاك جنه سماء فجر امل مسجد", c: "{ vec2 q = uv0 - vec2(.5 + .22 * sin(t * .3), -.12); float a = atan(q.x, q.y); float r = noise(vec2(a * 9., t * .55)) * .6 + noise(vec2(a * 23., -t * .4)) * .4; c += vec3(1., .86, .6) * smoothstep(.42, .95, r) * exp(-length(q) * 1.15) * 1.15 * K; }" },
  caustic: { n: "تحت الماء", w: "ماء مويه بحر تحت غطس مسبح حوت سمك قاع", c: "{ vec2 q = uv0 * vec2(A, 1.) * 5.; float s = 0.; for (int i = 0; i < 3; i++) { float z = float(i); q += vec2(sin(q.y * 1.7 + t * .9 + z), cos(q.x * 1.5 - t * .8 + z)) * .55; s += 1. / (abs(sin(q.x + q.y + z)) * 15. + .6); } c = c * mix(vec3(1.), vec3(.55, .88, 1.), .7 * K) + vec3(.55, .95, 1.) * s * .22 * K; }" },
  aurora: { n: "شفق", w: "شفق فضا فضاء ليل حلم سماء مجره شمال سحر قطب", c: "{ float s = 0.; for (int i = 0; i < 3; i++) { float z = float(i), y = .12 + z * .09 + .09 * sin(uv0.x * (3. + z) + t * (.5 + z * .2)) + .07 * fbm(vec2(uv0.x * 4. + z * 3., t * .35)); s += exp(-abs(uv0.y - y) * (13. - z * 2.)) * (.5 + .5 * noise(vec2(uv0.x * 28., t + z * 9.))); } c += mix(vec3(.12, 1., .62), vec3(.62, .3, 1.), clamp(uv0.y * 2.1, 0., 1.)) * s * .4 * K * smoothstep(.62, .1, uv0.y); }" },
  firefly: { n: "بضوّ طاير", w: "فراشات فراشه يراع سحر سحري غابه خرافه حكايه جنيه ليل", c: "for (int i = 0; i < 16; i++) { float z = float(i), h = hash(vec2(z, 2.)); vec2 p = vec2(fract(h + .06 * sin(t * (.5 + h) + z)), fract(hash(vec2(z, 5.)) - t * (.02 + .05 * h))); vec2 d = (uv0 - p) * vec2(A, 1.); c += mix(vec3(1., .85, .35), vec3(.55, 1., .5), h) * .00042 / (dot(d, d) + .00016) * (.35 + .65 * sin(t * 2.3 + z * 1.9)) * .4 * K; }" },
  veins: { n: "بالكهرباء", w: "كهربا كهرباء برق صاعقه طاقه قوه بطل سوبر رعد", c: "{ float f = fbm(vec2(uv0.x * 3.4 + t * .8, uv0.y * 5.2 - t * 1.7)) - fbm(vec2(uv0.x * 5. - t, uv0.y * 3.6 + 9.)); float l = .0075 / (abs(f) + .004), on = .35 + .65 * step(.4, hash(vec2(floor(t * 11.), 3.))); c += vec3(.45, .72, 1.) * min(l, 2.4) * .85 * on * K; }" },
  mist: { n: "بالضباب", w: "ضباب دخان غيم سحاب بخار غموض غامض خوف رعب فجر", c: "{ float f = fbm(uv0 * vec2(2.4, 3.6) + vec2(t * .16, -t * .05) + fbm(uv0 * 3.1 - t * .08)); c = mix(c, vec3(.82, .87, .94), smoothstep(.32, .85, f) * .78 * K); }" },
  scan: { n: "بالخطوط", w: "شاشه تلفزه هولوغرام مستقبل روبو روبوت سيبر سايبر هاكر رقمي كاسيت", c: "c *= 1. - .26 * K * (.5 + .5 * sin(uv0.y * 900.)); c += vec3(.25, .85, 1.) * K * .22 * smoothstep(.035, 0., abs(fract(uv0.y * .5 - t * .22) - .5) * .5);" },
  gridy: { n: "بالشبكة", w: "شبكه ثمانينات تران ريترو نيون مستقبل العاب جيمر", c: "{ float y = max(0., uv0.y - .62) / .38; if (y > 0.) { vec2 q = vec2((uv0.x - .5) / (.16 + y * .9) * 6., 1.6 / (y + .08) + t * 1.5); vec2 f = abs(fract(q) - .5); float l = smoothstep(.06, 0., .5 - max(f.x, f.y)); c = mix(c, vec3(.09, .01, .16), .55 * K * smoothstep(0., .15, y)) + vec3(1., .25, .82) * l * K * smoothstep(0., .25, y); } }" },
  bubbles: { n: "بالفقاعات", w: "فقاعات بالون صابون ماء بحر صغار فرحان حلوي حوت", c: "for (int i = 0; i < 14; i++) { float z = float(i), h = hash(vec2(z, 8.)), r = .018 + .045 * h; vec2 p = vec2(hash(vec2(z, 3.)) + .03 * sin(t + z), 1.15 - fract(h * 7. + t * (.07 + .1 * h)) * 1.35), d = (uv0 - p) * vec2(A, 1.); float q = length(d) / r; c += K * (hsv(h + q * .4, .45, 1.) * smoothstep(.25, 0., abs(q - .9)) * .5 + vec3(1.) * smoothstep(.22, 0., length(d / r - vec2(-.35, -.4))) * .8); }" },
  dust: { n: "بالنجوم", w: "فضا فضاء نجوم مجره كون ليل سما رمضان قمر", c: "for (int l = 0; l < 3; l++) { float z = float(l) + 1.; vec2 q = (uv0 - .5) * vec2(A, 1.) * (9. + z * 7.) / (1. + fract(t * .05 * z)) + z * 13., i = floor(q), f = fract(q) - .5; float h = hash(i); c += vec3(.85, .92, 1.) * step(.66, h) * 1.5 * smoothstep(.2, 0., length(f - (vec2(hash(i + 2.), hash(i + 4.)) - .5) * .7)) * (.4 + .6 * sin(t * 3. + h * 50.)) * K; }" },
};
const WHERE = { all: { n: "", w: "", c: "" }, edge: { n: "", w: "حواشي اطراف اطار", c: "c = mix(c0, c, smoothstep(.22, .62, length((uv0 - .5) * vec2(1., .8))));" }, beat: { n: "على الدقّة", w: "ايقاع موسيقي دقه بيت شطيح رقص حفله ديسكو", c: "c = mix(c0, c, .25 + .75 * pow(1. - fract(t * 2.), 1.6));" }, sweep: { n: "يتعدّى", w: "يتعدي يمشي ليزر سكانر", c: "{ float x = fract(t * .33) * 1.5 - .25; float w0 = uv0.x + (uv0.y - .5) * .25; c = mix(c0, c, smoothstep(x, x - .02, w0)); c += vec3(1., .95, .85) * smoothstep(.02, 0., abs(w0 - x)) * .8; }" } };
// passages: how the second picture comes (m: 0 the picture before, 1 the picture after), and what the line between them does
const COME = {
  burn: { n: "حريق", w: "نار حريق ورقه يحرق", c: "float f = fbm(uv * vec2(5., 7.)) * .8 + .1; float m = smoothstep(f - .02, f + .02, p * 1.1 - .05), e = smoothstep(.09, 0., abs(f - (p * 1.1 - .05))) * step(.001, p) * step(p, .999);", l: "vec3(1., .5, .12)" },
  drops: { n: "ماء", w: "ماء بحر موج قطره", c: "vec2 q = (uv - .5) * vec2(A, 1.); float r = length(q); float w0 = p * 1.25 - r; uv += normalize(q + 1e-4) * sin(r * 40. - p * 22.) * .03 * smoothstep(.3, 0., abs(w0)) * sin(p * 3.1416); float m = smoothstep(-.02, .05, w0), e = smoothstep(.05, 0., abs(w0)) * .4 * step(p, .98);", l: "vec3(.7, .93, 1.)" },
  storm: { n: "زوبعة", w: "دوامه زوبعه يدور سحر", c: "{ vec2 q = uv - .5; q.x *= A; float r = length(q); q = rot(sin(p * 3.1416) * 5. * (1. - r)) * q; q.x /= A; uv = q + .5; } float m = smoothstep(.4, .6, p), e = 0.;", l: "vec3(1.)" },
  smash: { n: "زجاج", w: "زجاج مكسر شظايا انفجار", c: "vec2 g = floor(uv * vec2(9. * A, 9.) + (noise(uv * 6.) - .5) * 1.6); float h = hash(g), u = clamp(p * 1.9 - h * .9, 0., 1.); vec2 uvb = uv + (vec2(hash(g + 1.), hash(g + 2.)) - .5) * u * .35; float m = smoothstep(.45, .55, u), e = smoothstep(.5, 0., abs(u - .5)) * .22 * step(.02, p) * step(p, .98); uv = mix(uv, uvb, (1. - m));", l: "vec3(.85, .95, 1.)" },
  fly: { n: "طيران", w: "سرعه طيران صاروخ فضا زمن خطفه", c: "float z = sin(p * 3.1416); uv = .5 + (uv - .5) * (1. - .55 * z * z * (p < .5 ? 1. : -.6)); uv = clamp(uv, 0., 1.); float m = smoothstep(.42, .58, p), e = z * z * z * .3;", l: "vec3(1., .96, .88)" },
  curtain: { n: "ستار", w: "ستار مسرح باب شرايط", c: "float k = floor(uv.x * 9.), u = clamp(p * 1.7 - hash(vec2(k, 3.)) * .7, 0., 1.); u = u * u * (3. - 2. * u); float m = step(1. - uv.y, u), e = smoothstep(.02, 0., abs(1. - uv.y - u)) * .7 * step(.01, p) * step(p, .99);", l: "vec3(1., .85, .4)" },
  magic: { n: "سحر", w: "سحر سحري نجوم حلم فراشات لمعه", c: "float f = fbm(uv * 3.2 + p) * .7 + .15; float x = p * 1.35 - .17 - f + (uv.y - .5) * -.2; float m = smoothstep(-.03, .03, x + (p > .97 ? 1. : 0.) - (p < .03 ? 1. : 0.)), e = smoothstep(.12, 0., abs(x)) * (.4 + 1.6 * step(.9, hash(floor(uv * vec2(90. * A, 90.)) + floor(p * 24.)))) * step(.02, p) * step(p, .98);", l: "vec3(.95, .75, 1.)" },
};
const LINE = { none: { n: "", w: "", c: "" }, fire: { n: "ناري", w: "نار حريق جمر لهب شمس", c: "L = vec3(1., .42, .1);" }, gold: { n: "ذهبي", w: "ذهب ذهبي فخم عرس", c: "L = vec3(1., .78, .3);" }, ice: { n: "ثلجي", w: "ثلج برد جليد ازرق", c: "L = vec3(.6, .9, 1.);" }, pink: { n: "وردي", w: "حب وردي رومنسي بنات", c: "L = vec3(1., .45, .75);" }, acid: { n: "نيون", w: "نيون ليزر مستقبل", c: "L = vec3(.35, 1., .6);" }, dark: { n: "أكحل", w: "رعب ليل اكحل", c: "L = vec3(-.6);" } };

// ------------------------------------------------------------------ putting them together
const TASTE = "made_taste", likes = () => kv(TASTE, {}); export function learn(x, by) { if (!x?.of) return; const t = likes(); for (const k of x.of) t[k] = clamp((t[k] || 0) + by, -4, 6); put(TASTE, t); }
const rnd = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, hash = s => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619); return h >>> 0; };
const root = w => w.replace(/^(?:و|ب|ك|ف)?(?:ال|لل)/, "").replace(/^(?:كال|بال)/, "");
// how much each part answers the words; what the person liked before weighs a little
function weigh(set, ws, kind, R, wild) { const t = likes(); return Object.entries(set).map(([k, x]) => { const W = x.w.split(" "); let s = x.far ? -1.4 : 0; const N = plain(x.n).split(" ").map(root); for (const w of ws) { if (w.length > 1 && N.includes(w)) s += 3; if (w.length > 1 && W.some(q => q === w || w.length > 3 && q.length > 3 && (q.startsWith(w) || w.startsWith(q)))) s += 3; } return { k, x, hit: Math.max(0, s), s: s + (t[kind + k] || 0) * .35 + R() * wild }; }).sort((a, b) => b.s - a.s); }
const come = (c, l) => `vec3 fx(vec2 uv, float p) { float A = uR.x / uR.y; vec3 L = ${COME[c].l}; ${LINE[l].c} ${COME[c].c} vec3 a = from(uv), b = to(uv); return mix(a, b, m) + L * e; }`;
const build = (w, k, t, l, m, hue) => `vec3 fx(vec2 uv, float t) { float A = uR.x / uR.y, K = .35 + .9 * uS, lit = 0., HUE = ${hue.toFixed(2)}; vec2 uv0 = uv; vec3 c0 = tex(uv); ${w ? WARP[w].c : ""} ${TAKE[k].c} c += lit * K; ${TONE[t].c} ${LIGHT[l].c} ${WHERE[m].c} return c; }`;
export function invent(text, o = {}) {
  const ws = plain(text).split(" ").map(root), R = rnd(o.seed ?? hash(plain(text)) + (o.turn || 0) * 7919), used = new Set(o.not || []), out = []; let guard = 0;
  while (out.length < (o.n || 3) && guard++ < 60) {
    const i = out.length, wild = .8 + i * 1.6 + guard * .12; let x; if (o.pass) { const cs = weigh(COME, ws, "c", R, wild), c = cs.find(q => !out.some(y => y.of[0] === "c" + q.k)) || cs[0], l = weigh(LINE, ws, "l", R, wild * .8)[0]; x = { pass: 1, n: [c.x.n, l.x.n].filter(Boolean).join(" "), of: ["c" + c.k, "l" + l.k], gl: come(c.k, l.k) }; }
    else {
      const w = weigh(WARP, ws, "w", R, wild), k = weigh(TAKE, ws, "k", R, wild), t = weigh(TONE, ws, "t", R, wild), l = weigh(LIGHT, ws, "g", R, wild), m = weigh(WHERE, ws, "m", R, 0), any = [w, k, t, l].some(q => q[0].hit); const need = q => q[0].hit || (o.tone ? false : R() < (any ? .3 : .62)); let W = o.tone ? null : need(w) ? w[0] : null, K = o.tone ? k.find(q => q.k === "plain") : need(k) ? k[0] : k.find(q => q.k === "plain"), T1 = need(t) || o.tone ? t.find(q => q.k !== "none") : t.find(q => q.k === "none"), L1 = o.tone ? l.find(q => q.k === "none") : need(l) ? l[0] : l.find(q => q.k === "none"); const M = m[0].hit ? m[0] : m.find(q => q.k === "all");
      if (!W && K.k === "plain" && T1.k === "none" && L1.k === "none") W = w[0]; if ([W, K.k !== "plain", T1.k !== "none", L1.k !== "none", M.k !== "all"].filter(Boolean).length > 4) continue; const nm = (W ? W.x.n : K.x.n || T1.x.n || "ضوّ") + (T1.x.n && (W || K.x.n) ? " " + T1.x.n : "") + (L1.x.n ? " " + L1.x.n : K.x.n && W ? " " + K.x.n : "");
      x = { n: nm.replace(/\s+/g, " ").trim().slice(0, 34), of: [W && "w" + W.k, K.k !== "plain" && "k" + K.k, T1.k !== "none" && "t" + T1.k, L1.k !== "none" && "g" + L1.k, M.k !== "all" && "m" + M.k].filter(Boolean), gl: build(W?.k, K.k, T1.k, L1.k, M.k, R() * .9) };
    }
    const key = x.of.join(); if (used.has(key)) continue; used.add(key); out.push({ ...x, key, d: 0, w: [...new Set([...plain(text).split(" "), ...plain(x.n).split(" ")])].filter(w => w.length > 2).slice(0, 8).join(" ") });
  } return out;
}

// ------------------------------------------------------------------ what was kept: buttons of the person's own
const BOX = "made_v1", MOST = 40; export const mine = () => kv(BOX, []).filter(x => x?.id && x.gl);
export function setUp(l) { for (const x of l || []) if (x?.id && /^mk\w{1,24}$/.test(x.id) && !check(x.gl)) { const n = String(x.n || "اختراع").slice(0, 34); if (x.pass) { PASS[x.id] = n; madeOf[x.id] = (B, A, e, W, H) => run(x.gl, B, A, W, H, e, 1, .6); } else { FX[x.id] = { n, d: x.d || 0, w: x.w || "", made: 1 }; extra[x.id] = (g, W, H, t, k, e) => { const c = run(x.gl, g.canvas, null, W, H, t, e, k); if (c) g.drawImage(c, 0, 0, W, H); }; } } }
export const plainOf = x => ({ id: x.id, n: x.n, gl: x.gl, ...(x.pass && { pass: 1 }), ...(x.w && { w: x.w }), ...(x.of && { of: x.of }) });
export function keep(x) { const l = mine(), old = l.find(q => q.gl === x.gl); if (old) { x.id = old.id; setUp([old]); return old; } x.id ??= "mk" + Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36); put(BOX, [{ ...plainOf(x), at: Date.now() }, ...l].slice(0, MOST)); setUp([x]); return x; }
export function drop(id) { const x = mine().find(q => q.id === id); put(BOX, mine().filter(q => q.id !== id)); if (x) learn(x, -1); return x; }
// one that came by itself and was never used: it goes without a word about taste (js/grown.js)
export function forget(id) { put(BOX, mine().filter(q => q.id !== id)); delete FX[id]; delete PASS[id]; delete extra[id]; delete madeOf[id]; }
export function rename(id, n) { put(BOX, mine().map(q => q.id === id ? { ...q, n: String(n).slice(0, 34) } : q)); setUp(mine()); }
// one a day, by itself, after what the person likes: it waits at the top of the effects
export function today() { const day = Math.floor(Date.now() / 864e5), had = mine().map(x => x.of?.join()).filter(Boolean); return { ...invent("", { seed: day * 977 + 13, n: 1, not: had })[0], day }; }
setUp(mine());

// ------------------------------------------------------------------ what the words ask for
const VERB = "(?:اخترع|اخترعلي|اخترعلنا|ابتكر|ابتكرلي|اخلق|اخلقلي|خلقلي|invente|invent|create|creer|اصنع|اصنعلي|اعمل|اعملي|اعمللي|خدملي|زيد|زيدلي|زيدني|حط|حطلي|ركب|هات|هاتلي|جرب|جربلي|نحب)", THING = "(?:ال)?(?:مؤثر|موثر|موءثر|اثر|تاثير|ايفي|افي|effet|effect|fx|فلتر|filter|filtre)(?:ات)?", PASSW = "(?:ال)?(?:دخله|دخلات|انتقال|نقله|ترانزيسيون|transition|ترانزيشن)", TONEW = "(?:ال)?(?:لون|الوان|لوك|look|ستيل|style)";
// -> { text, pass, tone } or null. known: does an effect of that name exist already?
// said that it must be a new one
export function firm(text) { const k = plain(text).replace(/^(?:باهي |ايا |يلا |و |تنجم |ممكن )+/, ""); return /^(?:اخترع|اخترعلي|اخترعلنا|ابتكر|ابتكرلي|اخلق|اخلقلي|خلقلي|invente|invent)(?: |$)/.test(k) || /(?:^| )(?:جديد|جديده|من عندك|من مخك|من راسك|ما شافو حد|ما شافها حد|ما ثماش كيفو|ما ثماش كيفها|موش موجود|موش موجوده|خارج عل العاده|غريب|غريبه|مجنون|مجنونه)(?: |$)/.test(k); }
export function asks(text, known = () => false) {
  const k = plain(text).replace(/^(?:باهي |ايا |يلا |و |تنجم |ممكن )+/, ""), inv = firm(text);
  if (/(?:فكره|افكار|سكريبت|سيناريو|قصه|حكايه|كلام|نص|عنوان|تصويره|صوره|تصاور|شخصيه|لوغو|اسم|موسيقي|غنايه|صوت|موشن|انيميشن|animation|motion|فيديو (?:علي|عن|جديد)|برومت|زر|بوتون|اداه|مهاره|skill)(?: |$)/.test(k) && !new RegExp(`(?:^| )(?:${THING}|${PASSW})(?: |$)`).test(k)) return null;
  const m = k.match(new RegExp(`^${VERB}(?: (?:لي|لنا|معايا))? ?(?:(${THING})|(${PASSW})|(${TONEW}))?(?: (.*))?$`)); if (!m) return null; const rest = (m[4] || "").replace(/^(?:متاع|كيما|كيف|بحال|يشبه|تشبه|فيه|فيها|يعمل|تعمل|يولي|من|ب)(?: |$)/, "").replace(/(?:^| )(?:جديد|جديده|من عندك|من مخك|من راسك|ما شافو حد|ما شافها حد|واحد|وحده|حاجه|شي|للفيديو|في الفيديو|علي الفيديو|بين المقاطع|بين التصاور)(?= |$)/g, " ").replace(/\s+/g, " ").trim();
  if (m[1]) return inv || rest && !known(rest) ? { text: rest } : null; if (m[2]) return inv || rest && !known(rest) ? { text: rest, pass: 1 } : null; if (m[3]) return inv ? { text: rest, tone: 1 } : null; return /^(?:اخترع|ابتكر|invente|invent)/.test(k) && !/^(?:و ?)?(?:اش|شنوه)/.test(rest) ? { text: rest } : null;
}

// ------------------------------------------------------------------ shown in the talk: each one moves on the person's own picture
let raf = 0, tiles = [];
export function show(ag, l, pic, other, use) { const box = el("div", "", "inv"); ag.put(box); add(ag, box, l, pic, other, use); ag.hold?.(box); return box; }
export function add(ag, box, l, pic, other, use) {
  for (const x of l) { const b = el("button"), c = document.createElement("canvas"); c.width = 132; c.height = Math.round(132 * pic.height / pic.width); b.append(c, el("span", x.n)); if (x.ai) b.classList.add("ai"); b.type = "button"; b.onclick = () => use(x, b); box.append(b); tiles.push({ x, c, pic, other, t0: performance.now() }); }
  if (!raf) { let last = 0; const go = now => { tiles = tiles.filter(q => q.c.isConnected); if (!tiles.length) { raf = 0; return; } raf = requestAnimationFrame(go); if (now - last < 66 || document.hidden) return; last = now; for (const q of tiles) { if (!q.c.offsetParent) continue; const u = (now - q.t0) / 1000, e = q.x.pass ? clamp((u % 2.2) / 1.1 - .3, 0, 1) : u, r = run(q.x.gl, q.pic, q.other || q.pic, q.c.width * 1.5, q.c.height * 1.5, e, 1, q.x.s ?? .6), g = q.c.getContext("2d"); if (r) g.drawImage(r, 0, 0, q.c.width, q.c.height); } }; raf = requestAnimationFrame(go); }
}
// every part alone (for the tests)
export const parts = pass => pass ? Object.keys(COME).map(k => ({ n: COME[k].n, of: ["c" + k], pass: 1, gl: come(k, "none") })) : [["w", WARP], ["k", TAKE], ["t", TONE], ["g", LIGHT], ["m", WHERE]].flatMap(([a, S]) => Object.keys(S).filter(k => S[k].c && k !== "plain").map(k => ({ n: S[k].n || k, of: [a + k], gl: build(a === "w" ? k : "", a === "k" ? k : "plain", a === "t" ? k : a === "m" ? "gold" : "none", a === "g" ? k : "none", a === "m" ? k : "all", .3) })));
export const draw = (x, src, other, W, H, t, s = .6) => run(x.gl, src, other, W, H, t, 1, s);
