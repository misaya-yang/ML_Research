"""Bound a specific decision using four external views per independent calibration task."""

from fractions import Fraction as F
from itertools import combinations, product
from math import comb, isqrt, log, prod, sqrt
import json

from model import moment, outcome


def add(p,q):
    return [(p[i] if i<len(p) else 0)+(q[i] if i<len(q) else 0) for i in range(max(len(p),len(q)))]


def mul(p,q):
    r=[F(0)]*(len(p)+len(q)-1)
    for i,a in enumerate(p):
        for j,b in enumerate(q):
            r[i+j]+=a*b
    return r


def val(p,x):
    return sum(b*x**j for j,b in enumerate(p))


def envelopes(u,v,gamma,obs):
    """For up to two test-time replies return quartic lower/upper polynomials."""
    if not (0<gamma<=min(u,-v) and -1<=v<0<u<=1 and len(obs)<=2 and all(z in (-1,1) for z in obs)):
        raise ValueError("infeasible signed support or observations")
    q=[F(1)]
    for z in obs:
        q=mul(q,[F(1,2),F(z,2)])
    dq=[j*q[j] for j in range(1,len(q))]
    a=-2*val(q,v)/(v-u)**2
    b=(-2*val(dq,v)-2*(v-u)*a)/(v-u)**2
    c=2*val(q,u)/(u-v)**2
    g=add(q,mul(mul([-u,1],[-u,1]),[a-b*v,b]))
    p=mul([-u,1],[-v,1])
    p2=mul(p,p)
    extrema=[]
    for left,right,root,constant in ((gamma,1,v,a),(-1,-gamma,u,c)):
        points={left,right}
        if b and left<=root-2*constant/b<=right:
            points.add(root-2*constant/b)
        extrema.extend(-(constant+b*(x-root))/(x-root)**2 for x in points)
    low,high=min(extrema),max(extrema)
    return {"lower":add(g,[low*x for x in p2]),"upper":add(g,[high*x for x in p2]),
            "coefficient_range":(low,high),"interpolant":g,"residual_polynomial":p2}


def estimate(row,coeff):
    """Unbiased expectation of a quartic from four distinct conditional-iid signs."""
    if len(row)!=4 or any(z not in (-1,1) for z in row):
        raise ValueError("a row must contain four external directions relative to the same incumbent")
    return sum(a*F(sum(prod(s) for s in combinations(row,j)),comb(4,j)) for j,a in enumerate(coeff))


def population_interval(u,v,gamma,obs,moments):
    if len(moments)!=5 or moments[0]!=1:
        raise ValueError("need moments zero through four")
    e=envelopes(u,v,gamma,obs)
    return [sum(a*b for a,b in zip(e[side],moments)) for side in ("lower","upper")]


def sampled_interval(u,v,gamma,obs,rows,alpha):
    """Fixed/split-fitted nodes, people independent within a prechosen stratum and pattern."""
    if not rows or not 0<alpha<1:
        raise ValueError("empty sample or invalid error level")
    e=envelopes(u,v,gamma,obs)
    out=[]
    for side,sign in (("lower",-1),("upper",1)):
        c=e[side]
        vals=[estimate(row,c) for row in product((-1,1),repeat=4)]
        width=float(max(vals)-min(vals))*sqrt(log(2/alpha)/(2*len(rows)))
        mean=sum(estimate(row,c) for row in rows)/len(rows)
        out.append(float(mean)+sign*width)
    return out


def decision(interval):
    """None means no certified override; retain the precommitted ordinary selector."""
    lo,hi=interval
    if lo>0:
        return "keep_incumbent"
    if hi<0:
        return "flip_incumbent"
    return None


def checks():
    u,v,gamma=F(3,8),F(-1,8),F(1,8)
    o={v:F(1,2),u:F(1,2)}
    e={F(-3,8):F(1,8),F(1,8):F(6,8),F(5,8):F(1,8)}
    eps=F(1,16)
    full={k:(1-eps)*o.get(k,0)+eps*e.get(k,0) for k in o.keys()|e.keys()}
    moment_list=[moment(full,k) for k in range(5)]
    env=envelopes(u,v,gamma,(-1,-1))
    interval=population_interval(u,v,gamma,(-1,-1),moment_list)
    assert env["coefficient_range"][1]==63 and interval[1]==F(-259,4096)
    for test in [(),(-1,),(1,-1),(-1,-1),(1,1)]:
        poly=envelopes(u,v,gamma,test)
        for x in (F(i,64) for i in range(-64,65) if abs(i)>=8):
            target=outcome({x:F(1)},test)[1]
            assert val(poly["lower"],x)<=target<=val(poly["upper"],x)
        for side in ("upper","lower"):
            actual=sum(estimate(row,poly[side])*outcome(full,row)[0] for row in product((-1,1),repeat=4))
            assert actual==sum(x*y for x,y in zip(poly[side],moment_list))
    values=[estimate(row,env["upper"]) for row in product((-1,1),repeat=4)]
    width=max(values)-min(values)
    # Swap these two mixing laws between the two equal-mass sets of radii.
    # A -- target has the same likelihood. Guessing its Bayes action requires
    # distinguishing the worlds. The training tasks supply four views each.
    def chisq(first,second):
        total=F(0)
        for row in product((-1,1),repeat=4):
            a,b=[outcome(law,row)[0] for law in (first,second)]
            total+=(a-b)**2/b
        return total
    chi=(chisq(full,e)+chisq(e,full))/2
    tv_squared_upper=((1+chi)**40-1)/4
    scale=10**8
    tv_upper=F(isqrt((tv_squared_upper.numerator*scale**2)//tv_squared_upper.denominator)+1,scale)
    assert tv_upper**2>=tv_squared_upper and tv_upper<1
    return {"population_interval_at_one_sixteenth_heterogeneity":interval,"decision":decision(interval),
            "pointwise_correction_range":env["coefficient_range"],"per_task_upper_statistic_range":width,
            "two_sided_95pct_upper_halfwidth_at_40":float(width)*sqrt(log(40)/80),
            "opposite_action_worlds_4view_chi_square_per_training_task":chi,
            "equal_prior_action_identification_success_upper_40":(1+tv_upper)/2,
            "finite_sample_method":"one simultaneous bound for a fixed pattern; nodes fixed independently"}


if __name__=="__main__":
    print(json.dumps(checks(),default=str,sort_keys=True,indent=2))
