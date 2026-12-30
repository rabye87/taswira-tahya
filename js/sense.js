// 🧠 6.4 what makes the agent understand: (1) it knows the video: each file is watched once by the server and what is in it is kept on this phone; (2) sentences whose
// words say how, and not what to write («اكتب تحت شكون هذا»); (3) the prompts it writes, on a sheet with a button that does them.
const KEEP = "seen_files", all = () => { try { return JSON.parse(localStorage.getItem(KEEP) || "{}"); } catch { return {}; } }, r1 = v => Math.round(v * 10) / 10;
const put = (id, v) => { const l = Object.entries({ ...all(), [id]: { ...v, at: Date.now() } }).sort((a, b) => b[1].at - a[1].at).slice(0, 24); try { localStorage.setItem(KEEP, JSON.stringify(Object.fromEntries(l))); } catch {} };
const files = (P, media) => { const len = {}; for (const c of P.clips) { const m = media.get(c.m); if (m && !c.wall && /video|image/.test(m.kind)) len[c.m] = (len[c.m] || 0) + (c.out - c.in); } return Object.entries(len).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([id]) => media.get(id)); };
// 9.5 what was seen in a file: a few words about it, and its strong moments (in its own seconds)
export const known = id => { const x = all()[id]; return x ? { about: [x.about, ...(x.shots || []).map(s => s.see)].filter(Boolean).join(" "), best: x.best || [] } : { about: "", best: [] }; };
export const unseen = (P, media) => { const l = all(); return files(P, media).filter(m => !l[m.id]); };

// small pictures of one file, spread over it
async function peek(m, most = 12) {
  const jpg = (src, w, h) => new Promise(r => { const c = document.createElement("canvas"), k = Math.min(1, 360 / Math.max(w, h) * 1.4); c.width = Math.max(2, Math.round(w * k)); c.height = Math.max(2, Math.round(h * k)); c.getContext("2d").drawImage(src, 0, 0, c.width, c.height); c.toBlob(r, "image/jpeg", .7); });
  if (m.kind === "image") return [[await jpg(m.img, m.w, m.h)], [0]];
  const v = document.createElement("video"), n = Math.min(most, Math.max(3, Math.ceil(m.dur / 2.5))), pics = [], ts = []; v.muted = true; v.playsInline = true; v.src = m.url;
  try { await new Promise((r, j) => { v.onloadeddata = r; v.onerror = j; setTimeout(j, 9000); }); for (let i = 0; i < n; i++) { const t = (i + .5) * m.dur / n; await new Promise(r => { v.onseeked = r; v.currentTime = t; setTimeout(r, 1500); }); const b = await jpg(v, v.videoWidth || m.w, v.videoHeight || m.h); if (b) { pics.push(b); ts.push(r1(t)); } } } finally { v.removeAttribute("src"); v.load(); }
  return [pics, ts];
}
// every file not known yet is watched, two at a time. sound(m) -> a wav of its own sound, or null. A server that can't is not asked again before the page is opened anew
let off = false; const going = new Map();
export async function watch({ S, P, media, sound, signal }) {
  if (off) return; const l = unseen(P, media); await Promise.all(l.slice(0, 4).map((m, i) => { if (!going.has(m.id)) going.set(m.id, (async () => { if (i > 1) await going.get(l[i - 2].id)?.catch(() => {}); const [pics, ts] = await peek(m); if (!pics.length) return; put(m.id, await S.see(pics, ts, m.kind === "video" ? m.dur : 0, m.kind === "video" ? await sound(m).catch(() => null) : null, signal)); })().catch(e => { if (/^(404|405|503)$/.test(e.status)) off = true; }).finally(() => going.delete(m.id))); return going.get(m.id); }));
}
// what is known, in seconds of the timeline as it is now; short, the nearest things to the cursor are never the ones left out
export function seen(P, media, starts, cursor = 0) {
  const l = all(), st = starts(), out = { about: [], shots: [], said: [], best: [], weak: [] }, once = new Set();
  P.clips.forEach((c, i) => { const s = l[c.m]; if (!s) return; const k = c.speed || 1, on = t => t >= c.in - .05 && t < c.out, at = t => r1(st[i] + (t - c.in) / k); if (!once.has(c.m)) { once.add(c.m); if (s.about) out.about.push(s.about + (s.mood ? ` (${s.mood})` : "")); }
    if (media.get(c.m)?.kind === "image") { out.shots.push({ t: r1(st[i]), see: s.about || s.shots?.[0]?.see || "" }); return; } if (c.rev) return;
    const first = [...s.shots || []].reverse().find(x => x.t <= c.in + .05); if (first) out.shots.push({ t: r1(st[i]), see: first.see }); for (const x of s.shots || []) if (x.t > c.in + .05 && x.t < c.out) out.shots.push({ t: at(x.t), see: x.see }); for (const x of s.said || []) if (on(x.t)) out.said.push({ t: at(x.t), text: x.text }); for (const t of s.best || []) if (on(t)) out.best.push(at(t)); for (const w of s.weak || []) if (w.a < c.out && w.b > c.in) out.weak.push({ a: at(Math.max(w.a, c.in)), b: at(Math.min(w.b, c.out)), why: w.why }); });
  if (!out.about.length && !out.shots.length) return null; const near = (a, n) => a.length <= n ? a : [...a].sort((x, y) => Math.abs(x.t - cursor) - Math.abs(y.t - cursor)).slice(0, n).sort((x, y) => x.t - y.t); return { about: out.about.slice(0, 4), shots: near(out.shots, 22), said: near(out.said, 24), best: out.best.slice(0, 6), weak: out.weak.slice(0, 5) };
}

