# ✨ تصويرة تحيا

تطبيق Telegram Mini App وتطبيق ويب تثبّتو على التلفون (PWA). تحوّل بيه تصويرة لفيديو يحكي، يقلّد حركة، ولا موديل 3D.

| الوضع | شنوّة يعمل | وين يخدم |
|---|---|---|
| 🗣️ يحكي | تصويرة + صوت ← فيديو بحركة طبيعية | إنترنت: `alexnasa/OmniAvatar`، وكان ما خدمش `multimodalart/MoDA-fast-talking-head` |
| ⚡ يحكي خفيف | تصويرة + صوت ← الفم والعينين والراس يتحرّكو مع الصوت | **على التلفون، بلا إنترنت** |
| 👄 يحكي فيديو | فيديو + صوت ← lip-sync | إنترنت: `fffiloni/LatentSync` |
| 🎭 يقلّد | تصويرة + فيديو حركة ← التصويرة تعاود نفس الحركة | إنترنت: `innoai/LivePortrait`، وكان ما خدمش `KwaiVGI/LivePortrait` |
| 🧊 3D | تصويرة ← موديل 3D (.glb) | إنترنت: `tencent/Hunyuan3D-2` |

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
Telegram Mini App + installable PWA, no server, no build step (plain static files for GitHub Pages).

- `index.html`, `styles.css`, `app.js`: UI, history (IndexedDB), outbox queue, Telegram integration (theme, back button, haptics, `downloadFile`).
- `js/remote.js`: Hugging Face Spaces via `@gradio/client`, with live status (asleep/waking, queue position, progress, ETA), endpoint check and fallback Spaces.
- `js/lite.js`: on-device talking photo. BlazeFace + FaceMesh (Human) find the face; the mouth/jaw are warped by the voice loudness, plus blinks and slight head motion; recorded with `MediaRecorder`.
- `js/media.js`, `js/db.js`: image resize, audio → 16 kHz WAV, thumbnails; IndexedDB storage.
- `sw.js`, `manifest.webmanifest`, `icons/`: offline shell and install.
- `lib/`, `fonts/`: bundled libraries and the Cairo font (see `lib/licenses/`).

When you change a file, bump `VERSION` in `sw.js` so phones pick up the new version.
