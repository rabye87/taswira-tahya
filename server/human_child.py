"""10.7 🗣️ The speaking engine, in a process of its own (human.py starts it). Lahgtna (MIT): Chatterbox, taught the Arabic that people really speak, the Tunisian too.
The ten speakers are invented: they were made out of the engine's own voice, no living person was copied. How the engine hears each of them is in human_voices.npz, so the four models that
listen to a sample aren't needed here. Every sound carries the engine's own mark (Perth): it can be told that a machine spoke.

    human_child.py job.json      {"dir", "voices", "threads", "lines": [{"i", "voice", "say", "feel", "seed", "out"}]} -> rows of JSON {"i", "secs", "took"}"""
import importlib.machinery
import importlib.util
import json
import os
import re
import sys
import time
import types
import warnings

os.environ["HF_HUB_OFFLINE"] = "1"                                       # everything it needs is here; it asks nobody

import numpy as np  # noqa: E402
import torch  # noqa: E402

warnings.filterwarnings("ignore")
# how it is said: (how much feeling, how closely it keeps to the words, how free)
FEEL = {"calm": (.5, .5, .68), "warm": (.6, .5, .7), "glad": (.75, .5, .72), "sad": (.6, .45, .68), "afraid": (.75, .45, .72), "angry": (.85, .5, .72), "sly": (.6, .5, .68), "excited": (.85, .5, .74), "whisper": (.45, .45, .66)}
STEPS = 6                                                                # of the sound's painter; ten say nothing more
QUIET, AT_ONCE = 4299, 8                                                # the sound of silence; so many lines are spoken side by side
LANG = {"tn": "da"}                                                      # the engine knows the Tunisian by this name


def _waves():
    """the two steps between a sound and its picture that the mark takes from torchaudio, which isn't installed: they are torch's own"""
    class There(torch.nn.Module):
        def __init__(self, n_fft, win_length, hop_length, window_fn, **k):
            super().__init__()
            self.k = {"n_fft": n_fft, "hop_length": hop_length, "win_length": win_length, "center": True, "normalized": False, "onesided": True}
            self.register_buffer("window", window_fn(win_length))

        def forward(self, x):
            return torch.stft(x, window=self.window, pad_mode="reflect", return_complex=True, **self.k)

    class Back(There):
        def forward(self, x):
            return torch.istft(x, window=self.window, **self.k)

    class Never(torch.nn.Module):                                       # the mark doesn't stretch anything, but its kept numbers have a place for it
        def __init__(self, n_freq, hop_length, **k):
            super().__init__()
            self.register_buffer("phase_advance", torch.linspace(0, torch.pi * hop_length, n_freq)[..., None])
    m, t = types.ModuleType("torchaudio"), types.ModuleType("torchaudio.transforms")
    t.Spectrogram, t.InverseSpectrogram, t.TimeStretch, m.transforms, m.__path__ = There, Back, Never, t, []
    sys.modules.update({"torchaudio": m, "torchaudio.transforms": t})


def _without():
    """the parts that only listen to samples aren't installed; what stands here in their name is never used"""
    class Nothing(torch.nn.Module):
        def __init__(self, *a, **k):
            super().__init__()
            self.p = torch.nn.Parameter(torch.zeros(1), requires_grad=False)
    for n, what in {"s3tokenizer": (), "s3tokenizer.utils": ("padding",), "s3tokenizer.model_v2": ("S3TokenizerV2", "ModelConfig"), "torchaudio": (), "torchaudio.compliance": (), "torchaudio.compliance.kaldi": (),
                    "omegaconf": ("DictConfig",)}.items():
        m = types.ModuleType(n)
        m.__path__, m.__spec__ = [], importlib.machinery.ModuleSpec(n, None, is_package=True)      # who asks whether it is there gets an answer
        for w in what:
            setattr(m, w, type(w, (Nothing,), {}))
        sys.modules[n] = m
    sys.modules["omegaconf"].DictConfig = lambda x: types.SimpleNamespace(**x) if isinstance(x, dict) else x
    return Nothing


