#!/usr/bin/env python3
"""Native CALM patch rollovers with fair physical batch costs and no token re-encoding."""
import argparse,json,random,time
from collections import Counter,deque
from pathlib import Path
from statistics import mean
import sys
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path.insert(0,str(REPO/'Claude_worksapce/A_STAR_Long/calm_quality'))
from fractional_power import sample_old
from collision_power import sample_collision
from calm_confirmation import canonical,digest,fixed_seed,native_preflight,locked,p95
BATCH=128
class OutOfBudget(Exception):pass
def allot(rem,steps,kind,total,interleave):
    # Always reserve at least one physical batch for each future step.
    floorfix=total//interleave//BATCH
    av=rem//BATCH//steps
    b=min(floorfix,rem//BATCH-(steps-1)) if kind=='fixed' else min(4*av,rem//BATCH-(steps-1))
    return max(0,b)*BATCH
class Oracle:
    def __init__(self,back,cap,end,clock):
        self.back,self.cap,self.end,self.clock=back,cap,end,clock
        self.charged=0;self.logical=0;self.pending=deque();self.counts=Counter();self.batches=0
    def draw_one(self):
        if self.clock()>=self.end:raise OutOfBudget('wall')
        if not self.pending:
            if self.charged+BATCH>self.cap:raise OutOfBudget('raw')
            got=self.back.batch(BATCH)
            if len(got)!=BATCH or any(len(x)!=4 for x in got):raise RuntimeError('bad raw patch batch')
            self.batches+=1;self.charged+=BATCH;self.counts.update(got);self.pending.extend(got)
            if self.clock()>=self.end:raise OutOfBudget('wall')
        self.logical+=1
        return self.pending.popleft()
    def draw_batch(self,n):return [self.draw_one() for _ in range(n)]
def counts_draw(c,r):
    if not c:return None
    k=list(c);w=[n*(n-1)*max(n-.5,0.)**.75 for n in c.values()]
    return r.choices(k,weights=w if sum(w)>0 else list(c.values()),k=1)[0]
class Native:
    def __init__(self,back):self.back=back;self.patch=back.m.patch_size
    def ids(self,x):
        raw=self.back.tk(x,return_tensors='pt').input_ids.tolist()[0]
        return raw+[self.back.m.padding_idx]*((-len(raw))%self.patch)
    def advance(self,ids):
        t=self.back.t;m=self.back.m
        with t.inference_mode():
            x=t.tensor([ids],device='cuda',dtype=t.long)
            em=m.embed_proj(m.transformer.embed_tokens(x).reshape(1,len(ids)//self.patch,-1))
            self.back.h=m.transformer(inputs_embeds=em,use_cache=False)[0][:,-1,:].unsqueeze(1).contiguous()
        self.back.sync()
    def reset(self,s):self.back.reset(s)
    def batch(self,n):return self.back.batch(n)
    def clock(self):return self.back.clock()
class Mock:
    def __init__(self):self.now=0.;self.r=random.Random();self.spec=0
    def ids(self,x):return [int(x),0,0,0]
    def advance(self,ss):
        self.spec=(sum(ss)+len(ss)//4+ss[0])%5
        self.now+=.002
    def reset(self,x):self.r.seed(x)
    def batch(self,n):
        self.now+=.028
        p=(.72,.53,.22,.09,.035)[self.spec]
        return [(0,0,0,0) if self.r.random()<p else (1,self.r.randrange(3+self.spec*15),3,0) for _ in range(n)]
    def clock(self):return self.now
ARMS=('wald_rollover','wald_fixed','cftp_mendo_rollover','fixed_empirical','rollover_empirical')
def one(b,id,prompt,rep,arm,H,total,limit):
    start=b.clock();end=start+limit; prefix=b.ids(prompt); paid=0; result=[]; details=[]; bad=False
    rule='rollover' if 'rollover' in arm else 'fixed'
    for t in range(H):
        if b.clock()>=end:break
        n=allot(total-paid,H-t,rule,total,H)
        if n<BATCH:break
        b.reset(fixed_seed('native-rollover-source-v1',id,rep,t));b.advance(prefix)
        rng=random.Random(fixed_seed('native-rollover-policy-v1',id,rep,arm,t));o=Oracle(b,n,end,b.clock)
        patch=None;cut=None
        try:
            if arm.startswith('wald'):patch=sample_collision(o,rng,'2.75')
            elif arm.startswith('cftp'):patch=sample_old(o,rng,'2.75')
            else:
                while True:
                    o.draw_batch(BATCH)
                    if arm=='rollover_empirical' and max(o.counts.values())>=6:break
                    if o.charged>=n:break
                patch=counts_draw(o.counts,rng)
        except OutOfBudget as exc:
            cut=str(exc);bad=True
            if cut=='raw':patch=counts_draw(o.counts,rng)
        paid+=o.charged
        details.append(dict(cap=n,physical=o.charged,logical=o.logical,cutoff=cut,seconds=b.clock()-start))
        if patch is None or b.clock()>end:break
        result.append(patch);prefix.extend(patch)
    assert paid<=total and all(x['physical']%BATCH==0 and x['physical']<=x['cap'] for x in details)
    audit_eligible=arm.startswith('wald') or arm.startswith('cftp')
    return dict(id=id,rep=rep,arm=arm,elapsed=b.clock()-start,complete=len(result)==H and b.clock()<=end,
        raw=paid,patches=result,steps=details,baseline_coupling_bad_event=(bad or len(result)!=H) if audit_eligible else None)
def summarize(rows):
    return {arm: dict(n=len(v),delivery=mean(x['complete'] for x in v),raw_mean=mean(x['raw'] for x in v),raw_p95=p95([x['raw'] for x in v]),
        p95_elapsed_attempt_s=p95([x['elapsed'] for x in v]),waits=sum(not x['complete'] for x in v),any_change_upper_point=mean(x['baseline_coupling_bad_event'] for x in v) if v[0]['baseline_coupling_bad_event'] is not None else None)
        for arm in ARMS if (v:=[x for x in rows if x['arm']==arm])}
def main():
    q=argparse.ArgumentParser();q.add_argument('--mode',choices=['mock','native'],required=True);q.add_argument('--panel',type=Path)
    q.add_argument('--out',type=Path,required=True);q.add_argument('--reps',type=int,default=4);q.add_argument('--horizon',type=int,default=8)
    q.add_argument('--total-raw',type=int,default=32768);q.add_argument('--deadline',type=float,default=3.0);q.add_argument('--split',choices=['smoke','dev','holdout'],default='smoke')
    a=q.parse_args()
    if a.total_raw%BATCH or a.total_raw<a.horizon*BATCH or a.reps<1:raise ValueError('invalid physical budget')
    a.out.mkdir(parents=True,exist_ok=True)
    if a.mode=='native':
        if not a.panel:raise ValueError('supply a frozen panel')
        panel=json.loads(a.panel.read_bytes())[a.split];b=Native(native_preflight(REPO,a.out,'patch1024'))
    else:panel=[dict(id='mock'+str(i),prompt=str(i)) for i in range(5)];b=Mock()
    identity=dict(mode=a.mode,horizon=a.horizon,total_raw=a.total_raw,deadline=a.deadline,reps=a.reps,panel_sha256=digest(canonical(panel)),script_sha256=digest(Path(__file__).read_bytes()),scope='smoke until physically validated; exact 4-token prefix blocks, fixed length no EOS stop')
    locked(a.out/'protocol.json',identity)
    rows=[]
    for x in panel:
        for i in range(a.reps):
            for arm in ARMS:
                f=a.out/f"{x['id']}-{i}-{arm}.json"
                if not f.exists():locked(f,one(b,x['id'],x['prompt'],i,arm,a.horizon,a.total_raw,a.deadline))
                rows.append(json.loads(f.read_text()))
    summary=summarize(rows);locked(a.out/'summary.json',summary);print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
