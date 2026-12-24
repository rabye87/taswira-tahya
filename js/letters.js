// 🔤 6.0 other letters for the words written in a copied video. Each kind is fetched the first time it is wanted; all of them are free (lib/licenses).
const AR = "U+0600-06FF,U+0750-077F,U+0870-08FF,U+200C-200E,U+2010-2011,U+204F,U+FB50-FDFF,U+FE70-FEFC", LA = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-200B,U+200F-200F,U+2012-204E,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215";
// how it is called here, its name for the page, the weight it has (or from which to which), how much bigger its Arabic must be to look as big as the others,
// and its boldest weight when it has several
export const FONTS = { "": ["عادي", "Cairo"], wide: ["عريض", "TT Wide", 400], round: ["مدوّر", "TT Round", 800], book: ["كلاسيكي", "TT Book", 700, 1.32], hand: ["بخط اليد", "TT Hand", 700, 1.34], tall: ["ضيّق", "TT Tall", "200 700", 1.12, 700] };
export const bold = (f, w) => FONTS[f][4] ? Math.min(FONTS[f][4], Math.max(400, w)) : FONTS[f][2];
const got = new Map(), ears = new Set();
export const arrived = f => ears.add(f);      // f() is called when new letters came: what is on the screen is drawn again
export const ready = f => !f || got.get(f) === true;
export function need(f) {
  if (!f || !FONTS[f]) return Promise.resolve(true); const was = got.get(f); if (was) return was === true ? Promise.resolve(true) : was; const [, name, weight] = FONTS[f], at = n => `url(${new URL(`../fonts/${f}-${n}.woff2`, import.meta.url)})`;
  const p = Promise.all([["ar", AR], ["la", LA]].map(([n, unicodeRange]) => new FontFace(name, at(n), { unicodeRange, weight: String(weight) }).load())).then(l => { l.forEach(x => document.fonts.add(x)); got.set(f, true); for (const g of ears) try { g(); } catch (e) { console.warn(e); } return true; }, () => { got.delete(f); return false; }); got.set(f, p); return p;
}
