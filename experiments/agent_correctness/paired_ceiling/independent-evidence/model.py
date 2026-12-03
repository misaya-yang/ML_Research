"""Unlabelled external directions. All numerical witnesses use rational arithmetic."""

from fractions import Fraction as F
from itertools import combinations, product
from math import comb, isqrt, prod
import json


I = {F(19,40): F(16,17), F(-4,5): F(1,17)}
II = {F(3,5): F(9,13), F(-1,20): F(4,13)}
RADII = [F(i,6) for i in range(1,6)]
MASSES = [F(n,16) for n in (1,4,6,4,1)]


def moment(law, degree):
    return sum(w*x**degree for x,w in law.items())


def likelihood(x, observations):
    return prod(((1+x*z)/2 for z in observations), start=F(1))


def outcome(law, observations):
    plus = sum(w*likelihood(x,observations) for x,w in law.items() if x>0)
    minus = sum(w*likelihood(x,observations) for x,w in law.items() if x<0)
    return plus+minus, plus-minus


def calibration_moments(rows, order):
    """One equal-weight row per task in a given stratum. Each entry is M times an external reply."""
    if not rows or order<1:
        raise ValueError("need a nonempty independent calibration cohort and positive moment order")
    values=[F(1)]
    for j in range(1,order+1):
        subtotal=F(0)
        for row in rows:
            if len(row)<order or any(z not in (-1,1) for z in row):
                raise ValueError("missing or malformed external replies; cannot silently drop tasks")
            subtotal+=F(sum(prod(s) for s in combinations(row,j)),comb(len(row),j))
        values.append(subtotal/len(rows))
    return values


def choose(law, majority, external):
    """Bayes submission direction. majority and external contain only visible signs."""
    if majority not in (-1,1) or any(w not in (-1,1) for w in external):
        raise ValueError("directions must be signs")
    _, signed = outcome(law, tuple(majority*w for w in external))
    return majority if signed>=0 else -majority


def roots_from_moments(m1,m2,m3):
    var = m2-m1*m1
    if var<=0:
        raise ValueError("two distinct occupied components required")
    s = (m3-m1*m2)/var
    t = s*m1-m2
    return s,t


def rational_model(m1,m2,m3):
    """Exact reconstruction on the rational examples. For real moments take the ordinary square root."""
    s,t = roots_from_moments(m1,m2,m3)
    square = s*s-4*t
    if square<0:
        raise ValueError("negative root discriminant")
    root = F(isqrt(square.numerator), isqrt(square.denominator))
    if root*root!=square:
        raise ValueError("roots are not rational; use fit_model for real moments")
    u,v=(s+root)/2,(s-root)/2
    p=(m1-v)/(u-v)
    if not (0<u<=1 and -1<=v<0 and 0<p<1):
        raise ValueError("no oriented, nondegenerate two-state law")
    return {u:p,v:1-p}


def fit_model(m1,m2,m3):
    from math import sqrt
    s,t=roots_from_moments(float(m1),float(m2),float(m3))
    u,v=(s+sqrt(s*s-4*t))/2,(s-sqrt(s*s-4*t))/2
    p=(m1-v)/(u-v)
    if not (0<u<=1 and -1<=v<0 and 0<p<1):
        raise ValueError("moments outside the oriented two-state model")
    return {u:p,v:1-p}


