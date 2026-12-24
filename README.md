# ✨ تصويرة تحيا

تطبيق Telegram Mini App وتطبيق ويب تثبّتو على التلفون (PWA). تحوّل بيه تصويرة لفيديو يحكي، يقلّد حركة، ولا موديل 3D.

| الوضع | شنوّة يعمل | وين يخدم |
|---|---|---|
| 👐 يحكي بيديه | تصويرة + صوت ← يحكي ويحرّك يديه وبدنو | إنترنت: `multimodalart/ltx2-audio-to-video` |
| 🎬 حرّك تصويرة | تصويرة + حركة تختارها ← فيديو | إنترنت: `zerogpu-aoti/wan2-2-fp8da-aoti-faster`، وكان ما خدمش `Upsampler/wan-2-2-14b-image-to-video` |
| 🕺 يقلّد البدن | تصويرة + فيديو ← البدن واليدين يعاودو الحركة | إنترنت: `alexnasa/Wan2.2-Animate-ZEROGPU` |
| 🗣️ يحكي | تصويرة + صوت ← فيديو بحركة طبيعية | إنترنت: `alexnasa/OmniAvatar`، وكان ما خدمش `multimodalart/MoDA-fast-talking-head` |
| ⚡ يحكي خفيف | تصويرة + صوت ← الفم والعينين والراس يتحرّكو مع الصوت | **على التلفون، بلا إنترنت** |
| 👄 يحكي فيديو | فيديو + صوت ← lip-sync | إنترنت: `fffiloni/LatentSync` |
| 🎭 يقلّد | تصويرة + فيديو حركة ← التصويرة تعاود نفس الحركة | إنترنت: `innoai/LivePortrait`، وكان ما خدمش `KwaiVGI/LivePortrait` |
| 🧊 3D | تصويرة ← موديل 3D (.glb) | إنترنت: `tencent/Hunyuan3D-2` |

## 🏆 أحلى نتيجة: الموديلات يخدمو مع بعضهم
في «يحكي» و«يحكي فيديو» و«يقلّد» تنجم تختار «أحلى نتيجة» (ولا «سريع»):
1. التلفون يحسّن التصويرة (يقرّب على الوجه، يفتّح الضوء، ينبّهك كان الوجه مايل ولا الفم محلول) والصوت (ينحّي الصوت التقيل والسكات، يسوّي العلوّ، ويختار أحسن 5 ثواني فيها كلام لـ OmniAvatar).
2. يعمل مسودّة على التلفون («يحكي خفيف») تشوفها وانت تستنى.
3. الموديلات الكبار يخدمو واحد بعد واحد، والتلفون يقيّم كل نتيجة من 100: الفم يمشي مع الصوت، الوجه يبان ويشبه للتصويرة، الوضوح، الرعشة، والحركة.
4. كان الفم ضعيف، LatentSync يعاود الفم على أحسن فيديو.
5. الأحلى يربح، والنسخ الأخرى تبقى محفوظة باش تقارن.

