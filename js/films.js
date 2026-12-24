// 🎞️ 5.6 films that are ready: taken apart second by second from real adverts (their movement and rhythm), with other words. t, d: seconds
export const FILMS = {
  app: { n: "إشهار تطبيق", d: 27.1, music: "calm", bg: { c: "#0e0f13" }, pal: { acc: "#5fc4b4" }, shots: [
    { n: "الخدمة تتكدّس", t: 0, d: 7, layers: [
      { k: "clock", x: .5, y: .075, w: .86, al: "right", size: .078, from: 9, upto: 21, run: 2.4, for: 2.8, t: 0, out: "fade" },
      { k: "panel", x: .5, y: .5, w: .64, h: .9, text: "منتاج فيديو", size: .085, bar: .02, bar2: .09, t: .12, to: 6.95, out: "suck" },
      { k: "flip", x: .3, y: .098, w: .22, h: .25, text: "أسبوع", from: 1, upto: 3, t: 3.85, run: .25, for: 1, out: "fade" },
      { k: "pile", x: .5, y: .5, w: .84, h: .96, n: 32, run: 1.9, t: .95, to: 7, dim: 4.4, big: "مستعجل!", out: "suck", items: ["قصّ الأول|2 ثواني زايدين", "زيد موسيقى|هادية ولا حماسية؟", "كتابة|فيها غلطة", "ترجمة|بالفرنسي زادة", "نحّي السكوت|12 بلاصة", "ألوان|ظلام برشا", "زوم|على الوجه", "الصوت واطي|ما يتسمعش", "مؤثرات", "قياس الستوري|9:16", "عنوان|مازال", "بدّل الخلفية|موش باهية", "نزّلو اليوم", "غلاف|للفيديو", "عاود الكل"] }] },
    { n: "الانفجار والجملة", t: 6.9, d: 3.75, layers: [
      { k: "burst", x: .5, y: .49, w: 2.2, h: 2.2, n: 760, t: 0, to: 2.4 }, { k: "dots", x: .5, y: .5, w: 1, h: 1.78, n: 40, t: .9 },
      { k: "glow", x: 0, y: .92, w: 1.5, h: 1.5, c: "acc", t: .75, out: "none" },
      { k: "text", x: .5, y: .44, w: .84, al: "right", size: .13, text: "موش *غلطك*. المنتاج ثقيل.", t: .85, out: "left", keys: [{ t: 2.3, x: .5 }, { t: 2.75, x: .56 }] },
      { k: "checklist", x: .24, y: .44, w: .4, h: .84, n: 6, text: "خدمة ما توفاش", t: 2.05, in: "fromleft", out: "fromleft", run: .9 }] },
    { n: "الطلب يولّي خدمة", t: 10.4, d: 6.7, layers: [
      { k: "glow", x: 0, y: .92, w: 1.5, h: 1.5, c: "acc", t: .25, in: "none", keys: [{ t: 4.6, a: 1 }, { t: 5.4, a: .35 }] },
      { k: "text", x: .5, y: .07, w: .86, al: "right", size: .05, text: "تصويرة تحيا", how: "fade", t: .1 },
      { k: "beam", x: .5, y: .33, w: 2.4, c: "acc", t: 0, to: 1.6, keys: [{ t: 0, y: .33 }, { t: 1.5, y: .76 }] },
      { k: "app", x: .38, y: .56, w: .6, h: 1.06, text: "مشروعك", n: 4, t: .55, in: "frombottom", keys: [{ t: 3.2, a: 1 }, { t: 3.8, a: .35 }] },
      { k: "wires", x: .84, y: .53, w: .3, h: .52, items: ["فيديو", "موسيقى", "كلام"], px: .6, py: .53, t: 1.6, to: 4.5, out: "fromright", keys: [{ t: 2.1, a: 1 }, { t: 2.6, a: .4 }] },
      { k: "blob", x: .6, y: .53, w: .66, h: .66, c: "acc", t: 4, in: "pop" },
      { k: "agenda", x: .09, y: .52, w: .52, h: 1.1, text: "اليوم", sub: "المنتاج: دقيقتين", from: 3, run: .5, t: 3.75, in: "fromleft" },
      { k: "panel", x: .42, y: .53, w: .46, h: .5, tag: "الطلب متاعك", text: "قصّ، ركّب ولوّن", size: .055, bar: 0, bar2: .35, run: 3.4, t: 2.75, keys: [{ t: .9, x: .42 }, { t: 1.6, x: .6 }] },
      { k: "notes", x: .5, y: .5, w: .36, h: .125, n: 5, items: ["نحّيت السكوت|12 بلاصة", "ركّبت الموسيقى|على الإيقاع", "كتبت الكلام|كل كلمة في وقتها", "بدّلت الألوان|سينما", "زدت عنوان|بالحركة"], t: 4.5, dim: 1.3 }] },
    { n: "التلفون يخدم", t: 17.05, d: 6.65, cam: [{ t: 0, s: 1 }, { t: 5.5, s: 1.03 }], layers: [
      { k: "panel", x: .5, y: .5, w: .5, h: .56, c: "paper", c2: "paper", ink: "dark", text: "نبداو؟", t: 0, to: .75, in: "grow", out: "fade" }, { k: "blob", x: .5, y: .53, w: .2, h: .2, c: "acc", t: .1, to: .7, keys: [{ t: 0, s: .2 }, { t: .5, s: 1.3 }] },
      { k: "phone", x: .5, y: .5, w: .7, h: 1.46, text: "يخدم وحدو", t: .55, to: 6.55, out: "shrink" },
      { k: "dial", x: .5, y: .49, w: .5, h: .5, from: 0, upto: 65, text: "%", tag: "قاعد يمنتج", t: .95, to: 6.5, run: .1, for: 1.1, done: 4.15, out: "shrink", keys: [{ t: 4.6, y: .49, s: 1 }, { t: 5.1, y: .47, s: .72 }] },
      { k: "bubble", x: .72, y: .3, w: .44, text: "تعديل جديد", me: true, t: 1.8, to: 2.5, in: "fromright", out: "pop", keys: [{ t: .1, x: .74 }, { t: .6, x: .66, y: .36 }] }, { k: "burst", x: .66, y: .36, w: .85, h: .85, n: 170, c: "acc", line: true, t: 2.4, to: 3.4 },
      { k: "typing", x: .5, y: .775, w: .62, h: .105, text: "زيد موسيقى هادية", tag: "عملتها ✓", for: .75, run: .15, t: 3, to: 5.1, in: "up", out: "down" },
      { k: "bars", x: .5, y: .73, w: .56, h: .42, items: ["أح 40", "إث 55", "ثل 74", "أر 52", "خم 47", "جم 43", "سب 36"], hi: 3, t: 5.05, to: 6.5, out: "shrink" }] },
    { n: "الإسم والجملة", t: 23.4, d: 3.7, layers: [
      { k: "burst", x: .5, y: .47, w: 1.1, h: 1.3, n: 150, t: 0, to: 1.4 }, { k: "pic", x: .5, y: .22, w: .2, h: .2, line: true, t: .25 },
      { k: "text", x: .5, y: .42, w: .84, al: "right", size: .15, c: "white", text: "تصويرة تحيا", line: true, t: .05, in: "grow" },
      { k: "text", x: .5, y: .535, w: .84, al: "right", size: .062, text: "قول شنوّة تحب.", t: .75 }, { k: "text", x: .5, y: .59, w: .84, al: "right", size: .062, text: "هو يمنتج.", t: 1.2 }, { k: "text", x: .5, y: .645, w: .84, al: "right", size: .062, text: "إنت انشر.", t: 1.65 },
      { k: "text", x: .5, y: .86, w: .84, size: .042, text: "بلاش، في Telegram", how: "fade", t: 2.1 }] }] },
};
