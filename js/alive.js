// 🌊 8.0 a real photo moves like a film: a camera goes through it (near things pass in front of far ones, what they hid is there), the water runs, the
// clouds pass, the trees sway, the fire burns; people keep their shape. The server says how far everything is and what it is (server/alive.py), once for
// each photo; every picture is drawn here, on the phone's own graphics chip, so a change is seen at once and the preview is what comes out.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), TAU = Math.PI * 2, FAR = .28, BAND = .042;
export const CAMS = { push: "تقرّب", pull: "تبعّد", orbit: "تدور حولها", slide: "تمشي بالجنب", rise: "تطلع", float: "عايمة", dive: "دوخة سينما", hand: "كاميرا في اليد", still: "واقفة" };
export const LIFE = { water: "الماء", sky: "السحاب", plant: "الشجر", fire: "النار", lamp: "الأضواء", fog: "ضباب", focus: "الخلفية مضبّبة" };
export const KINDS = { person: "شخص", fire: "نار", fall: "شلّال", sea: "بحر", pet: "حيوان", food: "ماكلة", night: "ليل", sky: "سماء", nature: "طبيعة", city: "مدينة", inside: "داخل دار", thing: "حاجة" };

const VS = `#version 300 es
in vec2 p; out vec2 v; void main(){ v = p * .5; gl_Position = vec4(p, 0., 1.); }`;
const FS = `#version 300 es
precision highp float; precision highp sampler2D;
in vec2 v; out vec4 o;
uniform sampler2D uPhoto, uPlate, uMaps, uLive, uFlow, uHand;
uniform vec3 cam; uniform float rho0, crop, roll, asp, t, loopT, px, N, seed; uniform float water, sky, plant, fire, lamp, fog, blur, focus, hasHand, zoomK; uniform vec3 mist; uniform vec2 T2; uniform float debug;
const float FAR = ${FAR};
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
vec2 uvOf(vec2 s){ return vec2(s.x + .5, .5 - s.y / asp); }
// where the camera looks, for a thing that is this near
vec2 at(vec2 s, float d){ float r = mix(FAR, 1., d); return s * zoomK * (1. - cam.z * r) - cam.xy * (r - rho0); }
float wave(float k, float ph){ return sin(${TAU.toFixed(6)} * t / loopT * k + ph); }
vec3 pick(sampler2D s, vec2 uv, float lod){ return textureLod(s, uv, lod).rgb; }
// two copies of the picture slide and hand over to each other, so it runs for ever; what is lost in contrast by mixing them is given back
vec3 run(sampler2D s, vec2 uv, vec2 way, float T, vec3 was, float amount, float lod, int ch){
  float ph = noise(uv * vec2(5., 5. * asp) + seed) , a = fract(t / T + ph), b = fract(a + .5), wa = 1. - abs(2. * a - 1.), wb = 1. - wa; vec2 ua = uv - way * (a - .5), ub = uv - way * (b - .5);
  float ma = ch == 2 ? texture(uFlow, ua).b * 2. - 1. : ch == 0 ? max(texture(uLive, ua).r, hasHand * texture(uHand, ua).b) : texture(uLive, ua).g, mb = ch == 2 ? texture(uFlow, ub).b * 2. - 1. : ch == 0 ? max(texture(uLive, ub).r, hasHand * texture(uHand, ub).b) : texture(uLive, ub).g; float lo = ch == 2 ? .02 : .25, hi = ch == 2 ? .3 : .75; wa *= smoothstep(lo, hi, ma); wb *= smoothstep(lo, hi, mb);
  if (wa + wb < .02) return was; vec3 ca = pick(s, ua, lod), cb = pick(s, ub, lod), m = textureLod(s, uv, lod + 4.5).rgb; float k = wa + wb; wa /= k; wb /= k;
  vec3 c = m + ((ca - m) * wa + (cb - m) * wb) / mix(1., sqrt(wa * wa + wb * wb), .6); return mix(was, clamp(c, min(ca, cb) - .035, max(ca, cb) + .035), amount * min(1., k * 3.));
}
vec3 shade(sampler2D s, vec2 u, float d, float lod){
  vec2 uv = uvOf(u); vec4 L = texture(uLive, uv), F = texture(uFlow, uv), H = hasHand > .5 ? texture(uHand, uv) : vec4(.5, .5, 0., 0.); float keep = 1. - H.a * hasHand, hot = max(0., F.b - .5) * 2., lit = F.b < .5 ? F.b * 2. : 0.;
  float pl = plant * L.b * keep; if (pl > .01) { float ph = noise(uv * 7. + seed) * 6.28; uv += vec2(wave(2., ph + uv.x * 9.) * .6 + wave(5., ph * 2.3 + uv.y * 14.) * .3, wave(3., ph * 1.7 + uv.x * 6.) * .35) * .0042 * pl * mix(.45, 1.15, d); }
  if (hot > .02 && fire > .01) { float n = noise(vec2(uv.x * 22., uv.y * 14. + t * 2.6)) - .5, m = noise(vec2(uv.x * 9. + 4., uv.y * 7. + t * 1.7)) - .5; uv += vec2(n * .011 + m * .012, m * .012) * hot * fire * keep; }
  float w = max(water * L.r, H.b * hasHand) * keep; vec2 f = (F.rg - .5) * 2.; f = mix(f, (H.rg - .5) * 2., H.b * hasHand); f.y *= -1.;
  if (water * L.r > .01) { float far = mix(3.2, 1., d), q = uv.y * asp; uv += vec2(sin(q * 60. * far + wave(1., 0.) * 2. + ${TAU.toFixed(6)} * t / loopT * 3.) * noise(uv * 9. + seed), sin(uv.x * 34. * far - ${TAU.toFixed(6)} * t / loopT * 4. + q * 21.) * .8) * .0016 * mix(.12, 1., smoothstep(0., .45, d)) * water * L.r * keep * (1. - .6 * smoothstep(.5, 1., length(f))); }
  vec3 c = pick(s, uv, lod);
  if (w > .01) c = run(s, uv, f * vec2(1., -1. / asp) * mix(.045, .085, d) * min(1.6, max(water, H.b * hasHand)), T2.x, c, w, lod, 0);
  float k = sky * L.g * keep; if (k > .01) c = run(s, uv, vec2(.055, 0.) * mix(.45, 1.2, clamp(1. - uv.y * 1.6, 0., 1.)) * sky, T2.y, c, L.g * keep, lod, 1);
  if (hot * fire > .02) c = run(s, uv, vec2((noise(vec2(uv.x * 6., uv.y * 4. + t * .7)) - .5) * .04, -.085 / asp), max(.9, T2.x * .5), c, smoothstep(.02, .35, hot) * min(1., fire) * keep, lod, 2);
  if (hot > .02) c *= 1. + hot * fire * .28 * (noise(vec2(t * 5.3, seed)) + noise(vec2(t * 11.7, seed + 3.)) - 1.);
  if (lit > .05 && lamp > .01) { float h = hash(floor(uv * 46.) + seed); c += c * lit * lamp * .55 * (.5 + .5 * wave(2. + floor(h * 5.), h * 40.)); }
  return c;
}
void main(){
  vec2 s = vec2(v.x, v.y * asp); float cr = cos(roll), sr = sin(roll); s = mat2(cr, sr, -sr, cr) * s; float was = 1., wasH = 0., d = 0., wall = 0., ray = 0.; vec2 u = vec2(0.); bool hit = false;
  for (int i = 0; i <= 64; i++) { if (float(i) > N) break; float di = 1. - float(i) / N; vec2 ui = at(s, di); float h = textureLod(uMaps, uvOf(ui), 0.).r;
    if (h >= di - 1e-4) { ray = di; float over = h - di, tol = 1.6 / N + .03; if (over > tol) wall = 1.; float a = was - wasH, b = di - h, k = i == 0 ? 1. : clamp(a / max(1e-5, a - b), 0., 1.); d = mix(was, di, k); u = at(s, d); hit = true; break; } was = di; wasH = h; }
  float e = length(vec2(cam.x, cam.y)) + abs(cam.z) * .35; vec2 q = uvOf(u), g = vec2(px, px / asp);
  float a0 = textureLod(uMaps, q + vec2(g.x, 0.), 0.).r, a1 = textureLod(uMaps, q - vec2(g.x, 0.), 0.).r, a2 = textureLod(uMaps, q + vec2(0., g.y), 0.).r, a3 = textureLod(uMaps, q - vec2(0., g.y), 0.).r, steep = max(max(a0, a1), max(a2, a3)) - min(min(a0, a1), min(a2, a3));
  float edge = max(wall, smoothstep(.07, .16, steep) * smoothstep(.002, .012, e)); float lod = 0.; vec3 c;
  float db = textureLod(uMaps, q, 0.).g; vec2 ub = u; for (int i = 0; i < 7; i++) { ub = at(s, db); db = textureLod(uMaps, uvOf(ub), 0.).g; }
  float dd = mix(d, db, edge), coc = blur * smoothstep(.06, .6, abs(dd - focus)); 
  if (coc > .02) { vec3 sum = vec3(0.); float n = 0.; lod = coc * 3.2; float R = coc * .013; for (int i = 0; i < 14; i++) { float a = float(i) * 2.39996, r = sqrt((float(i) + .5) / 14.) * R; vec2 off = vec2(cos(a), sin(a)) * r; vec2 uu = (edge > .5 ? ub : u) + off; float dn = textureLod(uMaps, uvOf(uu), 0.).r; float w = abs(dn - focus) < .08 && edge < .5 ? .04 : 1.; vec3 cc = edge > .5 ? shade(uPlate, uu, db, lod) : shade(uPhoto, uu, d, lod); w *= 1. + 1.6 * dot(cc, vec3(.33)); sum += cc * w; n += w; } c = sum / n; }
  else { float see = 1. - textureLod(uMaps, q, 0.).b; vec3 back = edge > .01 || see > .01 ? shade(uPlate, ub, db, 0.) : vec3(0.); c = edge < .99 ? shade(uPhoto, u, d, 0.) : vec3(0.); if (see > .01 && edge < .99) c = clamp(c + see * (back - pick(uPlate, q, 0.)), 0., 1.); if (edge > .01) c = mix(c, back, edge); }
  if (fog > .01) { float far = 1. - dd, m = noise(vec2(uvOf(u).x * 3. - wave(1., 0.) * .4, uvOf(u).y * 5.)) * .6 + noise(vec2(uvOf(u).x * 7. + wave(1., 1.6) * .5, uvOf(u).y * 9.)) * .4; c = mix(c, mist, clamp(fog * far * far * (.35 + .9 * m), 0., .85)); }
  if (debug > .5) { vec2 b = uvOf(edge > .5 ? ub : u); bool outside = b.x < 0. || b.y < 0. || b.x > 1. || b.y > 1.; float lost = wall > .5 ? step(ray + .1, db) : 0.; o = vec4(outside ? 1. : 0., lost, edge, 1.); return; }
  o = vec4(c, 1.);
}`;

