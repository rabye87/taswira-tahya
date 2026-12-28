// 🎨 9.0 the colours as they are worked by hand: warm or cold, the lights and the shadows one by one, sharp, faded, the file of a look (.cube) that others
// made, and the green sheet that is taken away. All of it in one pass on the phone's chip, while it plays and when the file is made. Light, contrast and
// strength of colour stay where they were (a filter of the canvas): a phone without this chip still has those three.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const KNOBS = { b: ["ضوّ", .5, 1.5, 1], c: ["تباين", .5, 1.5, 1], s: ["لون", 0, 2, 1], w: ["سخونة", -1, 1, 0], g: ["صبغة", -1, 1, 0], hi: ["الضوّ القوي", -1, 1, 0], sh: ["الظلّ", -1, 1, 0], x: ["حدّة", 0, 1, 0], f: ["باهت", 0, 1, 0], v: ["إطار غامق", 0, 1, 0], n: ["حبيبات", 0, 1, 0] };
const CHIP = ["w", "g", "hi", "sh", "x", "f"];
// what is written down: only what isn't as at first; nothing at all when everything is
export function tidy(a) { const o = { b: a.b ?? 1, c: a.c ?? 1, s: a.s ?? 1 }; for (const k of [...CHIP, "v", "n"]) if (Math.abs(a[k] || 0) > .004) o[k] = Math.round(a[k] * 1000) / 1000; return Object.keys(o).length === 3 && [o.b, o.c, o.s].every(v => Math.abs(v - 1) < .004) ? undefined : o; }
export const asks = c => !!(c.key || c.lut || c.adj && CHIP.some(k => Math.abs(c.adj[k] || 0) > .004));

