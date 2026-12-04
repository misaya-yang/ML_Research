"""Read-only audit of original exp2 records against collision-scale quadrature."""
import argparse
import hashlib
import json
from pathlib import Path
from common import mu as old_mu, split_alpha
from exp2_eta_exponent import mu, wald_identity, worst_configs


def main():
    p=argparse.ArgumentParser()
    p.add_argument('cells',type=Path)
    p.add_argument('--keys',action='store_true')
    a=p.parse_args()
    raw=a.cells.read_bytes()
    data={r['key']:r for line in raw.splitlines() if (r:=json.loads(line))}
    errors=[]
    for key,x in data.items():
        h,n=x['a'],x['N']
        m,c=[h,(1-h)/n],[1,n]
        estimate=wald_identity(x['alpha'],x['r'],m,c,x['ETk']['mean'])
        errors.append((abs(estimate/x['identity']-1),key))
    result={'sha256':hashlib.sha256(raw).hexdigest(),'rows':len(data),
            'max_errors':sorted(errors,reverse=True)[:6],
            'ultradiffuse_r2':{'old_mu':old_mu(2,[1e-14,1e-18],[1,10**18]),
                              'new_mu':mu(2,[1e-14,1e-18],[1,10**18])}}
    if a.keys:
        def keyset(**kwargs):
            return {f"{alpha}|r={r}|a={h:.4g}|N={n}"
                    for alpha in ("9/4", "11/4", "7/2", "15/4", "17/4", "9/2", "11/2")
                    for r in range(1,split_alpha(alpha)[1]+2)
                    for _,h,n,_ in worst_configs(alpha,r,1e7,16,**kwargs)}
        for label,new in (('historical_grid',keyset()),('corrected_grid',keyset(candidate_mu=mu))):
            result[label]={'keys':len(new),'old_only':sorted(data.keys()-new),'new_only':sorted(new-data.keys())}
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
