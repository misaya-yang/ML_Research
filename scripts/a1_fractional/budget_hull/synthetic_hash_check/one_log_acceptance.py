#!/usr/bin/env python3
"""External, CPU-only receipt for the public draw-only one-log audit reference.

The input distribution lives only in this test harness. Proven-law smoke tests
predeclare their trial count and require zero censoring; not proofs. Explicit
private-function fixtures control calendars only for white-box charge/alias tests.
"""
import argparse
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import sys
from itertools import product
from scipy.stats import chi2

DEFAULT=Path(__file__).with_name('universal_one_log_reference.py')

def load(path):
    spec=importlib.util.spec_from_file_location('independent_sampler_under_test',path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod

class Opaque:
    __slots__=('key',)
    def __init__(self,key):self.key=key
    def __hash__(self):return 7  # deliberately conflate native Python hash table positions
    def __eq__(self,v):return type(v) is Opaque and v.key==self.key
    def __lt__(self,v):raise AssertionError('ordered secret source labels')
    def __int__(self):raise AssertionError('decoded source label')
    def __str__(self):raise AssertionError('converted source label')
    def __repr__(self):raise AssertionError('formatted source label')
    def __bool__(self):raise AssertionError('tested label as a sentinel')

class MarkerFailure(Exception): pass
class SeedTape:
    """A callable is the only source argument; copied returned labels keep equality."""
    def __init__(self,gen,break_at=None):
        self._next=gen
        self.counts=Counter()
        self.history=[]
        self.attempts=0
        self.break_at=break_at
    def __call__(self):
        self.attempts+=1
        if self.attempts==self.break_at:raise MarkerFailure('source injected failure')
        x=self._next()
        if type(x) is Opaque:x=Opaque(x.key)
        self.history.append(x);self.counts[x]+=1
        return x

def scripted(prefix,tail=None,break_at=None):
    src=iter(prefix)
    # An explicitly supplied infinite tail avoids use of a sentinel as a label.
    return SeedTape(lambda:next(src) if tail is None else next(src,tail[0]),break_at)

def categorical(seed,labels,weights):
    r=random.Random(seed)
    def one():return r.choices(labels,weights,k=1)[0]
    return SeedTape(one)

def call(mod,src,a,m,seed,cap=100000,**limits):
    result=mod.sample_group(src,a,m,random.Random(seed),limits=mod.AuditLimits(max_draws=cap,**limits))
    assert result.raw==len(src.history)==src.attempts==sum(result.stages.values())
    assert all(type(v) is int and v>0 for v in result.stages.values())
    if result.outputs is None:
        assert result.termination != 'complete'
        if result.termination=='raw_cap':assert result.raw==cap
    else:
        assert result.termination=='complete' and type(result.outputs) is tuple and len(result.outputs)==m
        for x, mult in Counter(result.outputs).items():
            # Necessary pathwise universal exactness condition, not sufficient.
            assert src.counts[x]>=math.ceil(Fraction.from_float(a)*mult),(a,mult,src.counts[x])
    return result

def test_retry_and_billing(mod):
    aa,bb=Opaque(1),Opaque(2)
    raw=[aa,aa,aa,bb,aa,aa,None,None,aa,aa,-1,-1,-1,-1,-1,-1]
    # Independent expected first gate failure: two integer randrange calls, then the Wald coin.
    def fails(seed):
        r=random.Random(random.Random(seed).getrandbits(128))
        r.randrange(2);r.randrange(2);r.randrange(2)
        return r.random()<.75
    seed=next(s for s in range(20) if fails(s))
    one=call(mod,scripted(raw),2.75,1,seed)
    assert one.outputs==(-1,) and one.single_wald_attempts==2 and not one.cycles
    assert one.raw==16 and one.stages=={'wald_integer_collision':6,'wald_integer_batch':6,'wald_power_coin':4}
    packet=[None,None,aa,aa,aa,bb,aa,aa,-1,-1,-1,-1]
    j,full=next((seed,r) for seed in range(30) if (r:=call(mod,scripted(packet,(-1,)),2.75,2,seed)).stages.get('phase2_marks',0)>0)
    assert full.cycles[0].collision_t==2 and full.cycles[0].wald_attempts==1
    assert full.outputs==(-1,-1)
    assert full.cycles[0].virtual_width==((2+2)*2*1)**full.cycles[0].width_power
    cuts=sorted(set([1,3,5,7,10,11,12,full.raw-1]))
    for cut in cuts:
        r=call(mod,scripted(packet,(-1,)),2.75,2,j,cap=cut)
        assert r.outputs is None and r.termination=='raw_cap'
    r=call(mod,scripted(packet,(-1,)),2.75,2,j,cap=full.raw)
    assert r==full
    # External failure is not an iid abstention: propagated without retry or translation.
    for ix in [1,8,13,full.raw]:
        q=scripted(packet,(-1,),break_at=ix)
        try:
            mod.sample_group(q,2.75,2,random.Random(j))
        except MarkerFailure:
            assert q.attempts==ix and len(q.history)==ix-1
        else:
            raise AssertionError('swallowed external draw failure')
    return dict(single_seed=seed,single_attempts=one.single_wald_attempts,
                packet_seed=j,packet_draws=full.raw,packet_cycles=len(full.cycles),
                cuts=cuts,stage_counts=full.stages,external_failure_checks=4)

class Numbers:
    def __init__(self,v):self.values=iter(v)
    def random(self):return next(self.values)

class Clock(Numbers):
    def __init__(self,arr):
        v=[-math.expm1(-(y-x)) for x,y in zip([0.]+arr[:-1],arr)]
        super().__init__(v)

class Calendar:
    def __init__(self,star,priv):
        self.star=star;self.priv=priv;self.t={};self.steps=[]
    def count(self,j,t):
        old=self.t.setdefault(j,0.)
        assert t>=old
        self.t[j]=t;self.steps.append((j,t))
        return bisect_right(self.priv.get(j,()),t)-bisect_right(self.priv.get(j,()),old)

def test_fixed_calendars(mod):
    limits=mod.AuditLimits()
    # First raw timestamp is strictly after virtual all-zero completion:
    # zero bill, zero target labels fetched, zero touched state.
    empty=scripted([])
    assert mod._mask(mod._Bill(empty,limits),lambda x:0,1,.5,1,Calendar(1.,{}),Clock([1.2]),random.Random(9))==([],0,1)
    assert empty.attempts==0
    # Both buckets already passed their own private endpoint before their
    # first raw mark. Both in-window marks are paid; first beyond star is not.
    src=scripted([None,-1]); B=mod._Bill(src,limits)
    C=Calendar(1.,{0:[.1,.2],1:[.1,.2]})
    assert mod._mask(B,lambda x:0 if x is None else 1,1,.5,1,C,Clock([.35,.96,1.10]),random.Random(12))==([],2,1)
    assert B.raw==src.attempts==2 and B.stages=={'phase1_marks':2}
    # A first real1 at .1 interrupts the pure-zero prefix. At S*=1
    # bucket0 still needs a fractional success after its three private zeros.
    # First later matching1 fails that subgate; next three finish a positive.
    # A new bucket touched after S* is still billed but cannot be reopened.
    src=scripted([None,-1,None,None,None,None]);B=mod._Bill(src,limits)
    C=Calendar(1.,{0:[.2,.45,.8],1:[.2,.3,1.]})
    seed=next(i for i in range(50) if random.Random(random.Random(i).getrandbits(128)).random()<.5)
    assert mod._mask(B,lambda x:0 if x is None else 1,2,.5,1,C,Clock([.1,1.1,1.15,1.2,1.3,1.4,2.1]),random.Random(seed))==([(0,0)],1,2)
    assert B.raw==src.attempts==6 and B.stages=={'phase1_marks':6}
    return {'no_lookahead_calls':0,'inside_checkpoint_billed':2,'extension_billed':6}

def test_verify_alias_order(mod):
    aa,bb=Opaque(1),Opaque(2)
    src=scripted([None,aa,aa,aa,-1,bb,-1,-1,-1,None,None,None])
    bill=mod._Bill(src,mod.AuditLimits())
    # bin0: row0 fails at its integer comparison. Return archived row1=-1,
    # row3=None through same queue. Bin1's row2=aa finishes first (time order invalid).
    rows=[(0,0),(1,0),(2,1),(3,0)]
    got=mod._verify(bill,lambda x: 1 if x==aa else 2 if x==bb else 0,rows,2,.75,Numbers([]))
    assert got==(-1,aa,None) and bill.raw==12 and bill.stages=={'phase2_marks':12}
    fsrc=scripted([None,-1,-1,-1]); fB=mod._Bill(fsrc,mod.AuditLimits())
    got=mod._verify(fB,lambda x:0,[(0,0),(1,0)],1,.5,Numbers([.1]))
    assert got==(-1,) and fsrc.attempts==4
    return {'aliased_integer_mismatch_rows_dropped':1,'aliased_fractional_failure_rows_dropped':1,
            'phase2_ordered_outputs_with_sentinels':3,'physical_marks_cases':[12,4]}

def test_clocks_and_bulk(mod):
    for k in (1,2,3):
        for n in (0,k-1,k,k+1,17,1_000_008):
            f=mod._Bits(k,.75,1_000_008,Numbers([]))
            f.zeros(n);whole,rem=divmod(n,k+1)
            assert (f.finished,f.side,f.left,f.fails,f.ones)==(whole,0 if rem else -1,k-rem if rem else 0,0,[])
        f=mod._Bits(k,.75,3,Numbers([]))
        for _ in range(3*(k+1)):f.one()
        assert f.finished==3 and f.ones==[0,1,2]
    b=Fraction(3,4)
    S=[Fraction(1)]
    for i in range(1,50):S.append(S[-1]*(1-b/i))
    f=mod._Bits(2,.75,65,Numbers([float((S[13]+S[12])/2)]))
    f.one();f.one();f.zeros(48)
    assert (f.finished,f.side,f.left,f.fails,f.ones)==(11,0,0,0,[])
    p=mod._Bits(2,.75,65,Numbers([float(S[20]/2),float((S[27]+S[26])/(2*S[20]))]))
    p.one();p.one();p.zeros(20)
    assert p.side==1 and p.fails==20 and p.finished==0
    p.zeros(17) # exact conditional cutoff at 27, leaving 10 pure zeros
    assert (p.finished,p.side,p.left,p.fails,p.ones)==(3,0,1,0,[])
    w=2**850;lam=math.log(w);z=mod._ConditionalZeros(6,.7,w,lam,random.Random(181),10_000)
    assert 0<z.max_tail<2**-840 and math.isfinite(z.star) and 0<=z.winner<w
    assert 1-(1-z.max_tail)==0  # naive CDF subtraction would destroy this endpoint
    assert z.count(z.winner,z.star)==6
    assert z.count(z.winner,z.star)==0
    survival_errors=[]
    for already,n in [(0,33),(20,33),(10**6,33),(10**7,33),(10**7,4096)]:
        true=math.fsum(math.log1p(-.75/i) for i in range(already+1,already+n+1))
        got=mod._log_survival(.75,already,n)
        assert got<=0 and math.isclose(got,true,rel_tol=.015,abs_tol=1e-11),(already,n,got,true)
        survival_errors.append(abs((got-true)/true))
    return {'bulk_zero_pass_checks':18,'integer_clock_all_one_cases':3,'virtual_log_width':lam,
            'virtual_max_tail':z.max_tail,'max_relative_lgamma_diagnostic':max(survival_errors)}

def tail_draw(seed):
    # Infinite-support exact rational inverse from private bits; outside sampler.
    # p_i=1/(i(i+1)), R at alpha=1.5 diverges harmonically.
    rng=random.Random(seed)
    def f():
        lo,den=rng.getrandbits(32),1<<32
        while not lo or den//(lo+1)!=(den-1)//lo:
            lo=(lo<<32)|rng.getrandbits(32);den<<=32
        return Opaque(den//(lo+1))
    return SeedTape(f)

def test_limits_and_rare(mod):
    p=call(mod,scripted([],(-1,)),1.5,3,789,max_rows=2)
    assert p.outputs is None and p.termination=='rows_cap' and p.raw==0
    widths=[]
    for alpha in (math.nextafter(1.,2.),math.nextafter(2.,3.)):
        r=call(mod,scripted([],(None,)),alpha,2,7)
        assert r.outputs is None and r.termination=='virtual_width_precision_cap' and 0<r.raw<32
        widths.append(r.raw)
    counts=Counter()
    for i in range(24):
        r=call(mod,tail_draw(7137+i),1.5,3,61731+i,cap=25000)
        counts[r.termination]+=1
    assert counts['complete']>=15 and set(counts)<= {'complete','raw_cap'}
    rare=Counter()
    for i in range(12):
        r=call(mod,categorical(52831+i,(None,-1,Opaque(12)),[9997,2,1]),2.75,2,92158+i)
        rare[r.termination]+=1
    assert rare=={'complete':12}
    return dict(width_abort_paid=widths,rows_abort_paid=0,
                countably_infinite_infinite_mean_R=dict(counts),concentrated_near_one=dict(rare))

def run_product(mod,reps):
    cases=[(1.5,2,(3,3,4)),(2.75,2,(44,33,23)),(3.25,2,(36,34,30))]
    summary=[]
    labels=[None,-1,Opaque(3)]
    for j,(a,m,w) in enumerate(cases):
        rng=random.Random(37601749+j)
        obs=Counter();billed=[];cycle_stages=Counter(); phase2_groups=0
        for i in range(reps):
            r=call(mod,categorical(rng.getrandbits(128),labels,w),a,m,rng.getrandbits(128))
            assert r.outputs is not None,(j,i,r.raw,r.termination)
            for c in r.cycles:
                assert 0<=c.packet_successes<=c.singletons<=m
                assert c.mask_checkpoints>=1
                assert c.virtual_width==((m+2)*c.collision_t*c.wald_attempts)**c.width_power
            phase2_groups+=r.stages.get('phase2_marks',0)>0
            assert r.stages['phase1_marks']>0
            cycle_stages.update(r.stages)
            obs[tuple(labels.index(x) for x in r.outputs)]+=1
            billed.append(r.raw)
        assert phase2_groups>=.2*reps,(j,phase2_groups)
        q=[x**a/sum(t**a for t in w) for x in w]
        cells=[(obs[x,y],reps*q[x]*q[y]) for x,y in product(range(len(q)),repeat=2)]
        assert min(e for _,e in cells)>=5
        score=sum((n-e)**2/e for n,e in cells); pv=chi2.sf(score,len(cells)-1)
        # Fixed generous α over all tests to catch substantial deviations, not "prove" exactness.
        assert pv>1e-5,(j,score,pv)
        summary.append(dict(alpha=a,m=m,trials=reps,p_value=float(pv),raw_mean=sum(billed)/reps,
            phase2_groups=phase2_groups,raw_max=max(billed),counts=[[obs[i,j] for j in range(3)] for i in range(3)],
            q=q,stages=dict(cycle_stages)))
    return summary

def negative_controls():
    # p=(9,16,9)/34 and a=3/2; bin a,b has weight 25, bin c has weight 9.
    # Correct p^a masses 27:64:27; wrong repeated in-bucket verification leaves bin masses 125:27.
    correct=Fraction(27,118); wrong=Fraction(27,152)
    wrong_tv=correct-wrong
    # Deterministic finish times t(a)=1,t(b)=2 for two independent fair slots:
    # fastest chooses a with 3/4 instead of 1/2; ordering by finish deletes (b,a).
    fastest_shift=Fraction(3,4)-Fraction(1,2)
    assert wrong_tv>0 and fastest_shift==Fraction(1,4)
    return dict(alias_repeat_tv=str(wrong_tv),fastest_first_bias=str(fastest_shift),
                fastest_sorted_ordered_pair_TV='1/4')

def main():
    p=argparse.ArgumentParser();p.add_argument('--module',type=Path,default=DEFAULT)
    p.add_argument('--reps',type=int,default=768);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    mod=load(a.module)
    payload=dict(source_sha256=hashlib.sha256(a.module.read_bytes()).hexdigest(),
          scope='IEEE reference regression only; no p or label ordering available to production sample_group; no conditional-on-cap exactness; CPU only')
    for tag,fn in [('retry_billing',test_retry_and_billing),('calendars',test_fixed_calendars),('aliases_order',test_verify_alias_order),
          ('bulk_numeric',test_clocks_and_bulk),('limits_rare',test_limits_and_rare)]:
        payload[tag]=fn(mod);print(tag,'PASS',flush=True)
    payload['analytic_negative_controls']=negative_controls()
    payload['unguarded_product']=run_product(mod,a.reps)
    a.out.write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(payload,indent=2),flush=True)

if __name__=='__main__':main()