const CODE = `#version 300 es
precision highp float; precision highp sampler3D; uniform sampler2D uA; uniform sampler3D uL; uniform vec2 uS; uniform vec4 uT; uniform vec4 uF; uniform vec3 uC; uniform vec4 uK; in vec2 v; out vec4 o;
vec2 cc(vec3 c) { return vec2(-.168736 * c.r - .331264 * c.g + .5 * c.b, .5 * c.r - .418688 * c.g - .081312 * c.b); }
vec3 P(vec2 d) { return texture(uA, v + d / uS).rgb; }
void main() {
  vec3 c = texture(uA, v).rgb; float al = 1.;
  if (uK.w > .5) {
    vec3 q = (c * 2. + P(vec2(1.2, 0.)) + P(vec2(-1.2, 0.)) + P(vec2(0., 1.2)) + P(vec2(0., -1.2))) / 6.; vec2 k = cc(uC), m = cc(q); float far = distance(m, k), dark = smoothstep(.02, .14, dot(q, vec3(.299, .587, .114)));
    al = max(smoothstep(uK.x, uK.x + uK.y, far), 1. - dark);
    float most = uC.g >= uC.b ? max(c.r, c.b) : max(c.r, c.g), left = uK.z * (1. - smoothstep(uK.x + uK.y, uK.x + uK.y + .3, far) * .35);      // the colour of the sheet that fell on hair and edges
    if (uC.g >= uC.b) c.g = mix(c.g, min(c.g, most), left); else c.b = mix(c.b, min(c.b, most), left);
  }
  if (uF.y > .001) { vec3 b = (P(vec2(1., 0.)) + P(vec2(-1., 0.)) + P(vec2(0., 1.)) + P(vec2(0., -1.))) * .17 + (P(vec2(1., 1.)) + P(vec2(-1., 1.)) + P(vec2(1., -1.)) + P(vec2(-1., -1.))) * .08; c += clamp((c - b) * uF.y * 2.2, -.16, .16); }
  const vec3 W = vec3(.2126, .7152, .0722); float l0 = dot(c, W); c *= vec3(1. + .24 * uT.x + .07 * uT.y, 1. - .11 * uT.y + .02 * uT.x, 1. - .3 * uT.x + .07 * uT.y); c *= l0 / max(dot(c, W), .001);
  float l = clamp(dot(c, W), 0., 1.), lo = pow(1. - l, 3.), hi = smoothstep(.42, 1., l); c = c * (1. + (uT.w > 0. ? 1.5 : .75) * uT.w * lo * smoothstep(0., .1, l)) + uT.w * lo * (uT.w > 0. ? .045 : .02); c *= 1. + (uT.z > 0. ? .3 : .34) * uT.z * hi;
  c = clamp(c, 0., 1.); if (uF.w > .5) { float n = uF.w; vec3 z = texture(uL, (c * (n - 1.) + .5) / n).rgb; c = mix(c, z, uF.z); }
  if (uF.x > .001) c = mix(c, vec3(.1, .095, .105) + c * .8, uF.x);
  c = clamp(c, 0., 1.); o = vec4(c * al, al);
}`;
// one chip for what plays, one for what lies over it: the picture of the first is still needed when the second is drawn
const CHIPS = new Map();
function chip(slot) {
  const was = CHIPS.get(slot); if (was && !was.gl.isContextLost()) return was; if (CHIPS.get("no")) return null; const cv = document.createElement("canvas"), gl = cv.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true }); if (!gl) { CHIPS.set("no", true); return null; }
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }, p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\nlayout(location=0) in vec2 p; out vec2 v; void main(){ v = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }")); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, CODE)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { console.warn(gl.getProgramInfoLog(p)); CHIPS.set("no", true); return null; }
  gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const set = t => { for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], ...(t === gl.TEXTURE_3D ? [[gl.TEXTURE_WRAP_R, gl.CLAMP_TO_EDGE]] : [])]) gl.texParameteri(t, k, v); };
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, gl.createTexture()); set(gl.TEXTURE_3D); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB8, 1, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(3)); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); set(gl.TEXTURE_2D);
  const u = Object.fromEntries(["uA", "uL", "uS", "uT", "uF", "uC", "uK"].map(n => [n, gl.getUniformLocation(p, n)])); gl.uniform1i(u.uA, 0); gl.uniform1i(u.uL, 1); const G = { cv, gl, u, lut: "" }; CHIPS.set(slot, G); return G;
}
export const can = () => !!chip("clip");
const seats = {}; const seat = (f, slot) => { const c = seats[slot] ??= document.createElement("canvas"), w = f.displayWidth || f.videoWidth || f.width, h = f.displayHeight || f.videoHeight || f.height; if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } c.getContext("2d").drawImage(f, 0, 0, w, h); return c; };
const bytes = d => Uint8Array.from(atob(d), x => x.charCodeAt(0));
// f: the picture, w x h: its size, most: how many dots are needed on its long side; o: { adj, key, lut }; luts: the looks of this project -> a canvas, used at once
export function frame(f, w, h, most, o, luts, slot = "clip") {
  const G = chip(slot); if (!G || !w || !h) return f; const k = Math.min(1, Math.max(64, most) / Math.max(w, h), 2160 / Math.max(w, h)), W = Math.max(2, Math.round(w * k)), H = Math.max(2, Math.round(h * k)), { gl, cv, u } = G, a = o.adj || {}, L = o.lut && luts?.[o.lut.id], K = o.key;
  try {
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; } gl.viewport(0, 0, W, H); gl.activeTexture(gl.TEXTURE0); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); while (gl.getError()) ; try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, f); if (gl.getError()) throw 0; } catch { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, seat(f, slot)); }
    if (L && G.lut !== o.lut.id) { gl.activeTexture(gl.TEXTURE1); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB8, L.n, L.n, L.n, 0, gl.RGB, gl.UNSIGNED_BYTE, bytes(L.d)); gl.activeTexture(gl.TEXTURE0); G.lut = o.lut.id; }
    gl.uniform2f(u.uS, W, H); gl.uniform4f(u.uT, a.w || 0, a.g || 0, a.hi || 0, a.sh || 0); gl.uniform4f(u.uF, a.f || 0, a.x || 0, L ? o.lut.k ?? 1 : 0, L ? L.n : 0); gl.uniform3f(u.uC, ...(K ? K.c.map(v => v / 255) : [0, 1, 0])); gl.uniform4f(u.uK, K ? .04 + (K.t ?? .4) * .3 : 0, K ? .015 + (K.m ?? .35) * .2 : 1, K ? K.p ?? .9 : 0, K ? 1 : 0);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.TRIANGLES, 0, 3); return cv;
  } catch (e) { console.warn(e); return f; }
}
// over the finished picture: its edges darker, the grain of a film
let dust; const grain = () => { if (dust) return dust; const c = document.createElement("canvas"); c.width = c.height = 160; const g = c.getContext("2d"), d = g.createImageData(160, 160); for (let i = 0, r = 9; i < d.data.length; i += 4) { r = r * 1103515245 + 12345 & 0x7fffffff; const v = 128 + ((r >> 8 & 255) + (r >> 16 & 255) - 255) * .62; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); return dust = c; };
export function over(g, W, H, a, t) {
  if (a?.v > .004) { const r = Math.hypot(W, H) / 2, q = g.createRadialGradient(W / 2, H / 2, r * .42, W / 2, H / 2, r * 1.02); q.addColorStop(0, "rgba(0,0,0,0)"); q.addColorStop(.55, `rgba(0,0,0,${(a.v * .32).toFixed(3)})`); q.addColorStop(1, `rgba(0,0,0,${(a.v * .92).toFixed(3)})`); g.fillStyle = q; g.fillRect(0, 0, W, H); }
  if (a?.n > .004) { const n = Math.floor(t * 24), s = Math.max(1, Math.min(W, H) / 540), h = (n * 7919) % 160, z = (n * 104729) % 160; g.save(); g.globalCompositeOperation = "overlay"; g.globalAlpha = a.n * .75; g.scale(s, s); g.translate(-h, -z); g.fillStyle = g.createPattern(grain(), "repeat"); g.fillRect(h, z, W / s + 1, H / s + 1); g.restore(); }
}

