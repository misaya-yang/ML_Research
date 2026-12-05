"""Model-agnostic core: single-step optimal cross-tokenizer acceptance vs SLRS/TLI.

Definitions follow archive/duet/cross_tokenizer/THEORY.md (sections 1-6):
  Qbar(s)  = P(draft continuation string starts with bytes s)
  QtildeK  = Qbar(z) - sum of Qbar over z's children in the K-trie   (Prop 6)
  alphaK   = bottom-up greedy on the K-trie (Thm 2 / Prop 6): a lossless,
             implementable verifier, so alphaK <= alpha* <= alphaK + tail
  SLRS     = sum_t min(p(t), Qtilde(t))  (Prop 3); using K-children only gives
             QtildeK >= Qtilde, so  SLRS <= sum_K min(p, QtildeK) + tail
  TLI      = sum over draft tokens d whose bytes are a target token of
             min(p(bytes d), q(d)/q(I))   (Timor et al. Alg 4).  TLI drafts
             from the restricted q', so it is compared with alphaK_shared,
             the optimum for the string law of that restricted drafter.
All strings are byte strings.
"""
import bisect
import numpy as np


class DraftVocab:
    """Byte strings of the draft vocabulary, indexed for prefix queries."""

    def __init__(self, token_bytes):
        # token_bytes: list indexed by draft token id; None/b'' for specials
        self.tb = token_bytes
        ids = [i for i, b in enumerate(token_bytes) if b]
        ids.sort(key=lambda i: token_bytes[i])
        self.perm = np.array(ids, dtype=np.int64)
        self.sorted_bytes = [token_bytes[i] for i in ids]
        self.by_bytes = {}
        for i in ids:
            self.by_bytes.setdefault(token_bytes[i], []).append(i)

    def range_of_prefix(self, s):
        """[lo, hi) in sorted order of tokens whose bytes start with s."""
        lo = bisect.bisect_left(self.sorted_bytes, s)
        hi = lo
        # advance over the contiguous block that starts with s
        n = len(self.sorted_bytes)
        # binary search for the end of the block
        a, b = lo, n
        while a < b:
            m = (a + b) // 2
            if self.sorted_bytes[m].startswith(s) or self.sorted_bytes[m] < s:
                a = m + 1
            else:
                b = m
        hi = a
        return lo, hi


def draft_prefix_probs(cands, draft_next, dv, prune=1e-7, max_states=20000):
    """Qbar(s) for every byte string s in cands.

    draft_next(ids_tuple) -> numpy array of draft next-token probabilities after
    context + ids.  Branches with path probability < prune are cut; the total
    cut mass bounds the underestimate of every Qbar.
    Returns (Qbar dict, cut_mass, n_states).
    """
    cands = sorted(set(cands))
    Q = {s: 0.0 for s in cands}
    cut = 0.0
    stack = [((), b"", 1.0)]
    n_states = 0
    while stack:
        ids, b, w = stack.pop()
        n_states += 1
        if n_states > max_states:
            cut += w + sum(x[2] for x in stack)
            break
        q = draft_next(ids)
        cs = np.concatenate([[0.0], np.cumsum(q[dv.perm])])
        lo = bisect.bisect_left(cands, b)
        prefixes = set()
        for s in cands[lo:]:
            if not s.startswith(b):
                break
            if len(s) <= len(b):
                continue
            rest = s[len(b):]
            r0, r1 = dv.range_of_prefix(rest)
            Q[s] += w * (cs[r1] - cs[r0])
            for L in range(1, len(rest)):
                prefixes.add(rest[:L])
        for pre in prefixes:
            for d in dv.by_bytes.get(pre, ()):
                wd = w * float(q[d])
                if wd <= 0:
                    continue
                if wd < prune:
                    cut += wd
                else:
                    stack.append((ids + (d,), b + pre, wd))
    return Q, cut, n_states


def k_trie(cands):
    """parent[z] = longest proper prefix of z inside cands (or None)."""
    cs = set(cands)
    parent = {}
    for z in cands:
        par = None
        for L in range(len(z) - 1, 0, -1):
            if z[:L] in cs:
                par = z[:L]
                break
        parent[z] = par
    return parent