let G = null; const NAMES = ["cam", "rho0", "roll", "asp", "t", "loopT", "px", "N", "seed", "water", "sky", "plant", "fire", "lamp", "fog", "blur", "focus", "hasHand", "zoomK", "mist", "T2", "debug", "uPhoto", "uPlate", "uMaps", "uLive", "uFlow", "uHand"];
function gpu() {
  if (G && !G.gl.isContextLost()) return G; if (G?.dead) return null; const cv = document.createElement("canvas"); cv.width = cv.height = 16; const gl = cv.getContext("webgl2", { alpha: false, antialias: false, depth: false, premultipliedAlpha: false, preserveDrawingBuffer: false, powerPreference: "high-performance" }); if (!gl) { G = { dead: true, gl: { isContextLost: () => true } }; return null; }
  const sh = (k, src) => { const s = gl.createShader(k); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("alive: " + gl.getShaderInfoLog(s)); return s; }, pr = gl.createProgram();
  try { gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error("alive: " + gl.getProgramInfoLog(pr)); } catch (e) { console.warn(e); G = { dead: true, gl: { isContextLost: () => true } }; return null; }
  gl.useProgram(pr); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const a = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
  const U = {}; for (const n of NAMES) U[n] = gl.getUniformLocation(pr, n); ["uPhoto", "uPlate", "uMaps", "uLive", "uFlow", "uHand"].forEach((n, i) => gl.uniform1i(U[n], i)); G = { cv, gl, U, tex: new Map(), max: Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE)) }; return G;
}
export const can = () => !!gpu();
function texture(gl, src, mip) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); if (src.data) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, src.width, src.height, 0, gl.RGBA, gl.UNSIGNED_BYTE, src.data); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); if (mip) gl.generateMipmap(gl.TEXTURE_2D); return t; }
const shrink = (im, most) => { const k = Math.min(1, most / Math.max(im.width, im.height)); if (k === 1 && im.width) return im; const c = document.createElement("canvas"); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); const g = c.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(im, 0, 0, c.width, c.height); return c; };
const bare = { width: 1, height: 1, data: new Uint8Array([128, 128, 0, 0]) };
function dressed(m, live) {                                          // this photo's own textures; the last three photos stay on the chip
  const g = gpu(), k = m.id; let q = g.tex.get(k); const al = m.al, l = live.hand?.l, hand = l?.length ? live.hand.k || "1" : ""; if (q && (q.of === al)) { if (q.hand !== hand) { if (q.h !== q.none) g.gl.deleteTexture(q.h); q.h = hand ? texture(g.gl, painted(al, l)) : q.none; q.hand = hand; } g.tex.delete(k); g.tex.set(k, q); return q; }
  if (q) drop(k); while (g.tex.size > 2) drop(g.tex.keys().next().value); const gl = g.gl, r = al.ready; if (!r) return null; q = { of: al, hand, photo: texture(gl, shrink(m.img, Math.min(g.max, 2048)), true), plate: texture(gl, r.plate, true), maps: texture(gl, r.maps), live: texture(gl, r.live), flow: texture(gl, r.flow), none: texture(gl, bare) }; q.h = hand ? texture(gl, painted(al, l)) : q.none; g.tex.set(k, q); return q;
}
function drop(k) { const q = G?.tex?.get(k); if (!q) return; for (const t of new Set([q.photo, q.plate, q.maps, q.live, q.flow, q.none, q.h])) G.gl.deleteTexture(t); G.tex.delete(k); }
export const forget = k => drop(k), rest = () => { for (const k of [...G?.tex?.keys() || []]) drop(k); };

