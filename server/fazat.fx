// ✨ 10.1 «الفازات»: what a big studio does with a picture, written here from nothing, one small program for each. The same words run on the phone's graphics chip
// (js/fazat.js) and on the server (fazat.py, through Skia), so what is seen in the app is what the director puts in its film. No model, no key, no waiting.
// A program is given: P(u) the picture, B(u) what stands behind its subject, M(u) how much a point belongs to the subject, D(u) how near it is; u goes from 0 to 1,
// down is more. t: 0..1 through its time, s: seconds, k: how strong, asp: height over width, C: the middle of the subject, Q: its box, c1 c2 c3: the film's colours.
//@ = id | kind (do: something happens to the subject, look: the whole picture) | name | other ways to say it | seconds | needs a subject (1) or not (0), v: works on a video too, where nobody knows what is behind the person

//@ dust|do|يتبخّر غبار|غبار رماد يتفتّت يتبخر يختفي disintegrate dust ash snap thanos|4|1
vec4 fx(vec2 u){
  vec4 c = vec4(B(u), 1.); float g = 190., p = t * 1.5 - .12; vec2 wn = vec2(noise(u * 5. + s * .2), noise(u * 5. + 9.));
  float o0 = 1. - (u.x - Q.x) / max(.05, Q.z - Q.x), keep = o0 * .75 + fbm(u * vec2(9., 9. * asp)) * .5;
  if (M(u) > .02) c.rgb = mix(c.rgb, P(u), M(u) * smoothstep(p - .02, p + .02, keep));
  for (int i = 1; i < 15; i++) {
    float a = float(i) / 15.; vec2 w = vec2(.62, -.34) * a * a + vec2(a * .10, 0.); w += (wn - .5) * a * .5;
    vec2 q = u - w, e = floor(q * vec2(g, g * asp)), m = (e + .5) / vec2(g, g * asp); float r = hash(e);
    if (r < .35 + a * .5 || M(m) < .5) continue;
    float o = (1. - (m.x - Q.x) / max(.05, Q.z - Q.x)) * .75 + fbm(m * vec2(9., 9. * asp)) * .5, age = (p - o) * 1.7;
    if (abs(age - a) > .07) continue;
    vec2 f = fract(q * vec2(g, g * asp)) - .5; float d = smoothstep(.5, .3, length(f) / (1. - a * .55));
    c.rgb = mix(c.rgb, P(m) * (1. - a * .35), d * (1. - a));
  }
  return c;
}
//@ melt|do|يذوب|يسيح شمعة ذوبان melt liquid drip|4|1
vec4 fx(vec2 u){
  float p = t * t * (3. - 2. * t), h = max(.05, Q.w - Q.y), top = Q.y + h * p * .93, v = (u.y - top) / max(.02, Q.w - top);
  float n = noise(vec2(u.x * 26., 2.)) * .6 + noise(vec2(u.x * 60., 7.)) * .4, run = p * (n - .35) * .5;
  float wide = 1. + p * 1.6 * smoothstep(.45, 1., v), sway = (noise(vec2(u.y * 9. + s * .5, s * .3)) - .5) * .06 * p;
  vec2 q = vec2(C.x + (u.x - C.x) / wide + sway * v, Q.y + h * clamp(v - run * (1. - v), -1., 2.)); float m = v < -.2 ? 0. : M(q);
  float e = .004; vec2 nr = vec2(M(q + vec2(e, 0.)) - M(q - vec2(e, 0.)), M(q + vec2(0., e)) - M(q - vec2(0., e)));
  vec3 a = P(q); float gl = pow(clamp(noise(vec2(q.x * 30. + n * 5., u.y * 8. - s * .8)), 0., 1.), 6.) * p; a = mix(a, a * 1.12 + gl * .9 + dot(nr, vec2(-.25, -.35)) * p, min(1., p * 2.));
  vec3 b = B(u); float sh = smoothstep(.0, .06, u.y - Q.w + .07) * smoothstep(.10, .0, abs(u.y - Q.w)) * smoothstep(.45 * wide, .0, abs(u.x - C.x)) * .5 * p; b *= 1. - sh;
  return vec4(mix(b, a, m), 1.);
}
//@ gone|do|يغبر|يختفي شبح يطيح في الهواء vanish invisible ghost teleport|3|1
vec4 fx(vec2 u){
  float p = smoothstep(.15, .85, t), y = (u.y - Q.y) / max(.05, Q.w - Q.y), e = 1.15 - p * 1.35, n = (noise(vec2(u.x * 40., u.y * 6. * asp - s * 3.)) - .5) * .12, d = y - e + n;
  float gone = smoothstep(-.01, .01, d), near = exp(-abs(d) * 26.) * step(.02, p) * step(p, .98); vec2 q = u + vec2((hash(vec2(floor(u.y * 160.), floor(s * 24.))) - .5) * .05 * near, 0.);
  float m = M(q); vec3 c = mix(B(u), P(q), m * (1. - gone)); c += mix(c1, vec3(1.), .55) * near * (m * 1.1 + .12 * smoothstep(.5, 0., abs(u.x - C.x) / max(.05, Q.z - Q.x)));
  float st = step(.985, hash(floor(vec2(u.x * 120., u.y * 120. * asp + s * 40.)))); c += st * exp(-abs(d - .1) * 9.) * m * step(.02, p) * step(p, .99);
  return vec4(c, 1.);
}
//@ burn|do|يتحرق|نار يحترق ورقة محروقة burn fire paper|4|1
vec4 fx(vec2 u){
  float n = fbm(u * vec2(6., 6. * asp) + 3.), y = (Q.w - u.y) / max(.05, Q.w - Q.y), o = n * .62 + y * .55, p = t * 1.35 - .12, d = o - p, m = M(u);
  vec3 a = P(u), c = mix(B(u), a, m * smoothstep(0., .012, d)); float ch = smoothstep(.16, .0, d) * smoothstep(-.004, .004, d) * m; c = mix(c, vec3(.05, .025, .02), ch * .85);
  float e = exp(-abs(d) * 60.) * m, f = noise(u * vec2(40., 30. * asp) + vec2(0., s * 6.)); c += vec3(1.8, .62, .12) * e * (.6 + .9 * f);
  float g = 0.; for (int i = 0; i < 6; i++) { float r = float(i); vec2 w = vec2(u.x * 34. + r * 7. + sin(s * 2. + r + u.y * 20.) * .6, u.y * 34. * asp + s * (7. + r * 2.)), ce = floor(w); float h = hash(ce + r * 3.1); if (h > .955) g += smoothstep(.22, .0, length(fract(w) - .5)) * smoothstep(-.35, -.02, d) * step(d, .25); }
  c += vec3(1.6, .7, .2) * g * step(.03, t) * smoothstep(.6, 0., abs(u.x - C.x)); return vec4(c, 1.);
}
//@ wave|do|الدنيا تتموّج|عمارات تتموج موجة حيوط architecture wave ripple buildings|4|1v
vec4 fx(vec2 u){
  float a = smoothstep(0., .2, t) * smoothstep(1., .85, t) * k * 1.3, d = length((u - C) * vec2(1., asp)), w = sin(d * 26. - s * 6.) * exp(-d * .8); vec2 r = normalize((u - C) * vec2(1., asp) + 1e-4);
  vec2 q = u + r * w * .028 * a + vec2(sin(u.y * asp * 11. + s * 3.) * .018, sin(u.x * 10. - s * 2.6) * .016) * a; vec3 b = B(q) * (1. + w * .22 * a); return vec4(mix(b, P(u), M(u)), 1.);
}
//@ fold|do|الدنيا تتطوى|تتطوى تنقلب المدينة فوقي inception fold world bend|5|0v
vec4 fx(vec2 u){
  float p = smoothstep(.05, .8, t), hz = .94 * p, y = hz - u.y, bend = 1. + .55 * u.y; vec3 b = B(vec2(.5 + (u.x - .5) * mix(1., .96, p), u.y)); b *= mix(1., .82, p);
  if (y > 0.) { vec2 q = vec2(1. - (.5 + (u.x - .5) * bend), y * (1. + .10 * sin(u.x * 3.14))); vec3 a = B(q); a = mix(a, vec3(.62, .68, .76) * (.4 + lum(b)), .20 * (1. - y / max(hz, .01))); b = mix(b, a, smoothstep(.0, .30, y) * smoothstep(0., .1, p)); }
  return vec4(mix(b, P(u), M(u)), 1.);
}
//@ tilt|do|الدنيا مايلة|تتمايل مائلة ميلان incline tilted world slope|4|1
vec4 fx(vec2 u){
  float a = (smoothstep(.05, .35, t) - smoothstep(.7, .95, t)) * .55 * (1. + .06 * sin(s * 5.)) * k * 1.5; vec2 q = (u - vec2(.5, .62)) * vec2(1., asp); q = mat2(cos(a), sin(a), -sin(a), cos(a)) * q / (1. + abs(a) * 1.05); q = q / vec2(1., asp) + vec2(.5, .62);
  float lean = (u.y - Q.w) * -.10 * a; return vec4(mix(B(q), P(u + vec2(lean, 0.)), M(u + vec2(lean, 0.))), 1.);
}
//@ layers|do|طبقات مقصوصة|ورق مقصوص يتفكك طبقات cutout layers paper pop up|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(.05, .35, t) - smoothstep(.75, .97, t); vec3 c = c1 * .5 + .08; vec2 z = (u - .5);
  for (int i = 0; i < 4; i++) { float f = float(i) / 3., sc = 1. + p * (.16 * (1.5 - f * 3.) * -.35 + .10 * f), sp = p * (f - .5); vec2 q = .5 + z / sc + vec2(sin(s * 1.2 + f * 4.) * .016, .05 * sp) * (.4 + f) * p;
    float th = f * .72, e = .012, d = i == 3 ? M(q) : D(q) + noise(q * 14.) * .03, m = i == 0 ? 1. : i == 3 ? smoothstep(.35, .6, d) : smoothstep(th - e, th + e, d); vec2 o = vec2(.012, .016) * p * (.5 + f), rr = vec2(.0045, .0045 / asp) * p;
    float sh = i == 0 ? 0. : i == 3 ? M(q - o) : smoothstep(th - .05, th + .05, D(q - o)), ri = i == 0 ? 0. : i == 3 ? max(max(M(q + rr), M(q - rr)), max(M(q + rr * vec2(1., -1.)), M(q - rr * vec2(1., -1.)))) : m;
    c *= 1. - .5 * sh * p; if (i == 3) c = mix(c, vec3(.98, .96, .92), smoothstep(.3, .6, ri) * p); vec3 a = i == 3 ? P(q) : B(q); c = mix(c, a, m); }
  return vec4(c, 1.);
}
//@ clones|do|نسخ منّي|نسخ جيش نسخ مكرر clones copies army|4|1v
vec4 fx(vec2 u){
  vec3 c = B(u); float w = max(.12, Q.z - Q.x), sc = mix(1., min(1., .46 / w), smoothstep(0., .28, t)); u = vec2(C.x, Q.w) + (u - vec2(C.x, Q.w)) / sc;
  for (int i = 7; i > 0; i--) { float r = float((i + 1) / 2), side = (odd(i) < .5) ? 1. : -1., p = smoothstep(.06 + .07 * r, .30 + .07 * r, t); p = p * (1. + .25 * sin(p * 3.14)); float z = 1. - .13 * r; vec2 a = vec2(C.x + side * w * .62 * r * p, Q.w - .035 * r * p + abs(sin(s * 3. + r * 1.7)) * -.006), q = vec2(C.x, Q.w) + (u - a) / mix(1., z, p); if (side > 0.) q.x = 2. * C.x - q.x; float m = M(q) * step(.02, p); c = mix(c, P(q) * (1. - .10 * r), m); }
  return vec4(mix(c, P(u), M(u)), 1.);
}
//@ endless|do|بلا نهاية|يدخل في روحو تصويرة في تصويرة infinite zoom droste|5|0v
vec4 fx(vec2 u){
  float n = 3.2, z = pow(n, fract(t * 3.)); vec2 o = mix(vec2(.5), C, .5), q = o + (u - o) / z; vec3 c = P(q); float f = 1.;
  for (int i = 0; i < 4; i++) { vec2 v = o + (q - o) * n, b = min(v, 1. - v); float m = smoothstep(-.02, .02, min(b.x, b.y)); float fr = smoothstep(-.03, -.02, min(b.x, b.y * 1.)) - m; c = mix(c, vec3(.97), clamp(fr, 0., 1.) * .9); if (m > 0.) c = mix(c, P(v), m); q = v; if (min(b.x, b.y) < -.05) break; }
  return vec4(c, 1.);
}
//@ peel|do|ستيكر يتقلّع|ستيكر لصقة يتقشر sticker peel|3.5|1
vec4 fx(vec2 u){
  vec2 r = vec2(.011, .011 / asp); float m0 = 0.; for (int i = 0; i < 8; i++) { float a = float(i) * .7854; m0 = max(m0, M(u + vec2(cos(a), sin(a)) * r)); } m0 = max(m0, M(u));
  vec2 n = normalize(vec2(.75, .66)); float lo = dot(Q.xy, n), hi = dot(Q.zw, n), p = mix(hi + .02, lo - .1, smoothstep(.15, .9, t) * .82), d = dot(u, n) - p; vec3 b = B(u); float R = .075;
  vec3 st = mix(vec3(.985), P(u), smoothstep(.4, .6, M(u))); float on = smoothstep(.35, .55, m0); b *= 1. - .35 * on * smoothstep(-.03, .0, d) * smoothstep(.12, .0, d) * step(0., t - .15); vec3 c = d < 0. ? mix(b * (1. - .16 * M(u + vec2(-.008, -.008)) * (1. - on)), st, on) : b;
  if (d > -.16 && t > .15) { float x = d, a = x < R && x > -R ? asin(clamp(x / R, -1., 1.)) : 0.; float un = R * (3.1416 - a) ; vec2 q = u - n * x + n * un * 1.; float mb = 0.; for (int i = 0; i < 6; i++) { float g = float(i) * 1.0472; mb = max(mb, M(q + vec2(cos(g), sin(g)) * r)); } if (x < R && x > -.02) { float l = .80 + .22 * cos(a * 1.3 - .5); c = mix(c, vec3(.93, .93, .95) * l, smoothstep(.35, .55, mb)); } }
  return vec4(c, 1.);
}
//@ gold|do|يولّي ذهب|ذهب تمثال ذهبي gold statue midas|4|1v
vec4 fx(vec2 u){
  float y = (Q.w - u.y) / max(.05, Q.w - Q.y), n = fbm(u * vec2(12., 12. * asp)) * .22, p = t * 1.45 - .12, d = p - y - n + .11, m = M(u); vec2 e = vec2(.005, .005 / asp);
  float x0 = lum(P(u - vec2(e.x, 0.)) + P(u - vec2(e.x * 2.4, e.y))) * .5, x1 = lum(P(u + vec2(e.x, 0.)) + P(u + vec2(e.x * 2.4, e.y))) * .5, y0 = lum(P(u - vec2(0., e.y)) + P(u - vec2(e.x, -e.y * 2.4))) * .5, y1 = lum(P(u + vec2(0., e.y)) + P(u + vec2(-e.x, e.y * 2.4))) * .5, l = (x0 + x1 + y0 + y1) * .25, dx = x1 - x0, dy = y1 - y0; vec3 nn = normalize(vec3(-dx * 2.4, -dy * 2.4, 1.));
  float r = nn.x * .8 + nn.y * 1.3 + l * 1.1 + s * .05, env = .5 + .5 * sin(r * 7.), hi = pow(clamp(dot(nn, normalize(vec3(-.4, -.6, .7))), 0., 1.), 24.); vec3 g = mix(vec3(.26, .11, .01), vec3(1., .70, .20), smoothstep(.1, .85, env * .45 + l * .65)); g = mix(g, vec3(1., .93, .66), smoothstep(.72, 1., env * .4 + l * .6)) + hi * .4;
  vec3 c = mix(P(u), g, smoothstep(0., .02, d)); c += vec3(1.3, .9, .35) * exp(-abs(d) * 45.) * step(.02, t) * step(t, .97); return vec4(mix(B(u), c, m), 1.);
}
//@ ice|do|يتجمّد|ثلج يتجمد جليد freeze ice frozen|4|1v
vec4 fx(vec2 u){
  float y = (Q.w - u.y) / max(.05, Q.w - Q.y), n = fbm(u * vec2(14., 14. * asp)), p = t * 1.4 - .1, d = p - y - n * .3 + .15, on = smoothstep(0., .04, d); vec2 v = vor(u * vec2(16., 16. * asp)); float cr = smoothstep(.07, .0, v.y);
  vec2 q = u + (vec2(hash(vec2(v.x, 1.)), hash(vec2(v.x, 2.))) - .5) * .018 * on; float l = lum(P(q)), m = M(u); vec3 g = mix(vec3(.10, .30, .48), vec3(.86, .97, 1.), smoothstep(.05, .85, l * .85 + hash(vec2(v.x, 3.)) * .22)); g = mix(g, P(q), .22) + cr * .20 + pow(noise(u * vec2(60., 60. * asp)), 7.) * .8;
  vec3 c = mix(P(u), g, on) + vec3(.6, .9, 1.) * exp(-abs(d) * 40.) * step(.02, t) * step(t, .97); vec3 b = mix(B(u), B(u) * vec3(.72, .86, 1.05), smoothstep(.1, .8, t) * .8); c = mix(b, c, m); float fr = smoothstep(.5, .95, length(u - .5) * 1.25 + n * .4 - .25) * smoothstep(.4, 1., t); return vec4(mix(c, vec3(.88, .96, 1.), fr * .75), 1.);
}
//@ stone|do|يولّي تمثال|حجر رخام تمثال stone marble statue medusa|4|1v
vec4 fx(vec2 u){
  float y = (Q.w - u.y) / max(.05, Q.w - Q.y), n = fbm(u * vec2(10., 10. * asp)), p = t * 1.4 - .1, d = p - y - n * .25 + .12, on = smoothstep(0., .015, d); float l = lum(P(u)); vec2 e = vec2(.0025, .0025 / asp); float em = lum(P(u + e)) - lum(P(u - e)), ve = pow(1. - abs(fbm(u * vec2(5., 5. * asp) + n * 2.) * 2. - 1.), 9.);
  vec3 g = vec3(.80, .785, .75) * (.38 + .72 * smoothstep(.0, .9, l)) - em * .9; g -= ve * .20; g *= .94 + .12 * hash(floor(u * R * .5)); float ck = smoothstep(.035, .0, vor(u * vec2(7., 7. * asp) + n).y) * smoothstep(.0, .1, d) * smoothstep(.25, .05, d); vec3 c = mix(P(u), g * (1. - ck * .8), on);
  return vec4(mix(B(u), c, M(u)), 1.);
}
//@ neon|do|خطّ نيون|نيون نيون حدود ضو outline neon glow line|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(.02, .35, t), gl = 0., ln = 0.; for (int i = 0; i < 16; i++) { float a = float(i) * .3927, w = mod(float(i), 4.) + 1.; vec2 o = vec2(cos(a), sin(a) / asp); gl += abs(M(u + o * .010 * w) - M(u - o * .010 * w)) / w; if (i < 8) ln = max(ln, abs(M(u + o * .0035) - M(u - o * .0035))); }
  float an = atan((u.y - C.y) * asp, u.x - C.x) / TAU + .5, run = smoothstep(an - .02, an + .02, p * 1.05), fl = .86 + .14 * noise(vec2(s * 14., 1.)); vec3 nc = mix(c1, c2, .5 + .5 * sin(an * TAU * 2. + s * 2.)); nc = nc / max(.35, max(nc.r, max(nc.g, nc.b)));
  vec3 c = mix(B(u) * mix(1., .20, p), P(u) * mix(1., .55, p), M(u)); c += nc * gl * .20 * run * fl + nc * M(u) * .05 * p; c = mix(c, mix(nc, vec3(1.), .72), smoothstep(.25, .75, ln) * run); return vec4(c, 1.);
}
//@ scan|do|مسح ليزر|ليدار سكانير نقاط ثلاثي lidar scan point cloud|4|0v
vec4 fx(vec2 u){
  float p = t * 2.4, d = D(u), a = (1. - d) * .8 + abs(u.x - .5) * .3, f = p - a, on = smoothstep(0., .02, f) * smoothstep(1.25, 1.05, f); vec2 g = vec2(150., 150. * asp), e = (floor(u * g) + .5) / g; float dd = D(e), q = length(fract(u * g) - .5), dt = smoothstep(.42, .22, q + (1. - dd) * .12);
  vec3 h = .5 + .5 * cos(TAU * (dd * .9 + vec3(.0, .33, .67)) + 3.6), c = h * dt * (.35 + .9 * lum(P(e))) + vec3(.01, .015, .03); float fa = smoothstep(1.05, 1.25, f); c = mix(P(u), c, on); c += mix(c1, vec3(1.), .4) * (exp(-abs(f) * 38.) + exp(-abs(f - 1.15) * 30.) * .7); return vec4(c + fa * 0., 1.);
}
//@ holo|do|هولوغرام|هولوغرام شبح ازرق مستقبل hologram|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(.0, .2, t), j = step(.94, hash(vec2(floor(s * 12.), 3.))) * (hash(vec2(floor(u.y * 40.), floor(s * 24.))) - .5) * .05, m = M(u + vec2(j, 0.)), y = u.y * R.y / max(1., R.y / 420.); vec2 q = u + vec2(j, 0.); vec3 a = vec3(lum(P(q - vec2(.004, 0.))), lum(P(q)), lum(P(q + vec2(.004, 0.)))), hc = mix(c2, vec3(.25, .85, 1.), .75);
  float sl = .72 + .28 * sin(y * 1.9 - s * 9.), bar = exp(-abs(fract(u.y * 1.2 - s * .35) - .5) * 14.); vec3 h = hc * (a * 1.25 + .14) * sl + hc * bar * .5; float ri = 0.; for (int i = 0; i < 8; i++) { float w = float(i) * .7854; ri += 1. - M(q + vec2(cos(w), sin(w) / asp) * .008); } h += hc * ri * .11;
  vec3 b = B(u) * mix(1., .28, p); float fl = .9 + .1 * noise(vec2(s * 20., 2.)), cone = smoothstep(.34, .0, abs(u.x - C.x) - (Q.w + .08 - u.y) * .18) * smoothstep(Q.y - .05, Q.w + .05, u.y) * step(u.y, Q.w + .08); b += hc * cone * .16 * p; return vec4(mix(b, mix(P(u), h * fl + b * .35, p), m), 1.);
}
//@ shatter|do|يتكسّر كيما الزجاج|زجاج يتكسر مكسور shatter glass break|3|0v
vec4 fx(vec2 u){
  vec2 o = C, g = vec2(7., 7. * asp); float hit = .28, p = max(0., t - hit) / (1. - hit); vec3 c = B(u) * .35 * smoothstep(0., .4, p); if (Q.z - Q.x > .97) c = vec3(.02);
  if (t < hit) { float z = 1. + .02 * t; return vec4(P(.5 + (u - .5) / z), 1.); }
  for (int i = 0; i < 7; i++) { float a = 1. - float(i) / 7., f = p * p * (1.2 + a * 1.6), th = p * a; vec2 q = o + (u - o) / (1. + th * .9) + vec2(0., -f * (.25 + a * .5)); float r = (a - .5) * p * 1.5; q = o + mat2(cos(r), sin(r) / asp, -sin(r) * asp, cos(r)) * (q - o); vec2 v = vor(q * g); if (floor(hash(vec2(v.x, 5.)) * 7.) != float(6 - i) || q.x < 0. || q.y < 0. || q.x > 1. || q.y > 1.) continue; float e = smoothstep(.035, .0, v.y), gl = pow(hash(vec2(v.x, floor(s * 7.))), 5.); vec3 x = P(q + (hash(vec2(v.x, 8.)) - .5) * .03) * (1. + gl * .8 * p); c = mix(x, vec3(.9, .97, 1.), e * .75); }
  float cr = smoothstep(.05, .0, vor(u * g).y) * smoothstep(.12, .0, p); c += cr * .5 + exp(-p * 20.) * .7; return vec4(c, 1.);
}
//@ cubes|do|يتبنى مكعّبات|مكعبات بيكسل يتجمع lego cubes voxel build pixel|4|1
vec4 fx(vec2 u){
  vec3 c = B(u); vec2 g = vec2(42., 42. * asp); float p = t * 1.9;
  for (int i = 0; i < 9; i++) { float a = float(i) / 8.; vec2 w = vec2((hash(vec2(floor(u.x * 21.), 3.)) - .5) * .7, -.85) * a * a, q = u - w, e = floor(q * g), m = (e + .5) / g; if (M(m) < .5) continue; float y = (Q.w - m.y) / max(.05, Q.w - Q.y), st = y * .85 + hash(e) * .25, age = clamp((p - st) / .42, 0., 1.), h = 1. - age; if (p < st || abs(h - a) > .0626) continue; vec2 f = fract(q * g); float be = min(min(f.x, f.y), min(1. - f.x, 1. - f.y)); vec3 x = P(m); x *= .86 + .28 * smoothstep(.0, .16, 1. - f.y) * step(f.y, .16) - .22 * step(.86, f.y) + .10 * step(f.x, .14); float ro = smoothstep(.32, .26, length(f - .5)); x *= 1. + .10 * ro; c = x * mix(1., .7, smoothstep(.05, .0, be)); }
  float done = smoothstep(.86, .97, t); return vec4(mix(c, mix(B(u), P(u), M(u)), done), 1.);
}
//@ flame|do|جسم من نار|لهيب يشعل نار حواليه on fire flames body|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(0., .25, t), f = 0.; for (int i = 0; i < 12; i++) { float a = float(i) / 12.; vec2 q = u + vec2((noise(vec2(u.x * 11. + a * 2., u.y * 6. * asp + s * 3.6)) - .5) * .15 * a, a * .27); f += M(q) * (1. - a) * .17; }
  float n = fbm(vec2(u.x * 13., u.y * 9. * asp + s * 4.6)), h = clamp(f * 1.35 - .10 + (n - .5) * 2.1 * smoothstep(0., .35, f), 0., 1.) * p, m = M(u); vec3 fc = mix(vec3(.9, .10, .01), vec3(1., .55, .06), smoothstep(.12, .5, h)); fc = mix(fc, vec3(1., .93, .55), smoothstep(.5, .95, h)) * smoothstep(.02, .28, h) * 1.35;
  vec3 b = B(u) * mix(1., .35, p) * vec3(1.05, .95, .9), a = P(u) * mix(1., .62, p) * vec3(1.15, .95, .82); vec3 c = mix(b + fc, a + fc * .42 * smoothstep(.25, .8, n), m); c += vec3(.35, .12, .02) * p * exp(-length((u - C) * vec2(1., asp)) * 2.2) * (.85 + .15 * noise(vec2(s * 9., 4.))); return vec4(c, 1.);
}
//@ portal|do|بوّابة سحرية|بوابة دائرة سحر portal gate magic circle|4.5|1v
vec4 fx(vec2 u){
  float p = smoothstep(.08, .5, t); p *= 1. + .05 * sin(s * 3.); vec2 d = (u - vec2(C.x, mix(C.y, Q.y + (Q.w - Q.y) * .38, .7))) * vec2(1., asp); float r = length(d), a = atan(d.y, d.x), RR = .44 * p, w = fbm(vec2(a * 3. + s * 2.4, r * 9. - s)) * .05, x = r - RR - w * p;
  vec2 q = u + d * .3 / vec2(1., asp); float st = pow(noise(u * 190.), 22.) * 5.; vec3 in1 = mix(c3 * .15, c1 * .55, fbm(vec2(a * 1.3 - s * .4 + r * 8., r * 5. - s * .7))) + mix(c2, vec3(1.), .4) * pow(fbm(vec2(a * 2. + r * 12. - s, r * 4.)), 3.) * 1.2 + st; vec3 b = B(u) * mix(1., .55, p), c = mix(b, in1, smoothstep(.004, -.01, x) * step(.01, p));
  vec3 oc = vec3(1., .56, .14); float sp = pow(noise(vec2(a * 46. + s * 21., r * 34. - s * 9.)), 3.) * exp(-abs(x) * 15.) * 3.4; c += oc * (exp(-abs(x) * 58.) * 1.7 + sp) * step(.01, p) + oc * exp(-abs(x) * 7.) * .22 * p; vec3 su = P(u) + oc * .16 * p * smoothstep(.5, .0, abs(x)); return vec4(mix(c, su, M(u)), 1.);
}
//@ shock|do|موجة انفجار|انفجار صدمة shockwave explosion blast|2.5|0v
vec4 fx(vec2 u){
  float hit = .22, p = max(0., t - hit) / (1. - hit), r0 = p * 1.7; vec2 d = (u - C) * vec2(1., asp); float r = length(d), x = r - r0, ring = exp(-x * x * 170.) * (1. - p) * step(.001, p); vec2 n = d / max(r, 1e-3) / vec2(1., asp), sh = (vec2(noise(vec2(s * 34., 1.)), noise(vec2(s * 31., 5.))) - .5) * .05 * exp(-p * 5.) * step(.001, p), q = .5 + (u - .5) * (1. - .05 * smoothstep(0., hit, t) * exp(-p * 6.)) + sh - n * ring * .085;
  vec3 c = vec3(P(q - n * ring * .012).r, P(q).g, P(q + n * ring * .012).b); c *= 1. + ring * .55; float du = fbm(vec2(atan(d.y, d.x) * 5., r * 4. - s * 1.5)) * smoothstep(.0, -.35, x) * smoothstep(-1.2, -.2, x) * exp(-p * 2.) * step(.001, p); c = mix(c, vec3(.78, .70, .60), du * .85); c += vec3(1., .86, .62) * exp(-p * 9.) * step(.001, p) * (exp(-r * 3.) * 1.6 + .25); return vec4(c, 1.);
}
//@ under|do|تحت الماء|بحر غاطس ماء underwater sea deep|5|0v
vec4 fx(vec2 u){
  float p = smoothstep(0., .22, t); vec2 q = u + vec2(sin(u.y * asp * 8. + s * 1.6) * .010 + sin(u.y * asp * 19. - s * 2.1) * .004, cos(u.x * 9. + s * 1.3) * .007) * p; vec3 a = P(q); float d = 1. - D(q), ca = 0.; for (int i = 1; i < 4; i++) { float f = float(i); ca += pow(1. - abs(noise(u * vec2(5., 5. * asp) * f + vec2(s * .5, -s * .35) * f) * 2. - 1.), 7.) / f; }
  vec3 w = mix(vec3(.03, .34, .44), vec3(.0, .07, .17), u.y), c = mix(a, a * vec3(.42, .86, 1.) + w * .18, p); c = mix(c, w * 1.15, p * (.28 + .5 * d)); c += vec3(.55, .95, 1.) * ca * .20 * p * (1. - u.y * .6); float ray = pow(noise(vec2((u.x + u.y * .35) * 7. + s * .12, 2.)), 3.) * (1. - u.y); c += vec3(.35, .75, .85) * ray * .55 * p;
  float bu = 0.; for (int i = 0; i < 4; i++) { float f = 7. + float(i) * 6.; vec2 w2 = vec2(u.x * f + sin(s + u.y * 14. + float(i)) * .25, u.y * f * asp + s * (1.8 + float(i) * .5)), e = floor(w2); if (hash(e + float(i)) > .965) { float r = length(fract(w2) - .5), z = .12 + .22 * hash(e + 3.); bu += smoothstep(z + .05, z, r) * smoothstep(z - .16, z, r) + smoothstep(.07, .0, length(fract(w2) - .5 + z * .4)) * .8; } } c += bu * .5 * p; return vec4(c, 1.);
}
//@ giant|do|عملاق|كبير برشة عملاق giant colossal|4.5|1
vec4 fx(vec2 u){
  float p = smoothstep(.05, .75, t), hh = max(.1, Q.w - Q.y), z = mix(min(1., .34 / hh), max(1., .90 / hh), p), stomp = exp(-fract(s * 1.1) * 7.) * .010 * p; vec2 qb = vec2(.5, .92) + (u - vec2(.5, .92)) / mix(1., .72, p) + vec2(0., stomp); qb.y = 1. - abs(1. - qb.y); qb = abs(qb); qb.x = 1. - abs(1. - qb.x); vec3 b = B(qb); vec2 f = vec2(C.x, min(1., Q.w)), q = f + (u - f - vec2(0., stomp * .5)) / z; float m = M(q); vec3 a = P(q); float hz = smoothstep(Q.w - .55, Q.w + .05, u.y) * p, sk = .0; vec3 mist = mix(vec3(.80, .85, .90), B(vec2(.5, .06)), .5);
  a = mix(a, mist, hz * .55 + (1. - u.y) * .16 * p); vec3 c = mix(b, a, m); float cl = fbm(vec2(u.x * 5. - s * .10, u.y * 9. * asp)) * exp(-abs(u.y - (Q.w - .12)) * 9.) * p; c = mix(c, mist * 1.05, clamp(cl * 1.5, 0., .92)); float cr = 0.; for (int i = 0; i < 3; i++) { vec2 w = vec2(u.x * (30. + float(i) * 12.), u.y * 30. * asp - s * 14.), e = floor(w); cr += step(.985, hash(e + float(i))) * smoothstep(.3, .1, length(fract(w) - .5)) * smoothstep(.25, .0, abs(u.x - C.x)) * smoothstep(.4, .9, u.y); } return vec4(mix(c, vec3(.25, .2, .16), cr * p * .8), 1.);
}
//@ tiny|do|صغيّر قدّ صبع|صغير نملة ماكيت tiny miniature small|4|1
vec4 fx(vec2 u){
  float p = smoothstep(.08, .6, t), z = mix(1., .34, p * (1. + .10 * sin(p * 9.) * (1. - p))); vec2 f = vec2(C.x, min(.97, Q.w)), zb = f + (u - f) / mix(1., 1.12, p); vec3 b = vec3(0.); float bl = p * .010 * smoothstep(.06, .42, abs(u.y - f.y)); for (int i = 0; i < 9; i++) { float a = float(i) * 2.4, r = sqrt(float(i) / 9.); b += B(zb + vec2(cos(a), sin(a) / asp) * r * bl) / 9.; } vec2 q = f + (u - f) / z; float m = M(q), sh = exp(-length((u - f) * vec2(1. / (.22 * z + .02), 14.)) * 1.2) * .55 * p; return vec4(mix(b * (1. - sh), P(q), m) * mix(vec3(1.), vec3(1.06, 1.03, .98), p), 1.);
}
//@ fly|do|يطير|يرتفع في الهواء طاير levitate float fly rise|4|1
vec4 fx(vec2 u){
  float p = smoothstep(.05, .55, t), h = min(Q.y - .04, .20), up = max(.05, h) * p + sin(s * 2.) * .010 * p, a = sin(s * 1.3) * .05 * p; vec2 q = u + vec2(0., up); q = C + mat2(cos(a), sin(a) / asp, -sin(a) * asp, cos(a)) * (q - C); vec3 b = B(u); vec2 g = vec2(C.x, min(.96, Q.w)); float sh = exp(-dot((u - g) * vec2(4.6 - p, 26.), (u - g) * vec2(4.6 - p, 26.))); b *= 1. - sh * .55; float pa = 0.; for (int i = 0; i < 3; i++) { vec2 w = vec2(u.x * (16. + float(i) * 9.), u.y * 16. * asp + s * (1.1 + float(i) * .5)), e = floor(w); pa += step(.93, hash(e + float(i))) * smoothstep(.16, .02, length(fract(w) - .5)); } b += mix(c2, vec3(1.), .6) * pa * p * .55 * smoothstep(.55, .1, abs(u.x - C.x)); return vec4(mix(b, P(q), M(q)), 1.);
}
//@ trail|do|ظلال ورا الحركة|ظل خيال سرعة أثر echo trail motion speed ghost|3|1v
vec4 fx(vec2 u){
  float p = smoothstep(.0, .35, t) - smoothstep(.65, 1., t); vec3 c = mix(B(u), vec3(lum(B(u))) * .7, p * .7); for (int i = 8; i > 0; i--) { float f = float(i), e = p * f * .055; vec2 q = u + vec2(e + sin(s * 3. - f * .5) * .015 * p, 0.); float m = M(q); vec3 h = mix(c1, c2, f / 8.); h = h / max(.4, max(h.r, max(h.g, h.b))); c = mix(c, mix(h, h * lum(P(q)) * 1.7, .75), m * (1. - f / 9.) * .85 * smoothstep(0., .1, p)); } vec2 q = u + vec2(sin(s * 3.) * .015 * p, 0.); return vec4(mix(c, P(q), M(q)), 1.);
}
//@ stop|do|الوقت يوقف|يوقف الزمن تجميد time stop freeze world|4|1v
vec4 fx(vec2 u){
  float hit = .15, p = smoothstep(hit, hit + .12, t) * (1. - smoothstep(.86, .97, t)), e = max(0., t - hit); vec2 d = (u - C) * vec2(1., asp); float r = length(d), x = r - e * 5., rg = exp(-x * x * 60.) * step(.001, e); vec2 q = u - d / max(r, 1e-3) * rg * .05; vec3 b = B(q); b = mix(b, vec3(lum(b)) * vec3(.62, .74, .92), p * .92); float du = 0.; for (int i = 0; i < 4; i++) { float z = 14. + float(i) * 11.; vec2 w = u * vec2(z, z * asp) + float(i) * 3.7 + vec2(sin(s * .25 + float(i)), cos(s * .2)) * .12, g = floor(w); du += step(.86, hash(g)) * smoothstep(.14, .02, length(fract(w) - .5 - (hash(g + 2.) - .5) * .5)) * (1. - float(i) * .18); } b += vec3(.9, .95, 1.) * du * p * .75; b += rg * vec3(.5, .7, 1.) * .5; return vec4(mix(b, P(u) * mix(1., 1.06, p), M(u)) + exp(-e * 40.) * step(.001, e) * .6, 1.);
}
//@ storm|do|برق وعاصفة|عاصفة رعد مطر storm lightning thunder rain|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(0., .2, t), q = floor(s * 1.35), f = fract(s * 1.35), on = step(.30, hash(vec2(q, 2.))), fl = on * exp(-f * 7.) * (.6 + .4 * step(.5, fract(f * 9.))); float x = hash(vec2(q, 4.)) * .8 + .1, w = 0., am = .24; vec2 g = vec2(u.y * asp * 2.4, q * 7.); for (int i = 0; i < 5; i++) { w += (noise(g) - .5) * am; g *= 2.1; am *= .52; } float l = abs(u.x - x - w), bo = (exp(-l * 260.) * 2. + exp(-l * 26.) * .5) * fl * smoothstep(.72, .5, u.y); float cl = fbm(vec2(u.x * 3. - s * .12, u.y * 5. * asp + 2.));
  vec3 b = B(u); b = mix(b, vec3(lum(b)) * vec3(.42, .52, .70) * (.55 + .5 * cl), p * .9); b += vec3(.72, .82, 1.) * (bo + fl * .35 * (cl + .2)); vec3 a = P(u); a = mix(a, a * vec3(.62, .72, .90), p); float ri = clamp(M(u) - M(u + vec2((x - C.x) * .05, -.012)), 0., 1.); a += vec3(.8, .9, 1.) * (ri * 1.6 + .12) * fl; vec3 c = mix(b, a, M(u)); float ra = 0.; for (int i = 0; i < 3; i++) { float z = 1. + float(i) * .7; vec2 v = vec2((u.x + u.y * .12) * 90. / z, u.y * asp * 5. / z - s * (7. + float(i))), e = floor(v); ra += step(.80, hash(e + float(i) * 5.)) * smoothstep(.18, .0, abs(fract(v.x) - .5)) * smoothstep(.0, .5, fract(v.y)) * step(fract(v.y), .6) * .28; } return vec4(c + ra * vec3(.75, .85, 1.) * p, 1.);
}
//@ flashes|do|باباراتزي|فلاشات صحافة نجم سجاد احمر paparazzi red carpet flash celebrity|4|1v
vec4 fx(vec2 u){
  vec3 b = B(u) * vec3(.55, .53, .60), a = P(u); float hit = 0.; vec3 fl = vec3(0.); for (int i = 0; i < 9; i++) { float f = float(i), q = s * (1.3 + hash(vec2(f, 9.)) * 1.2) + hash(vec2(f, 1.)) * 3., n = floor(q), e = exp(-fract(q) * 9.) * step(.35, hash(vec2(n, f))); vec2 c0 = vec2(hash(vec2(n, f + 20.)), .12 + hash(vec2(n, f + 40.)) * .55), d = (u - c0) * vec2(1., asp); float r = length(d); fl += vec3(.92, .96, 1.) * e * (exp(-r * 30.) * 2.6 + exp(-r * 6.) * .5 + exp(-abs(d.y) * 160.) * exp(-abs(d.x) * 9.) * .7); hit += e * .13; }
  vec3 c = mix(b + fl, a * (.80 + hit * 1.2) + fl * .10, M(u)); c += (hash(u * R + s) - .5) * .07; c = mix(vec3(lum(c)), c, .86) * vec3(1.05, 1., .94); return vec4(c * (1. - .35 * dot(u - .5, u - .5) * 2.), 1.);
}
//@ ink|do|يخرج من الحبر|حبر لون يسيل ink bleed watercolor reveal|3.5|0v
vec4 fx(vec2 u){
  float n = fbm(u * vec2(4., 4. * asp)) * .6 + fbm(u * vec2(13., 13. * asp)) * .25, r = length((u - C) * vec2(1., asp)), d = t * 2.1 - r - n + .12, on = smoothstep(0., .05, d); vec3 pg = vec3(.955, .94, .905) * (.97 + .05 * noise(u * R * .12)), a = P(u), w = mix(pg * (.45 + .6 * lum(a)) , a, smoothstep(.1, .55, d)); float e = exp(-abs(d - .02) * 24.) * step(.0, d); vec3 c = mix(pg, w, on) * (1. - e * .42); float dr = step(.985, hash(floor(u * vec2(46., 46. * asp)))) * smoothstep(-.35, .0, d); c = mix(c, mix(c3 * .4, a, .4), dr * smoothstep(.45, .2, length(fract(u * vec2(46., 46. * asp)) - .5)) * (1. - on)); return vec4(c, 1.);
}
//@ mist|do|يخرج من الدخان|دخان ضباب يظهر smoke fog reveal|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(.0, .85, t), n = fbm(vec2(u.x * 4. - s * .35, u.y * 4. * asp + s * .25)), n2 = fbm(vec2(u.x * 8. + s * .5, u.y * 7. * asp + s * .3) + n * 2.), sm = clamp(n * .75 + n2 * .65 + .55 - p * 1.35, 0., 1.), bk = clamp(sm + .30 * (1. - p * .5) * n2 * 1.6, 0., 1.); vec3 g = mix(vec3(.10, .11, .14), vec3(.80, .83, .88), n2 * .9 + (1. - u.y) * .2), b = mix(B(u), g, bk), a = mix(P(u), g, smoothstep(.35, .95, sm)); return vec4(mix(b, a, M(u)), 1.);
}
//@ halo|do|هالة نور|نور شعاع ملاك halo god rays light divine|4|1v
vec4 fx(vec2 u){
  float p = smoothstep(.0, .4, t), ra = 0.; vec2 o = vec2(C.x, Q.y + (Q.w - Q.y) * .30), d = u - o; for (int i = 0; i < 16; i++) { vec2 q = o + d * (1. - float(i) / 16. * .85); ra += (1. - M(q)) * (.15 + 1.5 * pow(noise(vec2(atan(d.y * asp, d.x) * 9. + s * .4, 3.)), 1.6)) * (1. - float(i) / 18.) / 16.; } float r = length(d * vec2(1., asp)), g = exp(-r * 2.6); vec3 l = mix(vec3(1., .86, .58), c2, .22), b = B(u) * mix(1., .52, p) + l * pow(ra, 1.5) * g * 3.6 * p, a = P(u) * mix(1., .86, p), c; float ri = 0.; for (int i = 0; i < 8; i++) { float w = float(i) * .7854; ri += 1. - M(u + vec2(cos(w), sin(w) / asp) * .009); } a += l * ri * .10 * p; c = mix(b, a, M(u)); return vec4(c + l * g * .10 * p, 1.);
}
//@ spin|do|يدور كيما مجسّم|دورة كاملة منتوج يدور turntable rotation 360 product|4|1
vec4 fx(vec2 u){
  float a = smoothstep(.0, 1., t) * TAU, cs = cos(a), sg = cs < 0. ? -1. : 1., w = max(.035, abs(cs)), th = .055 * abs(sin(a)); vec3 b = B(u) * .82; float rr = length((u - vec2(C.x, min(.95, Q.w))) * vec2(2.2, 11.)); b = mix(b, b * .5, smoothstep(1., .6, rr) * .8); vec3 c = b; float mm = 0.; vec3 fc = vec3(0.);
  for (int i = 0; i < 9; i++) { float f = float(i) / 8. - .5, x = (u.x - C.x - f * th * sign(sin(a)) * sg * -1.) / w; vec2 q = vec2(C.x + x * sg, u.y); float m = M(q); if (m > .5) { float fr = i == 8 ? 1. : 0.; fc = mix(P(q) * .30 + c1 * .10, P(q), fr); mm = 1.; } } vec2 q = vec2(C.x + (u.x - C.x - .5 * th * sign(sin(a)) * sg * -1.) / w * sg, u.y); float m = M(q); vec3 fa = P(q) * (.72 + .34 * abs(cs)) + pow(max(0., 1. - abs((u.x - C.x) / max(.05, Q.z - Q.x) * 2. + sin(a) * 1.6)), 6.) * .30 * abs(sin(a)); c = mix(b, fc, mm); return vec4(mix(c, fa, m), 1.);
}
//@ water|do|مراية ماء|انعكاس على الماء بحيرة reflection lake mirror water|4|0v
vec4 fx(vec2 u){
  float p = smoothstep(.0, .3, t), h = mix(1.05, .66, p); if (u.y < h) return vec4(P(vec2(u.x, u.y / h * mix(1., .97, p))), 1.); float v = (u.y - h) / (1. - h + .001); vec2 q = vec2(u.x + (noise(vec2(u.x * 7., v * 34. - s * 2.4)) - .5) * .045 * (v + .15), 1. - v * .52 - (noise(vec2(u.x * 3., v * 60. - s * 3.2)) - .5) * .03); vec3 a = P(vec2(q.x, q.y * .97)) * mix(vec3(.80, .88, .92), vec3(.30, .42, .50), v); a += pow(noise(vec2(u.x * 26. + s, v * 90. - s * 4.)), 9.) * .8; a = mix(a, vec3(.9), exp(-v * 80.) * .35); return vec4(a, 1.);
}

