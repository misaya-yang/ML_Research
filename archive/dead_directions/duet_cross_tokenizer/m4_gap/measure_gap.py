#!/usr/bin/env python3
"""Measure the single-step gap between the optimal cross-tokenizer lossless
verifier and existing ones (SLRS, TLI) on a real draft/target model pair.

Usage (see README.md):
  python3 measure_gap.py --pair A
  python3 measure_gap.py --draft HuggingFaceTB/SmolLM2-135M --target Qwen/Qwen2.5-0.5B

Only forward passes; no training.  Byte-level BPE tokenizers only (GPT-2,
GPT-NeoX/Pythia, Qwen2/2.5, SmolLM/SmolLM2, Llama-3 style).
"""
import argparse, json, math, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gapcore as gc

PAIRS = {
    # name: (draft, target)
    "A": ("HuggingFaceTB/SmolLM2-135M", "Qwen/Qwen2.5-0.5B"),
    "B": ("EleutherAI/pythia-160m", "Qwen/Qwen2.5-1.5B"),
    "C": ("gpt2", "HuggingFaceTB/SmolLM2-1.7B"),
}

PROMPTS = [
    "The history of the printing press begins in",
    "In machine learning, overfitting happens when",
    "def quicksort(arr):\n    if len(arr) <= 1:\n        return arr\n",
    "Dear hiring manager,\n\nI am writing to apply for",
    "The recipe calls for two cups of flour, one egg, and",
    "Q: What is the capital of Australia?\nA:",
    "import numpy as np\n\ndef softmax(x):\n",
    "Once upon a time, in a small village by the sea,",
    "The stock market fell sharply on Monday after",
    "To prove that the square root of 2 is irrational, assume",
    "User: Can you explain how vaccines work?\nAssistant:",
    "SELECT name, COUNT(*) FROM orders WHERE",
    "The mitochondria is often described as",
    "Climate change affects agriculture in several ways. First,",
    "function debounce(fn, delay) {\n",
    "The theory of relativity, proposed by Albert Einstein,",
    "Here are three tips for better sleep:\n1.",
    "The French Revolution began in 1789 when",
    "<html>\n<head>\n<title>",
    "In the year 2050, cities will",
]


def bytes_to_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) \
        + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b); cs.append(256 + n); n += 1
    return dict(zip(bs, [chr(c) for c in cs]))


def token_bytes_table(tok, vocab_size):
    """Byte string of every token id (b'' for special/added tokens)."""
    dec = {v: k for k, v in bytes_to_unicode().items()}
    special = set(tok.all_special_ids)
    out, bad = [], 0
    for i in range(vocab_size):
        if i >= len(tok) or i in special:
            out.append(b""); continue
        s = tok.convert_ids_to_tokens(i)
        if s is None:
            out.append(b""); continue
        try:
            out.append(bytes(dec[ch] for ch in s))
        except KeyError:
            out.append(b""); bad += 1
    if bad > 0.01 * vocab_size:
        raise SystemExit(f"{tok.name_or_path}: {bad} tokens are not byte-level BPE; "
                         "this script supports byte-level BPE tokenizers only.")
    return out


class LM:
    def __init__(self, name, device, dtype):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=dtype).to(device).eval()
        self.device = device
        V = self.model.get_output_embeddings().weight.shape[0]
        self.V = V
        self.tb = token_bytes_table(self.tok, V)

    def encode(self, text):
        return self.tok(text, add_special_tokens=False)["input_ids"]

    def next_probs(self, ids):
        t = self.torch
        with t.no_grad():
            x = t.tensor([ids], device=self.device)
            logits = self.model(input_ids=x).logits[0, -1].float()
            return t.softmax(logits, -1).cpu().numpy().astype(np.float64)