// ---------------------------------------------------------------- what the server said about a photo, ready to draw
// al: { v, w, h, kind, cam, much, can, people, maps, live, flow, plate (Blobs) }
const opened = [];                                                    // the last six photos stay ready in the memory
export const open = al => al.ready ? Promise.resolve(al) : al.opening ??= open1(al).finally(() => { delete al.opening; });
async function open1(al) {
  const [maps, live, flow, plate] = await Promise.all([al.maps, al.live, al.flow, al.plate].map(b => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" })));
  const w = 72, h = Math.max(8, Math.round(72 * al.h / al.w)), c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(maps, 0, 0, w, h); const d = g.getImageData(0, 0, w, h).data, D = new Float32Array(w * h), B = new Float32Array(w * h); for (let i = 0; i < w * h; i++) { D[i] = d[i * 4] / 255; B[i] = d[i * 4 + 1] / 255; }
  // the thing that the picture is about: the people when there are some, else what is near the middle
  let s = 0, n = 0; const inBox = (x, y) => al.people?.some(p => x > p[0] + p[2] * .2 && x < p[0] + p[2] * .8 && y > p[1] && y < p[1] + p[3] * .6); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const a = (x + .5) / w, b = (y + .5) / h, v = D[y * w + x], k = al.people?.length ? inBox(a, b) ? 1 : 0 : Math.exp(-((a - .5) ** 2 + (b - .52) ** 2) * 14) * (v + .05); s += v * k; n += k; } al.focus = n > .01 ? s / n : .5;
  g.drawImage(plate, 0, 0, 1, 1); const top = g.getImageData(0, 0, 1, 1).data; g.drawImage(plate, 0, 0, plate.width, plate.height * .4, 0, 0, 1, 1); const f = g.getImageData(0, 0, 1, 1).data, up = Math.max(f[0], f[1], f[2], 1); al.mist = [0, 1, 2].map(i => clamp((f[i] / up * .35 + .65) * clamp((up + top[1]) / 330, .35, .95), 0, 1)); al.small = { w, h, D, B }; al.wide = maps.width; al.ready = { maps, live, flow, plate }; opened.push(al); if (opened.length > 6) { const o = opened.shift(); if (o !== al && o.ready) { for (const b of Object.values(o.ready)) b.close?.(); delete o.ready; } } return al;
}
const b64 = (s, type) => { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return new Blob([a], { type }); };
export const unpack = j => { const { maps, live, flow, plate, sec, ...r } = j; return { ...r, maps: b64(maps, "image/png"), live: b64(live, "image/webp"), flow: b64(flow, "image/webp"), plate: b64(plate, "image/jpeg") }; };
export const plainOf = al => al && (({ ready, opening, small, wide, focus, mist, room, roomK, ...r }) => r)(al);      // what is kept on the phone
// the photo as the server wants it
export async function packed(img) { const c = shrink(img, 1600), k = c.toBlob ? c : (() => { const q = document.createElement("canvas"); q.width = c.width; q.height = c.height; q.getContext("2d").drawImage(c, 0, 0); return q; })(); return new Promise((ok, no) => k.toBlob(b => b ? ok(b) : no(new Error("photo")), "image/jpeg", .93)); }

// ---------------------------------------------------------------- the camera's way. q: 0..1 through the piece, x: seconds, l: its length
const soft = q => q * .45 + .55 * q * q * (3 - 2 * q);
export function pose(live, q, x, l) {
  const a = live.a ?? 1, e = soft(clamp(q, 0, 1)), c = e * 2 - 1, L = l || 4, w = TAU * x / L; let X = 0, Y = 0, Z = 0, R = 0, dive = 0;
  switch (live.cam) {
    case "push": Z = .19 * a * e; Y = -.012 * a * c; break; case "pull": Z = .19 * a * (1 - e); Y = .012 * a * c; break;
    case "slide": X = .062 * a * c; Z = .02 * a; break; case "rise": Y = .058 * a * c; Z = .05 * a * e; break;
    case "orbit": X = .06 * a * Math.sin(c * 1.35); Y = -.014 * a * Math.cos(c * 1.35); Z = .05 * a + .05 * a * Math.cos(c * 1.35); R = .006 * a * c; break;
    case "float": X = .034 * a * Math.sin(w); Y = .02 * a * Math.sin(2 * w + .7); Z = .045 * a * (1 - Math.cos(w)) / 2 + .01; R = .004 * a * Math.sin(w + 1); break;
    case "dive": Z = .3 * a * e; dive = 1; break;
    case "hand": X = .02 * a * (Math.sin(x * 1.1) + .5 * Math.sin(x * 2.7 + 1)); Y = .016 * a * (Math.sin(x * 1.4 + 2) + .5 * Math.sin(x * 3.1)); Z = .03 * a + .05 * a * e; R = .006 * a * Math.sin(x * .9 + .5); break;
  } if (live.back) X = -X; return { X, Y, Z, R, dive };
}
const rho = d => FAR + (1 - FAR) * d;
// how much of the photo can be shown so that no end of it is ever seen, for the whole way
function room(al, live, l) {
  const key = [live.cam, live.a, live.back, l.toFixed(2), al.focus].join(); if (al.roomK === key) return al.room; const r0 = rho(al.focus), asp = al.h / al.w, half = [.5, asp / 2]; let k = 1;
  for (let i = 0; i <= 16; i++) { const p = pose(live, i / 16, i / 16 * l, l), turn = Math.abs(p.R); for (const d of [0, 1]) { const r = rho(d), z = (1 - p.Z * r) * (p.dive ? 1 / (1 - p.Z * r0) : 1); for (const j of [0, 1]) k = Math.min(k, (half[j] - Math.abs(j ? p.Y : p.X) * Math.abs(r - r0) - .004) / ((half[j] + turn * half[1 - j]) * z)); } }
  al.roomK = key; return al.room = clamp(k, .5, 1);
}
// 🔎 no mistakes: the whole way is worked out before it is shown. Too far (a hole would open, a face would stretch, too much of the photo lost): less;
// hardly anything moves: more. Gives the strength that is good, and why it isn't the asked one
export function tune(al, live, l) {
  const { w, h, D, B } = al.small, asp = al.h / al.w, r0 = rho(al.focus), look = a => { const v = { ...live, a }; let hole = 0, moved = 0, face = 0; const P0 = pose(v, 0, 0, l), to = (p, x, y, d) => { const r = rho(d), z = p.dive ? (1 - p.Z * r0) : 1; return [(x + p.X * (r - r0)) / (1 - p.Z * r) * z, (y + p.Y * (r - r0)) / (1 - p.Z * r) * z]; };
    for (const q of [.25, .5, .75, 1]) { const p = pose(v, q, q * l, l), T = Math.hypot(p.X, p.Y); let m = 0; for (let i = 0; i < w * h; i += 3) { const x = (i % w + .5) / w - .5, y = -(Math.floor(i / w) + .5) / h * asp + asp / 2, j = D[i] - B[i]; if (j > .08) hole = Math.max(hole, (T + p.Z * Math.hypot(x, y)) * (1 - FAR) * j); const a = to(p, x, y, D[i]), b = to(P0, x, y, D[i]); m += Math.hypot(a[0] - b[0], a[1] - b[1]); } moved = Math.max(moved, m / Math.ceil(w * h / 3)); for (const f of al.people || []) if (f[3] * asp > .12) { const x0 = clamp(Math.floor((f[0] + f[2] / 2) * w), 0, w - 1), y0 = Math.floor(f[1] * h); let lo = 1, hi = 0; for (let y = Math.max(0, y0); y < Math.min(h, y0 + f[3] * h * .35); y++) { const d = D[y * w + x0]; lo = Math.min(lo, d); hi = Math.max(hi, d); } face = Math.max(face, (T + p.Z * .3) * (1 - FAR) * (hi - lo) / (f[3] * asp * .35)); } }
    return { hole: hole / (BAND * Math.min(1, asp)), face: face / .06, crop: (1 - room(al, v, l)) / .16, moved }; };
  if (live.cam === "still") return { a: live.a ?? 1, why: "" }; let a = live.a ?? 1, why = "", r = look(a); for (let i = 0; i < 14 && Math.max(r.hole, r.face, r.crop) > 1; i++) { why = r.face >= Math.max(r.hole, r.crop) ? "face" : r.hole >= r.crop ? "hole" : "crop"; a *= .9; r = look(a); }
  if (!why) for (let i = 0; i < 8 && r.moved < .011; i++) { const n = look(a * 1.15); if (Math.max(n.hole, n.face, n.crop) > 1) break; a *= 1.15; r = n; why = "more"; } al.roomK = ""; return { a: +a.toFixed(3), why, r };
}

// one moment of it, as a picture with the photo's own shape. wide: how many points wide it will be shown
export function frame(m, live, x, l, wide, debug = 0) {
  const g = gpu(), al = m.al; if (!g || !al?.small) return null; const { gl, U, cv } = g, asp = al.h / al.w, W = Math.round(clamp(wide, 16, Math.min(g.max, 2160 / Math.max(1, asp)))), H = Math.max(16, Math.round(W * asp)); let q; try { q = dressed(m, live); } catch (e) { console.warn(e); return null; } if (!q) return null; if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; } gl.viewport(0, 0, W, H);
  const p = pose(live, l ? x / l : 0, x, l), k = room(al, live, l || 4), r0 = rho(al.focus), n = live.n || {}, T = Math.hypot(p.X, p.Y) + p.Z * .6, L = Math.max(2, l || 4), beat = v => L / Math.max(1, Math.round(L / v)), has = (a, b) => (al.can?.[a] || 0) > b ? 1 : 0;
  [q.photo, q.plate, q.maps, q.live, q.flow, q.h].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
  gl.uniform3f(U.cam, p.X, -p.Y, p.Z); gl.uniform1f(U.rho0, r0); gl.uniform1f(U.zoomK, k * (p.dive ? 1 / (1 - p.Z * r0) : 1)); gl.uniform1f(U.roll, p.R); gl.uniform1f(U.asp, asp); gl.uniform1f(U.t, x); gl.uniform1f(U.loopT, L); gl.uniform1f(U.px, 1 / al.wide); gl.uniform1f(U.N, clamp(Math.ceil(T * al.wide * .8), 10, 60)); gl.uniform1f(U.seed, 1.7);
  const v = (a, d) => +(n[a] ?? d) || 0; gl.uniform1f(U.water, v("water", has("water", .015))); gl.uniform1f(U.sky, v("sky", has("sky", .04))); gl.uniform1f(U.plant, v("plant", has("plant", .02))); gl.uniform1f(U.fire, v("fire", has("fire", .002))); gl.uniform1f(U.lamp, v("lamp", al.kind === "night" ? 1 : 0)); gl.uniform1f(U.fog, v("fog", 0)); gl.uniform1f(U.blur, v("focus", 0)); gl.uniform1f(U.focus, al.focus); gl.uniform1f(U.hasHand, live.hand?.l?.length ? 1 : 0); gl.uniform3f(U.mist, ...(al.mist || [.8, .85, .9])); gl.uniform2f(U.T2, beat(2.6 / (live.sp || 1)), beat(7 / (live.sp || 1))); gl.uniform1f(U.debug, debug); gl.drawArrays(gl.TRIANGLES, 0, 3); return cv;
}
// what the finished picture shows of mistakes, measured on the drawn points themselves: shares of the picture (beyond its ends, doubled things, filled in)
export function measure(m, live, l) { const g = gpu(), out = { ends: 0, twice: 0, filled: 0 }; for (const q of [0, .5, 1]) { const c = frame(m, live, q * l, l, 200, 1); if (!c) return null; const d = new Uint8Array(c.width * c.height * 4); g.gl.readPixels(0, 0, c.width, c.height, g.gl.RGBA, g.gl.UNSIGNED_BYTE, d); let a = 0, b = 0, e = 0; for (let i = 0; i < d.length; i += 4) { a += d[i]; b += d[i + 1]; e += d[i + 2]; } const n = d.length / 4 * 255; out.ends = Math.max(out.ends, a / n); out.twice = Math.max(out.twice, b / n); out.filled = Math.max(out.filled, e / n); } return out; }