class Engine:
    def __init__(self, folder, voices):
        try:
            if importlib.util.find_spec("pkg_resources") is None:         # what it asks the old packing tool for: where its own files lie
                m = types.ModuleType("pkg_resources")
                m.resource_filename = lambda n, f: os.path.join(os.path.dirname(sys.modules[n].__file__), f)
                sys.modules["pkg_resources"] = m
            if importlib.util.find_spec("torchaudio") is None:
                _waves()
            import perth                                                 # before the empty names: it asks for what is really there
            self.mark = perth.PerthImplicitWatermarker()
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"note": f"no mark: {type(e).__name__} {str(e)[:120]}"}), flush=True)
            self.mark = None
        nothing = _without()
        import chatterbox.models.s3gen.s3gen as G
        import chatterbox.models.t3.t3 as T
        from chatterbox.models.t3.modules.cond_enc import T3Cond
        from chatterbox.models.t3.modules.t3_config import T3Config
        from chatterbox.models.tokenizers import MTLTokenizer
        from safetensors.torch import load_file
        G.S3Tokenizer = lambda *a, **k: nothing()
        G.CAMPPlus = lambda *a, **k: nothing()
        self.Cond, self.Watch = T3Cond, T.AlignmentStreamAnalyzer
        self.t3 = T.T3(T3Config.multilingual())
        self.t3.load_state_dict(load_file(f"{folder}/t3_mtl23ls_v2.safetensors"), assign=True)
        self.t3.eval()
        self.gen = G.S3Token2Wav()
        left = self.gen.load_state_dict(load_file(f"{folder}/s3gen.safetensors"), strict=False, assign=True)
        if [k for k in left.missing_keys if k.startswith(("flow.", "mel2wav."))]:
            raise RuntimeError("the sound's painter isn't whole")
        self.gen.eval()
        self.tok = MTLTokenizer(f"{folder}/grapheme_mtl_merged_expanded_v1.json")
        with np.load(voices, allow_pickle=False) as z:
            self.v = {k: z[k] for k in z.files}

    def _line(self, q):
        """one line, ready to be said: what stands before its first sound, for the engine that knows the words and for the one that doesn't (cfg)"""
        from chatterbox.mtl_tts import punc_norm
        ex, cfg, free = FEEL.get(q.get("feel"), FEEL["calm"])
        cond = self.Cond(speaker_emb=self.V(q["voice"], "who").float(), cond_prompt_speech_tokens=self.V(q["voice"], "said").long(), emotion_adv=ex * torch.ones(1, 1, 1))
        hp, lang = self.t3.hp, q.get("lang", "tn")
        t = self.tok.text_to_tokens(punc_norm(q["say"]), language_id=LANG.get(lang, lang))
        t = torch.nn.functional.pad(torch.nn.functional.pad(torch.cat([t, t]), (1, 0), value=hp.start_text_token), (0, 1), value=hp.stop_text_token).long()
        x, n = self.t3.prepare_input_embeds(t3_cond=cond, text_tokens=t, speech_tokens=hp.start_speech_token * torch.ones_like(t[:, :1]), cfg_weight=cfg)
        x = torch.cat([x, self._sound(torch.tensor([[hp.start_speech_token]] * 2), 0)], 1)
        return Line(x, n, t.shape[1], hp.stop_speech_token, cfg, free, int(q.get("seed", 1)), min(900, 45 + 5 * len(re.findall(r"[^\W\d_]", q["say"]))), self.Watch)

    def _sound(self, tok, at):
        return self.t3.speech_emb(tok) + self.t3.speech_pos_emb.get_fixed_embedding(at)

    def V(self, voice, k):
        return torch.from_numpy(self.v[f"{voice}.{k}"])

    @torch.inference_mode()
    def tokens(self, jobs) -> list:
        """several lines side by side. On a plain processor most of the time goes into carrying the engine's two gigabytes past it, once for every step: eight lines cost hardly more than two"""
        l = [self._line(q) for q in jobs]
        c = Choir(self.t3, l)
        c.first()
        while c.step(self._sound):
            pass
        return [q.said() for q in l]

    @torch.inference_mode()
    def sounds(self, voice, l) -> list:
        """what one voice says, painted as one long sound: its sample is shown only once. A token is a twenty-fifth of a second, so it is known exactly where each line begins"""
        y, at = [torch.full((3,), QUIET)], []
        for t in l:
            n = sum(len(q) for q in y)
            at.append((n * 960, (n + len(t)) * 960))
            y += [t, torch.full((5,), QUIET)]
        tok = self.V(voice, "tok").long()
        w, _ = self.gen.inference(speech_tokens=torch.cat(y), ref_dict={"prompt_token": tok, "prompt_token_len": torch.tensor([tok.shape[1]]), "prompt_feat": self.V(voice, "mel").float(), "prompt_feat_len": None, "embedding": self.V(voice, "emb").float()},
                                  n_cfm_timesteps=STEPS)
        w = w.squeeze(0).numpy()
        out = [w[max(0, a - 480):b + 1920] for a, b in at]
        return [self.mark.apply_watermark(x, sample_rate=24000) if self.mark else x for x in out]


