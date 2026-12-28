// 🗣️ 9.4 the voices that speak: ten free ones from the server (server/voices.py), each character with its own. While the server is older, or its new voices are still
// on their way, its first voice is made higher or deeper here on the phone, so that a woman never speaks like a man.
import * as S from "./server.js";
import { encodeWav } from "./media.js";
import { voice as turn } from "./voice.js";
export const SAYERS = { F2: ["بنت", "f"], F1: ["مرا هادية", "f"], F4: ["مرا فرحانة", "f"], F3: ["مرا دافية", "f"], F5: ["مرا كبيرة", "f"], M1: ["شاب", "m"], M4: ["راجل", "m"], M3: ["راجل سريع", "m"], M5: ["راجل خشين", "m"], M2: ["معلّق سينما", "m"] };
const OF = { leila: ["F2"], sarra: ["F1"], doc: ["F3"], mannoubia: ["F5", "", .94], nour: ["F4", "high"], amine: ["M1"], youssef: ["M4"], salah: ["M2", "", .93], chef: ["M3"], robo: ["M5", "robot"] }, OLD = { nour: "kid", salah: "deep", robo: "robot", mannoubia: "high" };
export const voiceOf = who => (OF[who] || ["M1"])[0];
const read = async b => { const a = new DataView(await b.arrayBuffer()); if (a.byteLength < 60 || a.getUint32(0) !== 0x52494646) return null; const rate = a.getUint32(24, true); let p = 12; while (p + 8 < a.byteLength && a.getUint32(p) !== 0x64617461) p += 8 + a.getUint32(p + 4, true) + (a.getUint32(p + 4, true) & 1); p += 8; if (p >= a.byteLength || a.getUint16(22, true) !== 1 || a.getUint16(34, true) !== 16) return null; const n = (Math.min(a.byteLength, p + a.getUint32(p - 4, true)) - p) >> 1, d = new Float32Array(n); for (let i = 0; i < n; i++) d[i] = a.getInt16(p + i * 2, true) / 32768; return { d, rate }; };
// the silence before and after the words goes: one sentence follows the other like when somebody really talks
export function trim(d, rate) { const w = Math.round(rate * .01), n = Math.floor(d.length / w); let top = 0; const e = Array.from({ length: n }, (_, i) => { let s = 0; for (let k = i * w; k < (i + 1) * w; k++) s += d[k] * d[k]; s = Math.sqrt(s / w); if (s > top) top = s; return s; }); let a = 0, z = n - 1; while (a < n && e[a] < top * .035) a++; while (z > a && e[z] < top * .02) z--; if (z <= a) return d; const o = d.slice(Math.max(0, a - 7) * w, Math.min(d.length, (z + 14) * w)), f = Math.min(w, o.length >> 1); for (let i = 0; i < f; i++) { o[i] *= i / f; o[o.length - 1 - i] *= i / f; } return o; }
// h: { who, voice }; -> a sound file with this text said by this character
export async function speak(text, h = {}) {
  const [own, fx, speed = 1] = OF[h.who] || ["M1"], v = h.voice || own, b = await S.say(text, h.voice ? 1 : speed, v), q = await read(b); if (!q) return b; const real = q.rate > 30000, woman = SAYERS[v]?.[1] === "f", k = real ? h.voice ? "" : fx || "" : h.voice ? woman ? "high" : /M2|M5/.test(v) ? "deep" : "" : OLD[h.who] || (woman ? "high" : "");
  let d = trim(q.d, q.rate); if (k) d = await turn(d, q.rate, k); return new Blob([encodeWav(d, q.rate)], { type: "audio/wav" });
}
