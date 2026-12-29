// 🎭 9.7 the pictures of a film: one invented person who stays the same from scene to scene, and every picture says what its scene says. Where they come from, best first: the person's own
// files; the free generators of Hugging Face (the phone asks them itself); the painter of the server (server/draw.py), which is slower and never says "no more today"; a real free photograph
// that was looked at and does show it. A picture that shows something else is never taken: the scene is written with motion graphics until a right one is there.
const bare = s => String(s || "").replace(/\s+/g, " ").trim();
export const LOOK = ["35mm film photograph of ", ", cinematic light, natural skin texture, shallow depth of field"], shot = e => LOOK[0] + e.replace(/,,|, ,/g, ",").replace(/, (?=and |with |seen )/g, " ").replace(/\s+/g, " ") + LOOK[1];
// the person of the film, at an age
export function who(hero, age) {
  if (!hero || age == null) return ""; const f = hero.sex === "f", hair = f ? "long dark wavy hair" : "short dark curly hair", eyes = "brown eyes";
  if (age <= 1) return "a newborn baby wrapped in a soft white blanket"; if (age <= 5) return `a cute 2 year old toddler ${f ? "girl" : "boy"} with dark curly hair and ${eyes}, wearing a blue sweater,`; if (age <= 11) return `a happy ${age} year old ${f ? "girl" : "boy"} with ${hair} and ${eyes}, wearing a blue t-shirt,`;
  if (age <= 18) return `a ${age} year old teenage ${f ? "girl" : "boy"} with ${hair} and ${eyes}, wearing a blue sweater,`; if (age <= 35) return `a ${age} year old young ${f ? "woman" : "man"} with ${hair} and ${eyes}, wearing a navy blue coat,`; if (age <= 52) return `a ${age} year old ${f ? "woman" : "man"} with ${hair}, ${eyes}${f ? "" : ", short beard"}, wearing a navy blue suit jacket,`;
  if (age <= 68) return `a ${age} year old ${f ? "woman" : "man"} with grey ${f ? "wavy" : "curly"} hair, ${eyes}${f ? "" : ", grey beard"}, wrinkles, wearing a navy blue sweater,`; return `an old ${age} year old ${f ? "woman" : "man"} with white ${f ? "" : "curly "}hair, ${eyes}${f ? "" : ", white beard"}, deep wrinkles, wearing a navy blue cardigan,`;
}
// a line of a scenario says a moment; a painter needs to see it. [what is said, what is seen ({h}: the person), what a photo library knows it as, 1: a real photograph shows it better (hands, old objects), what the painter of the server paints when there is none: it draws fingers badly]
const SEEN = [
  [/tiny (?:fingers|hands?|feet)|baby'?s? (?:hand|finger)|أصابع|صوابع/i, "macro close-up of a newborn baby hand holding the finger of an adult, soft white blanket", "newborn baby hand", 1, "a newborn baby dressed in soft white knitted clothes and a little white hat, sleeping in a woven basket on a cream wool blanket, seen from above, soft morning window light"],
  [/first breath|new.?born|\bbirth\b|\bborn\b|nouveau.?n|مولود|رضيع|ولادة/i, "close-up of a newborn baby sleeping peacefully, wrapped in a soft white blanket, soft morning light", "newborn baby sleeping", 0],
  [/first steps|premiers pas|خطوات/i, "a {t} walking the first steps toward the camera in a sunny living room, warm light", "toddler walking", 0],
  [/play\w*.*(?:street|outside|ball)|jou\w+ .*rue|(?:يلعب|لعب).*(?:شارع|حومة|كورة)/i, "{h} playing with a ball in a sunny narrow old street, low angle", "child playing street", 0],
  [/laugh\w*|rire|يضحك|ضحك/i, "{h} laughing out loud with two friends, sunny day, green trees behind", "children laughing", 0],
  [/garden|jardin|meadow|field|حديقة|جنينة|جنان/i, "{h} running toward the camera through a green garden full of flowers, sunlight, joy", "child running garden", 0],
  [/school|classroom|corridor|[eé]cole|lyc[eé]e|مدرسة|معهد|قسم/i, "{h} in a navy blue hoodie with a backpack, in a bright school corridor with lockers, looking at the camera", "school corridor student", 0],
  [/friendship|friends|amis|amiti[eé]|أصدقاء|اصحاب|صداقة/i, "{h} sitting on a low wall with two friends at sunset, smiling and talking", "friends sunset", 0],
  [/horizon|(?:look|star)\w* (?:at|into) the (?:sky|sea|distance)|أفق/i, "{h} seen from behind, standing on a hill and looking at the wide horizon, golden sunset, wind", "silhouette horizon sunset", 0],
  [/(?:modern |big )?city|street|ville|مدينة|شارع/i, "{h} walking confidently toward the camera in a modern city street with glass buildings, low angle", "man walking city", 0],
  [/study\w*|exam|[eé]tud|يقرا|دراسة/i, "{h} working late on a laptop at a wooden desk near a window at night, warm lamp light", "studying laptop night", 0],
  [/career|office|\bwork\w*|carri[eè]re|bureau|خدمة|عمل|مكتب/i, "{h} standing in a modern office with large windows and a view of the city, morning light", "man office window", 0],
  [/marr\w+|wedding|relationship|mariage|عرس|زواج/i, "{h} and the {o} he loves on their wedding day, she wears a modest white wedding dress, both smiling, outdoors, golden light", "wedding couple", 0],
  [/in love|\blove\b|amour|romance|حب(?![\u0621-\u064a])/i, "{h} and a young {o} walking side by side and smiling at each other in a park, golden hour", "couple walking sunset", 0],
  [/disappoint|difficult|fail|lonel|sad\b|lost|[eé]chec|حزن|فشل|صعب|خيبة/i, "{h} sitting alone on stone steps at night, thoughtful, wet street and city lights behind", "man alone night", 0],
  [/child'?s hand|hold\w* .*(?:son|daughter|child)|fatherhood|motherhood|يد (?:ولد|طفل)/i, "{h} seen from behind walking on a path in nature, holding the hand of a small child, golden sunset", "father child walking", 0],
  [/sunset|coucher|غروب/i, "{h} standing on a balcony and watching the sunset after a long day, warm light on the face", "watching sunset", 0],
  [/old photograph|photograph|photo album|vieilles photos|صور قديمة|تصاور قديمة/i, "an old photo album open on a wooden table near a window, warm dusty light", "old photo album", 1],
  [/window|fen[eê]tre|شباك|نافذة/i, "{h} sitting in an armchair beside a window, soft sunset light on the face, thoughtful calm look", "old man window", 0],
  [/wrinkle|mirror|هرم|تجاعيد/i, "close-up portrait of {h}, looking at the camera, window light", "portrait old man", 0],
  [/family|famille|عايلة|عائلة/i, "{h} with family around a dinner table at home, warm light, smiling", "family dinner", 0],
  [/dream\w*|r[eê]ve|حلم|أحلام/i, "{h} lying on the grass at night and looking at a sky full of stars", "looking at stars night", 0],
];
const SOMEBODY = /^(?:the |a |an |le |la |un |une )?(?:(?:same|young|old|elderly|little|small|happy|main|adult|teenage|middle-aged|petite?|jeune|vieil(?:le)?) )*(?:baby|newborn|child|boy|girl|kid|teenager|teen|man|woman|person|character|hero|heroine|protagonist|lady|gentleman|human|homme|femme|enfant|gar[cç]on|fille|personnage)\b/i, DOES = /^(?:[A-Z]?[a-z]+ing)\b/;
// a line of the scenario -> { en: what is painted, q: what is looked for, real }
export function words(p, s, x) {
  const t = bare(x.t).replace(/[.!…]+$/, ""), h = who(p.hero, s.age), other = p.hero?.sex === "f" ? "man" : "woman", tod = who(p.hero, 2).replace(/^a /, "");
  const seat = (e, q, real, far) => ({ en: shot(e.replace("{h}", h || "a person").replace("{t}", tod).replace("{o}", other)), q, real: !!real, sure: 1, ...(far && { far: shot(far) }) }), mine = !!p.hero || p.life, n = t.split(" ").length, short = n <= (/[\u0600-\u06ff]/.test(t) ? 4 : 8); if (x.kind === "ages") return seat("close-up portrait of {h}, looking at the camera, plain dark background, soft window light", "portrait face", 0);
  if (mine) for (const [r, e, q, real, far] of SEEN) if (r.test(t) && (short || real)) return seat(e, s.age > 60 && /man/.test(q) ? q.replace("man", "old man").replace("old old", "old") : q, real, far);
  if (/[^\x00-\u024f\u2000-\u206f]/.test(t)) return { en: "", q: "", real: false, say: t };                     // Arabic: the server's reader turns it into a picture
  const lc = t.charAt(0).toLowerCase() + t.slice(1).replace(/^(?:extreme |medium |wide )?(?:close-?up|shot|view) of /i, m => m); let e = lc; if (h && SOMEBODY.test(t)) e = t.replace(SOMEBODY, h); else if (h && DOES.test(t)) e = `${h} ${lc}`; else if (h && s.age != null && !/\b(?:hand|city|room|house|sky|sea)\b/i.test(t)) e = `${lc}, ${h}`;
  return { en: shot(e), q: search(t), real: false };
}
const EMPTY = /^(?:the|a|an|of|in|on|at|to|and|or|with|from|into|its?|his|her|their|by|for|is|are|as|that|this|through|over|under|very|slowly|softly|quickly|beautiful|cinematic|slow|close-?up|extreme|shot|view|camera|appears?|takes?|becomes?|while|one|two|three|new|le|la|les|un|une|des|du|de|et|dans|sur|avec)$/i;
export const search = t => bare(t.replace(/[^\p{L}\p{N}' -]/gu, " ")).split(" ").filter(w => w && !EMPTY.test(w)).slice(0, 4).join(" ").toLowerCase();
// one word that says a moment, to be written big over it, in the language of the scenario
const WORD = [[/first steps/i, "GROW", "كبر", "GRANDIR"], [/play|laugh|joy/i, "JOY", "فرحة", "JOIE"], [/friend/i, "FRIENDS", "أصحاب", "AMIS"], [/horizon|dream/i, "DREAM", "أحلم", "RÊVER"], [/in love|\blove\b|حب/i, "LOVE", "حبّ", "AMOUR"], [/disappoint|difficult|fail|فشل|صعب/i, "FALL. RISE.", "طيح وقوم", "TOMBER. SE RELEVER."], [/stud|work|دراسة|خدمة/i, "WORK", "اخدم", "TRAVAIL"], [/career/i, "BUILD", "ابني", "BÂTIR"], [/marr|relationship|زواج|عرس/i, "TOGETHER", "مع بعضنا", "ENSEMBLE"], [/child's hand|family|عايلة/i, "FAMILY", "العايلة", "FAMILLE"], [/sunset|غروب/i, "BREATHE", "تنفّس", "RESPIRER"], [/city|confident/i, "FORWARD", "للقدّام", "AVANCER"], [/run|garden/i, "FREE", "حرّ", "LIBRE"], [/school/i, "LEARN", "تعلّم", "APPRENDRE"], [/photograph|memor/i, "REMEMBER", "تفكّر", "SOUVENIR"]];
export const keyword = (p, x) => { const w = WORD.find(([r]) => r.test(x.t)); return w ? w[p.lang === "ar" ? 2 : p.lang === "fr" ? 3 : 1] : ""; };
// the wishes that are written by hand over a scene of dreams
export const wishes = p => p.lang === "ar" ? ["نحب نشوف العالم", "نحب ونتحبّ", "نولّي حاجة كبيرة", "ما نوقفش"] : p.lang === "fr" ? ["voir le monde", "tomber amoureux", "devenir quelqu'un", "ne jamais lâcher"] : ["see the world", "fall in love", "become someone", "never give up"];
