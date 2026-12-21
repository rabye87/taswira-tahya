// «أحلى نتيجة»: the models work together, with an AI agent that reviews and decides.
//  1. the phone cleans the photo and the voice
//  2. a quick draft is made on the phone (offline engine)
//  3. a big model makes a video; the phone measures it and the AI agent watches it
//  4. the agent picks the next fix: redo the lips (LatentSync), more steps, another model, or accept
//  5. this repeats within a small budget; the best score wins, the other versions are kept
import { PROVIDERS, runOne, errText, isNetwork, isQuota, isBusy, Cancelled } from "./remote.js";
import { preparePhoto, prepareVoice, scoreVideo } from "./quality.js";
import { aiReview, aiTeach, ruleReview, hasBrain } from "./agent.js";
import * as learn from "./learn.js";

const GOOD = 82;            // stop trying more models when a result scores this high
const BUDGET = 4;           // most calls to the big models for one job (they share a small free GPU quota)
const DRAFT_FACTOR = 0.8;   // the offline draft only wins when the big models do worse
// «أحلى نتيجة» doesn't stop at the first good try: it keeps fixing until the video looks natural
const NATURAL = 85;         // natural = this score and the reviewer says "accept"
const GREAT = 93;           // or a score this high
const MAX_MIN = 180;        // gives up after this many minutes with the best version so far (the phone's GPU is slow on purpose)
const PLATEAU = 2;          // stops early when this many rounds in a row didn't beat the best by 3 points
const WAIT_QUOTA = 20;      // minutes to wait when the free GPU quota is used up
const WAIT_DOWN = 5;        // minutes to wait when the models don't answer

const asFile = (blob, name) => new File([blob], name, { type: blob.type || "video/mp4" });

async function fetchBlob(url) {
  const r = await fetch(url); if (!r.ok) throw new Error("ما نجمتش نجيب النتيجة (" + r.status + ")");
  return r.blob();
}

