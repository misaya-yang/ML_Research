#!/usr/bin/env python3
"""End-to-end CALM next-word controlled generation. No GPU/Drive usage in mock."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import time
from collections import Counter,defaultdict
from datetime import datetime,timezone
from uuid import uuid4
from protocol import *
from dataset import DATA_SHA,URL,load_public,mock_public
from backend import Real,Mock,prepare
from samplers import Oracle, Stop, suggest

def read_split(out,mock,cache=None):
    return mock_public() if mock else load_public(cache or out/'input'/'lambada_test.jsonl')
def plan(split,stage,reps,options=None):
    return [c for item in split[stage] for trial in range(reps[stage])
            for c in block(stage,item['id'],trial,options)]
def receipt_name(out,c):
    return out/'cells'/(rid(c)+'.json')
def expected_row(r,c,eid):
    if any(r.get(k)!=v for k,v in c.items()) or r['id']!=rid(c) or r['environment_id']!=eid:
        raise ValueError('invalid receipt identity')
    if r['delivered'] != bool(r['word_sha']) or (r['gold_hit'] and not r['delivered']):
        raise ValueError('unexpected outcome')
    if r['delivered'] and (r['elapsed_s']>STOP or r['status']!='delivered'):
        raise ValueError('late row marked deliverable')
    if not 0<=r['valid_used']<=r['raw_used']<=r['physical_draws']<=CAP or r['physical_draws']%MICRO:
        raise ValueError('unexpected source counts')
    if not 0<=r['valid_used']<=r['valid_generated']<=r['physical_draws']:
        raise ValueError('unexpected valid source counts')
    return r
def verified_rows(out,eid,expected,strict=True):
    rows=[]
    for c in expected:
        p=receipt_name(out,c)
        if not p.exists() and not strict:continue
        rows.append(expected_row(load(p),c,eid))
    return rows

def execute(back,c,item,eid):
    dimension,method,n,alpha=c['cfg']
    gs=seed(RULE,'source',c['stage'],c['item'],c['trial'])
    rs=seed(RULE,'randomness',c['stage'],c['item'],c['trial'],c['arm'],c['cfg'])
    rng=random.Random(rs);back.reset(gs)
    t0=back.clock()
    # Prompt preparation and model forward count in each request, once each.
    info=back.context(item['prompt'])
    prompt_s=back.clock()-t0
    oracle=Oracle(back,dimension,n if method in ('direct','classic','calibrated','joint','stopped') else MICRO,t0)
    status='delivered';w=None;mark=None
    try:
        label=suggest(oracle,rng,method,n,alpha)
        w=oracle.words[label];mark=oracle.marks[label]
    except Stop as e:
        status=str(e)
    back.sync();all_s=back.clock()-t0
    delivered=w is not None and all_s<=STOP
    if not delivered and status=='delivered':status='wall_cutoff'
    return dict(c,id=rid(c),environment_id=eid,runtime_id=back.runtime_id,status=status,
        delivered=delivered,gold_hit=delivered and w==item['gold'],
        word_sha=sha(w.encode()) if delivered else None,
        mark_sha=sha(canonical(mark)) if delivered else None,
        gold_sha=sha(item['gold'].encode()),input_sha=item['digest'],copy=item['copy'],
        elapsed_s=all_s,prefix_s=prompt_s,prefix_tokens=info['tokens'],
        prompt_token_sha=info['token_sha'],pad=info['pad'],
        physical_draws=oracle.physical,valid_generated=oracle.valid_generated,
        raw_used=oracle.raw,valid_used=oracle.valid,unused_raw=oracle.physical-oracle.raw,
        bursts=oracle.bursts,source_seed=gs,algorithm_seed=rs,
        source_first64_sha=oracle.first_raw_sha)

def diagnose(back,item,stage,eid,ns=DIAG_N):
    """Independent A/B raw pools; A chooses unordered pair, B tests prediction."""
    def half(h):
        back.reset(seed(RULE,'diag',stage,item['id'],h))
        back.context(item['prompt'])
        raw=back.batch(ns);words=back.words(raw)
        arr=[(patch,w) for patch,w in zip(raw,words) if w is not None]
        return arr
    def weighted_events(arr,pair):
        counts=Counter(w for _,w in arr); pc=defaultdict(Counter)
        for p,w in arr:pc[w][p]+=1
        D=max(1,len(arr)*(len(arr)-1))
        Z=max(1,len(arr))
        def stats(w):
            wcnt=counts[w]; chunks=pc[w].values()
            return dict(word_sha=sha(w.encode()),is_gold=w==item['gold'],
                word_frequency=wcnt/Z,word_count=wcnt,
                word_second_moment_pairs=wcnt*(wcnt-1),
                chunk_second_moment_pairs=sum(c*(c-1) for c in chunks),
                # Exploratory recipe only. Alpha=2 coordinates above are
                # unbiased U-statistics (divide by retained count*(count-1)).
                word_plugin_alpha275=(wcnt/Z)**2.75,
                chunk_plugin_alpha275=sum((c/Z)**2.75 for c in chunks))
        return dict(valid=len(arr),valid_pair_denominator=D,
               word_collision_u2=sum(v*(v-1) for v in counts.values())/D,
               chunk_collision_u2=sum(v*(v-1) for c in pc.values() for v in c.values())/D,
               rows=[stats(w) for w in pair])
    discover=half('A')
    top=Counter(w for _,w in discover)
    pair=[w for w,_ in sorted(top.items(),key=lambda t:(-t[1],t[0]))[:2]]
    return dict(version=RULE,item=item['id'],input_sha=item['digest'],copy=item['copy'],
           environment_id=eid,runtime_id=back.runtime_id,stage=stage,raw_per_half=ns,
           pair_provenance='two most frequent valid words in independent A; ties alphabetical',
           A=weighted_events(discover,pair),B=weighted_events(half('B'),pair))

def run(out,stage,model,mock,cache=None,limit=None):
    out=Path(out)
    if not mock:durable(out)
    out.mkdir(parents=True,exist_ok=True)
    split=read_split(out,mock,cache)
    reps=MOCK_REPS if mock else REPS
    back=Mock(model) if mock else Real(out,model)
    contract=dict(mode='mock' if mock else 'gpu',model=model,protocol=RULE,hardware=back.hardware,
       python=platform.python_version(),input_url=None if mock else URL,source_sha=None if mock else DATA_SHA,
       input_split={s:[{k:x[k] for k in ('id','digest','copy','source_index')} for x in xs] for s,xs in split.items()},
       reps=reps,alpha=ALPHA,cut_s=STOP,deadlines=DEADLINES,primary_s=PRIMARY,physical_cap=CAP,microbatch=MICRO,
       code_sha={p:sha((HERE/p).read_bytes()) for p in VERSIONED})
    eid=sha(canonical(contract));m=dict(contract,environment_id=eid)
    fp=out/'manifest.json'
    if fp.exists() and canonical(load(fp))!=canonical(m):raise ValueError('input, hardware or code changed; isolate a new stratum')
    if not fp.exists():store(fp,m)
    if stage!='canary':
        verified_rows(out,eid,plan(split,'canary',reps))
        if not any(r['delivered'] for r in verified_rows(out,eid,plan(split,'canary',reps))):
            raise ValueError('no canary delivery')
    options=None
    if stage=='holdout':
        dev=plan(split,'dev',reps); expected=select_dev(verified_rows(out,eid,dev),dev)[0]
        options=load(out/'tuning.json')['options']
        if options!=expected:raise ValueError('holdout arm choices do not match frozen dev')
    work=plan(split,stage,reps,options)
    items={x['id']:x for x in split[stage]}
    groups=defaultdict(list)
    for c in work:groups[c['item'],c['trial']].append(c)
    new_blocks=0;start=time.time()
    # GPU resident initialization should not be charged to any method.
    back.context(split['canary'][0]['prompt'])
    back.reset(seed(RULE,'warmup'))
    back.batch(MICRO);back.sync()
    for (item,try_i),cells in groups.items():
        found={rid(c):expected_row(load(receipt_name(out,c)),c,eid) for c in cells if receipt_name(out,c).exists()}
        epochs={r['runtime_id'] for r in found.values()}
        if len(found)==len(cells):
            if len(epochs)!=1:raise ValueError('paired block includes two different runtime epochs')
            continue
        if limit is not None and new_blocks>=limit:break
        if found and epochs!={back.runtime_id}:
            saved=out/'interrupted'/f'{stage}-{item}-{try_i}-{uuid4().hex[:10]}';saved.mkdir(parents=True)
            for c in cells:
                src=receipt_name(out,c)
                if src.exists():src.replace(saved/src.name)
            found={}
        for c in cells:
            if rid(c) in found:continue
            r=expected_row(execute(back,c,items[item],eid),c,eid);store(receipt_name(out,c),r)
        rows=verified_rows(out,eid,cells)
        # This is a receipt of the common random microstream, not an IID proof.
        if len({r['source_first64_sha'] for r in rows if r['source_first64_sha']})>1:
            raise RuntimeError('same random source seed gave different first draws in an interleaved pair')
        if len({r['prompt_token_sha'] for r in rows})!=1:raise RuntimeError('prompt changed within a pair')
        new_blocks+=1
        if new_blocks%10==1:print('CALM_QUALITY_BLOCK',stage,item,try_i,new_blocks,flush=True)
    rr=verified_rows(out,eid,work,strict=False)
    report=dict(stage=stage,n=len(rr),rows=len(rr),expected=len(work),delivered=sum(r['delivered'] for r in rr),
                environment_id=eid,mode=contract['mode'],elapsed_this_execution_s=time.time()-start)
    if len(rr)!=len(work):
        print('CALM_QUALITY_PARTIAL',json.dumps(report),flush=True);return report
    if stage=='dev':
        options,scores=select_dev(rr,work)
        store(out/'tuning.json',dict(environment_id=eid,options=options,scores=scores))
    # Never tune on diagnostic B. Fixed A/B pools not used for endpoint or choices.
    for item in split[stage]:
        dp=out/'diagnostics'/f"{stage}-{item['id']}.json"
        if dp.exists():
            prior=load(dp)
            if prior['environment_id']!=eid or prior['input_sha']!=item['digest']:
                raise ValueError('diagnostic checkpoint mismatch')
        else:store(dp,diagnose(back,item,stage,eid,ns=MICRO if mock else DIAG_N))
    store(out/f'{stage}-complete.json',report)
    print('CALM_QUALITY_STAGE_DONE',json.dumps(report),flush=True)
    return report

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--stage',choices=SIZES,default='canary')
    p.add_argument('--model',choices=['L','XL'],default='L')
    p.add_argument('--mock',action='store_true')
    p.add_argument('--prepare-only',action='store_true',help='Download verified public inputs only, no inference')
    p.add_argument('--dataset-cache',type=Path)
    p.add_argument('--limit-new-blocks',type=int)
    a=p.parse_args()
    if a.limit_new_blocks is not None and a.limit_new_blocks<=0:p.error('positive limit required')
    if a.prepare_only:
        if a.mock:p.error('prepare-only is a real input cache operation')
        durable(a.out)
        read_split(a.out,False,a.dataset_cache)
        w,_,_=prepare(a.out,a.model);print('CALM_QUALITY_CACHED',json.dumps(w),flush=True)
    else:run(a.out,a.stage,a.model,a.mock,a.dataset_cache,a.limit_new_blocks)
if __name__=='__main__':cli()
