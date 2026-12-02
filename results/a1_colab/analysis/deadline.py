"""Exact finite-deadline law of the collision-map CFTP used in the A100 comparison."""

from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
import json
from math import comb, factorial, prod
from pathlib import Path
import sys


def block_types(weights, k):
    # weight/total**length is the mass of all raw tapes for this map and length.
    s = len(weights)
    totals = Counter()
    for winner in range(s):
        others = [j for j in range(s) if j != winner]
        for counts in product(range(k), repeat=s-1):
            multiplicities = dict(zip(others, counts))
            length = k + sum(counts)
            orders = factorial(length-1) // (factorial(k-1)*prod(factorial(a) for a in counts))
            mass = orders * weights[winner]**k * prod(weights[j]**a for j,a in multiplicities.items())
            # One extra state represents every label outside the true finite support.
            mapping = tuple(j if multiplicities.get(j, 0) else winner for j in range(s+1))
            totals[length, mapping] += mass
    return totals


def cftp_deadlines(weights, k, limit):
    base, s = sum(weights), len(weights)
    blocks = block_types(weights, k)
    assert sum(F(v,base**n) for (n,_), v in blocks.items()) == 1
    states = [defaultdict(int) for _ in range(limit+1)]
    states[0][tuple(range(s+1))] = 1
    hits = [[0]*s for _ in range(limit+1)]
    for used, frontier in enumerate(states):
        for previous, old_weight in frontier.items():
            for (n, mapping), weight in blocks.items():
                when = used+n
                if when > limit:
                    continue
                new = tuple(previous[j] for j in mapping)
                if len(set(new)) == 1:
                    hits[when][new[0]] += old_weight*weight
                else:
                    states[when][new] += old_weight*weight
    cumulative = [F(0)]*s
    result = []
    for n, outcomes in enumerate(hits):
        cumulative = [x+F(c,base**n) for x,c in zip(cumulative,outcomes)]
        result.append(tuple(cumulative))
    return result


def analytic(p, k):
    # First two nonconstant blocks can complete at 2k+2. Each has one exception.
    sk = sum(x**k for x in p)
    sk1 = sum(x**(k+1) for x in p)
    s2 = sum(x*x for x in p)
    first_one_extra = k*(sk-sk1)
    first_two_extra = comb(k+1,2)*sum(
        x**k*((1-x)**2-(s2-x*x if k == 2 else 0)) for x in p
    )
    h = [(1-x)*(sk-x**k)-(sk1-x**(k+1)) for x in p]
    gamma = sum(x*b for x,b in zip(p,h))
    return tuple(x**k*(1+first_one_extra+first_two_extra+k*k*(gamma-x*b)) for x,b in zip(p,h))


def raw_replay(tape, k):
    outer = None
    seen = Counter()
    for symbol in tape:
        seen[symbol] += 1
        if seen[symbol] < k:
            continue
        # Reproduce the implementation's exception/default representation.
        if outer is None:
            default = symbol
            images = {j:j for j in seen if j != symbol}
        else:
            before, exceptions = outer
            default = exceptions.get(symbol, before)
            images = {j:exceptions.get(j,before) for j in seen if j!=symbol
                      and exceptions.get(j,before)!=default}
        if not images:
            return default
        outer = (default, images)
        seen = Counter()
    return None


def summarize(mass, p, k):
    completion = sum(mass)
    pi = tuple(x**k/sum(y**k for y in p) for x in p)
    if not completion:
        return {"completed":"0"}
    observed = [x/completion for x in mass]
    tv = sum(abs(a-b) for a,b in zip(pi,observed))/2
    return {"completed":str(completion),"target":[str(x) for x in pi],
            "conditional":[str(x) for x in observed],"tv":str(tv),
            "tv_percentage_points":float(100*tv)}


def main():
    output = Path(sys.argv[1])
    arms = []
    for weights in ((3,2,1),(2,1),(1,1,1),(4,3,2,1)):
        p = tuple(F(x,sum(weights)) for x in weights)
        for k in (2,3,4,8):
            laws = cftp_deadlines(weights,k,32)
            endpoint = 2*k+2
            exact = analytic(p,k)
            assert laws[endpoint] == exact
            assert all(summarize(laws[t],p,k).get("tv","0")=="0" for t in range(endpoint))
            if len(weights)<=2 or len(set(weights))==1:
                assert all(summarize(row,p,k).get("tv","0")=="0" for row in laws)
            if len(p)==3:
                d=prod(p)
                sk1=sum(x**(k-1) for x in p)
                ratios=[v/x**k - k*k*d*(sk1+x**(k-1)) for v,x in zip(exact,p)]
                assert len(set(ratios))==1
            if k==2 and len(weights)==3:
                hits=Counter()
                for tape in product(range(3),repeat=endpoint):
                    outcome=raw_replay(tape,k)
                    if outcome is not None:
                        hits[outcome]+=prod(weights[x] for x in tape)
                assert tuple(F(hits[i],sum(weights)**endpoint) for i in range(3))==exact
            arms.append({"integer_weights":weights,"k":k,
                         "first_possible_bias_at":endpoint,
                         "at_boundary":summarize(exact,p,k),
                         "at32":summarize(laws[32],p,k)})
    with output.open("x") as stream:
        json.dump(arms,stream,indent=2)
        stream.write("\n")
    print(json.dumps([{k:v for k,v in row.items() if k in ("k","integer_weights")} |
                       {"tv_at_boundary_pp":row["at_boundary"]["tv_percentage_points"],
                        "tv_at_32_pp":row["at32"]["tv_percentage_points"]} for row in arms]))


if __name__ == "__main__":
    main()
