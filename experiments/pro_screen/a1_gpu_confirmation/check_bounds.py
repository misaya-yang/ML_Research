"""Cross-check numerical cost bounds against exact rational tiny-support laws."""

from fractions import Fraction as F
import json
import math

from baseline_bounds import MICRO, OUT, certificates
from asymmetric import three_by_two_costs
import numpy as np


def prefix_cost(x, y, generic):
    z = x*y + (1-x)*(1-y)
    survival, bill = F(1), F(0)
    # A nonnegative prefix of the true mean already dominates the proposed
    # certificate in the cases below. Compute every small-batch success exactly.
    for t in (1, 2, 4, 8, 16, 32):
        bill += 2*t*survival
        if t == 32 or not survival:
            break
        n = t-1
        p_counts = [math.comb(n,i)*x**i*(1-x)**(n-i) for i in range(t)]
        q_counts = [math.comb(n,j)*y**j*(1-y)**(n-j) for j in range(t)]
        reciprocal = F(0)
        for i,p in enumerate(p_counts):
            for j,q in enumerate(q_counts):
                remaining = i*j + (n-i)*(n-j)
                increment = 2*t-1 if generic else 1+max(i+j,2*n-i-j)
                reciprocal += p*q/(remaining+increment)
        survival *= 1-t*t*z*reciprocal
    return bill


def main():
    records = []
    for x,y in ((F(1),F(1)), (F(3,4),F(1,4)), (F(1),F(1,4)),
                (F(1,8),F(7,8)), (F(3,8),F(5,8)), (F(255,256),F(127,128))):
        p,q = (x,1-x),(y,1-y)
        def moment(a,b):
            return sum(v**a*w**b for v,w in zip(p,q))
        z = moment(1,1)
        fixed = three_by_two_costs(*(moment(a,b) for a,b in ((1,1),(2,0),(0,2),(2,1),(1,2),(2,2))))
        s = sum(((v+w)/2)**2 for v,w in zip(p,q))
        marked_true = 2*(3-s)/z
        bounds = certificates(np.asarray(p,dtype="float64"),np.asarray(q,dtype="float64"))
        assert F(bounds["routed_upper_micro"],MICRO) >= fixed["routed"]
        assert F(bounds["marked_lower_micro"],MICRO) <= marked_true
        for generic, key in ((False,"growing_joint_lower_micro"),(True,"growing_generic_lower_micro")):
            assert F(bounds[key],MICRO) <= prefix_cost(x,y,generic)
        records.append({"p0":str(x),"q0":str(y),"exact_routed":str(fixed["routed"]),
                        "exact_marked":str(marked_true),**bounds})
    (OUT/"bound_checks.json").write_text(json.dumps(records,indent=2)+"\n")
    print(f"{len(records)} exact rational baseline checks passed")


if __name__ == "__main__":
    main()
