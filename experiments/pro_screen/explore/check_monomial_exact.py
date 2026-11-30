"""Exact (rational) check of the leave-out batch sampler for monomial targets
    pi_l  propto  prod_j p^(j)_l ^ alpha_j
from k independent sample-only sources with integer multiplicities alpha_j >= 1.

One batch: n_j fresh draws from source j. A "tuple" picks, for every j, an alpha_j-subset of
batch j, all with the same label. C = sum_l prod_j binom(c_jl, alpha_j). Pick a uniform tuple,
remove its samples, and let C' be the residual tuple count and
    D = C' + max_l [ prod_j binom(c'_jl + alpha_j, alpha_j) - prod_j binom(c'_jl, alpha_j) ].
Accept with probability C/D.
Special cases: one source with alpha = k is exact powering p^k (the ICLR'27 problem);
two sources with alpha = (1, 1) is A1.
"""
import itertools, random
from fractions import Fraction as F
from math import comb, prod

def tuples_count(counts, alphas, K):
    return sum(prod(comb(counts[j][l], alphas[j]) for j in range(len(alphas))) for l in range(K))

def law(ps, alphas, ns, K):
    out = [F(0)] * K
    ranges = [list(itertools.product(range(K), repeat=n)) for n in ns]
    for batches in itertools.product(*ranges):
        pr = F(1)
        for j, b in enumerate(batches):
            for x in b: pr *= ps[j][x]
        if pr == 0: continue
        counts = [[b.count(l) for l in range(K)] for b in batches]
        C = tuples_count(counts, alphas, K)
        if C == 0: continue
        # enumerate tuples by position: choose alpha_j positions in batch j with a common label
        for l in range(K):
            pos = [[i for i, x in enumerate(b) if x == l] for b in batches]
            for choice in itertools.product(*[itertools.combinations(pos[j], alphas[j]) for j in range(len(alphas))]):
                res = [[x for i, x in enumerate(b) if i not in set(choice[j])] for j, b in enumerate(batches)]
                rc = [[r.count(m) for m in range(K)] for r in res]
                Cp = tuples_count(rc, alphas, K)
                g = max(prod(comb(rc[j][m] + alphas[j], alphas[j]) for j in range(len(alphas)))
                        - prod(comb(rc[j][m], alphas[j]) for j in range(len(alphas))) for m in range(K))
                D = Cp + g
                assert C <= D
                out[l] += pr * F(1, D)
    return out

def rand_law(K, zero=()):
    w = [0 if i in zero else random.randint(1, 9) for i in range(K)]
    return [F(x, sum(w)) for x in w]

random.seed(20261130)
configs = [((3,), (3,)), ((3,), (4,)), ((3,), (5,)), ((2,), (4,)), ((4,), (6,)),   # powering
           ((1, 1, 1), (1, 1, 1)), ((1, 1, 1), (2, 2, 1)), ((1, 1, 1), (2, 1, 2)),  # three sources
           ((2, 1), (2, 1)), ((2, 1), (3, 2)), ((2, 1), (2, 2)), ((2, 1), (4, 1))]  # p^2 q
cases = 0
for alphas, ns in configs:
    for trial in range(6):
        K = random.choice([2, 3])
        ps = [rand_law(K, set(random.sample(range(K), random.randint(0, K - 1)))) for _ in alphas]
        w = [prod(ps[j][l] ** alphas[j] for j in range(len(alphas))) for l in range(K)]
        Z = sum(w)
        if Z == 0 or K ** sum(ns) > 6000: continue
        out = law(ps, alphas, ns, K)
        acc = sum(out)
        if acc == 0: continue
        tv = sum(abs(out[l] / acc - w[l] / Z) for l in range(K)) / 2
        assert tv == 0, (alphas, ns, ps, out)
        cases += 1
print(f"monomial leave-out sampler: {cases} rational cases, max TV to target = 0")
