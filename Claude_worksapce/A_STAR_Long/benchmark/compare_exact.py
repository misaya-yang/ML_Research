#!/usr/bin/env python3
"""Compare against prior NEWCARD exact implementations; CPU/stated promise vs no promise."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import argparse
import random
import sys
from frontier import Oracle, exact_promised, summary, high


class PriorOracle(Oracle):
    def draw_one(self): return self.draw()
    def draw_batch(self, n): return [self.draw() for _ in range(n)]


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=Path(__file__).resolve().parents[1]/'calm_quality')
    cli.add_argument('--reps',type=int,default=128)
    cli.add_argument('--out',type=Path,default=Path(__file__).with_name('prior_exact_cpu.json'))
    a=cli.parse_args()
    if a.reps<2: cli.error('require >= 2 replicates')
    sys.path.insert(0,str(a.old.resolve()))
    from calibrated_power import sample_calibrated
    from collision_power import sample_collision
    from fractional_power import sample_new
    source={f:hashlib.sha256((a.old/f).read_bytes()).hexdigest()
            for f in ('calibrated_power.py','collision_power.py','fractional_power.py')}
    alpha=Fraction(11,4); rho=Fraction(2)
    methods=[('promised',lambda o,r:exact_promised(o.draw,rho,alpha,r)),
      ('collision2',lambda o,r:sample_collision(o,r,alpha,r=2)),
      ('calibrated',lambda o,r:sample_calibrated(o,r,alpha,multiplier=1)),
      ('joint',lambda o,r:sample_new(o,r,alpha,multiplier=4))]
    results=[]
    for m in (48,192,768,3072):
      for name,fn in methods:
        queries=[]; score=[]
        for i in range(a.reps):
            # Model draw streams are conceptually held common up to each stop.
            src=PriorOracle(m,rho,random.Random(9299941+1379*m+i))
            y=fn(src,random.Random(6362743+1379*m+i))
            queries.append(src.n); score.append(y%2==0)
        results.append(dict(m=m,method=name,calls=summary(queries),max_calls=max(queries),
                            observed_high=summary(score),target_high=high(rho,alpha)))
    out=dict(status='CPU known-shape synthetic stress; informed specialized method vs uniform-domain methods, not equal information',
             target=str(alpha),rho=str(rho),code_sha=source,results=results,
             cost='all source calls, uncapped; no wall-clock or model evidence')
    a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(a.out)
if __name__=='__main__': main()
