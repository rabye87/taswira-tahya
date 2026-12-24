// 🎵 4.2 music and sound effects made by the phone itself, note by note: nothing to download and nobody's rights to ask for.
import { encodeWav } from "./media.js";

export const MUSIC = { calm: ["هادية", 76], hype: ["حماسية", 124], trap: ["راب", 140], cinema: ["سينما", 70], darb: ["دربوكة", 104] };
export const SFX = { whoosh: "هوا", pop: "بوب", ding: "دينغ", boom: "بوم", click: "كليك", rise: "طلوع" };
const RATE = 32000, hz = n => 440 * 2 ** ((n - 69) / 12);

function kit(o, out) {
  const nb = o.createBuffer(1, RATE, RATE), d = nb.getChannelData(0); let s = 7; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1; }
  const env = (t, a, v, l) => { const g = o.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + l); g.connect(out); return g; };
  const osc = (type, f, t, a, l, v, to, cut) => { const x = o.createOscillator(); x.type = type; x.frequency.setValueAtTime(f, t); if (to) x.frequency.exponentialRampToValueAtTime(to, t + l * .6); let g = env(t, a, v, l); if (cut) { const q = o.createBiquadFilter(); q.type = "lowpass"; q.frequency.value = cut; q.connect(g); g = q; } x.connect(g); x.start(t); x.stop(t + a + l + .02); };
  const noise = (type, f, q, t, a, l, v, to) => { const x = o.createBufferSource(), b = o.createBiquadFilter(); x.buffer = nb; x.loop = true; b.type = type; b.frequency.setValueAtTime(f, t); if (to) b.frequency.exponentialRampToValueAtTime(to, t + a + l); b.Q.value = q; x.connect(b).connect(env(t, a, v, l)); x.start(t, (t * 0.37) % 0.9); x.stop(t + a + l + .02); };
  return { osc, noise, kick: (t, v = .8) => osc("sine", 140, t, .002, .28, v, 45), snare: (t, v = .35) => { noise("highpass", 1500, .7, t, .001, .16, v); osc("triangle", 200, t, .001, .1, v * .7); }, hat: (t, v = .12, l = .04) => noise("highpass", 8000, .7, t, .001, l, v),
    dum: (t, v = .75) => { osc("sine", 118, t, .002, .3, v, 82); noise("lowpass", 500, .7, t, .001, .05, v * .5); }, tek: (t, v = .4) => { noise("bandpass", 3400, 2.500, t, .001, .06, v); osc("triangle", 640, t, .001, .05, v * .45); }, ka: (t, v = .2) => noise("bandpass", 2500, 2, t, .001, .04, v),
    chord: (t, l, notes, v = .07, cut = 900, type = "sawtooth") => notes.forEach(n => { osc(type, hz(n), t, l * .25, l * .8, v, 0, cut); osc(type, hz(n) * 1.004, t, l * .25, l * .8, v * .7, 0, cut); }), pluck: (t, n, v = .16, l = .35) => osc("triangle", hz(n), t, .004, l, v) };
}
async function make(secs, f) {
  const o = new OfflineAudioContext(1, Math.ceil(secs * RATE), RATE), m = o.createGain(), c = o.createDynamicsCompressor(); m.connect(c).connect(o.destination); f(kit(o, m), m.gain);
  const d = (await o.startRendering()).getChannelData(0); return full(d);
}
function full(d) {
  let top = 0.01; for (const v of d) top = Math.max(top, Math.abs(v)); for (let i = 0; i < d.length; i++) d[i] *= .85 / top; return encodeWav(d, RATE);
}
export async function music(kind, secs) {
  const bpm = MUSIC[kind][1], b = 60 / bpm, prog = { calm: [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 59, 64], [55, 59, 62, 65]], hype: [[57, 60, 64], [53, 57, 60], [60, 64, 67], [55, 59, 62]], trap: [[45, 57, 60], [45, 57, 60], [41, 53, 57], [43, 55, 58]], cinema: [[50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64]], darb: [[50, 57], [50, 57], [48, 55], [50, 57]] }[kind];
  // 5.4 after [first] bars the pattern comes round every [round] bars: what a long video needs is made once and gone round again, several times faster
  const [first, round] = { calm: [2, 4], hype: [4, 12], trap: [2, 4], cinema: [9, 4], darb: [4, 8] }[kind], bar1 = b * 4, one = (first + round) * bar1, long = secs > one + bar1, all = secs; if (long) secs = one;
  const more = d => { const o = new Float32Array(Math.ceil(all * RATE)), r = Math.round(round * bar1 * RATE), s = d.length - r, fade = Math.max(0, all - 1.2) * RATE; for (let i = 0; i < o.length; i++) o[i] = (i < d.length ? d[i] : d[s + (i - s) % r]) * (i > fade ? Math.max(0, 1 - (i - fade) / (1.2 * RATE)) : 1); return o; };
  // and it is played two bars at a time, each on its own: a thousand notes waiting in the same place made the phone crawl
  const sum = new Float32Array(Math.ceil(secs * RATE)), tail = Math.max(1.6, b * 1.2), at = []; for (let i = 0; i * b < secs; i += 8) at.push(i);
  const two = async from => { const o = new OfflineAudioContext(1, Math.ceil((8 * b + tail) * RATE), RATE), k = kit(o, o.destination);
    for (let i = from; i < from + 8 && i * b < secs; i++) {
      const t = (i - from) * b, bar = Math.floor(i / 4), q = i % 4, ch = prog[bar % 4], live = bar > 0;      // the first bar opens lightly
      if (kind === "calm") { if (!q) { k.chord(t, b * 4, ch, .05, 700); k.osc("sine", hz(ch[0] - 24), t, .02, b * 3, .22); } if (live) { if (q === 0 || q === 2) k.kick(t, .45); if (q % 2) k.snare(t, .14); k.hat(t + b / 2, .06); } k.pluck(t + (q % 2 ? b / 2 : 0), ch[(i * 3) % ch.length] + 12, .1, .6); }
      if (kind === "hype") { k.kick(t, .8); if (live && q % 2) k.snare(t, .3); k.hat(t + b / 2, .16, .06); if (!q) k.chord(t, b * 4, ch, .05, 1800); for (let e = 0; e < 4; e++) { if (e) k.osc("sawtooth", hz(ch[0] - 24), t + e * b / 4, .004, b * .2, .2, 0, 420); if (live) k.pluck(t + e * b / 4, ch[(i + e) % 3] + 12 + (e % 2) * 12, .08, .16); } }
      if (kind === "trap") { if (q === 0 || (q === 2 && bar % 2)) k.osc("sine", hz(ch[0] - 12) * 1.5, t, .004, b * 1.800, .75, hz(ch[0] - 12)); if (q === 2 && live) k.snare(t, .42); const r = q === 3 && bar % 2 ? 6 : 2; for (let e = 0; e < r; e++) k.hat(t + e * b / r, .13 - e * .01); if (live && q % 2 === 0) k.pluck(t, ch[1 + (bar + q / 2) % 2] + 12, .13, .7); }
      if (kind === "cinema") { if (!q) { k.chord(t, b * 4.4, ch, .06, 650 + 120 * Math.min(8, bar)); k.osc("sine", hz(ch[0] - 24), t, .05, b * 3.500, .3); if (live) k.kick(t, .7); } if (bar > 1) k.pluck(t, ch[i % ch.length] + 12, .09, .9); if (bar > 1) k.pluck(t + b / 2, ch[(i + 2) % ch.length] + 12, .06, .7); }
      if (kind === "darb") { // dum tek . tek | dum . tek . with small ka between, over a drone and claps
        if (q === 0) { k.dum(t); k.tek(t + b / 2); } if (q === 1) { k.ka(t); k.tek(t + b / 2, .32); } if (q === 2) { k.dum(t, .7); if (bar % 2) k.dum(t + b / 2, .5); } if (q === 3) { k.tek(t, .45); k.ka(t + b / 4); k.ka(t + b / 2, .24); if (bar % 4 === 3) [1, 2, 3].forEach(e => k.tek(t + e * b / 4, .3)); }
        if (live && q % 2) k.noise("bandpass", 1300, 1.200, t, .001, .09, .16); if (!q) k.chord(t, b * 4, ch, .03, 500); if (bar > 1) { const s = [62, 63, 66, 67, 69, 67, 66, 63]; k.pluck(t, s[(i * 5 + bar) % 8], .13, .3); if (q === 1 || q === 3) k.pluck(t + b / 2, s[(i * 5 + bar + 1) % 8], .1, .25); } }
    }
    const d = (await o.startRendering()).getChannelData(0), z = Math.round(from * b * RATE); for (let j = 0; j < d.length && z + j < sum.length; j++) sum[z + j] += d[j];
  };
  for (let i = 0; i < at.length; i += 4) await Promise.all(at.slice(i, i + 4).map(two));
  const o = new OfflineAudioContext(1, sum.length, RATE), x = o.createBufferSource(), y = o.createBuffer(1, sum.length, RATE); y.copyToChannel(sum, 0); x.buffer = y; x.connect(o.createDynamicsCompressor()).connect(o.destination); x.start(); return full(more((await o.startRendering()).getChannelData(0)));
}
export const sfx = kind => make({ whoosh: .6, pop: .16, ding: 1.200, boom: 1.300, click: .08, rise: 1.500 }[kind], k => ({
  whoosh: () => k.noise("bandpass", 400, 1.200, 0, .28, .3, .9, 5000), pop: () => k.osc("sine", 300, 0, .002, .12, .8, 900), ding: () => { k.osc("sine", 1568, 0, .002, 1.100, .5); k.osc("sine", 3136, 0, .002, .6, .2); },
  boom: () => { k.osc("sine", 110, 0, .003, 1.200, .9, 32); k.noise("lowpass", 700, .7, 0, .002, .5, .5); }, click: () => k.noise("highpass", 3000, 1, 0, .001, .04, .8), rise: () => { k.noise("bandpass", 300, 1.500, 0, 1.300, .15, .6, 7000); k.osc("sawtooth", 110, 0, 1.300, .15, .15, 880, 1500); } })[kind]());
