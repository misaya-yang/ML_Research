"""Independent exact check of the equality-matching batch sampler.

Written from the description in theory/proofs/two_source_product_complexity.md only
(no code from experiments/ is imported). For each (p, q, t, s) it enumerates every
pair of label sequences with rational probabilities and computes the exact law of
the accepted label and the acceptance probability.
"""
import itertools, random
from fractions import Fraction as F

def D_of(left, right):
    a, b = {}, {}
    for x in left: a[x] = a.get(x, 0) + 1
    for y in right: b[y] = b.get(y, 0) + 1
    C = sum(a[x] * b.get(x, 0) for x in a)
    labels = set(a) | set(b)
    M = max((a.get(x, 0) + b.get(x, 0) for x in labels), default=0)
    return C + 1 + M

def law(p, q, t, s):
    K = len(p)
    out = [F(0)] * K
    worst = F(0)
    for L in itertools.product(range(K), repeat=t):
        pl = F(1)
        for x in L: pl *= p[x]
        if pl == 0: continue
        for R in itertools.product(range(K), repeat=s):
            pr = pl
            for y in R: pr *= q[y]
            if pr == 0: continue
            edges = [(u, v) for u in range(t) for v in range(s) if L[u] == R[v]]
            C = len(edges)
            for (u, v) in edges:
                D = D_of(L[:u] + L[u+1:], R[:v] + R[v+1:])
                assert C <= D, (L, R, C, D)          # acceptance prob C/D <= 1
                out[L[u]] += pr * F(1, D)             # select 1/C, accept C/D
                worst = max(worst, F(C, D))
    return out, worst

def rand_law(K, zero=()):
    w = [0 if i in zero else random.randint(1, 9) for i in range(K)]
    S = sum(w)
    return [F(x, S) for x in w]

random.seed(20261130)
cases, maxtv = 0, F(0)
for trial in range(40):
    K = random.choice([2, 3, 4])
    zp = set(random.sample(range(K), random.randint(0, K - 1)))
    zq = set(random.sample(range(K), random.randint(0, K - 1)))
    p, q = rand_law(K, zp), rand_law(K, zq)
    Z = sum(p[i] * q[i] for i in range(K))
    if Z == 0:
        continue
    for (t, s) in [(1, 1), (1, 2), (2, 1), (2, 2), (2, 3), (3, 2), (3, 3)]:
        if K ** (t + s) > 5000:
            continue
        out, worst = law(p, q, t, s)
        acc = sum(out)
        target = [p[i] * q[i] / Z for i in range(K)]
        tv = sum(abs(out[i] / acc - target[i]) for i in range(K)) / 2
        maxtv = max(maxtv, tv)
        assert tv == 0, (p, q, t, s, out)
        cases += 1
print(f"cases checked: {cases}; max exact TV to target: {maxtv}")

# Contrast: choosing a uniform matching edge without the leave-out correction is biased.
p = [F(1, 2), F(1, 4), F(1, 4)]; q = [F(1, 2), F(1, 2), F(0)]
Z = sum(a * b for a, b in zip(p, q))
num = [F(0)] * 3
for L in itertools.product(range(3), repeat=2):
    for R in itertools.product(range(3), repeat=2):
        pr = p[L[0]] * p[L[1]] * q[R[0]] * q[R[1]]
        edges = [(u, v) for u in range(2) for v in range(2) if L[u] == R[v]]
        for (u, v) in edges:
            num[L[u]] += pr * F(1, len(edges))
acc = sum(num)
tv_naive = sum(abs(num[i] / acc - p[i] * q[i] / Z) for i in range(3)) / 2
print(f"naive uniform-edge rule, t=s=2: TV to target = {tv_naive} ({float(tv_naive):.4f})")
