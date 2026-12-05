#!/usr/bin/env python3
"""Check the mechanistic win margin using fresh CFTP pilot (no Wald outcome reuse)."""
import argparse,json,hashlib,math,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("--repo",type=Path,required=True)
p.add_argument("--in",dest="inp",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.repo/"Claude_worksapce/a1_theory_exps"))
from common import Categorical, FP, mu, Z

m=json.loads((a.inp/"manifest.json").read_text())
s=json.loads((a.inp/"summary.json").read_text())
N=8192
B=2500
rows=[]
for law,p in m["pmf"].items():
    seed=int.from_bytes(hashlib.sha256(f"m4-night-feature|{law}|20261203".encode()).digest()[:8],"little")
    o=Categorical(p,seed)
    t=np.empty(N,dtype=np.int32)
    for i in range(N):
        b=o.n;FP.cftp(o,2);t[i]=o.n-b
    r=np.random.default_rng(seed+1)
    means=[]
    for j in range(0,B,100):
        means.extend(t[r.integers(N,size=(min(100,B-j),N))].mean(axis=1))
    means=np.asarray(means)
    mm=mu(2,p,[1]*len(p))
    for alpha in m["alphas"]:
        from fractions import Fraction
        q=float(Fraction(alpha));b=q-2; z=lambda r:sum(x**r for x in p)
        D=z(q-1); S=z(2); L=2.; g=(2/mm)**b
        U=S*t.mean()
        Ub=S*means
        F=min((1-g)*U/D,L/(D+g*U))
        Fb=np.minimum((1-g)*Ub/D,L/(D+g*Ub))
        exact_ratio=(2*D+g*U)/(D+min(U,L))
        rb=(2*D+g*Ub)/(D+np.minimum(Ub,L))
        row=next(x for x in s if x["family"]==law and x["alpha"]==alpha and x["cap"]==2048)
        point=row["wald_over_baseline_RMST"]
        verdict=bool(F>1.)
        rows.append(dict(law=law,alpha=alpha,head=max(p),F=F,F_ci95=np.quantile(Fb,[.025,.975]).tolist(),predict_win=verdict,
                         E_CFTP=t.mean(),mu2=mm,eventual_cost_ratio=exact_ratio,eventual_cost_ratio_ci95=np.quantile(rb,[.025,.975]).tolist(),
                         administrative_RMST_ratio=point,administrative_RMST_CI95=row["ratio_ci95"],consistent=verdict==(point<1),
                         censored_by_arm={k:v["not_delivered"] for k,v in row["metric"].items()}))
        print(law,alpha,round(F,4),round(exact_ratio,4),round(point,4),"match" if verdict==(point<1) else "diff",flush=True)
a.out.write_text(json.dumps({"method":"Fresh pilot CFTP costs; bootstrap varies its mean only; μ2 quadrature and p exactly specified; chosen test laws not real-model data.", "n_CFTP_per_law":N,"B":B,"seed":20261203,"rows":rows},indent=2)+"\n")