def both_disagree_from_two(mu, sigma, gamma, self_at_least_fair=False):
    """Exact decision set given mean, positive square root of variance and orientation margin."""
    if not (-1<=mu<=1 and 0<gamma<=1 and sigma>=0):
        raise ValueError("invalid signed moments or support")
    if not sigma:
        if abs(mu)<gamma:
            raise ValueError("constant propensity outside allowed support")
        if mu==1:
            return {"action":"unreachable_pattern"}
        if self_at_least_fair and mu<0:
            raise ValueError("known orientation conflicts with a fair-or-better incumbent")
        return {"action":"keep" if mu>0 else "flip"}
    if abs(mu)==1:
        raise ValueError("a boundary mean must have zero variance")
    low=max(sigma/(1+mu),(gamma-mu)/sigma)
    high=(1-mu)/sigma
    if gamma+mu>0:
        high=min(high,sigma/(gamma+mu))
    if self_at_least_fair:
        high=min(high,F(1))
    if low>high:
        raise ValueError("no admissible oriented two-state mixture")
    boundary=(1-mu-sigma)/(1-mu+sigma)
    if low==high==boundary:
        action="tie"
    elif high<=boundary:
        action="keep"
    elif low>=boundary:
        action="flip"
    else:
        action="undetermined"
    return {"ratio_range":[low,high],"boundary":boundary,"action":action}


def labelled_checks(swap):
    """Global mixed products of vote correctness and external correctness."""
    def joint(k,j):
        total=F(0)
        for i,(r,mass) in enumerate(zip(RADII,MASSES)):
            law = (I,II)[(i+swap)%2]
            for x,w in law.items():
                sign=1 if x>0 else -1
                total += mass*w*(r*sign)**k*abs(x)**j
        return total
    return joint


def test_two_view_worlds():
    obs = list(product((-1,1),repeat=2))
    differing = [z for z in obs if choose(I,1,z)!=choose(II,1,z)]
    assert differing==[(-1,-1)]
    for z in obs:
        assert outcome(I,z)[0]==outcome(II,z)[0]
    pooled = [labelled_checks(s) for s in (0,1)]
    for k in range(4):
        for j in range(8):
            assert pooled[0](k,j)==pooled[1](k,j)
    a,b,m,c=(pooled[0](1,0),pooled[0](2,0),pooled[0](3,0),pooled[0](0,1))
    h=3*(c-pooled[0](2,1))/4
    d1=outcome(I,(-1,-1))[1]
    d2=-outcome(II,(-1,-1))[1]
    assert (d1,d2)==(F(117,6800),F(297,5200))
    self_acc=(I[max(I)]+II[max(II)])/2
    known=self_acc+d2/2
    majority=known-d1/2
    # Compute Bayes on the equal-world prior from the joint binary outcomes.
    mixture={x:w/2 for law in (I,II) for x,w in law.items()}
    value=(1+sum(abs(outcome(mixture,z)[1]) for z in obs))/2
    assert value==majority
    for law in (I,II):
        assert rational_model(*(moment(law,k) for k in (1,2,3)))==law
    ambiguous=both_disagree_from_two(F(2,5),F(3,10),F(1,20),True)
    identified=both_disagree_from_two(F(0),F(1,2),F(1,4),True)
    assert ambiguous["action"]=="undetermined" and identified["action"]=="flip"
    return {"radius":RADII,"radius_masses":MASSES,"global_labelled_calibrations":{"a":a,"b":b,"m":m,"c":c,"h":h},
            "first_three_products":{"I":[moment(I,k) for k in (1,2,3)],"II":[moment(II,k) for k in (1,2,3)]},
            "five_self_three_external_product_world_A_minus_B":pooled[0](5,3)-pooled[1](5,3),
            "signed_mass_both_disagree":{"I":d1,"II":-d2},"two_views_known_world":known,
            "two_views_unknown_world_minimax":majority,"self_alone":self_acc,
            "unrecoverable_accuracy_difference_with_two_calibration_views":d1/2,
            "two_moments_decision_examples":{"ambiguous":ambiguous,"identified_without_parameters":identified}}


