// «يحكي خفيف»: works fully on the phone, no internet.
// 1. finds the face with a small face-mesh model (Human / BlazeFace + FaceMesh, ~2 MB, stored in the app)
// 2. reads the loudness of the voice, frame by frame
// 3. opens the mouth / drops the jaw with the voice, adds blinks and a little head movement
// 4. records the canvas + the voice into a video with MediaRecorder
// Quality is far below the big online models; it is a quick offline preview.

let humanP = null;
export async function getHuman(onStage) {
  if (!humanP) humanP = (async () => {
    onStage?.("نحضّر موديل الوجه (مرّة وحدة)...");
    const { Human } = await import("../lib/human/human.esm.js");
    const base = new URL("../lib/human/models/", import.meta.url).href;
    const cfg = {
      modelBasePath: base, debug: false, async: true, warmup: "none", cacheSensitivity: 0,
      filter: { enabled: false },
      face: { enabled: true,
        detector: { enabled: true, rotation: false, maxDetected: 1, minConfidence: 0.2, return: false },
        mesh: { enabled: true }, iris: { enabled: false }, emotion: { enabled: false },
        description: { enabled: false }, antispoof: { enabled: false }, liveness: { enabled: false }, attention: { enabled: false } },
      body: { enabled: false }, hand: { enabled: false }, object: { enabled: false },
      gesture: { enabled: false }, segmentation: { enabled: false },
    };
    let h;
    for (const backend of ["webgl", "cpu"]) {
      try { h = new Human({ ...cfg, backend }); await h.load(); await h.tf.ready(); break; }
      catch (e) { console.warn("human backend", backend, "failed", e); h = null; }
    }
    if (!h) throw new Error("ما نجمتش نشغّل موديل الوجه على هالتلفون");
    // give the phone's graphics memory back as soon as each picture is done, instead of keeping it
    try { h.tf.env().set("WEBGL_DELETE_TEXTURE_THRESHOLD", 0); } catch {}
    return h;
  })().catch(e => { humanP = null; throw e; });
  return humanP;
}


// landmark sets (MediaPipe face mesh, 468 points)
const LOW_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308];
const UP_IN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308];
const EYES = [{ up: [33, 246, 161, 160, 159, 158, 157, 173, 133], low: [33, 7, 163, 144, 145, 153, 154, 155, 133] },
              { up: [362, 398, 384, 385, 386, 387, 388, 466, 263], low: [362, 382, 381, 380, 374, 373, 390, 249, 263] }];

const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

function polyY(pts) { // sorted by x -> f(x) by linear interpolation, flat outside
  const p = pts.slice().sort((a, b) => a[0] - b[0]);
  return x => {
    if (x <= p[0][0]) return p[0][1];
    for (let i = 1; i < p.length; i++) if (x <= p[i][0]) {
      const t = (x - p[i - 1][0]) / ((p[i][0] - p[i - 1][0]) || 1);
      return p[i - 1][1] + t * (p[i][1] - p[i - 1][1]);
    }
    return p[p.length - 1][1];
  };
}

// voice loudness per video frame, 0..1
async function envelope(blob, fps) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  const ctx = new Ctx();
  const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
  ctx.close?.();
  const ch = buf.getChannelData(0), hop = buf.sampleRate / fps;
  const n = Math.ceil(buf.duration * fps), raw = new Float32Array(n);
  for (let f = 0; f < n; f++) {
    let s = 0, c = 0;
    for (let i = Math.floor(f * hop), e = Math.min(ch.length, Math.floor((f + 1) * hop)); i < e; i++) { s += ch[i] * ch[i]; c++; }
    raw[f] = Math.sqrt(s / (c || 1));
  }
  const sorted = Array.from(raw).sort((a, b) => a - b);
  const q = p => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))] || 0;
  const floor = q(0.2) * 1.3 + 1e-4, top = Math.max(q(0.92), floor * 2);
  const out = new Float32Array(n); let v = 0;
  for (let f = 0; f < n; f++) {
    const t = Math.pow(clamp((raw[f] - floor) / (top - floor), 0, 1), 0.8);
    v += (t - v) * (t > v ? 0.65 : 0.35); // fast open, softer close
    out[f] = v;
  }
  return { env: out, buffer: buf };
}

