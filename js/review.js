// 🔎 5.4 the finished video is looked at for real: the file itself is opened again, its pictures and its sound are measured and compared with what
// the timeline should give; then (js/studio.js) the server's reviewer compares it with everything that was asked
import { encodeWav } from "./media.js";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), late = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error("late")), ms))]);
const tiny = document.createElement("canvas"); tiny.width = tiny.height = 24;
function seen(src) { const g = tiny.getContext("2d", { willReadFrequently: true }); g.drawImage(src, 0, 0, 24, 24); const d = g.getImageData(0, 0, 24, 24).data, l = new Float32Array(576); let s = 0, q = 0; for (let i = 0; i < 576; i++) { l[i] = .3 * d[i * 4] + .59 * d[i * 4 + 1] + .11 * d[i * 4 + 2]; s += l[i]; q += l[i] * l[i]; } s /= 576; return { l, mean: s, dev: Math.sqrt(Math.max(0, q / 576 - s * s)) }; }
const far = (a, b) => a.l.reduce((s, v, i) => s + Math.abs(v - b.l[i]), 0) / 576, jpg = c => new Promise(r => c.toBlob(r, "image/jpeg", .72));
export const moments = d => { const n = clamp(Math.ceil(d / 1.5), 4, 16); return [...Array(n)].map((_, i) => +((i + .5) * d / n).toFixed(2)); };
const tm = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;

// v: the finished file (null: only the timeline). c: { total, ratio: [w, h], shot(t, w) -> jpg, mix() -> the sound it should have }
export async function measure(v, c, on = () => {}) {
  const out = [], add = (k, en, ar) => out.push({ k, en, ar }), want = c.total, ts = moments(want), pics = [], due = []; for (const t of ts) due.push(await c.shot(t, 400));
  const ideal = await c.mix(), a0 = loud(ideal); if (!v) { for (const p of due) pics.push(p); hear(ideal, a0, add); return { out, pics, ts, snd: wav(ideal, a0) }; }
  const el = document.createElement("video"), url = URL.createObjectURL(v); el.muted = true; el.playsInline = true; el.preload = "auto"; el.src = url;
  try {
    await late(new Promise((ok, no) => { el.onloadeddata = ok; el.onerror = () => no(new Error("bad")); }), 15000).catch(() => { throw new Error("الفيديو اللي خرج ما يتحلّش"); });
    const d = isFinite(el.duration) ? el.duration : want; if (Math.abs(d - want) > .6) add("len", `the file lasts ${d.toFixed(1)} s and the timeline ${want.toFixed(1)} s`, `طول الملف ${d.toFixed(1)} ثانية موش ${want.toFixed(1)}`);
    if (Math.abs(el.videoWidth / el.videoHeight - c.ratio[0] / c.ratio[1]) > .02) add("shape", `the file is ${el.videoWidth}x${el.videoHeight}, not the asked format`, `قياس الملف ${el.videoWidth}×${el.videoHeight} موش كيما طلبت`);
    const k = document.createElement("canvas"); k.width = 400; k.height = Math.round(400 * el.videoHeight / el.videoWidth) || 711; const g = k.getContext("2d"); let before = null, still = 0, told = false;
    for (let i = 0; i < ts.length; i++) {
      on((i + 1) / ts.length); await late(new Promise(r => { el.onseeked = r; el.currentTime = Math.min(ts[i], d - .05); }), 5000).catch(() => {}); g.drawImage(el, 0, 0, k.width, k.height); pics.push(await jpg(k));
      const a = seen(k), b = seen(await createImageBitmap(due[i])); if (a.dev < 3 && b.dev > 9) add("empty", `the picture at ${ts[i]} s is empty (${a.mean < 20 ? "black" : "one colour"})`, `الصورة فارغة في ${tm(ts[i])}`);
      if (before && far(a, before.a) < .35 && far(b, before.b) > 7) { if (++still > 1 && !told) { told = true; add("still", `the picture is frozen around ${ts[i]} s`, `الصورة واقفة ما تتحرّكش في ${tm(ts[i])}`); } } else still = 0; before = { a, b };
    }
  } finally { el.removeAttribute("src"); el.load(); URL.revokeObjectURL(url); }
  let got = null; try { got = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await v.arrayBuffer()); } catch {}
  const a1 = got && loud(got); if (a0.top > .02 && (!got || a1.top < .005)) add("mute", "the file has no sound though the timeline has", "الفيديو خرج بلا صوت"); else if (got) hear(got, a1, add); return { out: out.slice(0, 8), pics, ts, snd: got ? wav(got, a1) : null };
}
function loud(b) { const d = b.getChannelData(0), r = b.sampleRate, n = Math.max(1, Math.floor(d.length / (r / 10))), w = new Float32Array(n), h = Math.floor(r / 10); let top = 0, hit = 0, sum = 0; for (let i = 0; i < n; i++) { let s = 0; for (let j = i * h, e = Math.min(d.length, j + h); j < e; j++) { const v = Math.abs(d[j]); if (v > top) top = v; if (v > .995) hit++; s += v * v; } w[i] = Math.sqrt(s / h); sum += s; } return { top, hit: hit / (d.length || 1), rms: Math.sqrt(sum / (d.length || 1)), w }; }
function hear(b, a, add) {
  if (a.top < .02) return; if (a.hit > .002) add("loud", "the sound is too loud and breaks", "الصوت عالي برشا ويتكسّر"); if (a.rms < .012) add("low", "the sound is very low", "الصوت ناقص برشا");
  let run = 0, best = 0, at = 0; a.w.forEach((v, i) => { run = v < .003 ? run + 1 : 0; if (run > best) { best = run; at = i - run + 1; } }); if (best > 50 && best < a.w.length * .9) add("quiet", `${(best / 10).toFixed(0)} s without any sound from ${(at / 10).toFixed(1)} s`, `${Math.round(best / 10)} ثواني بلا حتى صوت من ${tm(at / 10)}`);
}
function wav(b, a) { if (a.top < .005) return null; const r = b.sampleRate, d = b.getChannelData(0), k = r / 16000, n = Math.min(90 * 16000, Math.floor(d.length / k)); if (k === 1) return encodeWav(d.subarray(0, n), 16000); const o = new Float32Array(n); for (let i = 0; i < n; i++) o[i] = d[Math.floor(i * k)]; return encodeWav(o, 16000); }