class DraftContext:
    """draft_next(ids) for a fixed context, with KV-cache reuse when possible."""

    def __init__(self, lm, ctx_ids):
        self.lm, self.ctx = lm, list(ctx_ids)
        self.memo = {}
        self.cache = None
        t = lm.torch
        try:
            with t.no_grad():
                out = lm.model(input_ids=t.tensor([self.ctx], device=lm.device), use_cache=True)
            self.cache = out.past_key_values
            self.root = t.softmax(out.logits[0, -1].float(), -1).cpu().numpy().astype(np.float64)
            if not hasattr(self.cache, "crop"):
                self.cache = None
        except Exception:
            self.cache = None
            self.root = lm.next_probs(self.ctx)

    def __call__(self, ids):
        if not ids:
            return self.root
        if ids in self.memo:
            return self.memo[ids]
        lm, t = self.lm, self.lm.torch
        if self.cache is not None:
            try:
                with t.no_grad():
                    out = lm.model(input_ids=t.tensor([list(ids)], device=lm.device),
                                   past_key_values=self.cache, use_cache=True)
                self.cache.crop(len(self.ctx))
                q = t.softmax(out.logits[0, -1].float(), -1).cpu().numpy().astype(np.float64)
            except Exception:
                self.cache = None
                q = lm.next_probs(self.ctx + list(ids))
        else:
            q = lm.next_probs(self.ctx + list(ids))
        self.memo[ids] = q
        return q


def build_contexts(target, n_prompts, per_prompt, gen_len, seed):
    """Contexts = prompt + a prefix of a target-sampled continuation, cut at
    target-token boundaries that are valid UTF-8."""
    rng = np.random.default_rng(seed)
    ctxs = []
    for prompt_id, prompt in enumerate(PROMPTS[:n_prompts]):
        ids = target.encode(prompt)
        cont = []
        for _ in range(gen_len):
            p = target.next_probs(ids + cont)
            cont.append(int(rng.choice(len(p), p=p / p.sum())))
        cuts = np.linspace(0, gen_len - 1, per_prompt).astype(int)
        for j in sorted(set(cuts.tolist())):
            raw = b"".join(target.tb[i] for i in cont[:j])
            try:
                text = prompt + raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            ctxs.append((prompt_id, text))
    return ctxs


