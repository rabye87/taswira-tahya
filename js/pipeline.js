// «أحلى نتيجة»: the models work together.
//  1. the phone cleans the photo and the voice
//  2. a quick draft is made on the phone (offline engine)
//  3. the big models run one after the other; the phone scores each result
//  4. if the lips are weak, LatentSync re-does the mouth on the best video
//  5. the best score wins; the other versions are kept so you can compare
import { PROVIDERS, runOne, errText, isNetwork, Cancelled } from "./remote.js";
import { preparePhoto, prepareVoice, scoreVideo } from "./quality.js";

const GOOD = 82;            // stop trying more models when a result scores this high
const DRAFT_FACTOR = 0.8;   // the offline draft only wins when the big models do worse

const asFile = (blob, name) => new File([blob], name, { type: blob.type || "video/mp4" });

async function fetchBlob(url) {
  const r = await fetch(url); if (!r.ok) throw new Error("ما نجمتش نجيب النتيجة (" + r.status + ")");
  return r.blob();
}

export async function runBest(job, ctx) {
  const { token, signal, step, onStage, lite, draftOpts } = ctx;
  const cands = [];
  let lastErr = null;
  const check = () => { if (signal?.aborted) throw new Cancelled(); };

  // ---- 1. clean the inputs ----
  step("prep", "نحسّنو التصويرة والصوت", "now");
  let photo = null, voiceFull = null, voiceShort = null;
  const notes = [];
  if (job.files.img) {
    photo = await preparePhoto(job.files.img, { onStage: m => onStage?.(m) });
    notes.push(...photo.fixes, ...photo.warnings.map(w => "⚠️ " + w));
  }
  if (job.files.audio) {
    voiceFull = await prepareVoice(job.files.audio);
    voiceShort = voiceFull.duration > 5.5 ? await prepareVoice(job.files.audio, { windowSec: 5 }) : voiceFull;
    notes.push(...new Set([...voiceFull.fixes, ...(voiceShort !== voiceFull ? voiceShort.fixes : [])]));
  }
  step("prep", null, "done", notes.join(" · ") || "التصويرة والصوت باهين");
  check();

  const score = async (c, opts) => {
    step(c.id, null, "now", "نقيّم النتيجة...");
    const s = await scoreVideo(c.blob, { ref: photo?.ref, onStage: m => onStage?.(m), signal, ...opts });
    Object.assign(c, s);
    if (c.draft) c.score = Math.round(c.score * DRAFT_FACTOR);
    step(c.id, null, "done", s.notes.length ? s.notes.join("، ") : (c.score >= 75 ? "نتيجة باهية" : "نتيجة متوسطة"), c.score);
    cands.push(c);
    return c;
  };
  const tryRemote = async (p, files, id, extra = {}) => {
    step(id, p.label, "now", "نتصل بالموديل...");
    try {
      const out = await runOne(p, files, { token, signal, onStage: s => onStage?.(s, id) });
      step(id, null, "now", "نجيبو النتيجة...");
      const blob = await fetchBlob(out.url);
      return { id, label: p.label, provider: p.label, blob, url: out.url, mime: blob.type || "video/mp4", ...extra };
    } catch (e) {
      if (e?.cancelled || signal?.aborted) throw new Cancelled();
      lastErr = e; const m = errText(e);
      step(id, null, "fail", isNetwork(m) ? "ما وصلناش للموديل" : "ما خدمش: " + m.slice(0, 90));
      if (isNetwork(m) && !navigator.onLine) throw Object.assign(e, { partial: cands });
      return null;
    }
  };

  if (job.mode === "talk") {
    // ---- 2. draft on the phone ----
    if (lite && draftOpts) {
      step("draft", "مسودّة على التلفون (يحكي خفيف)", "now", "نحرّكو الفم مع الصوت...");
      try {
        const d = await lite.render(photo.file, voiceFull.file, { ...draftOpts, signal, onStage: m => step("draft", null, "now", m) });
        await score({ id: "draft", label: "مسودّة على التلفون", provider: "على التلفون", blob: d.blob, mime: d.mime, draft: true, voice: voiceFull },
          { audio: voiceFull.file, expectSec: voiceFull.duration });
      } catch (e) { if (e?.cancelled) throw new Cancelled(); step("draft", null, "fail", "المسودّة ما خدمتش"); }
    }
    // ---- 3. big models, scored one by one ----
    const [omni, moda] = PROVIDERS.talk;
    for (const [p, voice] of [[omni, voiceShort], [moda, voiceFull]]) {
      check();
      const c = await tryRemote(p, { img: photo.file, audio: voice.file }, p.space, { voice });
      if (c) await score(c, { audio: voice.file, expectSec: voiceFull.duration });
      if (cands.some(x => !x.draft && x.score >= GOOD)) break;
    }
    // ---- 4. fix the lips with LatentSync if needed ----
    const base = [...cands].filter(c => !c.draft).sort((a, b) => b.score - a.score)[0] || cands.find(c => c.draft);
    if (base && navigator.onLine && ((base.parts?.sync ?? 1) < 0.55 || (base.parts?.motion ?? 1) < 0.3)) {
      check();
      const fixer = PROVIDERS.sync[0];
      const c = await tryRemote({ ...fixer, label: "تصليح الفم (LatentSync)" },
        { video: asFile(base.blob, "base.mp4"), audio: base.voice.file }, "fix", { voice: base.voice, fixed: base.label });
      if (c) { c.label = `${base.label} + تصليح الفم`; await score(c, { audio: base.voice.file, expectSec: voiceFull.duration }); }
    } else if (base) step("fix", "تصليح الفم (LatentSync)", "skip", "ما يلزموش: الفم ماشي مع الصوت");
  }

  else if (job.mode === "sync") {
    const p = PROVIDERS.sync[0];
    const c = await tryRemote(p, { video: job.files.video, audio: voiceFull.file }, p.space, { voice: voiceFull });
    if (c) await score(c, { audio: voiceFull.file, expectSec: voiceFull.duration });
  }

  else if (job.mode === "mimic") {
    for (const p of PROVIDERS.mimic) {
      check();
      const c = await tryRemote(p, { img: photo.file, video: job.files.video }, p.space);
      if (c) await score(c, { useSync: false });
      if (cands.some(x => x.score >= 75)) break;
    }
  }

  if (!cands.length) throw lastErr || new Error("ما خدم حتى موديل");
  cands.sort((a, b) => b.score - a.score);
  step("pick", "نختارو الأحلى", "done", `${cands[0].label} · ⭐ ${cands[0].score}/100`);
  return { winner: cands[0], candidates: cands };
}