class Line:
    def __init__(self, x, cond, text, eos, cfg, free, seed, most, Watch):
        self.x, self.cfg, self.free, self.most, self.eos, self.ids, self.done = x, cfg, free, most, eos, [], False
        self.g = torch.Generator().manual_seed(seed)
        w = self.w = Watch.__new__(Watch)                                # the engine sees by itself where in the sentence it is; its own watcher, without the hooks for a single line
        w.text_tokens_slice, w.eos_idx, w.alignment, w.curr_frame_pos, w.text_position = (cond, cond + text), eos, torch.zeros(0, text), 0, 0
        w.started, w.started_at, w.complete, w.completed_at, w.generated_tokens = False, None, False, None, []
        self.back, self.cut = 0, None

    def take(self, logits, seen, start) -> int:
        """the numbers for the next sound -> the sound that is taken"""
        a = logits[0] + self.cfg * (logits[0] - logits[1])
        w = self.w
        w.last_aligned_attns = seen
        a = w.step(a[None], next_token=self.ids[-1] if self.ids else start)
        n, at, t = w.alignment.shape[1], int(w.alignment[-1].argmax()), w.alignment.shape[0]
        # it has said all of it and goes back to say it again: what comes from there on is thrown away, and it stops there
        self.back = self.back + 1 if w.complete and w.completed_at and t > w.completed_at + 3 and at < n - 6 else 0
        if self.back == 2:
            self.cut, self.done = len(self.ids) - 1, True
            return self.eos
        a, u = a[0], torch.tensor(sorted({start, *self.ids}))
        a[u] = torch.where(a[u] < 0, a[u] * 1.75, a[u] / 1.75)
        p = torch.softmax(a / self.free, -1)
        p = torch.where(p < .05 * p.max(), 0.0, p)
        k = int(torch.multinomial(p / p.sum(), 1, generator=self.g))
        self.ids.append(k)
        self.done = k == self.eos or len(self.ids) >= self.most
        return k

    def said(self):
        y = torch.tensor(self.ids[:max(8, self.cut)] if self.cut else self.ids)
        return y[y < 6561]