// ------------------------------------------------------------------ sentences that were taken word for word
const N1 = { "اول": 0, "اولي": 0, "ثاني": 1, "ثانيه": 1, "ثالث": 2, "ثالثه": 2, "رابع": 3, "رابعه": 3 }, digits = s => s.replace(/[٠-٩]/g, c => "٠١٢٣٤٥٦٧٨٩".indexOf(c)), secs = d => { const m = Math.floor(d / 60), s = Math.round(d % 60); return m ? `${m} دقيقة${s ? ` و${s} ثانية` : ""}` : `${s} ثانية`; };
// again(text): the same rules for another sentence; behind(words): is it a place or a colour known here?  -> an answer, null (not mine), or { ai: true } (somebody better answers)
export function sense(text, k, st, again, behind) {
  if (asksPrompt(k)) return { ai: true };
  const WR = "(?:اكتب|اكتبلي|كتب|كتبلي|اكتبو)", TXT = "(?:ال)?(?:كلام|كتابه|كتيبه|سوتيتر|كلمات)", cap = st.texts?.find(x => x.cap); let m;
  // the writing comes one word at a time
  if ((m = k.match(new RegExp(`^(?:(?:نحب|حبيت) )?(?:(?:${WR}|خلي|رد|اعمل|حط|نحب|حبيت)(?:لي)? )?(?:${TXT} )?(?:[تي]?(?:جي|طلع|ظهر|خرج|تكتب|كون) )?(?:كل )?كلمه (?:[تي]?(?:جي|طلع|ظهر|خرج) )?(?:كلمه|بكلمه|ب كلمه|بعد كلمه|ورا كلمه|(وحدها|وحده|برك))(?: (?:[تي]?(?:جي|طلع|ظهر|خرج)|وحدها|في (?:ال)?(?:شاشه|فيديو|كل مره)|(في (?:ال)?وسط|وسط)))*$`)))) {
    const anim = m[1] ? "one" : "words", mid = m[2] && { pos: "mid" }; if (!cap && !m[1] && st.texts?.length && !new RegExp(`^${WR} `).test(k)) return /^خلي (?:ال)?(?:كتابه|كلام) كلمه كلمه$/.test(k) ? null : again("خلي الكتابة كلمة كلمة"); return cap ? { ops: [{ op: "set", id: cap.id, anim, ...mid, why: "كلمة كلمة" }], say: "الكتابة ولّات تجي كلمة كلمة." } : { ops: [{ op: "captions", to: "", anim, ...mid }], say: "" };
  }
  if (new RegExp(`^${WR} ${TXT} (?:ب(?:ال)?)(?:دارجه|تونسي|تونسيه)$`).test(k)) return { ops: [{ op: "captions", to: "tn" }], say: "" };
  if (new RegExp(`^${WR} (?:شنوه|شنوا|اش|اللي|كيما)(?: قاعد)? (?:يقول|تقول|يحكي|تحكي)(?: (?:ال)?\\S+){0,2}$`).test(k)) return { ops: [{ op: "captions", to: "" }], say: "" };
  // the colour said before the words: «اكتب بالأحمر تخفيض»
  if ((m = text.trim().match(/^(\S+)\s+(ب(?:ال)?(?:[أا]حمر|[أا]صفر|[أا]بيض|[أا]كحل|[أا]سود|[أا]زرق|[أا]خضر|ذهبي|وردي|برتقالي|بنفسجي))\s+(\S[\s\S]*)$/)) && new RegExp(`^${WR}$`).test(again.plain(m[1])) && !/[«"“:：]/.test(text) && !new RegExp(`^${TXT}`).test(again.plain(m[3]))) return again(`${m[1]} ${m[3]} ${m[2]}`);
  // where it goes, said before the words: «اكتب تحت شكون هذا»
  if ((m = text.trim().match(/^(\S+)\s+(لفوق|الفوق|فوق|لوطى|لوطا|لوطي|تحت|لتحت|في\s+(?:ال)?وسط|في\s+(?:ال)?(?:أول|اول|لخر|آخر))\s+(\S[\s\S]*)$/)) && new RegExp(`^${WR}$`).test(again.plain(m[1])) && !/[«"“:：]/.test(text)) {
    const q = again.plain(m[3]); if (/^(?:ال)?(?:كتابه|كلام|فيديو|تصويره|راس|راسي|وجه|وجهي|عنوان|سوم|مقطع|يد|شي)(?: |$)/.test(q)) return { ai: true }; let rest = m[3].trim(); const own = rest.match(/^(?:ال)?[إا]سم\s+(?:ال)?(?:محل|حانوت|مطعم|صفحة|قهوة|قناة|شركة|مشروع)\s+(?:متاعي|متاعنا)\s+(\S.*)$/); if (own) rest = own[1]; else if (/^(?:ال)?اسم /.test(q)) return { ai: true };
    const dye = rest.match(/^(ب(?:ال)?(?:[أا]حمر|[أا]صفر|[أا]بيض|[أا]كحل|[أا]سود|[أا]زرق|[أا]خضر|ذهبي|وردي|برتقالي|بنفسجي))\s+(\S.*)$/); if (dye) rest = `${dye[2]} ${dye[1]}`; return again(`${m[1]} ${rest} ${m[2].replace(/^الفوق$/, "فوق")}`);
  }
  if (new RegExp(`^(?:${WR}(?:لي)? (?:ال)?|(?:زيد|حط)(?:لي)? )(?:عنوان|كتابه|نص|جمله)(?: (?:كبير|كبيره|صغير|صغيره|باهي|باهيه|واضح|واضحه|في (?:ال)?(?:اول|لخر|بدايه|وسط)|فوق|لفوق|لوطي|تحت))+$`).test(k)) return { say: "شنوّة نكتبو فيه؟ اكتبو لوطى.", runs: ["text"] };
  // «زيد طاقة» is a wish, not a noise from the library
  if (/^(?:زيد|زيدو|زيدلي|اعطي|عطي|حط)(?:ه|ها)? (?:شويه |برشا )?(?:ال)?(?:طاقه|حماس|حياه|جو|نشاط|روح|اكشن|حركيه|ديناميك)(?: (?:لل|في ?(?:ال)?|علي (?:ال)?)?فيديو)?$/.test(k)) { if (!st.clips.length) return { ai: true }; const song = st.audio.some(a => a.music); return { ops: [...song ? [] : [{ op: "music", kind: "hype", why: "موسيقى حماسية" }], ...st.clips.slice(0, 20).map((c, i) => ({ op: "zoom", clip: c.id, kind: i % 2 ? "out" : "in", why: "الكاميرا تتحرّك" })), { op: "look", clip: "all", look: "vivid", why: "ألوان حيّة" }], say: `زدتو طاقة: ${song ? "" : "موسيقى حماسية، "}الكاميرا تتحرّك، والألوان حيّة.` }; }
  // «عداد من 10 لـ 0», «10 9 8», «عد تنازلي 5»: from where to where
  if (/عداد|تنازلي|كونتداون|كونت داون|countdown|كونتور/.test(k) && !/^(?:نحي|فسخ|امسح|قداش|علاش)/.test(k)) {
    const d = digits(text).replace(/(\d{1,3})((?: \d{3})+)(?!\d)/g, (x, p, q) => p + q.replace(/ /g, "")), a = d.match(/(\d+)\s*(?:حتى\s*)?(?:لـ?|إلى|الى|حتى|←|->|-)\s*(?:لـ?\s*)?(\d+)/), row = d.match(/\d+(?:\s*[،,\s]\s*\d+){2,}/), down = /تنازلي|كونت ?داون|countdown|يهبط|ينقص/.test(k), one = d.match(/\d+/g); let from, to, rest = d; /* «12 500» is one number */
    if (a) { [from, to] = [+a[1], +a[2]]; rest = d.replace(a[0], " "); } else if (row) { const l = row[0].match(/\d+/g).map(Number); if (l[0] > l[1]) { from = l[0]; to = l.at(-1) <= 1 ? l.at(-1) : 0; rest = d.replace(row[0], " "); } } else if (down && one?.length === 1) { from = +one[0]; to = 0; rest = d.replace(one[0], " "); } else if (down && !one && /عداد|كونتور/.test(k)) { from = 3; to = 0; }
    if (from != null && from !== to) { const now = st.cursor >= st.dur - .1 ? 0 : st.cursor || 0, words = rest.split(/\s+/).filter(w => w && !/^(?:زيد|زيدلي|حط|اعمل|اعمللي|دير|نحب|حبيت|من|في|ثواني|ثانيه|عد|(?:ال)?عداد|(?:ال)?تنازلي|يهبط|ينقص|يعد|يطلع|كونتداون|countdown|كونتور|متحرك)$/.test(again.plain(w))).join(" ").replace(/^[\s:：،,«»"]+|[\s:：،,«»"]+$/g, ""), n = Math.abs(from - to);
      if (to === 0 && from <= 10 && down && !/عداد|كونتور/.test(k)) return { ops: [{ op: "motion", kind: "timer", t: now, from, d: from + 1, text: words || "هيا!" }], say: `زدت عدّ تنازلي من ${from}.` };      // 10.2
      return { ops: [{ op: "motion", kind: "count", t: now, from, to, ...(from > to && n <= 20 && { d: Math.max(2, Math.min(n + 1, st.dur - now || n + 1)) }), ...(words && { text: words }) }], say: `زدت عدّاد من ${from} لـ ${to}${words ? ` («${words}»)` : ""}.` }; }
  }
  if (st.clips.length) {
    if (/^(?:قداش|شحال)(?: (?:طول|مده|من ثانيه|يدوم|يطول|وقت))?(?: (?:في )?(?:ال)?(?:فيديو|مونتاج))(?: (?:طولو|مدتو|يدوم))?$|^(?:ال)?فيديو (?:قداش|شحال)(?: (?:طولو|يدوم|مدتو))?$/.test(k)) return { say: `الفيديو طولو ${secs(st.dur)}، فيه ${st.clips.length === 1 ? "مقطع واحد" : `${st.clips.length} مقاطع`}.` };
    if (/^(?:قداش|كم|شحال)(?: من| فيه| عندي)? (?:مقطع|مقاطع|لقطه|لقطات|كليب)(?: (?:عندي|فيه|ثما|في (?:ال)?فيديو))*$/.test(k)) return { say: `${st.clips.length === 1 ? "مقطع واحد" : `${st.clips.length} مقاطع`}، والطول الكل ${secs(st.dur)}.` };
    if (/^(?:سكت|اسكت) (?:ال)?فيديو(?: (?:برك|و ?خلي (?:كان )?(?:ال)?(?:موسيقي|موزيك|غنايه)))?$|^خلي كان (?:ال)?(?:موسيقي|موزيك|غنايه)(?: و ?(?:نحي|سكت|فسخ) (?:ال)?(?:صوت|صوت (?:متاع )?(?:ال)?فيديو))?$/.test(k)) { const l = st.clips.filter(c => c.type === "video"); return l.length ? { ops: l.map(c => ({ op: "volume", id: c.id, v: 0, why: "بلا صوت" })), say: st.audio.some(a => a.music) ? "سكّتت صوت الفيديو، والموسيقى قعدت." : "سكّتت صوت الفيديو." } : { say: "ما ثمّا حتى فيديو بالصوت هوني." }; }
    if ((m = k.match(/^(?:رد|خلي|اعمل|حط|بدل)(?:لي)? (?:ال)?(?:مقطع|لقطه|فيديو|تصويره) (?:ال)?(اول|اولي|ثاني|ثانيه|ثالث|ثالثه|رابع|رابعه|لخر|لخره|هذا|هذي) (?:ب|بال|ال)?(ابيض و ?(?:ال)?(?:اسود|اكحل)|نوار ايبلان|سينما|سينمائي|دافي|بارد|حي|بلا لون)$/))) { const w = m[1], i = /لخر/.test(w) ? st.clips.length - 1 : /هذ/.test(w) ? Math.max(0, st.clips.findIndex(c => st.cursor >= c.start && st.cursor < c.start + c.len)) : N1[w], c = st.clips[i], look = /^ابيض|نوار|بلا/.test(m[2]) ? "bw" : /سينما/.test(m[2]) ? "cinema" : /دافي/.test(m[2]) ? "warm" : /بارد/.test(m[2]) ? "cool" : "vivid"; return c ? { ops: [{ op: "look", clip: c.id, look, why: "اللون" }], say: `بدّلت لون المقطع ${i + 1}.` } : { say: `ما ثمّا كان ${st.clips.length === 1 ? "مقطع واحد" : `${st.clips.length} مقاطع`}.` }; }
    if (/^(?:ضبب|بلور|غبش|فلو)(?:لي)? (?:(?:ال)?(?:ناس|عباد|شي|حاجات) )?(?:اللي )?(?:ورايا|وراي|ورا (?:ال)?(?:شخص|راجل|مرا)|في (?:ال)?(?:تالي|خلفيه))$/.test(k)) return { ops: [{ op: "bg", clip: "all", kind: "blur", why: "الخلفية" }], say: "" };
    if (/^(?:ال)?فيديو (?:بالعرض|عرضي|افقي|عريض) (?:و ?)?(?:رد|خلي|حول|اعمل|دور)(?:و|ه|ها|هولي|لي)?(?: (?:ال)?فيديو)? (?:بال|لل|ب|ال)?(?:طول|عمودي|واقف)$/.test(k)) return { ops: [{ op: "ratio", r: "9:16", why: "بالطول" }], say: "الفيديو ولّى بالطول، 9:16." };
  }
  // a place that isn't in the phone's own list is looked for by the agent, not asked about
  if ((m = k.match(/^(?:بدل|بدلي|غير|حط|حطلي|خلي|رد)(?:لي)? (?:ال)?(?:خلفيه|باك ?قراوند|background) (\S.*)$/)) && !/(?:^| )و ?\S/.test(m[1]) && ![m[1], m[1].replace(/^(?:بال|في (?:ال)?|الي |ل|ب|متاع (?:ال)?|ال)/, "")].some(behind) && !/^(?:متاعي|متاع|هذي|ورايا|شويه|اخري|جديده)$/.test(m[1])) return { ai: true };
  return null;
}

// ------------------------------------------------------------------ prompts
const PROMPT = "(?:برومت|برومبت|بروميت|برومبط|brompt|prompt)";
export const asksPrompt = k => k.length < 90 && !/(?:^| )(?:نبعث|نلصق|نحط|نكتب|نعطي|عطيتك|بعثتلك|بعثت|هذا|هذاكا|متاعي)(?: |$|ك |لك )/.test(k) && (new RegExp(`(?:^| )(?:اعطي|اعطيني|عطيني|عطي|هات|هاتلي|اكتب|اكتبلي|اقترح|اقترحلي|وريني|جيب|جيبلي|ولد|ولدلي)(?: \\S+){0,3} (?:ال)?${PROMPT}(?: |$)`).test(k) || new RegExp(`(?:^| )(?:نحب|حبيت|اعمل|اعمللي|اصنع|صنع)(?: \\S+){0,2} ${PROMPT}(?: |$)`).test(k) || new RegExp(`^${PROMPT}(?: (?:جديد|معقد|صعيب|باهي|طويل|اخر|محترف|قوي))+$`).test(k));
// tried from beginning to end in the studio: when the server can't write one, this one is given
export const TRIED = `اعمللي فيديو أنيميشن كامل، 30 ثانية، بالطول 9:16. كل شي مرسوم ويتحرّك، من غير تصاور ومن غير فيديوات.
الحكاية: صاروخ صغير يخرج من تونس ويمشي للقمر.

الستيل: ليل فيه نجوم، لون رئيسي واحد برتقالي #ff8a3d، والكتابة بيضا، كبيرة وواضحة.
الموسيقى: سينما، على الفيديو الكل.

المشهد 1 (من 0 لـ 4): عنوان متحرّك كبير: «من تونس *للقمر*». تحتو كتابة صغيرة: «رحلة في نصف دقيقة»
المشهد 2 (من 4 لـ 7): عدّاد يهبط من 3 لـ 0. تحتو: «شدّو بلايصكم»
المشهد 3 (من 7 لـ 12): ارسم صاروخ بالأشكال: بدن أبيض، راس وجناحات برتقالي، شبّاك أزرق مدوّر، ولهب يتحرّك لوطى. يقعد يهتزّ لحظة، ومبعد يطلع بالزربة ويخرج من فوق. وقت اللي يطلع: صوت انفجار، والتصويرة تهتزّ نصف ثانية.
المشهد 4 (من 12 لـ 17): ارسم القمر كبير لفوق بالحفر متاعو، ونقطة برتقالية تدور بيه. لوطى عدّاد يطلع من 0 لـ 384400 كم. تحتو: «المسافة للقمر»
المشهد 5 (من 17 لـ 22): الخلفية تتبدّل زرقا بتلاشي. نقاط تجي وحدة ورا وحدة، العنوان: «شنوّة هزّينا معانا؟» والنقاط: «هريسة»، «كسكسي»، «تاي بالنعناع»
المشهد 6 (من 22 لـ 26): رسم بياني، العنوان: «شنوّة كمل الأوّل؟» هريسة 90، كسكسي 60، تاي 40
المشهد 7 (من 26 لـ 30): نرجعو لليل والنجوم. عنوان كبير لفوق: «وإنت، وين *تحلم* تمشي؟» ولوطى زرّ «تابعني»

شريط الوقت لفوق في الفيديو الكل.
حتى كتابة ما تجي فوق كتابة أخرى، وكل مشهد يفسخ اللي قبلو.
كي تكمّل، راجع مشهد بمشهد وصلّح اللي ناقص.`;
// a sheet with the prompt: read it, change it, do it, copy it
export function sheet(ag, text, go) {
  const box = document.createElement("div"), t = document.createElement("textarea"); box.className = "ag-p"; t.value = text; t.rows = Math.min(12, text.split("\n").length + 1); t.setAttribute("aria-label", "البرومت، تنجّم تبدّل فيه"); box.append(t); ag.put(box);
  ag.buttons([["اخدمو توّا", (b, r) => { const v = t.value.trim(); if (!v) return; r.remove(); t.readOnly = true; go(v); }], ["انسخو", async b => { let ok = false; try { await navigator.clipboard.writeText(t.value); ok = true; } catch { t.select(); try { ok = document.execCommand("copy"); } catch {} } b.textContent = ok ? "تنسخ ✓" : "اضغط عليه طويل وانسخو"; setTimeout(() => { b.textContent = "انسخو"; }, 2500); }, true]]);
}
