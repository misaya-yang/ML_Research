import sys, pickle, numpy as np
sys.path.insert(0, ".."); sys.path.insert(0, "../block_opt")
from explore_ratio import build, lexi
from lp_block import solve_lp, greedy_tok, pc
from scipy.optimize import linprog
T, cond, S, Q, K, paths, cur = pickle.load(open(sys.argv[1], "rb"))
var, A, b = build(T, cond, S, Q, K, paths)
r = linprog(-np.ones(len(var)), A_ub=A, b_ub=b, bounds=(0, None), method="highs")
x = r.x
lev = [0]*(K+1)
for (i, y, j), k in var.items(): lev[i] += x[k]
print("OPT", -r.fun, "levels", [round(v, 4) for v in lev[1:]])
print("lexi", lexi(T, cond, S, Q, K, paths))
# which strings use branches in OPT
for j, s in enumerate(S):
    if Q[j] < 1e-3: continue
    g = tuple(greedy_tok(s, T))
    use = [(i, y, round(x[k], 4)) for (i, y, jj), k in var.items() if jj == j and x[k] > 1e-5]
    br = [(i, y, v) for (i, y, v) in use if tuple(g[:i]) != y]
    if br: print(s, round(Q[j], 4), "spine", g, "branch use", br)