function pickMime() {
  const list = ["video/mp4;codecs=avc1.42E01E,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
  return list.find(m => window.MediaRecorder?.isTypeSupported?.(m)) || "";
}

// Find the face first (so the UI can tell the user quickly if the photo is not usable)
export async function analyse(imgFile, onStage) {
  const human = await getHuman(onStage);
  onStage?.("نلوّج على الوجه...");
  const bmp = await createImageBitmap(imgFile, { imageOrientation: "from-image" });
  const s = Math.min(1, 720 / Math.max(bmp.width, bmp.height));
  let W = Math.round(bmp.width * s), H = Math.round(bmp.height * s);
  W -= W % 2; H -= H % 2;
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  c.getContext("2d").drawImage(bmp, 0, 0, W, H); bmp.close?.();
  const res = await human.detect(c);
  const face = res.face?.[0];
  if (!face?.mesh || face.mesh.length < 468) throw Object.assign(new Error("ما لقيتش وجه واضح في التصويرة"), { noFace: true });
  return { canvas: c, W, H, mesh: face.mesh.map(p => [p[0], p[1]]), score: face.score };
}

// Build the per-frame warp for one face
function makeRig(m, W, H) {
  const P = i => m[i];
  const cx = (P(61)[0] + P(291)[0]) / 2, mouthHalf = Math.abs(P(291)[0] - P(61)[0]) / 2;
  const innerHalf = Math.abs(P(308)[0] - P(78)[0]) / 2 || mouthHalf * 0.85;
  const icx = (P(308)[0] + P(78)[0]) / 2;
  const low = polyY(LOW_IN.map(P)), up = polyY(UP_IN.map(P));
  const line = x => (low(x) + up(x)) / 2;
  const L0 = line(cx), chinY = P(152)[1], noseY = P(2)[1];
  const jaw = Math.max(8, chinY - L0);
  const below = jaw * 0.55;
  const region = {
    x0: Math.max(0, Math.floor(cx - mouthHalf * 2.4)), x1: Math.min(W - 1, Math.ceil(cx + mouthHalf * 2.4)),
    y0: Math.max(0, Math.floor(noseY)), y1: Math.min(H - 1, Math.ceil(chinY + below + 4)),
  };
  const eyes = EYES.map(e => {
    const u = polyY(e.up.map(P)), l = polyY(e.low.map(P));
    const xs = e.up.map(i => P(i)[0]), xa = Math.min(...xs), xb = Math.max(...xs);
    const ecx = (xa + xb) / 2, ehw = (xb - xa) / 2;
    const eh = Math.max(2, l(ecx) - u(ecx));
    return { u, l, ecx, ehw, eh,
      r: { x0: Math.max(0, Math.floor(xa - ehw * 0.25)), x1: Math.min(W - 1, Math.ceil(xb + ehw * 0.25)),
           y0: Math.max(0, Math.floor(u(ecx) - eh * 2.6)), y1: Math.min(H - 1, Math.ceil(l(ecx) + 2)) } };
  });
  return { cx, icx, mouthHalf, innerHalf, line, L0, chinY, noseY, jaw, below, region, eyes,
    pivot: [cx, chinY + jaw * 0.6], maxOpen: jaw * 0.3 };
}

function sampler(src, W, H) {
  const d = src.data;
  return (x, y, out, o) => { // bilinear
    x = clamp(x, 0, W - 1.001); y = clamp(y, 0, H - 1.001);
    const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0;
    const i00 = (y0 * W + x0) * 4, i10 = i00 + 4, i01 = i00 + W * 4, i11 = i01 + 4;
    for (let k = 0; k < 3; k++)
      out[o + k] = (d[i00 + k] * (1 - fx) + d[i10 + k] * fx) * (1 - fy) + (d[i01 + k] * (1 - fx) + d[i11 + k] * fx) * fy;
    out[o + 3] = 255;
  };
}

function warpMouth(rig, src, dst, W, H, a) {
  const { region: r, line, icx, innerHalf, mouthHalf, chinY, noseY, jaw, below } = rig;
  const open = rig.maxOpen * a, lift = open * 0.16;
  const samp = sampler(src, W, H), out = dst.data;
  const tmp = [0, 0, 0, 0];
  for (let x = r.x0; x <= r.x1; x++) {
    const L = line(x);
    const wx = 1 - ss(0.75, 1.45, Math.abs(x - icx) / (mouthHalf * 1.25));
    const gq = 1 - Math.pow((x - icx) / innerHalf, 2), g = gq > 0 ? Math.sqrt(gq) : 0;
    const D = open * wx, U = lift * g;
    const sx = icx + (x - icx) * (1 + 0.06 * a * g); // lips narrow a little when the mouth opens
    for (let y = r.y0; y <= r.y1; y++) {
      const o = (y * W + x) * 4;
      let sy, gap = -1;
      if (y < L) {
        sy = y + U * ss(noseY, L, y);
        if (sy > L) gap = sy - L;
      } else {
        const shape = g + (1 - g) * ss(L, L + jaw * 0.6, y);
        const wy = y <= chinY ? 1 : 1 - ss(chinY, chinY + below, y);
        sy = y - D * shape * wy;
        if (sy < L && g > 0) gap = L - sy;
      }
      if (gap < 0 || !(g > 0)) { samp(sx, sy, out, o); continue; }
      // inside the open mouth: dark, with a hint of upper teeth at the top
      const gh = Math.max(1, U + D * g); // gap height in this column
      const t = clamp((y - (L - U)) / gh, 0, 1);
      // dark warm mouth, upper teeth at the top, a hint of tongue at the bottom
      let cr = 46 * (0.6 + 0.4 * g), cg = 14 * (0.6 + 0.4 * g), cb = 12 * (0.6 + 0.4 * g);
      if (gh > 4) {
        const teeth = Math.min(0.24, 3.2 / gh + 0.08);
        if (t < teeth) { const k = (0.55 + 0.4 * g) * (1 - Math.pow(t / teeth, 3)); cr += (232 - cr) * k; cg += (224 - cg) * k; cb += (212 - cb) * k; }
        else if (t > 0.7) { const k = ss(0.7, 1, t) * 0.55 * g; cr += (150 - cr) * k; cg += (58 - cg) * k; cb += (56 - cb) * k; }
      }
      const al = clamp(gap / 1.6, 0, 1);
      samp(sx, L, tmp, 0);
      out[o] = tmp[0] + (cr - tmp[0]) * al; out[o + 1] = tmp[1] + (cg - tmp[1]) * al; out[o + 2] = tmp[2] + (cb - tmp[2]) * al; out[o + 3] = 255;
    }
  }
}

function warpEyes(rig, src, dst, W, H, b) {
  if (b <= 0.01) return;
  const samp = sampler(src, W, H), out = dst.data;
  for (const e of rig.eyes) {
    const r = e.r;
    for (let x = r.x0; x <= r.x1; x++) {
      const gq = 1 - Math.pow((x - e.ecx) / (e.ehw * 1.1), 2); if (gq <= 0) continue;
      const g = Math.sqrt(gq), lo = e.l(x), top = e.u(x) - e.eh * 2.4;
      const D = b * Math.max(0, lo - e.u(x)) * g * 1.05;
      for (let y = r.y0; y <= Math.min(r.y1, Math.floor(lo)); y++) {
        const w = ss(top, e.u(x), y);
        samp(x, y - D * w, out, (y * W + x) * 4);
      }
    }
  }
}

// render(imgFile, audioFile, opts) -> { blob, mime, duration }
export async function render(imgFile, audioFile, { onStage = () => {}, onProgress = () => {}, preview, strength = 1, signal, audioCtx } = {}) {
  const face = await analyse(imgFile, onStage);
  onStage("نقرا الصوت...");
  const fps = 25;
  const { env, buffer } = await envelope(audioFile, fps);
  const { W, H } = face;
  const rig = makeRig(face.mesh, W, H);
  const base = face.canvas.getContext("2d").getImageData(0, 0, W, H);
  const work = new ImageData(new Uint8ClampedArray(base.data), W, H);
  const warped = document.createElement("canvas"); warped.width = W; warped.height = H;
  const wctx = warped.getContext("2d");
  const outC = preview || document.createElement("canvas"); outC.width = W; outC.height = H;
  const octx = outC.getContext("2d");

  // blinks every 2.5–5 s
  const blinks = []; for (let t = 1 + Math.random() * 1.5; t < buffer.duration; t += 2.5 + Math.random() * 2.5) blinks.push(t);
  const blinkAt = t => { for (const b of blinks) { const d = (t - b) / 0.09; if (d > -1 && d < 1.2) return d < 0 ? 1 + d : Math.max(0, 1 - d / 1.2); } return 0; };

  const draw = t => {
    const f = Math.min(env.length - 1, Math.max(0, Math.floor(t * fps)));
    const a = clamp(env[f] * strength, 0, 1.25);
    work.data.set(base.data);
    warpMouth(rig, base, work, W, H, a);
    warpEyes(rig, base, work, W, H, blinkAt(t));
    wctx.putImageData(work, 0, 0);
    const slow = env.slice(Math.max(0, f - 12), f + 1).reduce((s, v) => s + v, 0) / 13;
    const ang = 0.013 * Math.sin(t * 1.7) + 0.007 * Math.sin(t * 3.3 + 1) + 0.01 * (slow - 0.3);
    const [px, py] = rig.pivot;
    octx.setTransform(1, 0, 0, 1, 0, 0);
    octx.drawImage(warped, 0, 0); // background (hides borders)
    octx.translate(px + Math.sin(t * 0.9) * W * 0.003, py - a * H * 0.003);
    octx.rotate(ang); octx.scale(1.035, 1.035);
    octx.translate(-px, -py);
    octx.drawImage(warped, 0, 0);
    octx.setTransform(1, 0, 0, 1, 0, 0);
  };
  draw(0);

  // real-time recording: canvas frames + the voice
  const mime = pickMime();
  if (!window.MediaRecorder || !outC.captureStream) throw new Error("هالتلفون ما يسمحش بتسجيل الفيديو من الصفحة");
  // the AudioContext is made on the tap (phones only start audio after a tap)
  const actx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
  await actx.resume?.().catch(() => {});
  const dest = actx.createMediaStreamDestination();
  const srcNode = actx.createBufferSource(); srcNode.buffer = buffer; srcNode.connect(dest);
  const stream = new MediaStream([...outC.captureStream(fps).getVideoTracks(), ...dest.stream.getAudioTracks()]);
  const rec = new MediaRecorder(stream, mime ? { mimeType: mime, videoBitsPerSecond: 4e6 } : undefined);
  const chunks = []; rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  const done = new Promise(r => { rec.onstop = r; });
  onStage("نسجّل الفيديو... خلّي الشاشة محلولة");
  rec.start(500);
  const t0 = actx.currentTime + 0.15; srcNode.start(t0);
  let lastT = -1, stuckSince = performance.now();
  await new Promise((resolve, reject) => {
    const tick = () => {
      if (signal?.aborted) { reject(Object.assign(new Error("cancelled"), { cancelled: true })); return; }
      const t = actx.currentTime - t0;
      if (t !== lastT) { lastT = t; stuckSince = performance.now(); }
      else if (performance.now() - stuckSince > 4000) { reject(new Error("الصوت ما بداش يخدم. اضغط «ابدا» مرّة أخرى.")); return; }
      if (t >= buffer.duration + 0.1) { resolve(); return; }
      draw(Math.max(0, t)); onProgress(clamp(t / buffer.duration, 0, 1));
      setTimeout(tick, 1000 / 30);
    };
    tick();
  }).finally(() => { try { srcNode.stop(); } catch {} rec.state !== "inactive" && rec.stop(); });
  await done; stream.getTracks().forEach(t => t.stop()); actx.close?.();
  const type = (rec.mimeType || mime || "video/webm").split(";")[0];
  return { blob: new Blob(chunks, { type }), mime: type, duration: buffer.duration };
}

export const warm = onStage => getHuman(onStage);
