#!/usr/bin/env python3
"""Paired, held-out language utility; no sample-histogram TV."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import random
from statistics import mean,median,stdev,NormalDist
from protocol import *
from run import plan,verified_rows

def qtile(xs,q):
    s=sorted(xs)
    return s[round((len(s)-1)*q)]
def interval(x,rs,tail):
    v=[mean(x[j] for j in ids) for ids in rs]
    return [mean(x),qtile(v,tail),qtile(v,1-tail)]
def receipt_contract(dirpath,m):
    if m.get('protocol')!=RULE:raise ValueError('wrong analysis revision')
    code={f:sha((HERE/f).read_bytes()) for f in VERSIONED}
    if code!=m['code_sha']:raise ValueError('analysis and runner code revisions differ')
    return m['input_split']

def context_summary(rs,t):
    n=len(rs);counts=Counter(r['word_sha'] if in_time(r,t) else '__ABSTAIN__' for r in rs)
    delivered=sum(in_time(r,t) for r in rs)/n
    hit=sum(r['gold_hit'] and in_time(r,t) for r in rs)/n
    collision=sum(v*(v-1) for v in counts.values())/(n*(n-1)) if n>1 else None
    ans=dict(delivery=delivered,hit=hit,wrong=delivered-hit,
          utility=hit-0.25*(delivered-hit),
          rmst=mean(r['elapsed_s'] if in_time(r,t) else t for r in rs),
          physical=mean(r['physical_draws'] for r in rs))
    if n>1:
        # Proper multiclass Brier reward up to the irrelevant constant +1.
        ans['brier_reward']=2*hit-collision
        ans['pair_collision']=collision
    return ans
def diagnostics(root, items,eid, by_pair,stage,repeats):
    rows=[]
    wrong_ids={x for x in items}
    for f in sorted((root/'diagnostics').glob(stage+'-*.json')):
        d=load(f);k=d['item']
        if d['environment_id']!=eid or k not in wrong_ids:raise ValueError('diagnostic identity mismatch')
        wrong_ids.remove(k)
        rows.append(d)
    def gaps(h,poly):
        x=h['rows']
        if len(x)!=2 or h['valid']<2:return 0.,0.
        a,b=x
        if poly=='pairs':
            dw=(a['word_count']-b['word_count'])/h['valid']
            dc=(a['chunk_second_moment_pairs']-b['chunk_second_moment_pairs'])/h['valid_pair_denominator']
        else:
            dw=a['word_plugin_alpha275']-b['word_plugin_alpha275']
            dc=a['chunk_plugin_alpha275']-b['chunk_plugin_alpha275']
        return dw,dc
    def direction(h,k):
        dw,dc=gaps(h,k)
        return (1 if dw>0 else -1) if dw*dc<0 else 0
    out=dict(available=len(rows),missing=len(wrong_ids),using='independent raw discovery A and verification B')
    if rows:
        out['median_word_collision_B']=median(r['B']['word_collision_u2'] for r in rows)
        out['median_chunk_collision_B']=median(r['B']['chunk_collision_u2'] for r in rows)
        nsz=[r['B']['valid']/r['raw_per_half'] for r in rows]
        out['mean_raw_closed_word_rate']=mean(nsz)
    for typ,desc in [('pairs','alpha2_U_statistics'),('plugin','alpha275_plugin_exploratory')]:
        nominated=[(direction(r['A'],typ),r) for r in rows if direction(r['A'],typ)]
        verified=[(dir_a,r) for dir_a,r in nominated if direction(r['B'],typ)==dir_a]
        # Do not confirm the A prediction if B flips in the opposite direction.
        supporting=[(dir_a,r) for dir_a,r in verified if
                    r['B']['rows'][0 if dir_a>0 else 1]['is_gold']]
        deltas=[]
        for _,r in supporting:
            p=by_pair.get(r['item'])
            if p:
                deltas.append(context_summary(p['word_stopped'],PRIMARY)['hit']-
                              context_summary(p['chunk_stopped'],PRIMARY)['hit'])
        o=dict(A_nominated=len(nominated),B_same_orientation=len(verified),
              B_favors_gold_top_word_while_chunk_favors_other=len(supporting),
              measured_primary_hit_delta_on_that_exploratory_subset=mean(deltas) if deltas else None)
        if nominated:
            # Independent B moments, oriented by A. Resample whole contexts.
            # In alpha2 estimates the chunk statistic is unbiased given Nvalid.
            rg=random.Random(seed(RULE,'diag-A-B',typ));m=len(nominated)
            ix=[[rg.randrange(m) for _ in range(m)] for _ in range(repeats)]
            action=[];chunk=[];served=[]
            for dir_a,r in nominated:
                aw,cw=gaps(r['B'],typ);action.append(dir_a*aw);chunk.append(-dir_a*cw)
                p=by_pair[r['item']]
                wh=[z['word_sha'] for z in r['A']['rows']]
                def margin(arm):
                    return mean((int(z['word_sha']==wh[0])-int(z['word_sha']==wh[1]))
                                if in_time(z,PRIMARY) else 0 for z in p[arm])
                served.append(dir_a*(margin('word_stopped')-margin('chunk_stopped')))
            o.update(independent_B_mean_word_mass_gap_CI=interval(action,ix,.025),
                     independent_B_mean_chunk_moment_gap_CI=interval(chunk,ix,.025),
                     timely_word_vs_chunk_orientation_shift_CI=interval(served,ix,.025))
        out[desc]=o
    return out

def evaluate(out,repeats=3000):
    out=Path(out);m=load(out/'manifest.json');eid=m['environment_id'];split=receipt_contract(out,m)
    options=load(out/'tuning.json')['options'] if (out/'tuning.json').exists() else None
    if options:
        dev=plan(split,'dev',m['reps'])
        if options!=select_dev(verified_rows(out,eid,dev),dev)[0]:
            raise ValueError('invalid frozen dev choice')
    stage='holdout' if options and any((out/'cells').glob('holdout-*.json')) else ('dev' if options else 'canary')
    expected=plan(split,stage,m['reps'],options)
    rows=verified_rows(out,eid,expected,strict=False)
    decision=dict(stage=stage,mode=m['mode'],complete=len(rows)==len(expected),expected=len(expected),
                  usable=len(rows),application_pass=False,kernel_pass=False,expand_xl=False,
                  reason='No completed real primary holdout.')
    payload=dict(stage=stage,model=m['model'],hardware=m['hardware'],rows=len(rows),expected=len(expected),
          frozen_options=options,deadline_s=PRIMARY,report_rule=RULE,decision=decision)
    if options:
        tuning=load(out/'tuning.json')
        chosen={a:next(y for y in tuning['scores'][a] if y['cfg']==cfg) for a,cfg in options.items()}
        payload['selected_dev_metrics']=chosen
        dev_selected=defaultdict(list)
        for r in verified_rows(out,eid,dev):
            if r['cfg']==options[r['arm']]:
                dev_selected[r['item'],r['arm']].append(r)
        powers={}
        for competitor in ('word_approx','word_mode','chunk_approx'):
            gaps=[]
            for x in split['dev']:
                def hit(arm):
                    return mean(z['gold_hit'] and in_time(z,PRIMARY) for z in dev_selected[x['id'],arm])
                gaps.append(hit('word_stopped')-hit(competitor))
            std=stdev(gaps)
            z=NormalDist().inv_cdf(1-.025/3)+NormalDist().inv_cdf(.8)
            powers[competitor]=dict(dev_delta=mean(gaps),dev_context_sd=std,
                 rough_80pct_MDE_at_frozen_holdout_n=z*std/(len(split['holdout'])**.5))
        payload['rough_pilot_power_not_confirmatory']=powers
    if stage!='holdout' or len(rows)!=len(expected) or not (out/'holdout-complete.json').exists():
        store(out/'summary.json',payload);store(out/'decision.json',decision)
        print(json.dumps(payload,indent=2));return payload
    completion=load(out/'holdout-complete.json')
    if completion.get('n',completion['rows'])!=len(expected) or completion['environment_id']!=eid:
        raise ValueError('invalid holdout completion receipt')
    blocks=defaultdict(list)
    by_pair=defaultdict(lambda:defaultdict(list))
    ordered=[x['id'] for x in split[stage]]
    for r in rows:
        by_pair[r['item']][r['arm']].append(r)
        blocks[r['item'],r['trial']].append(r)
    for rr in blocks.values():
        if len({r['runtime_id'] for r in rr})!=1:raise ValueError('invalid mixed-clock pairing')
        if len({r['source_first64_sha'] for r in rr if r['source_first64_sha']})>1:
            raise ValueError('first raw stream mismatch in paired block')
    for x in ordered:
        if set(by_pair[x])!=set(SCORED) or any(len(rs)!=m['reps'][stage] for rs in by_pair[x].values()):
            raise ValueError('incomplete application pair')
    rt=Counter(r['runtime_id'] for r in rows)
    rng=random.Random(seed(RULE,'context-bootstrap'))
    idxs=[[rng.randrange(len(ordered)) for _ in ordered] for _ in range(repeats)]
    for_t={}
    for tau in DEADLINES:
        stats={a:[context_summary(by_pair[k][a],tau) for k in ordered] for a in SCORED}
        d={a:{name:mean(x[name] for x in rs) for name in rs[0]} for a,rs in stats.items()}
        comparisons={}
        for main,control in [('word_stopped',b) for b in ('chunk_stopped','word_reference','word_approx','word_mode','chunk_approx','raw')]:
            comparisons[main+'__vs__'+control]={}
            for name in ('hit','delivery','utility','rmst','brier_reward'):
                x=[y[name]-z[name] for y,z in zip(stats[main],stats[control])]
                # Bonferroni across the 3 cheap-family accuracy guard comparisons.
                comparisons[main+'__vs__'+control][name]=interval(x,idxs,0.025/3 if name=='hit' else 0.025)
        for_t[str(tau)]=dict(metrics_by_arm=d,paired_differences=comparisons)
    payload['deadline_metrics']=for_t
    payload['runtime_units']=dict(rt)
    payload['alignment']=dict(aligned_items=sum(all(r['pad']==0 for rs in by_pair[k].values() for r in rs) for k in ordered),
          any_padding_items=sum(any(r['pad']!=0 for rs in by_pair[k].values() for r in rs) for k in ordered))
    payload['parse_diagnostics']=diagnostics(out,ordered,eid,by_pair,stage,repeats)
    p=for_t[str(PRIMARY)]
    payload['copy_word_presence_secondary']={}
    copy={x['id'] for x in split[stage] if x['copy']}
    for case,sub in [('appears_in_prefix',copy),('not_in_prefix',set(ordered)-copy)]:
        if sub:
            payload['copy_word_presence_secondary'][case]=dict(n=len(sub),hit={a:mean(context_summary(by_pair[k][a],PRIMARY)['hit'] for k in sub) for a in SCORED})
    payload['eventual_gold_bounds_due_only_to_missing_outputs']={}
    for a in ('word_stopped','word_reference','chunk_stopped','chunk_reference','raw'):
        g=[r for r in rows if r['arm']==a];k=sum(x['gold_hit'] for x in g);c=sum(not r['delivered'] for r in g)
        # Identification bounds for this set of coupled trials (not sampling CIs).
        payload['eventual_gold_bounds_due_only_to_missing_outputs'][a]=[k/len(g),(k+c)/len(g)]
    payload['full_cap_status']={a:dict(Counter(r['status'] for r in rows if r['arm']==a)) for a in SCORED}
    paired=p['paired_differences'];chief='word_stopped__vs__'
    ci={a:paired[chief+a]['hit'] for a in ('word_approx','word_mode','chunk_approx')}
    # Require a meaningful absolute +2 pp point gain and positive simultaneous
    # LCB against every cheap family frozen on dev; no oracle picks per item.
    app=all(v[0]>=0.02 and v[1]>0 for v in ci.values())
    ref=paired[chief+'word_reference']
    kernel=ref['rmst'][2]<0 and ref['delivery'][0]>=-0.03
    if m['mode']=='gpu':
        verdict='meaningful win' if app else ('meaningful 2pp win excluded against at least one strong cheap family' if any(v[2]<.02 for v in ci.values()) else 'inconclusive: interval does not distinguish meaningful win from no gain')
        decision.update(application_pass=app,application_verdict=verdict,kernel_pass=kernel,expand_xl=app and kernel and m['model']=='L',
          reason='Only full real holdout can authorize expansion; exact word must beat three tuned cheap families in timely gold hit by +2pp with simultaneous LCB>0; stopped gate must also beat strongest frozen exact word reference in RMST without >3pp delivery loss.')
    payload['decision']=decision
    store(out/'summary.json',payload);store(out/'decision.json',decision)
    md=["# CALM next-word application holdout",
          f"**{len(ordered)} contexts × {m['reps'][stage]} requests per arm; {m['mode']}**. Primary {PRIMARY:.2f}s; model {m['model']}.",
          "",'|Arm|Correct by deadline|Delivered|Brier reward|Restricted sec|Physical draws (1s cap)|',
          '|---|---:|---:|---:|---:|---:|']
    for a,r in p['metrics_by_arm'].items():
        md.append(f"|{a}|{r['hit']:.2%}|{r['delivery']:.2%}|{r['brier_reward']:.3f}|{r['rmst']:.3f}|{r['physical']:.1f}|")
    md.append('\nNo-go/decision: '+json.dumps(decision)+'\n')
    md.append('Censored outcomes count as no suggestion. Finite-horizon delivered output is not asserted exact. Word/exact vs chunk/exact changes the target; inference only concerns next-word application, no whole-sequence global power.')
    atomic_bytes(out/'REPORT.md', ('\n'.join(md)+'\n').encode())
    print(json.dumps(payload,indent=2));return payload

def cli():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();evaluate(a.out)
if __name__=='__main__':cli()