def misspecification():
    low,high=F(-1,8),F(3,8)
    fitted={low:F(1,2),high:F(1,2)}
    heterogeneous={F(-3,8):F(1,8),F(1,8):F(6,8),F(5,8):F(1,8)}
    z=(-1,-1)
    s,t=roots_from_moments(*(moment(fitted,k) for k in (1,2,3)))
    assert all(moment(fitted,k)==moment(heterogeneous,k) for k in range(4))
    residual=moment(heterogeneous,4)-s*moment(heterogeneous,3)+t*moment(heterogeneous,2)
    assert residual==sum(w*((x-low)*(x-high))**2 for x,w in heterogeneous.items())==F(3,256)
    d0,d1=outcome(fitted,z)[1],outcome(heterogeneous,z)[1]
    assert (d0,d1)==(F(-7,64),F(91,1024))
    eps=F(1,16)
    upper=d0+63*eps*residual
    actual=(1-eps)*d0+eps*d1
    assert actual<=upper<0
    return {"common_first_three_products":[moment(fitted,k) for k in (1,2,3)],
            "two_state_signed_mass":d0,"heterogeneous_signed_mass":d1,"fourth_residual":residual,
            "mixture_flips_at":-d0/(d1-d0),"certificate_residual_cutoff":-d0/63,
            "one_sixteenth_mixture":{"residual":eps*residual,"certificate_upper":upper,"actual":actual}}


def finite_order_example(k):
    """Two rational populations with k matching moments and opposite actions on k negative replies."""
    if k<2:
        raise ValueError("k must be at least two")
    nodes=[F(-3,4)]+[F(1,4)+F(i+1,2*(k+2)) for i in range(k+1)]
    signed=[1/prod((x-y for y in nodes if y!=x),start=F(1)) for x in nodes]
    norm=sum(v for v in signed if v>0)
    laws=[{x:sign*v/norm for x,v in zip(nodes,signed) if sign*v>0} for sign in (1,-1)]
    obs=(-1,)*k
    midpoint=sum(outcome(l,obs)[1] for l in laws)/2
    common=nodes[0] if midpoint>0 else nodes[-1]
    offset=likelihood(common,obs)*(1 if common>0 else -1)
    epsilon=midpoint/(midpoint-offset) if midpoint else F(0)
    for law in laws:
        for x in list(law):
            law[x]*=1-epsilon
        law[common]=law.get(common,0)+epsilon
    # Give both laws both signs even if one initial divided-difference rule
    # had only positive nodes. This common component has zero signed target mass.
    fp=likelihood(nodes[-1],obs)
    fn=-likelihood(nodes[0],obs)
    pos=-fn/(fp-fn)
    for law in laws:
        for x in list(law):
            law[x]*=F(3,4)
        law[nodes[-1]]=law.get(nodes[-1],0)+pos/4
        law[nodes[0]]=law.get(nodes[0],0)+(1-pos)/4
    assert all(moment(laws[0],j)==moment(laws[1],j) for j in range(k+1))
    left,right=[outcome(l,obs)[1] for l in laws]
    assert left==-right and left!=0
    return {"views":k,"external_correctness_advantage_lower_bound":F(1,4),"opposite_signed_mass_magnitude":abs(left)}


def copied_record():
    # A single imperfect physical record is copied four times. The fourth
    # residual vanishes although the oriented two-state interpretation is false.
    self_accuracy,external_accuracy=F(4,5),F(7,10)
    m1=(2*self_accuracy-1)*(2*external_accuracy-1)
    fit=rational_model(m1,F(1),m1)
    assert set(fit)=={-1,1} and moment(fit,4)==1
    achieved=F(0)
    for y,py in ((1,self_accuracy),(-1,1-self_accuracy)):
        for v,pv in ((1,external_accuracy),(-1,1-external_accuracy)):
            z=y*v
            chosen=choose(fit,1,(z,z))
            achieved+=py*pv*(chosen==y)
    assert achieved==external_accuracy
    return {"moments":[m1,1,m1,1],"fourth_residual":0,"inferred_external_accuracy":1,
            "actual_submission_accuracy":achieved,"actual_incumbent_accuracy":self_accuracy}


if __name__=="__main__":
    result={"homogeneous":test_two_view_worlds(),"heterogeneity":misspecification(),
            "finite_order_examples":[finite_order_example(k) for k in (2,3,4,5,6)],
            "copied_source_counterexample":copied_record()}
    print(json.dumps(result,default=str,sort_keys=True,indent=2))