// ---------------------------------------------------------------- ☝️ the person paints with a finger where it should move, and which way
// l: [{ p: [[x, y], ...] in 0..1, r: width, stop }] -> a small picture: way x, way y, how much, kept still
export function painted(al, l) {
  const W = 256, H = Math.max(16, Math.round(256 * al.h / al.w)), f = new Float32Array(W * H * 4); for (const s of l) for (let i = 0; i < s.p.length; i++) { const [x, y] = s.p[i], a = s.p[Math.max(0, i - 2)], b = s.p[Math.min(s.p.length - 1, i + 2)]; let dx = (b[0] - a[0]) * W, dy = (b[1] - a[1]) * H; const n = Math.hypot(dx, dy) || 1; dx /= n; dy /= n; const R = s.r * W, cx = x * W, cy = y * H; for (let v = Math.max(0, Math.floor(cy - R)); v <= Math.min(H - 1, cy + R); v++) for (let u = Math.max(0, Math.floor(cx - R)); u <= Math.min(W - 1, cx + R); u++) { const q = 1 - Math.hypot(u - cx, v - cy) / R; if (q <= 0) continue; const k = (v * W + u) * 4, w = q * q * (3 - 2 * q); if (s.stop) { f[k + 3] = Math.max(f[k + 3], Math.min(1, w * 1.8)); f[k + 2] *= 1 - w; } else { f[k] += dx * w; f[k + 1] += dy * w; f[k + 2] = Math.max(f[k + 2], Math.min(1, w * 1.8)); f[k + 3] *= 1 - w; } } }
  const d = new Uint8Array(W * H * 4); for (let i = 0; i < W * H; i++) { const n = Math.hypot(f[i * 4], f[i * 4 + 1]) || 1; d[i * 4] = 128 + f[i * 4] / n * 120; d[i * 4 + 1] = 128 + f[i * 4 + 1] / n * 120; d[i * 4 + 2] = f[i * 4 + 2] * 255; d[i * 4 + 3] = f[i * 4 + 3] * 255; } return { width: W, height: H, data: d };
}

