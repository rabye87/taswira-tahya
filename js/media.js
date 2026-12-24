// Media helpers: image resize, audio -> WAV, thumbnails, durations.

// Any picture -> JPEG no bigger than `max` px on its long side (faster uploads on mobile data).
export async function prepImage(file, max = 1280) {
  const bmp = await createImageBitmap(file, { imageOrientation: "from-image" }).catch(() => null);
  if (!bmp) return file;
  const s = Math.min(1, max / Math.max(bmp.width, bmp.height));
  if (s === 1 && /jpe?g|png/i.test(file.type) && file.size < 1.5e6) { bmp.close?.(); return file; }
  const c = OffscreenCanvasOr(Math.round(bmp.width * s), Math.round(bmp.height * s));
  c.ctx.drawImage(bmp, 0, 0, c.width, c.height); bmp.close?.();
  const blob = await c.toBlob("image/jpeg", 0.9);
  return new File([blob], "photo.jpg", { type: "image/jpeg" });
}

function OffscreenCanvasOr(w, h) {
  const el = document.createElement("canvas"); el.width = w; el.height = h;
  return { width: w, height: h, ctx: el.getContext("2d"), el,
    toBlob: (t, q) => new Promise(r => el.toBlob(r, t, q)) };
}

// Any audio -> 16 kHz mono 16-bit WAV, max `maxSec` seconds, so every model can read it.
export async function toWav(blob, maxSec = 30) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  const ctx = new Ctx();
  try {
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
    const rate = 16000, len = Math.max(1, Math.min(Math.ceil(buf.duration * rate), rate * maxSec));
    const off = new OfflineAudioContext(1, len, rate);
    const src = off.createBufferSource(); src.buffer = buf; src.connect(off.destination); src.start();
    const data = (await off.startRendering()).getChannelData(0);
    return { wav: encodeWav(data, rate), duration: len / rate, cut: buf.duration > maxSec };
  } finally { ctx.close?.(); }
}

export function encodeWav(data, rate) {
  const out = new DataView(new ArrayBuffer(44 + data.length * 2));
  const w = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  w(0, "RIFF"); out.setUint32(4, 36 + data.length * 2, true); w(8, "WAVEfmt ");
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, rate, true); out.setUint32(28, rate * 2, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true);
  w(36, "data"); out.setUint32(40, data.length * 2, true);
  for (let i = 0; i < data.length; i++) out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, data[i])) * 0x7fff, true);
  return new Blob([out], { type: "audio/wav" });
}

export function videoInfo(file) {
  return new Promise(res => {
    const v = document.createElement("video"); v.preload = "metadata"; v.muted = true;
    const url = URL.createObjectURL(file);
    v.onloadedmetadata = () => { res({ duration: v.duration, w: v.videoWidth, h: v.videoHeight }); URL.revokeObjectURL(url); };
    v.onerror = () => { res({ duration: 0 }); URL.revokeObjectURL(url); };
    v.src = url;
  });
}

// Small JPEG thumbnail of a picture or of a video's first frames.
export async function thumbOf(blob, kind) {
  try {
    let src;
    if (kind === "video") {
      src = document.createElement("video"); src.muted = true; src.playsInline = true;
      const url = URL.createObjectURL(blob); src.src = url;
      await new Promise((r, j) => { src.onloadeddata = r; src.onerror = j; setTimeout(j, 8000); });
      src.currentTime = Math.min(0.5, (src.duration || 1) / 3);
      await new Promise(r => { src.onseeked = r; setTimeout(r, 1500); });
      setTimeout(() => URL.revokeObjectURL(url), 100);
    } else {
      src = await createImageBitmap(blob, { imageOrientation: "from-image" });
    }
    const w0 = src.videoWidth || src.width, h0 = src.videoHeight || src.height;
    const s = 240 / Math.max(w0, h0);
    const c = OffscreenCanvasOr(Math.round(w0 * s), Math.round(h0 * s));
    c.ctx.drawImage(src, 0, 0, c.width, c.height);
    return await c.toBlob("image/jpeg", 0.8);
  } catch { return null; }
}

export const fmtSec = s => {
  s = Math.max(0, Math.round(s));
  return s < 60 ? `${s} ث` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")} د`;
};

export async function saveFile(blob, name) {     // into the phone: its own share sheet when it has one, else a download
  const f = new File([blob], name, { type: blob.type });
  if (navigator.canShare?.({ files: [f] }) && /Android|iPhone/.test(navigator.userAgent)) { try { await navigator.share({ files: [f] }); return; } catch (e) { if (e.name === "AbortError") return; } }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove();
}
