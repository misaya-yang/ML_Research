"""Aggregate the fixed groups as the independent sampling units."""

import hashlib
import json
from pathlib import Path
import numpy as np


HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'results'/'pro_screen'/'a4'


def describe(values,ids):
    a=np.asarray(values,dtype=float)
    return dict(mean=float(a.mean()),cluster_bootstrap_95=np.quantile(a[ids].mean(axis=1),[.025,.975]).tolist(),
                min=float(a.min()),max=float(a.max()))


def summarize(groups):
    ids=np.random.default_rng(814).integers(len(groups),size=(10000,len(groups)))
    out={}
    for method in groups[0]['scores']:
        items=[group['scores'][method] for group in groups]
        rec={}
        for end in ('event','endpoint'):
            m=[x[end] for x in items]
            rec[end]={stat:describe([x[stat] for x in m],ids) for stat in ('brier','bias','incidence','ece5')}
            rec[end]['mean_abs_group_bias']=describe([abs(x['bias']) for x in m],ids)
            counts=np.array([x['bin_counts'] for x in m]).sum(axis=0)
            res=np.array([x['bin_residual_sums'] for x in m]).sum(axis=0)
            rec[end]['pooled_ece5']=float(np.sum(abs(res))/np.sum(counts))
        if 'squared_gap_to_gaussian' in items[0]:
            rec['approx_oracle_risk_gap']=[describe([x['squared_gap_to_gaussian'][j] for x in items],ids) for j in (0,1)]
        out[method]=rec
    diffs={}
    for typ in ('gaussian','rounded_gaussian'):
        for r,h in ((1,2),(2,3),(3,5),(5,9),(3,9)):
            m1=f'{typ}_r{r}';m2=f'{typ}_r{h}'
            diffs[f'{m1}_minus_{m2}']={e:describe([g['scores'][m1][e]['brier']-g['scores'][m2][e]['brier'] for g in groups],ids)
                                         for e in ('event','endpoint')}
    pairs={}
    for k in groups[0]['matches']:
        matched=[g['matches'][k] for g in groups]
        count=sum(p['pairs'] for s in matched for p in s)
        result=dict(pairs=count,center_configurations=sum(map(len,matched)),
                    max_abs_displacement=max(p['worst_u'] for s in matched for p in s),
                    max_abs_velocity_proxy=max(p['worst_vhat'] for s in matched for p in s),
                    discordant_counts=[round(sum(p['pairs']*p['discordance'][i] for s in matched for p in s)) for i in (0,1)],
                    past_rms=describe([np.mean([p['past_rms'] for p in s]) for s in matched],ids),
                    future_sensor_rms=describe([np.mean([p['future_sensor_rms'] for p in s]) for s in matched],ids))
        for stat in ['discordance']+[f'within_pair_brier_gain_r{r}' for r in (3,5,9)]+[f'risk_spread_r{r}' for r in (3,5,9)]:
            result[stat]={end:describe([np.mean([p[stat][j] for p in s]) for s in matched],ids)
                          for j,end in enumerate(('event','endpoint'))}
        pairs[k]=result
    return dict(group_ids=[g['group'] for g in groups],scores=out,brier_differences=diffs,matching=pairs)


def main():
    cfg=json.loads((HERE/'protocol.json').read_text())
    dg=hashlib.sha256((HERE/'protocol.json').read_bytes()).hexdigest()
    pr=hashlib.sha256((HERE/'precision_check.json').read_bytes()).hexdigest()
    groups=[json.loads((OUT/f'group_{n:02d}.json').read_text()) for n in range(32)]
    if any(g['protocol_sha256']!=dg or g['precision_check_sha256']!=pr or g['group']!=i for i,g in enumerate(groups)):
        raise ValueError('Mismatched frozen protocol or group')
    results={split:summarize([groups[i] for i in sel]) for split,sel in cfg['groups'].items()}
    results['counts']=dict(independent_conditions=32,threshold_only_draws=32*cfg['threshold_only_draws'],
                           unpaired_test_trajectories=32*cfg['evaluation_draws_per_group'],
                           held_out_conditions=8,held_out_unpaired_trajectories=8*cfg['evaluation_draws_per_group'],
                           matched_pairs_each_interface=32*cfg['match_center_sets_per_group']*cfg['pairs_per_center_set'],
                           seconds_group_computations=sum(g['seconds'] for g in groups))
    (OUT/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
