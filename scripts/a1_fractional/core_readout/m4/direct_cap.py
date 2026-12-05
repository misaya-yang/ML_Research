"""Deterministic raw-call survival/fidelity of direct fractional rejection."""
import math

def direct_cap(p, k, beta, caps, gold=None):
    p = tuple(p)
    if k < 2 or not 0 < beta < 1 or not p or not all(x > 0 for x in p) or not math.isclose(sum(p), 1):
        raise ValueError('Need a positive probability vector, k >= 2 and 0 < beta < 1')
    caps = sorted(set(caps))
    B = max(caps)
    if caps[0] < 0:
        raise ValueError('Caps must be nonnegative')
    f = [0.]*(B+1)
    for t in range(2,min(B,k)+1):
        f[t] = math.fsum(x**(t-1)*(1-x) for x in p)
    coeff = [0.]*(B+1)
    a = 1.
    for j in range(1,B-k+1):
        coeff[k+j] = a
        f[k+j] = beta*a/j*math.fsum(x**k*(1-x)**j for x in p)
        a *= 1-beta/j
    renewal = [1.]*(B+1)
    for t in range(2,B+1):
        renewal[t] += math.fsum(f[v]*renewal[t-v] for v in range(2,t+1))
    acc = [0. if t<=k else coeff[t]*math.fsum(x**(k+1)*(1-x)**(t-k-1) for x in p) for t in range(B+1)]
    target = [x**(k+beta) for x in p]; z = sum(target)
    rmst = 0.
    out = {}
    for b in range(B+1):
        delivery = math.fsum(acc[t]*renewal[b-t] for t in range(k+1,b+1))
        if b in caps:
            mass = [math.fsum(coeff[t]*x**(k+1)*(1-x)**(t-k-1)*renewal[b-t]
                              for t in range(k+1,b+1)) for x in p]
            assert math.isclose(sum(mass),delivery,rel_tol=1e-12,abs_tol=1e-15)
            out[b] = dict(delivery=delivery, restricted_raw_mean=rmst,
                          conditional_tv=.5*sum(abs(v/delivery-q/z) for v,q in zip(mass,target)) if delivery else None,
                          conditional_head=max(mass)/delivery if delivery else None,
                          correct_and_delivered=mass[gold] if gold is not None else None)
        rmst += 1-delivery
    return out

if __name__=='__main__':
    p=[.40,.18,.15,.11,.08,.05,.03]
    checks=direct_cap(p,2,.75,[0,2,3,12,32],gold=0)
    assert checks[2]['restricted_raw_mean']==2 and checks[2]['delivery']==0
    assert math.isclose(checks[3]['delivery'],sum(x**3 for x in p))
    assert all(x['conditional_tv']==0 for x in direct_cap([1.0],2,.75,[3,12,32]).values())
    assert math.isclose(checks[12]['delivery'],.3762,abs_tol=.0001)
    for item in checks.items(): print(*item)