// ---------------------------------------------------------------- 🧠 it learns: for each kind of photo, which camera and how strong this person likes it
const SUIT = { person: ["float", "orbit", "push"], fire: ["push", "float"], fall: ["rise", "push", "slide"], sea: ["push", "slide", "float"], pet: ["orbit", "push", "float"], food: ["orbit", "push", "slide"], night: ["slide", "push", "pull"], sky: ["rise", "push"], nature: ["push", "slide", "rise"], city: ["slide", "push", "rise"], inside: ["push", "slide", "orbit"], thing: ["orbit", "push", "slide"] }, MUCH = { person: .8, fire: .8, fall: .9, pet: .8, food: .9 };
const read = () => { try { return JSON.parse(localStorage.getItem("alive_taste")) || {}; } catch { return {}; } }, keep = t => { try { localStorage.setItem("alive_taste", JSON.stringify(t)); } catch {} };
export const taste = () => read();
// w: how sure it is of what the person meant (1: said so, .5: chose another one, .3: left it in the video that came out)
export function learn(al, live, w) { if (!al || !live?.cam) return; const t = read(), k = t[al.kind] ??= { cam: {}, n: 0 }, c = k.cam[live.cam] ??= [0, 0]; if (w > 0) c[0] += w; else c[1] -= w; k.n += Math.abs(w); if (w > 0 && live.asked) k.a = +((k.a ?? 1) * .7 + clamp(live.asked, .3, 2) * .3).toFixed(3); keep(t); }
export function rank(al, no = []) { const k = read()[al.kind] || { cam: {} }, all = read(), own = SUIT[al.kind] || SUIT.thing, of = c => { const [a, b] = k.cam[c] || [0, 0]; let x = 0, y = 0; for (const [z, q] of Object.entries(all)) if (z !== al.kind) { x += q.cam[c]?.[0] || 0; y += q.cam[c]?.[1] || 0; } const i = own.indexOf(c); return (a - b) / (a + b + 1.5) * 1.6 + (x - y) / (x + y + 4) * .5 + (i < 0 ? -.45 : .3 - i * .15); }; return Object.keys(CAMS).filter(c => c !== "still" && !no.includes(c)).sort((a, b) => of(b) - of(a)); }
export const best = (al, no) => { const cam = rank(al, no)[0] || al.cam; return { cam, a: +((MUCH[al.kind] ?? 1) * (read()[al.kind]?.a ?? 1)).toFixed(3) }; };