export async function runBest(job, ctx) {
  const { token, signal, step: rawStep, onStage, lite, draftOpts, onError = () => {} } = ctx;
  // every step says how long it took, so a slow one is easy to spot
  const t0 = {};
  const step = (id, label, st, msg) => {
    if (st === "now" && !t0[id]) t0[id] = Date.now();
    if ((st === "done" || st === "fail") && t0[id]) { const s = Math.round((Date.now() - t0[id]) / 1000); msg = `${msg || ""} · ⏱️ ${s} ث`; delete t0[id]; }
    return rawStep(id, label, st, msg);
  };
  const cands = [], warn = []; let brainDown = false;
  let lastErr = null, quotaHit = false, useAI = hasBrain(token);
  if (!useAI) warn.push("🤖 العون الذكي يلزمو مفتاح Gemini (بلاش) في ⚙️. بلاش بيه، القرارات تتاخذ بالقواعد متاع التلفون.");
  const check = () => { if (signal?.aborted) throw new Cancelled(); };
  const PATIENT = job.quality === "best" && job.mode === "talk";
  const deadline = Date.now() + MAX_MIN * 60e3;
  const sleep = ms => new Promise((r, j) => { const t = setTimeout(r, ms); signal?.addEventListener("abort", () => { clearTimeout(t); j(new Cancelled()); }, { once: true }); });
  const waitForGpu = async (round, mins) => {
    // wait until the earliest model is rested, but never more than `mins`, and not past the deadline
    const spaces = [...PROVIDERS.talk, ...PROVIDERS.sync].map(p => p.space);
    const scale = +localStorage.getItem("dev_wait_scale") || 1; // only for testing the long wait quickly
    const until = Math.min(Date.now() + mins * 60e3 * scale, deadline, ...spaces.map(s => learn.restUntil(s)).filter(t => t > Date.now()));
    const id = `wait${round}`;
    step(id, "⏳ نستناو الـ GPU البلاش يرجع", "now");
    while (Date.now() < until) {
      const left = Math.ceil((until - Date.now()) / 60e3);
      step(id, null, "now", `باقي تقريبا ${left} دقيقة ومبعد نكمّلو وحدنا · خلّي التطبيق محلول والشاشة شاعلة`);
      await sleep(Math.min(15e3, until - Date.now()));
    }
    spaces.forEach(s => learn.wake(s));
    step(id, null, "done", "رجعنا نخدمو");
  };

  // ---- 1. clean the inputs ----
  step("prep", "نحسّنو التصويرة والصوت", "now");
  let photo = null, voiceFull = null, voiceShort = null;
  const notes = [];
  // if the phone can't improve an input, the original is used as it is
  if (job.files.img) {
    try {
      photo = await preparePhoto(job.files.img, { onStage: m => onStage?.(m) });
      notes.push(...photo.fixes, ...photo.warnings.map(w => "⚠️ " + w));
    } catch (e) {
      onError("photo", errText(e));
      photo = { file: job.files.img, ref: null, noFace: !!e?.noFace };
      notes.push(e?.noFace ? "⚠️ ما لقيتش الوجه في التصويرة، نبعثوها كيما هي" : "بعثنا التصويرة كيما هي");
    }
  }
  if (job.files.audio) {
    try {
      voiceFull = await prepareVoice(job.files.audio);
      voiceShort = voiceFull.duration > 5.5 ? await prepareVoice(job.files.audio, { windowSec: 5 }) : voiceFull;
      notes.push(...new Set([...voiceFull.fixes, ...(voiceShort !== voiceFull ? voiceShort.fixes : [])]));
    } catch (e) {
      onError("voice", errText(e));
      voiceFull = voiceShort = { file: job.files.audio, duration: 0, fixes: [] };
    }
  }
  step("prep", null, "done", notes.join(" · ") || "التصويرة والصوت باهين");
  check();

  const score = async (c, opts) => {
    step(c.id, null, "now", "نقيّم النتيجة...");
    let s;
    try { s = await scoreVideo(c.blob, { ref: photo?.ref, onStage: m => onStage?.(m), signal, ...opts }); }
    catch (e) {
      if (e?.cancelled) throw new Cancelled();
      onError("score", errText(e)); // can't score it on this phone: keep it with a neutral score
      s = { score: c.draft ? 50 : 70, parts: {}, notes: ["ما نجمتش نقيّمها على التلفون"], duration: 0 };
    }
    Object.assign(c, s);
    // the AI agent watches the video and decides what to do next
    let r = null;
    if (useAI && !c.draft) {
      step(c.id, null, "now", "🤖 العون الذكي يتفرّج في الفيديو...");
      try { r = await aiReview({ token, photo: photo?.file || job.files.img, video: c.blob, mode: job.mode, label: c.label, metrics: s.parts, lessons: learn.lessons(), signal }); }
      catch (e) {
        if (e?.name === "AbortError" || signal?.aborted) throw new Cancelled();
        onError("agent", errText(e) + (e?.detail ? " | " + e.detail : "")); brainDown = true;
        if (e?.fatal) { useAI = false; warn.push("🤖 " + e.message + "، كمّلنا بالقواعد متاع التلفون."); }
      }
    }
    if (r) c.score = Math.round(0.45 * c.score + 0.55 * r.score10 * 10);
    else r = ruleReview(c);
    if (c.draft) c.score = Math.round(c.score * DRAFT_FACTOR);
    c.review = { ai: !!r.model, action: r.action, note: r.note, problems: r.problems || [] };
    c.buckets = learn.problemBuckets([r.note, ...(r.problems || [])], s.parts);
    // learn from earlier mistakes: if this fix didn't help for this problem before, use the one that did
    if (!c.draft && c.review.action !== "accept") {
      const allowed = job.mode === "talk" ? ["fix_lips", "more_steps", "other_model"] : ["other_model"];
      const best = learn.bestFixFor(c.buckets, allowed);
      if (learn.fixFailedBefore(c.buckets, c.review.action) || (!r.model && best && best.action !== c.review.action)) {
        const AR = { fix_lips: "تصليح الفم", more_steps: "خطوات أكثر", other_model: "موديل آخر" };
        const alt = best?.action || allowed.find(x => x !== c.review.action && !learn.fixFailedBefore(c.buckets, x));
        if (alt) { r.note = `${r.note || ""} · 🧠 تعلّمنا من المرّات اللي فاتو: «${AR[c.review.action] || c.review.action}» ما نفعش، نجرّبو «${AR[alt]}»`; c.review.action = alt; c.review.learned = true; }
      }
    }
    if (c.space) { learn.recordModel(c.space, { score: c.score }); learn.reward(c.space, learn.modelReward(c.score), c.score >= 75); }
    if (c.teach?.prompt && c.space) { learn.recordPrompt(c.teach.prompt, learn.modelReward(c.score), { steps: c.teach.steps, cfg: c.teach.cfg }); learn.reward("teacher", learn.modelReward(c.score), c.score >= 75); }
    if (c.base) {
      const gain = c.score - c.base.score;
      learn.recordFix(c.fixKind, gain); learn.recordProblemFix(c.base.buckets, c.fixKind, gain);
      learn.reward(c.fixKind, learn.fixReward(gain, c.score), gain > 0 && c.score >= 75);
    }
    if (!c.draft) c.notes = r.model ? [r.note, ...(r.problems || [])].filter(Boolean) : [...(c.notes || []), r.note].filter(Boolean);
    const said = c.draft ? (s.notes.join("، ") || "مسودّة") : `🤖 ${r.model ? "" : "(بلا عون ذكي) "}${r.note || ""}${r.problems?.length ? " · " + r.problems.join("، ") : ""}`;
    step(c.id, null, "done", said, c.score);
    cands.push(c);
    return c;
  };
  const tryRemote = async (p, files, id, extra = {}) => {
    if (quotaHit) { step(id, p.label, "skip", "ما جرّبناهش: كوطة GPU البلاش وفات"); return null; }
    if (learn.resting(p.space, !!token)) { step(id, p.label, "skip", "🧠 يرتاح: الكوطة متاعو وفات قبل شوية"); return null; }
    step(id, p.label, "now", "نتصل بالموديل...");
    try {
      const out = await runOne(p, files, { token, signal, onStage: s => onStage?.(s, id) });
      step(id, null, "now", "نجيبو النتيجة...");
      const blob = await fetchBlob(out.url);
      return { id, label: p.label, provider: p.label, blob, url: out.url, mime: blob.type || "video/mp4", ...extra };
    } catch (e) {
      if (e?.cancelled || signal?.aborted) throw new Cancelled();
      lastErr = e; const m = errText(e);
      onError(p.space, m);
      learn.recordModel(p.space, { failed: true, quota: isQuota(m), msg: m, token: !!token });
      if (!isNetwork(m)) learn.reward(p.space, isQuota(m) ? -0.1 : -0.5);
      // the free GPU quota is shared by all these Spaces: once it's used up, the others will refuse too
      if (isQuota(m)) quotaHit = true;
      step(id, null, "fail", isQuota(m) ? "كوطة GPU البلاش وفات" : isBusy(m) ? "الموديل مشغول توّا" : isNetwork(m) ? "ما وصلناش للموديل" : "ما خدمش: " + m.slice(0, 90));
      if (isNetwork(m) && !navigator.onLine) throw Object.assign(e, { partial: cands });
      return null;
    }
  };

  if (job.mode === "talk") {
    // 🎮 the phone's own GPU: only when the person turned it on; it works slowly on purpose (about a quarter of the
    // GPU) and takes part like the other models, and it carries on alone when the free GPU quota is used up
    const PHONE = "phone/talkinghead";
    let phone = null;
    try { const ph = await import("./phonegpu.js"); if (ph.ready() && ph.auto() && !(await ph.check()).length) phone = ph; } catch {}
    const phoneM0 = phone ? { p: { space: PHONE, label: "🎮 على GPU التلفون" }, voice: voiceFull, local: true } : null;
    const models = learn.orderModels([{ p: PROVIDERS.talk[0], voice: voiceShort }, { p: PROVIDERS.talk[1], voice: voiceFull }, ...(phoneM0 ? [phoneM0] : [])]);
    const phoneM = phoneM0;
    // 🖥️ the person's own server: slow but with no daily limit. Used only when the free GPU is used up
    const SERVER = "server/talkinghead";
    let srv = null;
    try { const S = await import("./server.js"); if (S.configured() && await S.check()) srv = S; } catch {}
    const serverM = srv ? { p: { space: SERVER, label: "🖥️ على سرفارك (بلا حدّ)" }, voice: voiceShort || voiceFull, local: true, server: true } : null;
    const tryServer = async (a, sid, extra) => {
      const label = a.m.p.label;
      step(sid, label, "now", "نبعثو لسرفارك: الـ GPU البلاش وفى، وسرفارك يخدم بلا حدّ (ياخذ دقايق)");
      try {
        const out = await srv.render(photo.file, a.m.voice.file, { signal, seed: round, head: round > 2 ? 0.8 : 1,
          onStage: m => step(sid, null, "now", m), onProgress: pr => onStage?.({ kind: "work", label, progress: pr }, sid) });
        return { id: sid, label, provider: label, blob: out.blob, mime: out.mime, space: SERVER, ...extra };
      } catch (e) {
        if (e?.cancelled || signal?.aborted) throw new Cancelled();
        const m = errText(e); lastErr = e; onError(SERVER, m);
        learn.recordModel(SERVER, { failed: true, msg: m });
        step(sid, null, "fail", "سرفارك ما خدمش: " + m.slice(0, 120));
        if (e?.off) srv = null;
        return null;
      }
    };
    // what can still work when the free GPU is used up: the phone's GPU (if turned on), then the person's server
    const freeNext = tried => phoneM && phone && !tried.has(PHONE) ? { kind: "model", m: phoneM }
      : serverM && srv && !tried.has(SERVER) ? { kind: "model", m: serverM } : null;
    const tryPhone = async (a, sid, extra) => {
      const label = a.m.p.label;
      step(sid, label, "now", "نحضّرو GPU التلفون...");
      try {
        const out = await phone.render(photo.file, a.m.voice.file, { signal, seed: round, headMotion: round > 2 ? 0.8 : 1,
          onStage: m => step(sid, null, "now", m), onProgress: pr => onStage?.({ kind: "work", label, progress: pr }, sid) });
        return { id: sid, label, provider: label, blob: out.blob, mime: out.mime, space: PHONE, ...extra };
      } catch (e) {
        if (e?.cancelled || signal?.aborted) throw new Cancelled();
        const m = errText(e); lastErr = e; onError(PHONE, m);
        learn.recordModel(PHONE, { failed: true, msg: m });
        step(sid, null, "fail", "GPU التلفون ما خدمش: " + m.slice(0, 120));
        if (e?.unsupported || e?.badFile) { phone = null; const i = models.indexOf(phoneM); if (i >= 0) models.splice(i, 1); }
        return null;
      }
    };
    if (models[0].p !== PROVIDERS.talk[0]) step("learn", "🧠 تعلّمنا من المرّات اللي فاتو", "done", `نبداو بـ ${models[0].p.label} خاطر خرّج نتايج أحسن معاك`);
    // ---- 👨‍🏫 the teacher writes the models' instructions (and rewrites them after a weak video) ----
    const OMNI = PROVIDERS.talk[0].space, MODA = PROVIDERS.talk[1].space;
    let teach = null;
    const applyTeach = t => {
      for (const m of models) {
        if (m.p.space === OMNI) m.p = { ...m.p, set: { ...m.p.set, text: t.prompt, prompt: t.prompt, num_steps: t.steps } };
        if (m.p.space === MODA) m.p = { ...m.p, set: { ...m.p.set, cfg_scale: t.cfg } };
      }
    };
    const doTeach = async (id, critique) => {
      step(id, "👨‍🏫 الأستاذ يكتب التعليمات للموديلات", "now", critique ? "يصلّح التعليمات حسب الغلطة..." : "يتفرّج في التصويرة ويحضّر التعليمات...");
      try {
        teach = await aiTeach({ token, photo: photo.file, examples: learn.bestPrompts(3), critique, lessons: learn.lessons(), signal,
          current: teach && { prompt: teach.prompt, steps: teach.steps, cfg: teach.cfg } });
        applyTeach(teach);
        step(id, null, "done", `${teach.note ? teach.note + " · " : ""}«${teach.prompt.slice(0, 80)}${teach.prompt.length > 80 ? "…" : ""}» · ${teach.steps} خطوات`);
        return true;
      } catch (e) {
        if (e?.name === "AbortError" || signal?.aborted) throw new Cancelled();
        onError("teacher", errText(e) + (e?.detail ? " | " + e.detail : "")); brainDown = true;
        if (e?.fatal) { useAI = false; warn.push("🤖 " + e.message + "، كمّلنا بالقواعد متاع التلفون."); }
        step(id, null, "fail", "الأستاذ ما جاوبش، نكمّلو بالتعليمات العادية");
        return false;
      }
    };
    // the teacher reads the photo while the phone makes the draft: no waiting for each other
    // 🧠 instructions from the teacher that already won twice are applied straight away: no waiting for the teacher
    const proven = learn.bestPrompts(1)[0];
    let teachP = null;
    if (proven && proven.avg >= 1.2 && proven.plays >= 2) {
      teach = { prompt: proven.text, steps: proven.steps || 4, cfg: proven.cfg || 1.2, note: "🧠 طبّقنا تعليمات الأستاذ اللي نجحت قبل" };
      applyTeach(teach);
      step("teach", "👨‍🏫 تعليمات الأستاذ", "done", `${teach.note} · «${teach.prompt.slice(0, 70)}…» · ربحت ${proven.plays} مرّات`);
    } else if (useAI) { teachP = doTeach("teach"); teachP.catch(() => {}); }
    // ---- 2. draft on the phone (the teacher reads the photo at the same time) ----
    if (lite && draftOpts && !photo.noFace) {
      step("draft", "مسودّة على التلفون (يحكي خفيف)", "now", "نحرّكو الفم مع الصوت...");
      try {
        const d = await lite.render(photo.file, voiceFull.file, { ...draftOpts, signal, onStage: m => step("draft", null, "now", m) });
        await score({ id: "draft", label: "مسودّة على التلفون", provider: "على التلفون", blob: d.blob, mime: d.mime, draft: true, voice: voiceFull },
          { audio: voiceFull.file, expectSec: voiceFull.duration });
      } catch (e) { if (e?.cancelled) throw new Cancelled(); onError("draft", errText(e)); step("draft", null, "fail", "المسودّة ما خدمتش"); }
    }
    if (teachP) await teachP;
    // ---- 3. the agent loop: make, measure, review, fix ----
    // ---- 3. the agent loop: make, measure, review, fix; round after round until the video looks natural ----
    const natural = c => !!c && !c.draft && (c.score >= NATURAL && c.review?.action === "accept" || c.score >= GREAT);
    const bestReal = () => cands.filter(c => !c.draft).sort((a, b) => b.score - a.score)[0];
    let round = 0, emptyRounds = 0; const bestByRound = [];
    // the free GPU is already known to be used up: don't knock on the models' door, go straight to what still works
    if (learn.gpuBackAt(!!token)) quotaHit = true;
    while (true) {
      round++; check();
      const tried = new Set(), plan = [];
      const best = bestReal();
      if (round === 1) plan.push({ kind: "model", m: models[0] });
      else {
        // a new round starts from what was learned: lips on the best try, then each model again with the new instructions
        if (best && !best.fixed && learn.fixHelps("fix_lips")) plan.push({ kind: "fix", base: best });
        for (const m of learn.orderModels(models.map(x => ({ ...x })), x => x.p.space))
          plan.push({ kind: "model", m: models.find(x => x.p.space === m.p.space), steps: m.p.space === OMNI && round > 2 ? Math.min(10, 4 + 2 * round) : 0, base: best });
        if (!best && cands.some(c => c.draft)) plan.push({ kind: "fixdraft" });
      }
      const before = cands.length;
      let rcalls = 0;
      const nextModel = base => { const m = models.find(x => !tried.has(x.p.space) && !learn.resting(x.p.space, !!token)); return m ? { kind: "model", m, base } : null; };
      while (plan.length && rcalls < BUDGET) {
        check();
        const a = plan.shift();
        if (a.kind === "model" && tried.has(a.m.p.space + (a.steps ? "#more" : ""))) continue;
        const isFree = a.kind === "model" && a.m.local, isServer = isFree && !!a.m.server, isPhone = isFree && !isServer;
        if (isPhone && !phone) continue;
        if (isServer && !srv) continue;
        // the free GPU is used up: only the phone's own GPU and the person's server can still work
        if (quotaHit && !isFree) { const f = freeNext(tried); if (f && !plan.some(x => x.m?.local)) plan.unshift(f); continue; }
        rcalls++;
        const sid = round === 1 ? `m${rcalls}` : `r${round}m${rcalls}`;
        let c = null;
        if (a.kind === "model") {
          tried.add(a.m.p.space + (a.steps ? "#more" : "")); if (!a.steps) tried.add(a.m.p.space);
          const p = a.steps ? { ...a.m.p, label: a.m.p.label + " · خطوات أكثر", set: { ...a.m.p.set, num_steps: a.steps } } : a.m.p;
          if (isPhone) c = await tryPhone(a, sid, { voice: a.m.voice, ...(a.base ? { base: a.base, fixKind: "other_model" } : {}) });
          else if (isServer) c = await tryServer(a, sid, { voice: a.m.voice, ...(a.base ? { base: a.base, fixKind: "other_model" } : {}) });
          else c = await tryRemote(p, { img: photo.file, audio: a.m.voice.file }, sid, { voice: a.m.voice, space: a.m.p.space, more: !!a.steps, teach: teach && { ...teach }, ...(a.base ? { base: a.base, fixKind: a.steps ? "more_steps" : "other_model" } : {}) });
        } else if (a.kind === "fix") {
          c = await tryRemote({ ...PROVIDERS.sync[0], label: "تصليح الفم (LatentSync)" },
            { video: asFile(a.base.blob, "base.mp4"), audio: a.base.voice.file }, sid, { voice: a.base.voice, fixed: true, base: a.base, fixKind: "fix_lips" });
          if (c) c.label = `${a.base.label} + تصليح الفم`;
        } else if (a.kind === "fixdraft") {
          const draft = cands.find(x => x.draft);
          c = await tryRemote({ ...PROVIDERS.sync[0], label: "تصليح الفم على المسودّة" },
            { video: asFile(draft.blob, "draft.mp4"), audio: voiceFull.file }, sid, { voice: voiceFull, fixed: true });
        }
        if (!c) {
          if (quotaHit && freeNext(tried)) plan.unshift(freeNext(tried));
          else if (a.kind === "model" && round === 1) { const n = nextModel(); if (n) plan.push(n); }
          continue;
        }
        await score(c, { audio: c.voice.file, expectSec: voiceFull.duration });
        if (natural(c) || (!PATIENT && (c.score >= GOOD || c.review.action === "accept"))) break;
        const act = c.review.action;
        const omni = models.find(x => x.p.space === OMNI);
        // the teacher rewrites the instructions from what went wrong before the next try
        if (useAI && (act === "more_steps" || act === "other_model") && rcalls < BUDGET)
          await doTeach(`teach${sid}`, [c.review.note, ...(c.review.problems || [])].filter(Boolean).join("; "));
        if (act === "fix_lips" && !c.fixed && learn.fixHelps("fix_lips")) plan.unshift({ kind: "fix", base: c });
        else if (act === "more_steps" && c.space === omni.p.space && !c.more && !tried.has(omni.p.space + "#more") && learn.fixHelps("more_steps")) plan.unshift({ kind: "model", m: omni, steps: Math.min(10, Math.max(8, teach?.steps || 8)), base: c });
        else { const n = nextModel(c); if (n) plan.unshift(n); else if (!c.fixed && act !== "accept") plan.unshift({ kind: "fix", base: c }); }
      }
      // ---- is it natural yet? if not, and the person asked for the best, keep going ----
      if (natural(bestReal())) break;
      bestByRound.push(bestReal()?.score ?? 0);
      const k = bestByRound.length;
      if (PATIENT && k > PLATEAU && !quotaHit && bestByRound[k - 1] < bestByRound[k - 1 - PLATEAU] + 3) {
        warn.push(`🧠 وقفنا بعد ${round} جولات: الجولات الأخيرة ما حسّنتش (أحسن ⭐ ${bestByRound[k - 1]}). اللي تعلّمناه يتطبّق المرّة الجاية.`);
        break;
      }
      if (!PATIENT) {
        // every big model failed (not the quota): let LatentSync put real lips on the phone draft
        const draft = cands.find(c => c.draft);
        if (!cands.some(c => !c.draft) && draft && !quotaHit && navigator.onLine) {
          const c = await tryRemote({ ...PROVIDERS.sync[0], label: "تصليح الفم على المسودّة" },
            { video: asFile(draft.blob, "draft.mp4"), audio: voiceFull.file }, "fixdraft", { voice: voiceFull, fixed: true });
          if (c) await score(c, { audio: voiceFull.file, expectSec: voiceFull.duration });
        }
        break;
      }
      if (Date.now() > deadline) { warn.push(`⏳ خدمنا ${MAX_MIN} دقيقة وما وصلناش لنتيجة طبيعية 100%. هذي أحسن نسخة طلعت، والتطبيق تعلّم من كل محاولة.`); break; }
      emptyRounds = cands.length === before && !quotaHit ? emptyRounds + 1 : 0;
      if (quotaHit || emptyRounds) {
        // the free GPU is used up (or the models are down): wait, then try again
        if (!navigator.onLine) throw Object.assign(new Error("الكونكسيون طاحت"), { partial: cands });
        if (emptyRounds >= 4) { warn.push("الموديلات الكبار ما يجاوبوش برشا مرّات توّا. هذي أحسن نسخة، عاود بعد شوية."); break; }
        // the free GPU comes back in hours: don't keep the phone awake for nothing. Keep what we have and say when
        const back = quotaHit ? learn.gpuBackAt(!!token) : 0;
        if (back && back - Date.now() > 30 * 60e3) {
          if (cands.some(c => !c.draft)) { warn.push(cands.some(c => c.space === "server/talkinghead") ? "🖥️ الـ GPU البلاش وفى لليوم، فعملناها على سرفارك." : "⏳ الـ GPU البلاش وفى لليوم. هذي أحسن نسخة طلعت قبل ما يوفى."); break; }
          throw Object.assign(new Error("quota: the free GPU is used up"), { quotaUntil: back, partial: cands });
        }
        await waitForGpu(round, quotaHit ? WAIT_QUOTA : WAIT_DOWN);
        quotaHit = false;
        continue;
      }
      // the teacher writes better instructions from the best try's problems, then a new round
      const b2 = bestReal();
      step(`round${round}`, `🔁 جولة ${round + 1}: مازالت موش طبيعية 100%`, "done", b2 ? `أحسن وحدة ⭐ ${b2.score}/100 · ${[b2.review?.note, ...(b2.review?.problems || [])].filter(Boolean).join("، ")}` : "نعاودو بتعليمات جديدة");
      if (useAI) await doTeach(`teachR${round}`, b2 ? [b2.review?.note, ...(b2.review?.problems || [])].filter(Boolean).join("; ") : "");
    }
  }

  else if (job.mode === "sync") {
    const p = PROVIDERS.sync[0];
    const c = await tryRemote(p, { video: job.files.video, audio: voiceFull.file }, p.space, { voice: voiceFull });
    if (c) await score(c, { audio: voiceFull.file, expectSec: voiceFull.duration });
  }

  else if (job.mode === "mimic") {
    for (const p of learn.orderModels(PROVIDERS.mimic, x => x.space)) {
      check();
      const c = await tryRemote(p, { img: photo.file, video: job.files.video }, p.space);
      if (c) await score(c, { useSync: false });
      if (c && (c.score >= 75 || c.review.action === "accept")) break;
    }
  }

  if (!cands.length) throw lastErr || new Error("ما خدم حتى موديل");
  if (brainDown && useAI) warn.push("🤖 دماغ العون ما جاوبش هالمرّة، فقرّرنا بالقواعد متاع التلفون. السبب مكتوب في ⚙️ «آخر الأخطاء».");
  if (quotaHit && !PATIENT) warn.push("الموديلات الكبار ما خدموش: كوطة GPU البلاش متاع Hugging Face وفات. حطّ مفتاح Hugging Face في ⚙️ ولا عاود غدوة.");
  else if (cands.every(c => c.draft)) warn.push("الموديلات الكبار ما خدموش توّا، هذي النسخة اللي تعملت على التلفون.");
  cands.sort((a, b) => b.score - a.score);
  // after a long job, keep the best few versions (and the phone draft), not all of them
  if (cands.length > 6) { const keep = cands.filter(c => !c.draft).slice(0, 5); const d = cands.find(c => c.draft); cands.splice(0, cands.length, ...keep, ...(d ? [d] : [])); cands.sort((a, b) => b.score - a.score); }
  learn.recordJob();
  step("pick", "نختارو الأحلى", "done", `${cands[0].label} · ⭐ ${cands[0].score}/100`);
  return { winner: cands[0], candidates: cands, warn };
}
