"""Measure the branch length b of real tokenizers (conj_c/NOTE.md, Lemma 1 and conjecture C_b).
For every vocabulary token g and every proper prefix r of g, count how many tokens r splits into:
  - greedy: longest-match over the vocabulary (the notion used in the theory code);
  - bpe:    the tokenizer's own BPE model applied to r (closer to what the model is trained on).
b = max count; we also report the distribution, since a few odd tokens can set the max.
Usage: python3 branch_length.py [hf names...]   (default: the target and draft models of measure_gap.py)
Writes branch_length.json. Needs only `transformers` (no model weights are downloaded)."""
import json, sys, collections, time

DEFAULT = ["Qwen/Qwen2.5-0.5B", "HuggingFaceTB/SmolLM2-135M", "EleutherAI/pythia-160m", "gpt2"]
MAXLEN = 32   # longer tokens are skipped (counted in 'skipped_long')

def greedy_count(r, vocab, maxlen):
    n, i = 0, 0
    while i < len(r):
        for L in range(min(maxlen, len(r) - i), 0, -1):
            if r[i:i + L] in vocab:
                i += L; n += 1; break
        else:
            return None  # cannot tokenize (should not happen for byte-level vocabularies)
    return n

def analyse(tokens, bpe_tokenize=None):
    vocab = set(tokens); maxlen = max(len(t) for t in tokens)
    cg, cb = collections.Counter(), collections.Counter()
    worst_g, worst_b, skipped = (0, None), (0, None), 0
    tok_any2_g = tok_any2_b = 0
    for g in tokens:
        if len(g) > MAXLEN: skipped += 1; continue
        mg = mb = 1
        for k in range(1, len(g)):
            r = g[:k]
            ng = greedy_count(r, vocab, maxlen)
            if ng is not None:
                cg[ng] += 1; mg = max(mg, ng)
                if ng > worst_g[0]: worst_g = (ng, g)
            if bpe_tokenize is not None:
                nb = len(bpe_tokenize(r)); cb[nb] += 1; mb = max(mb, nb)
                if nb > worst_b[0]: worst_b = (nb, g)
        tok_any2_g += mg >= 2; tok_any2_b += mb >= 2
    n = len(tokens) - skipped
    out = {"n_tokens": len(tokens), "skipped_long": skipped,
           "greedy": {"b": worst_g[0], "worst_token": worst_g[1], "prefix_split_hist": dict(sorted(cg.items())),
                      "frac_tokens_with_b_ge_2": tok_any2_g / max(n, 1)}}
    if bpe_tokenize is not None:
        out["bpe"] = {"b": worst_b[0], "worst_token": worst_b[1], "prefix_split_hist": dict(sorted(cb.items())),
                      "frac_tokens_with_b_ge_2": tok_any2_b / max(n, 1)}
    return out

def main():
    names = sys.argv[1:] or DEFAULT
    from transformers import AutoTokenizer
    res = {}
    for name in names:
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(name)
        special = set(tok.all_special_tokens)
        tokens = [t for t in tok.get_vocab() if t not in special and len(t) > 0]
        model = tok.backend_tokenizer.model
        res[name] = analyse(tokens, lambda r: model.tokenize(r))
        g, b = res[name]["greedy"], res[name]["bpe"]
        print(f"{name}: greedy b={g['b']} (tokens with b>=2: {g['frac_tokens_with_b_ge_2']:.3f})  "
              f"bpe b={b['b']} (tokens with b>=2: {b['frac_tokens_with_b_ge_2']:.3f})  {time.time()-t0:.0f}s", flush=True)
    json.dump(res, open("branch_length.json", "w"), indent=1, ensure_ascii=False)
    print("wrote branch_length.json")

if __name__ == "__main__":
    main()