//@ noir|look|نوار|أبيض وأسود سينما قديمة noir black white|0|0
vec4 fx(vec2 u){ float l = lum(P(u)), b = 0.; for (int i = 0; i < 8; i++) { float a = float(i) * .7854; b += lum(P(u + vec2(cos(a), sin(a) / asp) * .014)); } l = mix(l, l + (l - b / 8.) * .8, .7); l = smoothstep(.10, .82, l); l *= 1. - .75 * smoothstep(.35, .85, length((u - .5) * vec2(.95, 1.))); float bl = smoothstep(.42, .5, abs(fract(u.y * 9. + u.x * 1.4 - .1) - .5)) * .28 * k; l *= 1. - bl; l += (hash(u * R + floor(s * 18.)) - .5) * .09; return vec4(vec3(l) * vec3(.97, 1., 1.03), 1.); }
//@ comic|look|كوميكس|قصة مصورة كرتون comic pop art|0|0
vec4 fx(vec2 u){ vec2 e = vec2(.0022, .0022 / asp); vec3 a = vec3(0.); for (int i = 0; i < 9; i++) { float w = float(i) * 2.4; a += P(u + vec2(cos(w), sin(w)) * e * 1.6 * sqrt(float(i))); } a /= 9.; float gx = lum(P(u + vec2(e.x, 0.))) - lum(P(u - vec2(e.x, 0.))), gy = lum(P(u + vec2(0., e.y))) - lum(P(u - vec2(0., e.y))), ed = smoothstep(.07, .20, length(vec2(gx, gy))); float l = lum(a), q = (floor(l * 5.) + .5) / 5.; vec3 c = a / max(l, .04) * q; c = mix(vec3(lum(c)), c, 1.75); vec2 g = mat2(.707, .707, -.707, .707) * (u * vec2(1., asp)) * 92.; float d = length(fract(g) - .5); if (l < .52) c *= 1. - .42 * smoothstep(.5 - l * .75, .42 - l * .75, d); c = mix(c, vec3(.03, .02, .06), ed); return vec4(clamp(c, 0., 1.), 1.); }
//@ sketch|look|قلم رصاص|رسم رصاص سكيتش pencil sketch drawing|0|0
vec4 fx(vec2 u){ float f = floor(s * 7.); vec2 j = (vec2(noise(u * 22. + f), noise(u * 22. + f + 9.)) - .5) * .003, q = u + j; float l = lum(P(q)), b = 0.; for (int i = 0; i < 12; i++) { float a = float(i) * .5236; b += lum(P(q + vec2(cos(a), sin(a) / asp) * (odd(i) < .5 ? .010 : .005))); } b /= 12.; float ln = clamp(l / max(b, .03), 0., 1.); ln = smoothstep(.70, .98, ln); vec2 h = u * vec2(1., asp) * 300.; float ha = 1.; ha -= .34 * smoothstep(.60, .30, l) * smoothstep(.1, .7, noise(vec2(h.x + h.y, (h.x - h.y) * .06))); ha -= .34 * smoothstep(.36, .12, l) * smoothstep(.1, .7, noise(vec2(h.x - h.y, (h.x + h.y) * .06) + 5.)); vec3 pg = vec3(.965, .95, .92) * (.95 + .07 * noise(u * R * .25)); return vec4(pg * mix(.18, 1., ln * ha), 1.); }
//@ paint|look|دهان بالفرشة|رسم زيتي فرشاة لوحة oil painting brush|0|0
vec4 fx(vec2 u){ vec2 e = vec2(.0030, .0030 / asp) * (.7 + .6 * k); vec3 best = P(u); float lo = 9.; for (int q = 0; q < 4; q++) { vec2 g = vec2(odd(q) < .5 ? -1. : 1., q < 2 ? -1. : 1.); vec3 m = vec3(0.), v = vec3(0.); for (int i = 0; i < 9; i++) { vec3 c = P(u + g * e * vec2(mod(float(i), 3.), floor(float(i) / 3.)) * 1.25); m += c; v += c * c; } m /= 9.; v = abs(v / 9. - m * m); float d = v.r + v.g + v.b; if (d < lo) { lo = d; best = m; } } float l = lum(best); vec2 a = u * R * .22; float br = noise(vec2(a.x * .35 + l * 9., a.y * 1.6)) - .5; best = mix(vec3(l), best, 1.28) * (1. + br * .20); return vec4(best, 1.); }
//@ duo|look|لونين|لونين فقط duotone two color|0|0
vec4 fx(vec2 u){ float l = smoothstep(.06, .90, lum(P(u))); vec3 a = c3 * .55, b = mix(c1, vec3(1.), .10), h = mix(c2, vec3(1.), .55); if (lum(a) > .3) a *= .35; vec3 c = l < .55 ? mix(a, b, l / .55) : mix(b, h, (l - .55) / .45); return vec4(c + (hash(u * R) - .5) * .03, 1.); }
//@ print|look|مجلّة مطبوعة|طباعة نقاط جريدة halftone print magazine riso|0|0
vec4 fx(vec2 u){ vec3 a = P(u); vec3 c = vec3(.965, .945, .90); float n = 78.; for (int i = 0; i < 3; i++) { float an = i == 0 ? .26 : i == 1 ? 1.31 : .78; vec2 p = u * vec2(1., asp) * n, g = mat2(cos(an), sin(an), -sin(an), cos(an)) * p, e = floor(g) + .5; vec2 b = mat2(cos(an), -sin(an), sin(an), cos(an)) * e / n / vec2(1., asp); vec3 q = P(b); float v = i == 0 ? 1. - q.r : i == 1 ? 1. - q.g : 1. - q.b, d = length(g - e), on = smoothstep(.06, -.06, d - sqrt(clamp(v, 0., 1.)) * .66); vec3 k3 = i == 0 ? vec3(.05, .62, .86) : i == 1 ? vec3(.93, .16, .45) : vec3(1., .86, .08); c *= mix(vec3(1.), k3, on * .92); } c *= 1. - .55 * smoothstep(.30, .08, lum(a)); return vec4(c * (.97 + .05 * noise(u * R * .3)), 1.); }
//@ acid|look|ألوان مجنونة|سايكيديليك نيون acid psychedelic lsd trippy|0|0
vec4 fx(vec2 u){ vec2 q = u + vec2(fbm(u * 3. + s * .25), fbm(u * 3. + 7. - s * .2)) * .05 * k - .025 * k; float l = lum(P(q)), b = l * 2.2 + fbm(q * vec2(3., 3. * asp) + s * .12) * 1.1 + s * .10; vec3 c = .5 + .5 * cos(TAU * (b + vec3(0., .33, .67))); c = mix(c, c * c * (3. - 2. * c), .8); float li = smoothstep(.06, .0, abs(fract(b * 2.) - .5) - .02); c = mix(c, P(q), .18) * (.45 + .75 * smoothstep(.0, .7, l)); return vec4(c * (1. - li * .25), 1.); }
//@ thermal|look|كاميرا حرارية|حرارة حرارية thermal heat predator|0|0
vec4 fx(vec2 u){ vec3 a = vec3(0.); for (int i = 0; i < 7; i++) { float w = float(i) * 2.4; a += P(u + vec2(cos(w), sin(w) / asp) * .005 * sqrt(float(i))); } float l = clamp(lum(a / 7.) * .72 + M(u) * .30 + (noise(u * 40. + s * 2.) - .5) * .04, 0., 1.); vec3 c = l < .25 ? mix(vec3(.02, .0, .12), vec3(.25, .0, .55), l * 4.) : l < .5 ? mix(vec3(.25, .0, .55), vec3(.90, .12, .30), l * 4. - 1.) : l < .75 ? mix(vec3(.90, .12, .30), vec3(1., .68, .08), l * 4. - 2.) : mix(vec3(1., .68, .08), vec3(1., 1., .86), l * 4. - 3.); return vec4(c, 1.); }
//@ night|look|رؤية ليلية|كاميرا مراقبة ليل اخضر night vision green security|0|0
vec4 fx(vec2 u){ vec2 d = (u - .5) * vec2(1., asp); float l = lum(P(u)); l = pow(l, .72) * 1.25; l += (hash(u * R + floor(s * 24.)) - .5) * .20; l *= .90 + .10 * sin(u.y * R.y * 1.4 / max(1., R.y / 640.)); float v = smoothstep(.80, .42, length(d / vec2(1., max(1., asp * .72)))); return vec4(vec3(.16, 1., .32) * l * v + vec3(.0, .03, .01), 1.); }
//@ glass|look|زجاج ملوّن|زجاج معشق فسيفساء stained glass mosaic|0|0
vec4 fx(vec2 u){ vec2 g = vec2(34., 34. * asp), v = vor(u * g), c0 = vorc(u * g) / g; vec3 a = P(c0); a = mix(a, P(u), .30); a = mix(vec3(lum(a)), a, 1.7) * (.96 + .22 * noise(u * 60.) + .08 * sin(s * 1.5 + v.x * 30.)); return vec4(mix(vec3(.05, .045, .05), a, smoothstep(.035, .085, v.y)), 1.); }
//@ poly|look|أوريغامي|ورق مطوي مثلثات low poly origami|0|0
vec4 fx(vec2 u){ vec2 g = vec2(15., 15. * asp), p = u * g; p += (vec2(noise(floor(p) * 1.7), noise(floor(p) * 1.7 + 5.)) - .5) * 0.; vec2 e = floor(p), f = fract(p); float w = hash(e) > .5 ? 1. : 0.; vec2 h = w > .5 ? f : vec2(1. - f.x, f.y); float up = h.x > h.y ? 1. : 0.; vec2 m = up > .5 ? vec2(.667, .333) : vec2(.333, .667); if (w < .5) m.x = 1. - m.x; vec3 a = P((e + m) / g) * .6 + P((e + m * .5 + .25) / g) * .4; float sh = .84 + .32 * hash(e + up * 7.) , ln = smoothstep(.05, .0, abs(h.x - h.y)) * .10 + smoothstep(.04, .0, min(min(f.x, f.y), min(1. - f.x, 1. - f.y))) * .08; return vec4(mix(vec3(lum(a)), a, 1.25) * sh + ln, 1.); }
//@ dots|look|جزيئات ضو|نقاط ضوء particles light points|0|0
vec4 fx(vec2 u){ vec3 c = vec3(.012, .012, .03); for (int i = 0; i < 2; i++) { vec2 g = vec2(105. + float(i) * 34., (105. + float(i) * 34.) * asp), w = vec2(noise(u * 4. + s * .3), noise(u * 4. + 9. - s * .25)) * .012 - .006, q = u + w, e = floor(q * g), m = (e + .5 + (vec2(hash(e), hash(e + 4.)) - .5) * .5) / g; vec3 a = P(m); float l = lum(a), r = length((q - m) * g), z = .20 + .42 * l; c += mix(a, vec3(1.), .20) * 1.7 * smoothstep(z, z * .25, r) * (.75 + .5 * hash(e + floor(s * 5.))) * (i == 0 ? 1.15 : .6); } return vec4(c, 1.); }
//@ lava|look|لافا|حمم بركان lava magma|0|0
vec4 fx(vec2 u){ float l = lum(P(u + (vec2(noise(u * 6. + s * .3), noise(u * 6. + 4.)) - .5) * .02)), f = fbm(u * vec2(6., 6. * asp) + vec2(0., s * .15) + l * 1.4), cr = pow(1. - abs(f * 2. - 1.), 5.), h = clamp(l * .85 + cr * .75 - .22, 0., 1.); vec3 c = mix(vec3(.05, .02, .025), vec3(.62, .05, .01), smoothstep(.18, .48, h)); c = mix(c, vec3(1., .42, .04), smoothstep(.45, .74, h)); c = mix(c, vec3(1., .92, .52), smoothstep(.74, 1., h)); return vec4(c * (.93 + .12 * noise(vec2(s * 5., u.x * 3.))), 1.); }
//@ marble|look|رخام|تمثال رخام marble sculpture|0|0
vec4 fx(vec2 u){ vec2 e = vec2(.0026, .0026 / asp); float l = 0.; for (int i = 0; i < 6; i++) { float a = float(i) * 1.047; l += lum(P(u + vec2(cos(a), sin(a)) * e * 1.4)) / 6.; } float em = lum(P(u - e)) - lum(P(u + e)), n = fbm(u * vec2(3.5, 3.5 * asp) + l * .4), v = pow(1. - abs(fbm(u * vec2(5., 5. * asp) + n * 2.6) * 2. - 1.), 11.); vec3 c = mix(vec3(.30, .30, .33), vec3(.985, .975, .955), smoothstep(.04, .72, l)) + em * 1.1; c = mix(c, vec3(.42, .42, .46), v * .55); return vec4(c, 1.); }
//@ ocean|look|محيط|بحر ماء ازرق ocean liquid blue|0|0
vec4 fx(vec2 u){ vec2 q = u + vec2(sin(u.y * asp * 16. + s * 1.7) * .008, sin(u.x * 13. - s * 1.4) * .008) * (.6 + k * .7); float l = lum(P(q)), ca = pow(1. - abs(noise(q * vec2(9., 9. * asp) + s * .5) * 2. - 1.), 5.) + pow(1. - abs(noise(q * vec2(17., 17. * asp) - s * .4) * 2. - 1.), 6.) * .6; vec3 c = mix(vec3(.0, .05, .14), vec3(.02, .42, .56), smoothstep(.05, .5, l)); c = mix(c, vec3(.78, .98, .95), smoothstep(.5, .96, l)); return vec4(c + ca * vec3(.10, .24, .24), 1.); }
//@ over|look|ضو قوي|تعريض عالي حلم overexposed dream bright|0|0
vec4 fx(vec2 u){ vec3 a = P(u), b = vec3(0.); for (int i = 0; i < 16; i++) { float w = float(i) * 2.4, r = sqrt(float(i) / 16.) * .06; vec3 c = P(u + vec2(cos(w), sin(w) / asp) * r); b += c * smoothstep(.35, .9, lum(c)); } b /= 16.; vec3 c = 1. - (1. - a * 1.12) * (1. - b * 1.5 * (.5 + k * .8)); c = mix(vec3(lum(c)), c, .80) + vec3(.06, .045, .03); return vec4(c, 1.); }
//@ glow|look|وهج نيون|توهج نيون سايبر cyberpunk neon city glow|0|0
vec4 fx(vec2 u){ vec3 a = P(u), b = vec3(0.); for (int i = 0; i < 16; i++) { float w = float(i) * 2.4, r = sqrt(float(i) / 16.) * .045; vec3 c = P(u + vec2(cos(w), sin(w) / asp) * r); float m = max(c.r, max(c.g, c.b)), sa = m - min(c.r, min(c.g, c.b)); b += c * smoothstep(.30, .85, m) * (.35 + sa * 1.6); } b /= 16.; float l = lum(a); vec3 g = mix(vec3(.10, .02, .24), vec3(.05, .55, .85), smoothstep(.0, .55, l)); g = mix(g, vec3(1., .30, .70), smoothstep(.48, .92, l)); vec3 c = mix(a, g, .62) * (.35 + .95 * l) + b * 1.35 * vec3(1.15, .75, 1.25); return vec4(c, 1.); }
//@ toxic|look|سامّ|اخضر مشع toxic radioactive green|0|0
vec4 fx(vec2 u){ float l = lum(P(u)), n = fbm(u * vec2(4., 4. * asp) + vec2(s * .1, -s * .2)), h = clamp(l * 1.1 + (n - .5) * .35, 0., 1.); vec3 c = mix(vec3(.03, .02, .06), vec3(.10, .40, .06), smoothstep(.08, .4, h)); c = mix(c, vec3(.72, 1., .06), smoothstep(.4, .78, h)); c = mix(c, vec3(1., 1., .82), smoothstep(.82, 1., h)); return vec4(c + vec3(.35, .9, .1) * pow(n, 5.) * .7, 1.); }
//@ ultra|look|بنفسجي|فوق بنفسجي ultraviolet uv blacklight purple|0|0
vec4 fx(vec2 u){ vec3 a = P(u); float l = lum(a), m = max(a.r, max(a.g, a.b)) - min(a.r, min(a.g, a.b)); vec3 c = mix(vec3(.03, .0, .12), vec3(.30, .06, .86), smoothstep(.05, .52, l)); c = mix(c, vec3(.30, .92, 1.), smoothstep(.58, .9, l)); c = mix(c, vec3(1., .20, .82), smoothstep(.25, .6, m) * .7); return vec4(c * (.92 + .1 * noise(vec2(s * 8., 1.))), 1.); }
//@ engrave|look|نقش قديم|حفر ورقة نقدية نقش engraving vintage ink banknote|0|0
vec4 fx(vec2 u){ float l = lum(P(u)); l = smoothstep(.05, .92, l); vec2 p = u * vec2(1., asp); float w = (l - .5) * .05 + (noise(p * 3.) - .5) * .02, a = abs(fract((p.y + w + sin(p.x * 5.) * .02) * 105.) - .5) * 2., b = abs(fract((p.x * .72 + p.y * .72 + w) * 105.) - .5) * 2.; float v = smoothstep(l * 1.12 - .14, l * 1.12 + .10, a); v = 1. - v; float i1 = smoothstep(-.10, .10, l * 1.15 - (1. - a)), i2 = smoothstep(-.10, .10, l * 2.3 - (1. - b) - .12); return vec4(mix(vec3(.09, .12, .16), vec3(.95, .92, .84), i1 * i2) * (.96 + .06 * noise(u * R * .2)), 1.); }
//@ windows|look|شبابيك حاسوب|نوافذ ويندوز windows desktop retro interface|0|0
vec4 fx(vec2 u){ vec3 c = mix(c1, c3, u.y) * .7 + .08; c *= .94 + .06 * step(.5, fract(u.y * 60.)); for (int i = 0; i < 6; i++) { float f = float(i); vec2 z = i == 5 ? vec2(.74, .56) : vec2(.40 + .24 * hash(vec2(f, 3.)), .24 + .14 * hash(vec2(f, 5.))), o = i == 5 ? vec2(.13, .22) : vec2(hash(vec2(f, 7.)) * (1. - z.x), hash(vec2(f, 9.)) * (.92 - z.y)); o += vec2(sin(s * .5 + f * 2.), cos(s * .4 + f)) * .014; vec2 q = (u - o) / z; float b = .030 / z.y, sh = step(-.01, q.x - .02) * step(q.x, 1.03) * step(-.01, q.y - .02) * step(q.y, 1.03); if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) { vec2 v = i == 5 ? u : fract(o * 1.3) * .35 + q * (.42 + .2 * hash(vec2(f, 2.))); c = q.y < b ? mix(c2, vec3(1.), .25) : P(v); if (i != 5 && odd(i) < .5 && q.y >= b) c = vec3(lum(c)) * mix(c1, vec3(1.), .4) * 1.3; vec2 bt = vec2((1. - q.x) * z.x, (q.y - b * .5) * z.y * asp); if (q.y < b) c = mix(c, vec3(.1), smoothstep(.007, .006, length(bt - vec2(.022, 0.))) + smoothstep(.007, .006, length(bt - vec2(.046, 0.)))); float e = min(min(q.x, 1. - q.x) * z.x, min(q.y, 1. - q.y) * z.y * asp); c = mix(vec3(.06), c, smoothstep(.0022, .0034, e)); } else if (sh > .5) c *= .55; } return vec4(c, 1.); }
//@ shards|look|مراية مكسّرة|مرآة مكسورة شظايا broken mirror fragments|0|0
vec4 fx(vec2 u){ vec2 g = vec2(3.6, 3.6 * asp), v = vor(u * g + .7); float h = hash(vec2(v.x, 1.)), a = (h - .5) * .5; vec2 o = (vec2(hash(vec2(v.x, 2.)), hash(vec2(v.x, 3.))) - .5) * .16 * (.5 + k) + vec2(sin(s * .7 + h * 9.), cos(s * .6 + h * 7.)) * .010, q = .5 + mat2(cos(a), sin(a) / asp, -sin(a) * asp, cos(a)) * (u - .5) + o; q = abs(q); q = 1. - abs(1. - q); vec3 c = P(q) * (.80 + .40 * hash(vec2(v.x, 4.))); float e = smoothstep(.030, .004, v.y); return vec4(mix(c, vec3(.92, .97, 1.), e * .8) - smoothstep(.06, .03, v.y) * (1. - e) * .15, 1.); }
//@ bubbles|look|فقاقيع|صابون فقاعات bubbles soap dreamy|0|0
vec4 fx(vec2 u){ vec3 c = P(u) * .94; for (int i = 0; i < 9; i++) { float f = float(i), z = .06 + .10 * hash(vec2(f, 1.)); vec2 o = vec2(hash(vec2(f, 2.)) + sin(s * .6 + f) * .03, fract(hash(vec2(f, 3.)) - s * (.03 + .04 * hash(vec2(f, 4.)))) * 1.3 - .15), d = (u - o) * vec2(1., asp) / z; float r = length(d); if (r < 1.) { vec2 q = u - d * pow(r, 3.) * .11 / vec2(1., asp); vec3 a = P(q), ir = .5 + .5 * cos(TAU * (r * 1.7 + d.x * .35 + s * .12 + f * .3 + vec3(0., .33, .67))); a = mix(a, ir, pow(r, 5.) * .62) + pow(r, 9.) * .28; a += smoothstep(.24, .0, length(d - vec2(-.42, -.45))) * .85 + smoothstep(.12, .0, length(d - vec2(.46, .50))) * .35; c = a; } } return vec4(c, 1.); }
//@ track|look|كاميرا تتبّع|خطوط تتبع ذكاء tracking detection boxes data|0|0
vec4 fx(vec2 u){ vec3 a = P(u); vec3 c = vec3(lum(a)) * .72, lc = mix(c2, vec3(1.), .15); lc /= max(.4, max(lc.r, max(lc.g, lc.b))); float ln = 0.; vec2 pv = C; for (int i = 0; i < 9; i++) { float f = float(i), q = floor(s * 1.6 + f * .37); vec2 o = mix(Q.xy, Q.zw, vec2(.06 + .88 * hash(vec2(q, f)), .06 + .88 * hash(vec2(q, f + 30.)))); float z = .018 + .035 * hash(vec2(q, f + 60.)); vec2 d = abs((u - o) * vec2(1., asp)); float m = max(d.x, d.y); if (m < z) c = a * 1.08; ln = max(ln, smoothstep(.0022, .0008, abs(m - z))); vec2 pa = (u - pv) * vec2(1., asp), ba = (o - pv) * vec2(1., asp); float h = clamp(dot(pa, ba) / max(1e-4, dot(ba, ba)), 0., 1.); ln = max(ln, smoothstep(.0016, .0004, length(pa - ba * h)) * .6); pv = o; } return vec4(mix(c, lc, ln), 1.); }
//@ pixel|look|بيكسل|لعبة قديمة بيكسل pixel art 8bit retro game|0|0
vec4 fx(vec2 u){ vec2 g = vec2(108., 108. * asp), e = floor(u * g); vec3 a = P((e + .5) / g); float d = mod(e.x + e.y * 2., 4.) / 4. - .375; a = mix(vec3(lum(a)), a, 1.45); a = floor(clamp(a + d * .16, 0., 1.) * 5. + .5) / 5.; vec2 f = fract(u * g); return vec4(a * (.90 + .10 * step(.12, f.x) * step(.12, f.y)), 1.); }
//@ paper|look|ورق مقصوص|ورق ملون طبقات paper cut craft|0|0
vec4 fx(vec2 u){ vec3 c = vec3(0.); vec2 e = vec2(.006, .006 / asp); float l0 = 0., l1 = 0.; for (int i = 0; i < 8; i++) { float a = float(i) * .7854; vec2 o = vec2(cos(a), sin(a) / asp) * .007; l0 += lum(P(u + o)) / 8.; l1 += lum(P(u + o - e)) / 8.; } float q = floor(l0 * 5.) / 4., sh = clamp(floor(l1 * 5.) - floor(l0 * 5.), 0., 1.); vec3 d = c3 * .5; if (lum(d) > .28) d *= .5; c = q < .5 ? mix(d, c1, q * 2.) : mix(c1, mix(c2, vec3(1.), .62), q * 2. - 1.); c = mix(c, P(u), .16); c *= (1. - .34 * sh) * (.95 + .09 * noise(u * R * .35)); return vec4(c, 1.); }
//@ cold|look|بارد|ضو ازرق ثلجي سينما cold blue teal cinematic|0|0
vec4 fx(vec2 u){ vec3 a = P(u); float l = lum(a); vec3 c = mix(vec3(l), a, .55); c = mix(c * vec3(.55, .80, 1.12), c * vec3(1.06, 1.02, .96), smoothstep(.35, .9, l)); c = (c - .5) * 1.18 + .47; c *= 1. - .35 * smoothstep(.4, .9, length(u - .5)); return vec4(c + (hash(u * R + s) - .5) * .03, 1.); }
//@ warm|look|عشيّة دافية|ذهبي غروب دافئ golden hour warm sunset|0|0
vec4 fx(vec2 u){ vec3 a = P(u); float l = lum(a); vec3 c = mix(a, a * vec3(1.18, .98, .74), .85); c += vec3(1., .52, .16) * exp(-length((u - vec2(.92, .10)) * vec2(1., asp)) * 1.9) * .55; c = mix(c, c * vec3(.86, .80, .98), smoothstep(.35, .0, l) * .6); return vec4((c - .5) * 1.08 + .52, 1.); }
//@ chrome|look|كروم|معدن فضة كروم سائل chrome liquid metal silver y2k|0|0
vec4 fx(vec2 u){ vec2 e = vec2(.004, .004 / asp); float l = lum(P(u)), dx = lum(P(u + vec2(e.x, 0.))) - lum(P(u - vec2(e.x, 0.))), dy = lum(P(u + vec2(0., e.y))) - lum(P(u - vec2(0., e.y))), r = l * 2.6 + dx * 2.4 + dy * 3.4 + u.y * .8 + s * .12, v = .5 + .5 * sin(r * TAU * .8); vec3 c = mix(vec3(.07, .08, .13), vec3(.72, .78, .90), smoothstep(.15, .6, v)); c = mix(c, vec3(1.), smoothstep(.72, .98, v)); c = mix(c, vec3(.86, .62, .95), smoothstep(.45, .55, v) * smoothstep(.72, .55, v) * .5); return vec4(c * (.55 + .55 * smoothstep(.0, .5, l)), 1.); }
//@ day|do|نهار وليل|يتبدل الضو تايم لابس شروق غروب timelapse day night sunrise|5|0v
vec4 fx(vec2 u){
  vec3 a = P(u); float l = lum(a), sk = (1. - D(u)) * smoothstep(.75, .25, u.y), h = t * 1.0; vec3 da = a * vec3(.78, .74, 1.02) * .72 + vec3(.20, .06, .10) * (1. - u.y) * .5, no = (a - .5) * 1.06 + .53, go = a * vec3(1.20, .86, .58) + vec3(.34, .12, .0) * (1. - u.y) * .45, ni = vec3(l) * vec3(.16, .24, .48) + a * a * vec3(1.1, .75, .35) * smoothstep(.55, .95, l) * 1.2;
  vec3 c = mix(da, no, smoothstep(.05, .28, h)); c = mix(c, go, smoothstep(.38, .58, h)); c = mix(c, ni, smoothstep(.62, .86, h)); vec2 o = vec2(mix(-.1, 1.1, h / .72), .42 - .30 * sin(clamp(h / .72, 0., 1.) * 3.14)); float r = length((u - o) * vec2(1., asp)); c += mix(vec3(1., .92, .75), vec3(1., .5, .2), smoothstep(.3, .6, h)) * (exp(-r * 6.) * .45 + smoothstep(.045, .035, r) * sk) * step(h, .74);
  vec2 g = u * vec2(70., 70. * asp), e = floor(g); c += step(.955, hash(e)) * smoothstep(.22, .0, length(fract(g) - .5)) * sk * smoothstep(.72, .92, h) * (.6 + .4 * sin(s * 3. + hash(e) * 40.)); return vec4(c, 1.);
}
//@ lens|in|عدسة|lens|0|0
vec4 fx(vec2 u){
  vec3 a = vec3(0.); float w = 0., n = hash(floor(u * R) * .71) * .9; for (int i = 0; i < 10; i++) { float f = (float(i) + n) / 10. - .5; vec2 p = (u - .5) * vec2(1., asp); float z = 1. / (c1.x * exp(c2.z * f)); float d = dot(p, p) / (.25 + .25 * asp * asp); p *= z * (1. + c1.y * (d - .75)); p = mat2(cos(c1.z), sin(c1.z), -sin(c1.z), cos(c1.z)) * p; vec2 q = p / vec2(1., asp) + .5 + C + c2.xy * f; a += P(q); w += 1.; if (abs(c2.x) + abs(c2.y) + abs(c2.z) < .002) break; } return vec4(a / w * (1. - c1.y * .55 * smoothstep(.45, 1.1, length((u - .5) * 1.6))), 1.);
}