// ------------------------------------------------------------------ by itself: what the picture lacks is measured. l: small pictures of the clip (ImageData)
export function auto(l) {
  const L = [], n = [0, 0, 0]; let near = 0, sat = 0, all = 0; for (const { data: d } of l) for (let i = 0; i < d.length; i += 4) { const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255, y = .2126 * r + .7152 * g + .0722 * b, hi = Math.max(r, g, b), s = hi ? (hi - Math.min(r, g, b)) / hi : 0; L.push(y); sat += s; all++; if (y > .2 && y < .92 && s < .34) { n[0] += r; n[1] += g; n[2] += b; near++; } }
  if (!all) return undefined; L.sort((a, b) => a - b); const p = q => L[Math.min(L.length - 1, Math.floor(q * L.length))], lo = p(.02), mid = p(.5), hi = p(.98), a = { b: clamp(1 + (.45 - mid) * .5, .86, 1.24), c: clamp(1 + (.84 - (hi - lo)) * .45, .95, 1.22), s: clamp(1 + (.34 - sat / all) * .55, .94, 1.18) };
  if (near > all * .05) { const [r, g, b] = n.map(v => v / near); a.w = clamp((b - r) * 1.7, -.5, .5); a.g = clamp((g - (r + b) / 2) * 3, -.4, .4); if (Math.abs(a.w) < .05) a.w = 0; if (Math.abs(a.g) < .05) a.g = 0; }
  if (p(.12) < .06 && mid < .42) a.sh = .3; if (p(.95) > .965) a.hi = -.3; for (const k of ["b", "c", "s"]) if (Math.abs(a[k] - 1) < .02) a[k] = 1; return tidy(a);
}
// the colour of the sheet: what there is most of, strong and green or blue, along the edges -> [r, g, b] or null
export function guess({ data: d, width: w, height: h }) {
  const best = { g: [0, 0, 0, 0], b: [0, 0, 0, 0] }; let all = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (x > w * .16 && x < w * .84 && y > h * .14) continue; all++; const i = (y * w + x) * 4, r = d[i], g = d[i + 1], b = d[i + 2], k = g > 60 && g > r * 1.25 && g > b * 1.2 ? "g" : b > 70 && b > r * 1.3 && b > g * 1.18 ? "b" : ""; if (k) { const q = best[k]; q[0] += r; q[1] += g; q[2] += b; q[3]++; } }
  const q = best.g[3] >= best.b[3] ? best.g : best.b; return q[3] > all * .22 ? q.slice(0, 3).map(v => Math.round(v / q[3])) : null;
}

// ------------------------------------------------------------------ the file of a look (.cube), as other programs write it: made small enough to live in the project
export function cube(text) {
  let N = 0, lo = [0, 0, 0], hi = [1, 1, 1]; const v = []; if (text.length > 12e6) throw new Error("الملف كبير برشا");
  for (const raw of text.split(/\r?\n/)) { const s = raw.trim(); if (!s || s[0] === "#") continue; let m; if ((m = s.match(/^LUT_3D_SIZE\s+(\d+)/i))) N = +m[1]; else if (/^LUT_1D_SIZE/i.test(s)) throw new Error("النوع هذا (1D) ما نقراوهش. حطّ ملف ‎.cube 3D"); else if ((m = s.match(/^DOMAIN_(MIN|MAX)\s+(\S+)\s+(\S+)\s+(\S+)/i))) { const q = m.slice(2).map(Number); /min/i.test(m[1]) ? lo = q : hi = q; } else if (/^[-+.\d]/.test(s)) { const q = s.split(/\s+/).map(Number); if (q.length < 3 || q.slice(0, 3).some(x => !Number.isFinite(x))) throw new Error("الملف هذا فيه غلطة"); v.push(q[0], q[1], q[2]); } }
  if (N < 2 || N > 129 || v.length !== N * N * N * 3) throw new Error("هذا موش ملف ألوان ‎.cube"); const n = Math.min(17, N), out = new Uint8Array(n * n * n * 3), at = (r, g, b, k) => v[(r + g * N + b * N * N) * 3 + k];
  for (let b = 0, i = 0; b < n; b++) for (let g = 0; g < n; g++) for (let r = 0; r < n; r++) { const p = [r, g, b].map((q, j) => clamp((q / (n - 1) - lo[j]) / (hi[j] - lo[j] || 1), 0, 1) * (N - 1)), f = p.map(q => Math.min(N - 2, Math.floor(q))), e = p.map((q, j) => q - f[j]);
    for (let k = 0; k < 3; k++, i++) { let s = 0; for (let c = 0; c < 8; c++) { const w = (c & 1 ? e[0] : 1 - e[0]) * (c & 2 ? e[1] : 1 - e[1]) * (c & 4 ? e[2] : 1 - e[2]); if (w) s += w * at(f[0] + (c & 1), f[1] + (c >> 1 & 1), f[2] + (c >> 2 & 1), k); } out[i] = Math.round(clamp(s, 0, 1) * 255); } }
  let s = ""; for (let i = 0; i < out.length; i += 4096) s += String.fromCharCode(...out.subarray(i, i + 4096)); return { n, d: btoa(s) };
}
