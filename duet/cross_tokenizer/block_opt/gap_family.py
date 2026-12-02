"""Prop 9 family: T={a,b,a^k b}; draft strings a^k b and a b a^{k-1} (1/2 each);
target p(a)=p(a^k b)=1/2, p(a|a^j)=1 (j<k), p(b|a^k)=1. Block depth gamma=k+1.
Claim: OPT=(k+1)/2, layer-wise (lexicographic) = RBV = 1, so ratio 2/gamma."""
import sys
sys.path.insert(0, "..")
from explore_ratio import lexi
from lp_block import paths_upto, solve_lp, rbv
for k in [2, 3, 4]:
    long = "a" * k + "b"; T = ["a", "b", long]; L = k + 1; K = k + 1
    S = [long, "ab" + "a" * (k - 1)]; Q = [0.5, 0.5]
    paths = paths_upto(T, K, L)
    cond = {}
    for i in range(K):
        for y in paths[i]:
            st = "".join(y)
            if st == "":
                cond[y] = {"a": .5, "b": 0.0, long: .5}
            elif set(st) == {"a"} and len(st) < k:
                cond[y] = {"a": 1.0, "b": 0.0, long: 0.0}
            elif st == "a" * k:
                cond[y] = {"a": 0.0, "b": 1.0, long: 0.0}
            else:
                cond[y] = {"a": 1/3, "b": 1/3, long: 1/3}
    opt, lev = solve_lp(T, cond, S, Q, K, paths)
    print(f"k={k} gamma={K}: OPT={opt:.4f} (claim {(k+1)/2})  lexi={lexi(T, cond, S, Q, K, paths):.4f}  RBV={rbv(T, cond, S, Q, K):.4f}")
