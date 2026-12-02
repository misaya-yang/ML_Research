import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lp_block import *
rng = np.random.default_rng(1)
# sanity: homogeneous single-char vocab, LP should equal Sun (rbv)
L, K = 3, 3
S = strings(L)
T = list(ALPHA)
worst = 0
for _ in range(30):
    paths = paths_upto(T, K, L)
    cond = make_target(T, paths, K, rng)
    Q = rng.dirichlet(np.ones(len(S)) * 0.5)
    lp, lev = solve_lp(T, cond, S, Q, K, paths)
    worst = max(worst, abs(lp - rbv(T, cond, S, Q, K)))
print("homogeneous: max |LP - Sun| =", worst)
# Sun's example: Mb=(1/3,2/3) for A,B ; Ms=(2/3,1/3), gamma=2 -> 11/9
T = ["a", "b"]; S = strings(2); K = 2
paths = paths_upto(T, K, 2)
cond = {y: {"a": 1/3, "b": 2/3} for k in range(K) for y in paths[k]}
qa = {"a": 2/3, "b": 1/3}
Q = np.array([qa[s[0]] * qa[s[1]] for s in S])
print("Sun example LP:", solve_lp(T, cond, S, Q, K, paths)[0], " 11/9 =", 11/9,
      " sum alpha*_k:", sum(alpha_k_star(T, cond, S, Q, k, paths) for k in (1, 2)))