### 🤖 العون الذكي و🧠 التعلّم
- مع مفتاح Google Gemini (بلاش من aistudio.google.com)، عون ذكي (موديل يشوف التصاور) يتفرّج في كل فيديو حذا التصويرة الأصلية، يقول شنوّة غالط، ويختار التصليح الجاي: يعاود الفم، يعاود بخطوات أكثر، يجرّب موديل آخر، ولا يقبل. بلا مفتاح، التلفون ياخذ القرار بقواعد بسيطة.
- التطبيق يتفكّر على تلفونك أما موديل وأما تصليح خرّج نتايج أحسن، ويبدا بيهم المرّة الجاية (⚙️ ← «ابدا من جديد» باش ينسى).
- الموديلات الكبار يخدمو على GPU بلاش ومحدود (ZeroGPU). كي الكوطة توفى، يوقف ويعطيك النسخة اللي تعملت على التلفون ويقلّك علاش.
- **يتعلّم من أخطاءو:** كل غلطة تتسجّل (كوطة، موديل مشغول، ملفات ما تقبلهاش، تصليح ما نفعش). الموديل اللي كوطتو وفات يرتاح، والتصليح اللي ما نفعش لمشكل معيّن يتبدّل بالتصليح اللي نجح قبل.
- **👨‍🏫 الأستاذ:** موديل ذكي يشوف التصويرة قبل ما يبداو ويكتب للموديلات التعليمات (كيفاش الشخص يحكي ويتحرّك، قدّاش من خطوة، قوّة التعابير). بعد كل فيديو ضعيف، يعاود يكتب التعليمات حسب الغلطة. التعليمات اللي ربحت مكافآت يتفكّرها ويتعلّم منها.
- **🏅 مكافآت:** كل موديل وكل تصليح ياخذ نقاط على قدّ ما حسّن النتيجة. العون يعطي الفرص الأولى للّي عندو أكثر نقاط، ويخلّي شوية فرص للباقين باش يتعلّم (UCB). اللوحة في ⚙️.
- قائمة الأخطاء في ⚙️ تنجم تنسخها وتبعثها باش تتصلّح.
- **📨 Rabyebot يبعثلك الفيديو:** سيرفر صغير بلاش (`server/`) على Hugging Face، فيه مفتاح البوت. كي يكمل الفيديو، التطبيق يبعثو للسيرفر، والسيرفر يثبّت في الإمضاء متاع Telegram ويبعثو ليك انت برك في الشات (حتى 50 MB).
- **🤫 في الخفاء:** بعد المسودّة، «أحلى نتيجة» تكمّل وحدها والتطبيق يقعد حرّ. خانة في «الخدمات اللي تستنى» توريك شنوّة يعمل توّا وشنوّة حقّق. وكان التطبيق تسكّر في نصّ خدمة، ما تعاودش تبدا وحدها: تستنى «🔁 عاود».
- **🎯 حتى تطلع طبيعية:** في «أحلى نتيجة» ما يرجعلكش بأوّل نسخة. يعاود جولة ورا جولة (الأستاذ يكتب تعليمات جديدة من الغلطة، تصليح الفم، خطوات أكثر، موديل آخر) حتى تطلع طبيعية (⭐ 85 وأكثر والعون يقبلها)، حتى 3 سوايع. كي كوطة GPU البلاش توفى، يستنى ويكمّل وحدو. خلّي التطبيق محلول، والشاشة تقعد شاعلة.
- **🎮 GPU التلفون:** موديل Ampixa talkinghead (Apache-2.0) يعمل الفيديو اللي يحكي على الـ GPU متاع تلفونك (WebGPU)، بلا كوطة Hugging Face. تحمّلو مرّة برك من ⚙️ (172 MB)، وكل ملف يتثبّت في البصمة (SHA-256) متاعو قبل ما يتخزّن. مطفي حتى تشعلو انت. كي يخدم، يخدم مرتاح: ثلث الـ GPU برك، تصويرة صغيرة، ويفرّغ الـ RAM كي يكمل. وكان التلفون علق، المرّة الجاية يتطفّى وحدو. يلزمو تلفون فيه WebGPU (Chrome الجديد).
- **👁️📏 فريق في السرفار، بلا مفتاح:** «العين» (موديل الوجه متاع Google) و«المقياس» (أرقام) يتفرّجو في كل فيديو يخدمو السرفار: الفم مع الصوت، الراس يترعش ولا واقف، الوجه يتبدّل ولا يتغبّش. يقولو رايهم في Rabyebot، ويعاودو بتصليح كي ما يطلعش طبيعي. مع مفتاح Gemini في السرفار، Gemini يتفرّج زادة ويعطي الكلمة الأخيرة.
- **دماغ العون:** Gemini هو الأوّل (بلاش). Hugging Face (DeepSeek، Muse، Qwen…) يخدم كان كي يكون عندك رصيد، على خاطر من أكتوبر 2026 الحسابات البلاش ما عادش عندها رصيد للموديلات هاذي.

التقييم تقريبي (يقيس حركة الفم مع علوّ الصوت وشكل الوجه)، موش حكم إنسان. «أحلى نتيجة» تاكل كوطة أكثر وتاخذ وقت أطول من «سريع».

## بلا كونكسيون
- التطبيق يتحل حتى بلا إنترنت، وكل اللي عملتهم محفوظين في التلفون (تتفرّج، تنزّل، تبارتاجي).
- «يحكي خفيف» يخدم كامل على التلفون بموديل وجه صغير (~2 MB) محطوط مع التطبيق.
- الأوضاع الكبار تتسجّل في «الخدمات اللي تستنى» وتتبعث وحدها كي ترجع الكونكسيون وانت حال التطبيق.

