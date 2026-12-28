// 🔍 8.1 a small or blurred picture is made clearer on the phone itself, while it plays and when it is made: grown with a finer curve than the browser's,
// then its edges are brought out, never past what is around them (no white halo). No waiting and no server; the bigger one that the server makes takes its
// place when it is there.
let G = null; const CODE = `#version 300 es
precision highp float; uniform sampler2D uA; uniform vec2 uS; uniform float uK, uD; in vec2 v; out vec4 o;
vec3 fine(vec2 u) {
  vec2 p = u * uS, c = floor(p - .5) + .5, f = p - c, f2 = f * f, f3 = f2 * f, w0 = f2 - .5 * (f3 + f), w1 = 1.5 * f3 - 2.5 * f2 + 1., w3 = .5 * (f3 - f2), w2 = 1. - w0 - w1 - w3, w = w1 + w2, m = (c + w2 / w) / uS, a = (c - 1.) / uS, b = (c + 2.) / uS;
  return texture(uA, vec2(m.x, a.y)).rgb * w.x * w0.y + texture(uA, vec2(a.x, m.y)).rgb * w0.x * w.y + texture(uA, m).rgb * w.x * w.y + texture(uA, vec2(b.x, m.y)).rgb * w3.x * w.y + texture(uA, vec2(m.x, b.y)).rgb * w.x * w3.y
    + (texture(uA, a).rgb * w0.x * w0.y + texture(uA, vec2(b.x, a.y)).rgb * w3.x * w0.y + texture(uA, vec2(a.x, b.y)).rgb * w0.x * w3.y + texture(uA, b).rgb * w3.x * w3.y);
}
float L(vec3 c) { return dot(c, vec3(.299, .587, .114)); }
void main() {
  vec2 d = uD / uS; vec3 n = texture(uA, v - vec2(0., d.y)).rgb, s = texture(uA, v + vec2(0., d.y)).rgb, w = texture(uA, v - vec2(d.x, 0.)).rgb, e = texture(uA, v + vec2(d.x, 0.)).rgb;
  vec3 a = texture(uA, v - d).rgb, b = texture(uA, v + d).rgb, q = texture(uA, v + vec2(d.x, -d.y)).rgb, r = texture(uA, v + vec2(-d.x, d.y)).rgb, c = fine(v), blur = (n + s + w + e) * .15 + (a + b + q + r) * .1;
  float lo = min(min(min(L(n), L(s)), min(L(w), L(e))), L(c)), hi = max(max(max(L(n), L(s)), max(L(w), L(e))), L(c)), was = L(c), k = uK * smoothstep(.008, .05, hi - lo) * (1. - .45 * smoothstep(.35, .75, hi - lo));
  float now = clamp(was + k * (was - L(blur)), lo - .012, hi + .012); o = vec4(clamp(c + (now - was), 0., 1.), 1.);
}`;
function chip() {
  if (G && !G.gl.isContextLost()) return G; if (G === false) return null; const cv = document.createElement("canvas"), gl = cv.getContext("webgl2", { alpha: false, antialias: false, preserveDrawingBuffer: true }); if (!gl) { G = false; return null; }
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); return x; }, p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\nlayout(location=0) in vec2 p; out vec2 v; void main(){ v = vec2(p.x * .5 + .5, .5 - p.y * .5); gl_Position = vec4(p, 0., 1.); }")); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, CODE)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { console.warn(gl.getProgramInfoLog(p)); G = false; return null; }
  gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return G = { cv, gl, u: Object.fromEntries(["uS", "uK", "uD"].map(n => [n, gl.getUniformLocation(p, n)])), last: "", src: null };
}
export const can = () => !!chip();
let plain = null; const seat = f => { plain ??= document.createElement("canvas"); const w = f.displayWidth || f.videoWidth || f.width, h = f.displayHeight || f.videoHeight || f.height; if (plain.width !== w || plain.height !== h) { plain.width = w; plain.height = h; } plain.getContext("2d").drawImage(f, 0, 0, w, h); return plain; };
// f: the picture, w x h: its own size; to: how many times bigger it is shown. how: 1 it is small, 2 it is blurred. -> a canvas (used at once), or f itself
export function frame(f, w, h, to, how = 1, fixed = false) {
  const g = chip(); if (!g || !w || !h) return f; const k = Math.min(Math.max(1, to), 3, 1920 / Math.max(w, h) * (Math.max(w, h) > 1920 ? 1 : 1)), W = Math.max(2, Math.round(w * Math.max(k, .2))), H = Math.max(2, Math.round(h * Math.max(k, .2))), key = [w, h, W, H, how].join(); if (fixed && g.src === f && g.last === key) return g.cv;
  const { gl, cv, u } = g; try { if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; } gl.viewport(0, 0, W, H); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); while (gl.getError()) ; try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, f); if (gl.getError()) throw 0; } catch { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, seat(f)); }
    gl.uniform2f(u.uS, w, h); gl.uniform1f(u.uD, how === 2 ? Math.max(1.6, Math.max(w, h) / 620) : 1.15); gl.uniform1f(u.uK, how === 2 ? 2.4 : 1.7); gl.drawArrays(gl.TRIANGLES, 0, 3); g.src = fixed ? f : null; g.last = key; return cv; } catch (e) { console.warn(e); return f; }
}