def bootstrap_ci(x, prompt_ids, B=2000, seed=0):
    """Resample independent prompts, not correlated positions."""
    groups = {}
    for gid, value in zip(prompt_ids, x):
        groups.setdefault(gid, []).append(value)
    if len(groups) < 2:
        return None
    totals = np.array([sum(v) for v in groups.values()])
    counts = np.array([len(v) for v in groups.values()])
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(groups), size=(B, len(groups)))
    means = totals[ix].sum(axis=1) / counts[ix].sum(axis=1)
    return [float(v) for v in np.quantile(means, [.025, .975])]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", choices=sorted(PAIRS), default=None)
    ap.add_argument("--draft"); ap.add_argument("--target")
    ap.add_argument("--prompts", type=int, default=20)
    ap.add_argument("--per-prompt", type=int, default=10)
    ap.add_argument("--gen-len", type=int, default=48)
    ap.add_argument("--cover", type=float, default=0.99, help="target top-p mass kept in K")
    ap.add_argument("--kmax", type=int, default=256)
    ap.add_argument("--prune", type=float, default=1e-7)
    ap.add_argument("--device", default=None)
    ap.add_argument("--dtype", default="float32", choices=["float32", "bfloat16", "float16"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.pair:
        a.draft, a.target = PAIRS[a.pair]
    if not (a.draft and a.target):
        ap.error("give --pair or both --draft and --target")
    import torch
    device = a.device or ("mps" if torch.backends.mps.is_available() else "cpu")
    dtype = getattr(torch, a.dtype)
    print(f"draft={a.draft} target={a.target} device={device} dtype={a.dtype}", flush=True)
    draft = LM(a.draft, device, dtype)
    target = LM(a.target, device, dtype)
    dv = gc.DraftVocab(draft.tb)

    ctxs = build_contexts(target, a.prompts, a.per_prompt, a.gen_len, a.seed)
    print(f"{len(ctxs)} contexts", flush=True)
    rows, t0 = [], time.time()
    for k, (prompt_id, text) in enumerate(ctxs):
        p = target.next_probs(target.encode(text))
        p_by = {}
        for i, b in enumerate(target.tb):
            if b and p[i] > 0:
                p_by[b] = p_by.get(b, 0.0) + float(p[i])
        z = sum(p_by.values())
        p_by = {b: v / z for b, v in p_by.items()}     # drop special-token mass
        dn = DraftContext(draft, draft.encode(text))
        r = gc.measure_context(p_by, dn, dv, draft.tb, a.cover, a.kmax, a.prune)
        r["ctx_index"] = k
        r["prompt_id"] = prompt_id
        rows.append(r)
        if k in (0, 4) or (k + 1) % 20 == 0:
            el = time.time() - t0
            print(f"[{k+1}/{len(ctxs)}] {el/(k+1):.1f}s/context, ETA {el/(k+1)*(len(ctxs)-k-1)/60:.1f} min",
                  flush=True)

    if not rows:
        raise SystemExit("no valid contexts")
    prompt_ids = [r["prompt_id"] for r in rows]
    keys = ["best_optimal_upper", "alphaK", "slrsK", "slrs_upper", "tli", "alphaK_shared", "best_optimal",
            "best_baseline_upper", "tail", "cut", "cut_shared", "bytes_greedy", "bytes_slrsK"]
    mean = {k: float(np.mean([r[k] for r in rows])) for k in keys}
    gap_slrs = [r["alphaK"] - r["slrs_upper"] for r in rows]          # same drafter, conservative
    gap_tli = [r["alphaK_shared"] - r["tli"] for r in rows]           # TLI's drafter
    gap_best = [r["best_optimal"] - r["best_baseline_upper"] for r in rows]
    rel_best = (mean["best_optimal"] - mean["best_baseline_upper"]) / max(mean["best_baseline_upper"], 1e-12)
    summary = {
        "draft": a.draft, "target": a.target, "contexts": len(rows),
        "prompt_clusters": len(set(prompt_ids)), "bootstrap_unit": "prompt",
        "means": mean,
        "gap_vs_SLRS_same_drafter": {"mean": float(np.mean(gap_slrs)), "ci95": bootstrap_ci(gap_slrs, prompt_ids)},
        "gap_vs_TLI_same_drafter": {"mean": float(np.mean(gap_tli)), "ci95": bootstrap_ci(gap_tli, prompt_ids)},
        "gap_best_vs_best": {"mean": float(np.mean(gap_best)), "ci95": bootstrap_ci(gap_best, prompt_ids)},
        "relative_gap_best_vs_best": rel_best,
    }
    # The conservative gap is a lower bound, so a small value is
    # not evidence of a small true gap. Only an upper bound can kill.
    denom_lower = mean["tli"]
    ratio_upper = (
        (mean["best_optimal_upper"] - denom_lower) / denom_lower
        if denom_lower > 0 else None
    )
    summary["relative_gap_upper_using_tli_lower"] = ratio_upper
    if rel_best >= .10 and len(set(prompt_ids)) >= 10:
        verdict = "SCREEN PASS: the conservative point gap is >=10%; inspect prompt-level intervals"
    elif ratio_upper is not None and ratio_upper < .05:
        verdict = "SMALL GAP on measured contexts: even the conservative upper bound is <5%"
    else:
        verdict = "INCONCLUSIVE: neither a useful lower bound nor a small-gap upper bound"
    summary["verdict"] = verdict
    out = a.out or f"gap_{a.draft.split('/')[-1]}__{a.target.split('/')[-1]}.json"
    with open(out, "w") as f:
        json.dump({"summary": summary, "rows": rows}, f, indent=1)
    print(json.dumps(summary, indent=1))
    print("VERDICT:", verdict)
    print("wrote", out)


if __name__ == "__main__":
    main()
