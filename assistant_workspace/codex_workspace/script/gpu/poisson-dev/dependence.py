#!/usr/bin/env python3
"""Reference-free diagnostic for dependence induced by drawing M answers from one estimated law.
This is a secondary outcome: do not replace the preregistered XL primary tail-event score.
"""
from argparse import ArgumentParser
from collections import defaultdict
import hashlib,json,math,random
from pathlib import Path
from statistics import mean
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def moment(rows):
    m=rows[0]['m']; r=len(rows)
    if r<2 or m<2:raise ValueError("need two independent groups, each size >= 2")
    dim=34; sums=[0]*dim; within=diag=0
    for z in rows:
        if z['m']!=m:raise ValueError("mixed M")
        v=(list(z['counts'])+[0]) if z['delivered'] else [0]*33+[m]
        if len(v)!=dim or sum(v)!=m or min(v)<0: raise ValueError("invalid projected count")
        within+=sum(c*(c-1) for c in v)
        diag+=sum(c*c for c in v)
        sums=[a+b for a,b in zip(sums,v)]
    w=within/(r*m*(m-1))
    b=(sum(s*s for s in sums)-diag)/(r*(r-1)*m*m)
    return (w-b,1-b,mean(not z['delivered'] for z in rows))
def read_group(p):
    protocol=p/'protocol.json'; finish=json.loads((p/'complete.json').read_bytes())
    pd=sha(protocol)
    if pd!=finish['protocol']:raise ValueError('invalid protocol hash')
    proto=json.loads(protocol.read_bytes())
    groups=defaultdict(list)
    for basename,d in sorted(finish['receipt_shas'].items()):
        if Path(basename).name!=basename:raise ValueError('receipt name')
        f=p/basename
        if sha(f)!=d:raise ValueError('invalid receipt: '+basename)
        cell=json.loads(f.read_bytes())
        if cell['protocol']!=pd:raise ValueError('inconsistent cell protocol')
        for cap in (proto['caps'] if 'caps' in proto else proto['budgets']):
            for m in (proto['ms'] if 'ms' in proto else [proto['m']]):
                for arm in proto['arms']:
                    rows=[dict(z,m=m) for z in cell['rows'] if z['cap']==cap and z.get('m',m)==m and z['arm']==arm]
                    if len(rows)!=proto.get('reps',4):raise ValueError('rep count mismatch')
                    groups[cap,m,arm].append(moment(rows))
    ss={}
    for (cap,m,arm),v in groups.items():
        dep,scatter,fail=[mean(x[i] for x in v) for i in range(3)];rho=dep/scatter if scatter>0 else None
        factor=(1+(m-1)*rho) if rho is not None else None
        rng=random.Random(1707); boots=sorted(mean(x[0] for x in rng.choices(v,k=len(v))) for _ in range(4000))
        obs={'prefixes':len(v),'D_within_minus_across':dep,'prefix_ci95_D':[boots[99],boots[3899]],'extended_dropout_rate':fail,
             'rho_trace':rho,'M_effective_descriptive':m/factor if factor and factor>0 else None}
        if arm!='image_fallback' and (cap,m,'image_fallback') in groups:
            paired=[x[0]-y[0] for x,y in zip(v,groups[cap,m,'image_fallback'])]
            boot=sorted(mean(rng.choices(paired,k=len(v))) for _ in range(4000))
            obs['paired_D_minus_image']=[mean(paired),boot[99],boot[3899]]
        ss[f'{cap}/{m}/{arm}']=obs
    return dict(scope='Observed joint policy including common all-slot abstention. Prefix-cluster CIs descriptive; not full joint TV. If failures occur, dependence may be caused by shared abstention rather than word generation.',source_seal=sha(p/'complete.json'),moments=ss)
def binary(n,alpha,m):
    # p0=p1=1/2: true powered Bernoulli and unconditional plugin marginal
    # are exactly 1/2 by exchange symmetry for every n. Sum in log space.
    var=mass=0.
    for h in range(n+1):
        w=math.exp(math.lgamma(n+1)-math.lgamma(h+1)-math.lgamma(n-h+1)-n*math.log(2))
        if w==0:continue
        a=h**alpha;b=(n-h)**alpha;q=a/(a+b)
        var+=w*(q-.5)**2;mass+=w
    var/=mass
    rho=4*var
    return dict(n=n,alpha=alpha,M=m,single_label_bias=0.,pair_collision_lift=2*var,rho=rho,effective_independent_outputs=m/(1+(m-1)*rho))
def selftest():
    z=lambda a:dict(m=2,delivered=True,counts=[a,2-a]+[0]*31)
    # Constant labels across both rows have no variance (rho undefined); two
    # rows always counterbalanced inside, and differently oriented rows always agree within.
    assert moment([z(2),z(2)])[:2]==(0.,0.)
    assert moment([z(1),z(1)])[:2]==(-.5,.5)
    assert moment([z(2),z(0)])[:2]==(1.,1.)
    for m in (2,32,128):
        assert abs(binary(8,1,m)['rho']-1/8)<1e-12
    assert moment([z(1),dict(m=2,delivered=False,counts=None)])[2]==.5
if __name__=='__main__':
    ap=ArgumentParser(description=__doc__);ap.add_argument('stage',nargs='?',type=Path)
    ap.add_argument('--selftest',action='store_true');ap.add_argument('--binary',action='store_true')
    a=ap.parse_args()
    if a.selftest:selftest();print("DEPENDENCE_TEST_OK")
    if a.stage:print(json.dumps(read_group(a.stage),indent=2))
    if a.binary:print(json.dumps([binary(n,2.75,m) for n in (64,256,1024,65536) for m in (32,128,512)],indent=2))