## التثبيت على التلفون
حل الرابط في Chrome على Android واضغط «ثبّت» (ولا ⋮ ← Add to Home screen).

## في Telegram
1. في @BotFather ابعث `/newapp`، اختار البوت، وحط رابط الصفحة كـ Web App URL.
2. ولا حطّو زر في البوت: `/mybots` ← Bot Settings ← Menu Button.

Telegram ما يخلّيش الصفحات تحفظ فيديو مصنوع على التلفون («يحكي خفيف»). باش تنزّلو، حل التطبيق في Chrome.

## مفتاح Hugging Face
الموديلات البلاش مشتركة: ساعات تكون راقدة ولا الكوطة تكمل. مفتاح Read من huggingface.co (⚙️ في التطبيق) يزيد الكوطة. يتخزّن في التلفون برك.

---

## English

Phone GPU engine: Ampixa talkinghead (Apache-2.0) runs on the phone's own GPU via WebGPU. Its libraries are copied into `lib/talkinghead` (checked against their npm packages, see `lib/talkinghead/SHA256SUMS`); its 8 model files download once from Hugging Face at a pinned commit and are checked against their SHA-256 before they are stored.

The AI reviewer and teacher use Google Gemini first (free key from aistudio.google.com, entered in ⚙️), then Hugging Face Inference Providers if the account has credit (free accounts have none since Oct 2026).

Telegram Mini App + installable PWA, no server, no build step (plain static files for GitHub Pages).

- `index.html`, `styles.css`, `app.js`: UI, history (IndexedDB), outbox queue, Telegram integration (theme, back button, haptics, `downloadFile`).
- `js/remote.js`: Hugging Face Spaces via `@gradio/client`, with live status (asleep/waking, queue position, progress, ETA), endpoint check and fallback Spaces.
- `js/pipeline.js` + `js/quality.js`: "best result" chain. Input clean-up (face framing, exposure, voice high-pass/trim/level/best-window), on-device draft, several Spaces in turn, on-device scoring of each video (mouth-opening vs voice loudness correlation, face presence, face-shape similarity to the photo, sharpness, landmark jitter, mouth motion), LatentSync lip fix when lips score low, best score wins, other versions kept.
- `js/lite.js`: on-device talking photo. BlazeFace + FaceMesh (Human) find the face; the mouth/jaw are warped by the voice loudness, plus blinks and slight head motion; recorded with `MediaRecorder`.
- `js/media.js`, `js/db.js`: image resize, audio → 16 kHz WAV, thumbnails; IndexedDB storage.
- `sw.js`, `manifest.webmanifest`, `icons/`: offline shell and install.
- `lib/`, `fonts/`: bundled libraries and the Cairo font (see `lib/licenses/`).

When you change a file, bump `VERSION` in `sw.js` so phones pick up the new version.

## بالكود (Google Colab)

نفس الموديلات البلاش بلا تطبيق، والصوت حتى 30 ثانية في «يحكي بيديه»: [حلّ الكود في Colab](https://colab.research.google.com/github/rabye87/taswira-tahya/blob/main/colab/taswira.ipynb)

## 🧠 اليدين تتعلّم وحدها

الكود (`motion/`) يرسم حركة اليدين على الصوت بلا GPU، وGemini يتفرّج ويسمع ويصلّح، وما يتحفظ كان اللي طلع خير: [حلّ الدرس في Colab](https://colab.research.google.com/github/rabye87/taswira-tahya/blob/main/colab/yetaallem.ipynb)

- `motion/engine.py`: the puppet and the drawing. Movements are data (`KNOBS`, `GESTURES`), never code.
- `motion/learn.py`: lessons (kept against new, judged with the sound), learning gestures from a real video, the memory (`motion.json`, in the user's Drive).

## 🎬 المونتاج (4.1)

- `studio.html`, `studio.css`, `js/studio.js`: a phone video editor. The project is data, `draw()` paints any moment for the preview and the export alike, the mp4 is made on the phone (WebCodecs, `lib/mediabunny.js`, MPL-2.0).
- `server/studio.py` (`/studio/plan`): Gemini sees small pictures and hears the sound of the timeline, and answers with edits from a fixed list; the page does them one by one in view. Without it, the phone's own measures (silences) are used.
- `/hands`: «يحكي بيديه» moves the photo itself. The GPU models that made the person up again are no longer used for it.