class Choir:
    HEADS = ((12, 15), (13, 11), (9, 2))                                 # where the engine looks at its text (Chatterbox: LLAMA_ALIGNED_HEADS)

    def __init__(self, t3, lines):
        self.t3, self.m, self.l, self.start = t3, t3.tfmr, lines, t3.hp.start_speech_token
        self.W = [(a.input_layernorm.weight, a.self_attn.q_proj.weight, a.self_attn.k_proj.weight, a.self_attn.v_proj.weight, a.self_attn.o_proj.weight, a.post_attention_layernorm.weight, a.mlp.gate_proj.weight, a.mlp.up_proj.weight,
                   a.mlp.down_proj.weight) for a in self.m.layers]
        self.eps, self.n = self.m.config.rms_norm_eps, max(q.x.shape[1] for q in lines)
        most = self.n + max(q.most for q in lines) + 1
        self.pad = torch.tensor([self.n - q.x.shape[1] for q in lines for _ in (0, 1)])
        R = 2 * len(lines)
        self.K, self.V = ([torch.zeros(R, 16, most, 64) for _ in self.W] for _ in (0, 1))
        self.on = torch.arange(most)[None] >= self.pad[:, None]          # what stands before a short line is nothing

    def _norm(self, x, w):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * w

    def run(self, x, a):
        R, t = x.shape[:2]
        b = a + t
        cos, sin = self.m.rotary_emb(x, (torch.arange(a, b)[None] - self.pad[:, None]).clamp(min=0))
        cos, sin = cos[:, None], sin[:, None]
        mask = self.on[:, None, None, :b]
        if t > 1:
            mask = mask & (torch.arange(b)[None] <= torch.arange(a, b)[:, None])[None, None] | (torch.arange(b)[None] == torch.arange(a, b)[:, None])[None, None]
        turn = lambda q: q * cos + torch.cat([-q[..., 32:], q[..., :32]], -1) * sin  # noqa: E731
        lin, seen = torch.nn.functional.linear, {}
        for i, (n1, q, k, v, o, n2, g, u, d) in enumerate(self.W):
            h = self._norm(x, n1)
            q, k, v = (lin(h, w).view(R, t, 16, 64).transpose(1, 2) for w in (q, k, v))
            q = turn(q)
            self.K[i][:, :, a:b], self.V[i][:, :, a:b] = turn(k), v
            K, V = self.K[i][:, :, :b], self.V[i][:, :, :b]
            for layer, head in self.HEADS:
                if layer == i:
                    z = q[0::2, head] @ K[0::2, head].transpose(1, 2) / 8
                    seen[layer] = torch.softmax(z.masked_fill(~mask[0::2, 0].expand_as(z), -1e9), -1)
            x = x + lin(torch.nn.functional.scaled_dot_product_attention(q, K, V, attn_mask=mask).transpose(1, 2).reshape(R, t, 1024), o)
            h = self._norm(x, n2)
            x = x + lin(torch.nn.functional.silu(lin(h, g)) * lin(h, u), d)
        self.at = b
        self.out = self.t3.speech_head(self._norm(x[:, -1:], self.m.norm.weight))[:, 0]
        self.seen = [seen[a] for a, _ in self.HEADS]

    def first(self):
        x = torch.zeros(2 * len(self.l), self.n, 1024)
        for i, q in enumerate(self.l):
            x[2 * i:2 * i + 2, self.n - q.x.shape[1]:] = q.x
            q.x = None
        self.run(x, 0)

    def step(self, sound) -> bool:
        k = []
        for i, q in enumerate(self.l):
            p = int(self.pad[2 * i])
            k.append(q.eos if q.done else q.take(self.out[2 * i:2 * i + 2], [a[i, p if a.shape[1] > 1 else 0:, p:] for a in self.seen], self.start))
        if all(q.done for q in self.l):
            return False
        live = [i for i, q in enumerate(self.l) if not q.done]
        if len(live) <= .75 * len(self.l):                               # who has finished goes home
            r = torch.tensor([v for i in live for v in (2 * i, 2 * i + 1)])
            for l in (self.K, self.V):
                for i in range(len(l)):
                    l[i] = l[i][r]
            self.pad, self.on, self.l, k = self.pad[r], self.on[r], [self.l[i] for i in live], [k[i] for i in live]
        self.run(sound(torch.tensor([[v] for v in k for _ in (0, 1)]), len(next(q for q in self.l if not q.done).ids)), self.at)
        return True


def main(job):
    torch.set_num_threads(int(job.get("threads", 2)))
    t = time.time()
    e = Engine(job["dir"], job["voices"])
    print(json.dumps({"ready": round(time.time() - t, 1)}), flush=True)
    todo = sorted(job["lines"], key=lambda q: -len(q["say"]))
    for k in range(0, len(todo), AT_ONCE):
        part, t = todo[k:k + AT_ONCE], time.time()
        try:
            y = e.tokens(part)
        except Exception as x:  # noqa: BLE001 - these lines; the others go on
            print(json.dumps({"no": f"{type(x).__name__} {str(x)[:160]}"}), flush=True)
            continue
        said = time.time() - t
        for v in dict.fromkeys(q["voice"] for q in part):
            mine = [(q, a) for q, a in zip(part, y) if q["voice"] == v and len(a) > 4]
            try:
                l = e.sounds(v, [a for _, a in mine]) if mine else []
            except Exception as x:  # noqa: BLE001
                print(json.dumps({"no": f"{type(x).__name__} {str(x)[:160]}"}), flush=True)
                continue
            for (q, _), w in zip(mine, l):
                with open(q["out"] + ".half", "wb") as f:
                    np.save(f, np.asarray(w, np.float32))
                os.replace(q["out"] + ".half", q["out"])
                print(json.dumps({"i": q["i"], "secs": round(len(w) / 24000, 2)}), flush=True)
        print(json.dumps({"lines": len(part), "said": round(said, 1), "took": round(time.time() - t, 1)}), flush=True)


if __name__ == "__main__":
    main(json.load(open(sys.argv[1], encoding="utf-8")))