// ---------------------------------------------------------------- 📦 9.2 the app's own photos carry their depth with them (library/deep, worked out once by server/alive.py): no server, no waiting
// j: d3 = near | behind | how solid, three greys side by side; patch = what stands behind the near things, only where a camera can uncover it
export async function own(j, img) {
  const at = s => createImageBitmap(b64(s, "image/webp"), { colorSpaceConversion: "none", premultiplyAlpha: "none" }), cvs = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }, out = (c, type, q) => new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(new Error("photo")), type, q)), flat = (r, g, b) => { const c = cvs(4, 4), x = c.getContext("2d"); x.fillStyle = `rgb(${r},${g},${b})`; x.fillRect(0, 0, 4, 4); return out(c, "image/png"); };
  const d = await at(j.d3), w = Math.floor(d.width / 3), h = d.height, c = cvs(w * 3, h), g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(d, 0, 0); const s = g.getImageData(0, 0, w * 3, h).data, m = new ImageData(w, h), o = m.data; for (let y = 0, i = 0; y < h; y++) for (let x = 0, k = y * w * 12; x < w; x++, i += 4, k += 4) { o[i] = s[k]; o[i + 1] = s[k + w * 4]; o[i + 2] = s[k + w * 8]; o[i + 3] = 255; }
  const mc = cvs(w, h); mc.getContext("2d").putImageData(m, 0, 0); const pc = cvs(img.width, img.height), p = pc.getContext("2d"); p.drawImage(img, 0, 0); if (j.patch) p.drawImage(await createImageBitmap(b64(j.patch, "image/webp")), 0, 0, pc.width, pc.height); const { d3, patch, live, flow, ...r } = j, [maps, plate, l, f] = await Promise.all([out(mc, "image/png"), out(pc, "image/jpeg", .9), live ? b64(live, "image/webp") : flat(0, 0, 0), flow ? b64(flow, "image/webp") : flat(128, 128, 0)]); d.close?.(); return { ...r, maps, plate, live: l, flow: f, own: 1 };
}

