"""Exact rational stopping-tree experiment; all numerical outputs are per-instance rows."""
from fractions import Fraction as F
from math import comb
import json
import os
from pathlib import Path
import random


def stopping_tree(rng, height):
    """Positive transition weights sum to 16. A cut is decided before visiting children."""
    groups = []
    cut_depth = rng.randint(1, height)
    def visit(level, mass, group):
        cut = group is None and (level == cut_depth or (level > 0 and rng.randrange(7) == 0))
        if cut:
            group = len(groups)
            groups.append([F(0),F(0)])
        if level == height:
            v = F(rng.randrange(33),32)
            groups[group][0] += mass
            groups[group][1] += mass*v
            return
        n = rng.randint(2,4)
        edges = [0,*sorted(rng.sample(range(1,16), n-1)),16]
        for j in range(n):
            visit(level+1, mass*F(edges[j+1]-edges[j],16), group)
    visit(0,F(1),None)
    assert sum(a for a,_ in groups) == 1
    return [(a, s/a) for a,s in groups]


def transport(law, order_a, order_b):
    """Couple two discrete marginals by exact mass transport along two chosen orderings."""
    left = [[*law[i]] for i in order_a]
    right = [[*law[j]] for j in order_b]
    i = j = 0
    while i < len(left):
        w = min(left[i][0], right[j][0])
        yield w,left[i][1],right[j][1]
        left[i][0] -= w
        right[j][0] -= w
        i += left[i][0] == 0
        j += right[j][0] == 0
    assert j == len(right)


def check_one(index):
    seed = 819091 + index
    rng = random.Random(seed)
    height = rng.randint(2,6)
    law = stopping_tree(rng,height)
    p = sum(w*v for w,v in law)
    assert 0 < p < 1
    var = sum(w*(v-p)**2 for w,v in law)
    g = var/(p*(1-p))
    failed_value = sum(w*(1-v)*v for w,v in law)/(1-p)
    correct_value = sum(w*v*v for w,v in law)/p
    pair_failure = sum(w*(1-v)**2 for w,v in law)
    errors = {"T1": abs(failed_value-p*(1-g)), "T2": abs(correct_value-(p+(1-p)*g)),
              "T3": abs(pair_failure-(1-p)*(1-p*(1-g)))}
    # Count successful groups two ways: enumerate Bernoulli sibling outcomes and
    # use the factorial-moment estimator, integrating over every possible bank count.
    k = 8
    m = rng.randint(2,5)
    w,v = rng.choices(law, weights=[float(w) for w,_ in law], k=1)[0]
    pmf = [comb(k,s)*v**s*(1-v)**(k-s) for s in range(k+1)]
    phi = sum(pr*F(comb(k-s,m),comb(k,m)) for s,pr in enumerate(pmf))
    second = sum(pr*F(s*(s-1),k*(k-1)) for s,pr in enumerate(pmf))
    thirds = sum(pr*F(comb(s,3),comb(k,3)) for s,pr in enumerate(pmf))
    branching = sum(w*sum(comb(m,j)*x**j*(1-x)**(m-j) for j in range(1,m+1)) for w,x in law)
    errors["T4"] = max(abs(branching-(1-sum(w*(1-x)**m for w,x in law))),abs(phi-(1-v)**m))
    errors["U"] = max(abs(second-v*v),abs(thirds-v**3))
    successes = sum(rng.random() < v for _ in range(k))
    uerr = F(successes*(successes-1),k*(k-1))-v*v
    uvar = 4*v**3*(1-v)/k + 2*v**2*(1-v)**2/(k*(k-1))
    order_a = list(range(len(law)))
    order_b = list(order_a)
    rng.shuffle(order_a)
    rng.shuffle(order_b)
    coupling = list(transport(law, order_a, order_b))
    assert sum(w*x for w,x,y in coupling) == sum(w*y for w,x,y in coupling) == p
    covariance = sum(w*(x-p)*(y-p) for w,x,y in coupling)
    pass_two = sum(w*(x+(1-x)*y) for w,x,y in coupling)
    gain = pass_two - (1-(1-p)**2)
    errors["T5"] = abs(gain+covariance)
    survival = F(rng.randrange(1,16),16)
    t = rng.randint(0,height)
    hazard_p = survival**height
    resolved_var = survival**t * survival**(2*(height-t)) - hazard_p**2
    errors["T7"] = abs(resolved_var/(hazard_p*(1-hazard_p))-(survival**(-t)-1)/(survival**(-height)-1))
    return dict(index=index,seed=seed,depth=height,stopped_states=len(law),m=m,
                errors={key:str(x) for key,x in errors.items()},bound_violation=gain>var,
                u_error=float(uerr),u_variance=float(uvar))


if __name__ == "__main__":
    folder = Path(os.environ["RL_RUN_DIR"])
    with (folder/"rows.jsonl").open("w") as f:
        for index in range(2000):
            f.write(json.dumps(check_one(index))+"\n")
