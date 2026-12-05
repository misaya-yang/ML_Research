"""Estimate fixed-common-deadline RMST/delivery, not uncensored mean runtime."""
import argparse, collections, json, random
from statistics import mean
from pathlib import Path
from protocol import ARMS, TAU, TEST_SEEDS, CTX
def denom(rows):return len(rows)
def fields(rows):
    return dict(n=len(rows),delivered=sum(r['done'] for r in rows),rmst_s=mean(r['rmst_observation_s'] for r in rows),
        bounded_logical=mean(r['logical'] for r in rows),bounded_physical=mean(r['physical'] for r in rows),
        unused=mean(r['unused'] for r in rows),anytime={str(t):mean(r['done'] and r['elapsed_s']<=t for r in rows) for t in [.25,.5,1.,TAU]})
def analyze(rows,scope):
    out={'stage':scope,'per_arm':{k:fields([r for r in rows if r['arm']==k]) for k in ARMS},
         'notes':'capped draws = actual work including censored trials; not draws to eventual exact output'}
    if scope!='holdout':return out
    groups=collections.defaultdict(list)
    for r in rows:groups[(r['idx'],r['arm'])].append(r)
    ids=set(r['idx'] for r in rows)
    if not all(len(groups[i,arm])==TEST_SEEDS for i in ids for arm in ARMS):raise ValueError('incomplete context; no final estimates')
    baselines=['cftp_mendo','direct']
    out['paired_context_bootstrap']={}
    for a in ['joint','calibrated']:
        for b in baselines:
            for field,key in [('rmst_observation_s','delta_rmst_s'),('done','delta_delivery')]:
                d=[mean(r[field] for r in groups[i,a])-mean(r[field] for r in groups[i,b]) for i in sorted(ids)]
                rng=random.Random(29273)
                boot=sorted(mean(rng.choices(d,k=len(d))) for _ in range(4000))
                out['paired_context_bootstrap'][a+'-'+b+'/'+key]=[mean(d),boot[100],boot[3899]]
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);a=ap.parse_args()
    rows=[json.loads(p.read_text()) for p in (a.out/'cells').glob('*.json')]
    print('observed cells',len(rows))
    for stage in ['canary','dev','holdout']:
        rr=[r for r in rows if r['stage']==stage]
        expect={'canary':8,'dev':128,'holdout':768}[stage]
        if len(rr)!=expect:print(stage,'incomplete',len(rr),'of',expect);continue
        print(json.dumps(analyze(rr,stage),indent=2))
        if stage=='holdout':
            labels={p.stem:json.loads(p.read_text()) for p in (a.out/'populations').glob('*.json')}
            subset=[r for r in rr if labels[f"{r['idx']:02d}"]['all']['screen']]
            print('prespecified CALM descriptive subgroup:',len(subset)//(4*8),'contexts')
            if subset:print(json.dumps(analyze(subset,stage),indent=2))