// ---------------------------------------------------------------- 📵 no server: the phone's own eye. Rougher: the ground comes nearer towards the bottom, the person (cut out by person.js) stands on it
export async function guess(img, me) {
  const W = 512, H = Math.max(64, Math.round(512 * img.height / img.width)), cvs = (w = W, h = H) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }, D = new Float32Array(W * H), M = new Float32Array(W * H), c = cvs(), g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0, W, H); const pic = g.getImageData(0, 0, W, H).data; let share = 0, box = [W, H, 0, 0];
  if (me) { g.clearRect(0, 0, W, H); g.drawImage(me, 0, 0, W, H); const a = g.getImageData(0, 0, W, H).data; for (let i = 0; i < W * H; i++) { const v = M[i] = a[i * 4 + 3] / 255; if (v > .5) { share++; const x = i % W, y = i / W | 0; box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)]; } } } share /= W * H; const some = share > .015 && share < .85, near = .72;
  for (let y = 0; y < H; y++) { const v = clamp((y / H - .38) / .62, 0, 1) ** 1.3 * .62; for (let x = 0; x < W; x++) { const i = y * W + x; D[i] = some && M[i] > .5 ? Math.max(near, v) : v; } }
  // what is behind the person: colours of around it, spread from the outside in on smaller and smaller pictures
  const plate = cvs(), pg = plate.getContext("2d"); pg.drawImage(img, 0, 0, W, H); if (some) { let l = [], w = W, h = H, cur = new Float32Array(W * H * 4); for (let i = 0; i < W * H; i++) { const k = M[i] < .04 ? 1 : 0; for (let j = 0; j < 3; j++) cur[i * 4 + j] = pic[i * 4 + j] * k; cur[i * 4 + 3] = k; } for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (M[y * W + x] > .04) for (const [a, b] of [[3, 0], [-3, 0], [0, 3], [0, -3]]) { const q = (y + b) * W + x + a; if (x + a >= 0 && x + a < W && y + b >= 0 && y + b < H && M[q] < .04) cur[q * 4 + 3] = Math.min(cur[q * 4 + 3], .999); }
    while (Math.min(w, h) > 2) { l.push([cur, w, h]); const w2 = w + 1 >> 1, h2 = h + 1 >> 1, n = new Float32Array(w2 * h2 * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const a = (y * w + x) * 4, b = ((y >> 1) * w2 + (x >> 1)) * 4; for (let j = 0; j < 4; j++) n[b + j] += cur[a + j]; } for (let i = 0; i < w2 * h2; i++) { const k = n[i * 4 + 3]; if (k > 1) for (let j = 0; j < 4; j++) n[i * 4 + j] /= k; } cur = n; w = w2; h = h2; }
    while (l.length) { const [up, W2, H2] = l.pop(); for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) { const i = (y * W2 + x) * 4, k = up[i + 3]; if (k >= .99) continue; const fx = clamp((x + .5) / 2 - .5, 0, w - 1), fy = clamp((y + .5) / 2 - .5, 0, h - 1), x0 = fx | 0, y0 = fy | 0, x1 = Math.min(w - 1, x0 + 1), y1 = Math.min(h - 1, y0 + 1), ax = fx - x0, ay = fy - y0; let s = 0; const v = [0, 0, 0]; for (const [q, z] of [[y0 * w + x0, (1 - ax) * (1 - ay)], [y0 * w + x1, ax * (1 - ay)], [y1 * w + x0, (1 - ax) * ay], [y1 * w + x1, ax * ay]]) { const kk = cur[q * 4 + 3]; s += z * kk; for (let j = 0; j < 3; j++) v[j] += cur[q * 4 + j] * z; } if (s > 0) for (let j = 0; j < 3; j++) up[i + j] = up[i + j] + v[j] / s * (1 - k); up[i + 3] = Math.max(k, s > 0 ? 1 : 0); } cur = up; w = W2; h = H2; }
    const im = pg.getImageData(0, 0, W, H); for (let i = 0; i < W * H; i++) { const k = clamp(M[i] * 14, 0, 1); for (let j = 0; j < 3; j++) im.data[i * 4 + j] = im.data[i * 4 + j] * (1 - k) + cur[i * 4 + j] * k; } pg.putImageData(im, 0, 0); }
  const maps = cvs(), mg = maps.getContext("2d"), o = mg.createImageData(W, H); for (let y = 0; y < H; y++) { const v = clamp((y / H - .38) / .62, 0, 1) ** 1.3 * .62; for (let x = 0; x < W; x++) { const i = y * W + x; let k = M[i]; if (some && k <= .5) for (const s of [2, 4]) { if (Math.max(M[Math.min(H - 1, y + s) * W + x], M[Math.max(0, y - s) * W + x], M[y * W + Math.min(W - 1, x + s)], M[y * W + Math.max(0, x - s)]) > .5) { D[i] = Math.max(near, v); break; } } o.data[i * 4] = D[i] * 255; o.data[i * 4 + 1] = v * 255; o.data[i * 4 + 2] = some && D[i] > v + .05 ? clamp((k - .1) / .7, 0, 1) * 255 : 255; o.data[i * 4 + 3] = 255; } } mg.putImageData(o, 0, 0);
  const flat = (r, gg, b) => { const q = cvs(8, 8), z = q.getContext("2d"); z.fillStyle = `rgb(${r},${gg},${b})`; z.fillRect(0, 0, 8, 8); return q; }, blob = (q, t = "image/png") => new Promise(ok => q.toBlob(ok, t, .92)); const people = some ? [[box[0] / W, box[1] / H, (box[2] - box[0]) / W, (box[3] - box[1]) / H]] : [];
  return { v: 1, rough: true, w: img.width, h: img.height, kind: some ? "person" : "thing", cam: some ? "float" : "push", much: .7, can: { water: 0, sky: 0, plant: 0, fire: 0, lamp: 0 }, people, maps: await blob(maps), live: await blob(flat(0, 0, 0)), flow: await blob(flat(128, 128, 0)), plate: await blob(plate, "image/jpeg") };
}