def single_step(pK, Qbar):
    """pK: dict bytes -> target prob on K;  Qbar: dict bytes -> prefix prob.
    Returns dict with alphaK, slrsK, bytes accepted under greedy and SLRS."""
    cands = list(pK)
    parent = k_trie(cands)
    children = {z: [] for z in cands}
    for z, par in parent.items():
        if par is not None:
            children[par].append(z)
    Qt = {z: max(0.0, Qbar[z] - sum(Qbar[c] for c in children[z])) for z in cands}
    left, a = {}, {}
    for z in sorted(cands, key=len, reverse=True):
        pool = Qt[z] + sum(left[c] for c in children[z])
        a[z] = min(pK[z], pool)
        left[z] = pool - a[z]
    alphaK = sum(a.values())
    slrs = {z: min(pK[z], Qt[z]) for z in cands}
    return {
        "alphaK": alphaK,
        "slrsK": sum(slrs.values()),
        "bytes_greedy": sum(a[z] * len(z) for z in cands),
        "bytes_slrsK": sum(slrs[z] * len(z) for z in cands),
    }


def tli(p_by_bytes, q_root, draft_token_bytes):
    """Timor et al. TLI acceptance: draft restricted to the shared vocabulary."""
    qI = {}
    for d, b in enumerate(draft_token_bytes):
        if b and b in p_by_bytes and q_root[d] > 0:
            qI[b] = qI.get(b, 0.0) + float(q_root[d])
    tot = sum(qI.values())
    if tot <= 0:
        return 0.0
    return sum(min(p_by_bytes[b], v / tot) for b, v in qI.items())


def choose_K(p_by_bytes, cover=0.99, kmax=256):
    items = sorted(p_by_bytes.items(), key=lambda kv: -kv[1])
    K, mass = {}, 0.0
    for b, v in items:
        if mass >= cover or len(K) >= kmax:
            break
        K[b] = v
        mass += v
    return K, max(0.0, 1.0 - mass)


def measure_context(p_by_bytes, draft_next, dv, draft_token_bytes,
                    cover=0.99, kmax=256, prune=1e-7):
    K, tail = choose_K(p_by_bytes, cover, kmax)
    Qbar, cut, nst = draft_prefix_probs(list(K), draft_next, dv, prune)
    r = single_step(K, Qbar)
    r["tail"] = tail
    r["cut"] = cut
    r["states"] = nst
    # Pruning censors source strings. On the event of censorship the
    # deepest K-prefix category can change; its TV change is <= cut.
    # The target outside K can contribute at most tail to either method.
    r["slrs_upper"] = min(1.0, r["slrsK"] + cut + tail)
    r["alpha_upper"] = min(1.0, r["alphaK"] + cut + tail)
    r["tli"] = tli(p_by_bytes, draft_next(()), draft_token_bytes)
    # TLI changes the drafter: it samples only shared-vocabulary tokens (q').
    # Its fair optimum is alpha* under that drafter's string law, computed the
    # same way with a masked draft model.
    mask = np.array([1.0 if (b and b in p_by_bytes) else 0.0 for b in draft_token_bytes])
    def draft_next_shared(ids):
        q = draft_next(ids) * mask
        s = q.sum()
        return q / s if s > 0 else q
    Qs, cut2, nst2 = draft_prefix_probs(list(K), draft_next_shared, dv, prune)
    r2 = single_step(K, Qs)
    r["alphaK_shared"] = r2["alphaK"]
    r["slrsK_shared"] = r2["slrsK"]
    r["alpha_upper_shared"] = min(1.0, r["alphaK_shared"] + cut2 + tail)
    r["cut_shared"] = cut2
    r["states"] += nst2
    r["best_baseline_upper"] = max(r["slrs_upper"], r["tli"])
    r["best_optimal"] = max(r["alphaK"], r["alphaK_shared"])
    r["best_optimal_upper"] = max(r["alpha_upper"], r["alpha_upper_shared"])
    return r
