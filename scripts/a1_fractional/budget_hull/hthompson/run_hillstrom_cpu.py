#!/usr/bin/env python3
"""Data-grounded CPU audit of two powered batched Thompson designs; no real assignments.

Run from any directory. A local gzip may be supplied; otherwise the implementation
reads the hash-pinned public data into RAM and does not persist/redistribute records.
"""
from __future__ import annotations
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import beta, binom, hypergeom

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
sys.path.insert(0, str(PARENT))
import rational_275_approx_256 as approx275
import rational_275_first_then_final as old275
from adaptive_approx_275 import joint_runtime, runtime as adaptive
from binary_provisional_repair import Provisional as Provisional150
from native_binary_320_skew_certificate import load_rows as load150

SOURCE = "https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz"
SOURCE_SHA = "bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f"
K = 65_536
SEEDS = [20261205, 32180491]
MONEY_UNIT = "USD per whole allocation batch, unweighted across fixed segments"


def read_data(data_path):
    raw = data_path.read_bytes() if data_path else subprocess.check_output(
        ["curl", "-fsSL", "--retry", "1", "--max-time", "60", SOURCE])
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("public dataset digest mismatch; do not substitute another release")
    data = list(csv.DictReader(io.StringIO(gzip.decompress(raw).decode("utf8"))))
    if len(data) != 64_000:
        raise ValueError("unexpected public trial size")
    groups = defaultdict(lambda: [[[], []], [[], []]])
    for i, row in enumerate(data):
        if row["segment"] not in ("Mens E-Mail", "Womens E-Mail"):
            continue
        group = (row["channel"], row["zip_code"], row["newbie"])
        arm = int(row["segment"] == "Mens E-Mail")
        side = int.from_bytes(hashlib.sha256(("h-TS/v1/"+str(i)).encode()).digest()[:8], "big") % 2
        groups[group][arm][side].append(float(row["spend"]))
    if len(groups) != 18:
        raise ValueError("expected all observed 3 x 3 x 2 disjoint segments")
    return groups


def bb_mean(x, rng):
    """IID Rubin Bayesian-bootstrap draws of a mean, not an MCMC path."""
    x = np.asarray(x, dtype=float)
    pos, nz = x[x>0], np.count_nonzero(x==0)
    if len(pos) + nz != len(x) or not len(x):
        raise ValueError("empty arm or negative spending")
    if not len(pos):
        return np.zeros(K)
    out = np.empty(K, dtype=float)
    for a in range(0,K,1024):
        weights = rng.exponential(1., (1024,len(pos)))
        # Independent Exp(1) weights on all zero-revenue rows can sum into one gamma.
        z = rng.gamma(nz,1.,1024) if nz else 0
        out[a:a+1024] = np.einsum("ij,j->i", weights, pos)/(weights.sum(axis=1)+z)
    assert np.isfinite(out).all()
    return out


def cp(x,n,alpha):
    lo = float(beta.ppf(alpha/2, x, n-x+1)) if x else 0.
    hi = float(beta.ppf(1-alpha/2, x+1, n-x)) if x<n else 1.
    return [lo,hi]


def posterior_panel(groups):
    rngs = [np.random.default_rng(s) for s in SEEDS]
    panel = []
    for group, arms in sorted(groups.items()):
        counts = []
        for rng in rngs:
            # Fresh independent posterior weights for both arms and all repetitions.
            a,b = [bb_mean(arms[arm][0],rng) for arm in (0,1)]
            # Use a fresh fair coin on a tie, even when both arms have no positive spend.
            win = (b>a) | ((b==a) & (rng.random(K)<.5))
            counts.append(int(win.sum()))
        y0,y1 = [np.asarray(arms[arm][1]) for arm in (0,1)]
        gap = float(y1.mean()-y0.mean())
        se = float((y1.var(ddof=1)/len(y1)+y0.var(ddof=1)/len(y0))**.5)
        panel.append(dict(group=list(group), train_counts=[len(x[0]) for x in arms],
                          evaluation_counts=[len(y0),len(y1)], posterior_wins=counts,
                          p_finite_ensemble=counts[0]/K, p_independent_validation=counts[1]/K,
                          validation_continuous_p_simultaneous_95=cp(counts[1],K,.05/len(groups)),
                          evaluation_mean_spend_gap=gap,evaluation_gap_se=se))
    return panel


def conditional_kernel(joint=False):
    """Conditional first count/cost given total input successes after max budget.

    Hypergeometric prefix-count lifting is p-independent, including on the
    survivor paths. accum[c] is UNCONDITIONAL conditional on the final total,
    not conditional on delivery. The final coordinate is the expected bill.
    """
    if joint:
        ex,Q,pol,sha = joint_runtime.load(joint_runtime.PRIMARY_PATH)
        if sha != joint_runtime.PRIMARY_SHA:
            raise ValueError("joint table hash mismatch")
        steps=joint_runtime.J
    else:
        Q,pol=adaptive.load(); steps=adaptive.STAGES
    surv=np.array([[1.]])
    acc=np.zeros((1,34))
    old=0
    for n in steps:
        lift=hypergeom.pmf(np.arange(old+1)[None,:],n,np.arange(n+1)[:,None],old)
        before=np.einsum("ij,jk->ik",lift,surv)
        acc=np.einsum("ij,jk->ik",lift,acc)
        row=(np.array(pol[n],float)/Q if n!=88 else np.tile([0]*33+[1],(n+1,1)))
        hz=np.zeros((n+1,33))
        if joint:
            for c in range(n+1):
                for b,z in joint_runtime.hazards(ex,n,c).items(): hz[c,b]=float(z)
        first=hz+(1-hz.sum(axis=1)[:,None])*row[:,:33]
        acc[:,:33]+=before*first
        acc[:,-1]+=before[:,0]*first.sum(axis=1)*(64*((n+63)//64))
        surv=before*(1-first.sum(axis=1)[:,None])
        old=n
    assert np.max(abs(acc[:,:33].sum(axis=1)-1))<1e-12
    return acc[:,:33], acc[:,-1]


def powq(p,h):
    return p**h/(p**h+(1-p)**h)


def build_kernels():
    # Dictionaries map each policy name to its p-blind table and its conditional
    # charged first bill. Final/no-deadline means are presented separately.
    mats={}
    for h,m,n in [(2.75,32,256),(1.5,128,320)]:
        x=np.arange(m+1); q=powq(np.arange(n+1)/n,h)
        plug=binom.pmf(x[None,:],m,q[:,None])
        constant=np.full(n+1,n,dtype=float)
        mats[h]={"shared_plugin":(plug,constant)}
        if h==2.75:
            fixed=np.array(approx275.load(),float)/(2**32)
            ex,_,rows=old275.components()
            old=np.zeros((257,33))
            for c,(tot,entries) in enumerate(rows):
                for b,w in entries:old[c,b]=w/tot
            # Marginal first bill: 128 on unanimity at 88; 192 on next checkpoint.
            oldcost=[]
            for c in range(257):
                u=float((math.comb(c,88)+math.comb(256-c,88))/math.comb(256,88))
                z=float(sum(ex.sums[0][a]*math.comb(192,a)*math.comb(64,c-a)
                            for a in range(max(0,c-64),min(192,c)+1))/
                        (math.comb(256,c)*(1<<40)))
                oldcost.append(256-128*u-64*z)
            mats[h].update(fixed_shape256=(fixed,constant), old6j_first=(old,np.array(oldcost)),
                           adaptive_first=conditional_kernel(), joint90_first=conditional_kernel(True))
        else:
            fixed=np.array(load150()[0],float)/(2**32)
            a=Provisional150()
            n1,den=a.exact.fast.n,a.exact.fast.den
            h1=np.zeros((n1+1,129))
            for c,row in enumerate(a.dense):
                for b,w in row:h1[c,b]=w/(den*math.comb(n1,c))
            # 294 logical rows, but the service bills in 64-row chunks: 320.
            mats[h].update(fixed_skew320=(fixed,constant),
                           provisional294=(h1,np.full(n1+1,320.)))
        for table,cost in mats[h].values():
            assert np.max(abs(table.sum(axis=1)-1))<1e-10 and min(cost)>0
    fair=binom.pmf(np.arange(257),256,.5)
    assert abs(np.sum(fair*mats[2.75]["adaptive_first"][1])-235.80912)<1e-4
    assert abs(np.sum(fair*mats[2.75]["joint90_first"][1])-234.05580)<1e-4
    return mats


def eval_policy(p,h,m,table,cost):
    p=np.atleast_1d(p)
    mmax=len(table)-1
    x=np.arange(m+1)
    src=binom.pmf(np.arange(mmax+1)[None,:],mmax,p[:,None])
    want=binom.pmf(x[None,:],m,powq(p,h)[:,None])
    got=np.einsum("ij,jk->ik",src,table)
    assert np.isfinite(got).all() and np.max(abs(got.sum(axis=1)-1))<1e-9
    d=got-want
    event=(x<=m//4)|(x>=m-m//4)
    return {"ordered_group_tv":.5*np.abs(d).sum(axis=1),
            "abs_quarter_shortfall_risk_error":abs(d[:,event].sum(axis=1)),
            "signed_quarter_shortfall_risk_error":d[:,event].sum(axis=1),
            "expected_mens_count_minus_target":np.einsum("ij,j->i",d,x),
            "charged_first_mean":np.einsum("ij,j->i",src,cost),
            "target_quarter_shortfall_risk":want[:,event].sum(axis=1)}


def continuous_error_bound(panel,h,m,table):
    """Simultaneous (>=95%) outer confidence bounds for finite-panel macro error.

    Bonferroni CP intervals come from independent validation BB draws. For the
    event probability in ANY n-observation kernel, derivative <= n (Bernstein
    differences). The target has derivative <= m*h: q'=h*cosh(logit(p)/2)^2 /
    cosh(h*logit(p)/2)^2 <= h.  Thus |risk error| is (n+mh)-Lipschitz.
    Grid interpolation uses that constant and conservative double-roundoff pad.
    """
    n=len(table)-1
    x=np.arange(m+1); event=(x<=m//4)|(x>=m-m//4);r=table[:,event].sum(axis=1)
    # Sharper globally valid derivative bound from actual Bernstein coefficients.
    k=n*float(np.max(abs(np.diff(r))))
    # m*max difference for a 0/1 event; target derivative <= m*h.
    L=k+m*h
    los=[];his=[]
    for rec in panel:
        lo,hi=rec["validation_continuous_p_simultaneous_95"]
        steps=max(1,int(np.ceil((hi-lo)/2.5e-6)))
        grid=np.linspace(lo,hi,steps+1)
        mn,mx=1.,0.
        for start in range(0,steps+1,320):
            p=grid[start:start+320]
            probs=binom.pmf(np.arange(n+1)[None,:],n,p[:,None])
            calculated=np.einsum("ij,j->i",probs,r)
            q=powq(p,h)
            reference=binom.cdf(m//4,m,q)+binom.sf(m-m//4-1,m,q)
            vals=abs(calculated-reference); mn=min(mn,float(vals.min()));mx=max(mx,float(vals.max()))
        pad=L*(hi-lo)/(2*steps)+1e-10
        los.append(max(0,mn-pad));his.append(min(1,mx+pad))
    return [float(np.mean(los)),float(np.mean(his))]


def finite_final_cost(p,ex):
    """Conservative charged final bounds for the specified 2.75 serial+joint exact samplers.
    Distinct contract: full completion, not required to return by 256."""
    if p==0 or p==1:
        # Scalar at p=0/1 always makes 3 raw queries; deterministic final joint uses 88.
        return [128.,128.,96.,128.]
    t=1-p
    e0=p**88+t**88
    e1=np.sum(binom.pmf(np.arange(193),192,p)*np.asarray(ex.sums[0])/(1<<40))
    e2=np.sum(binom.pmf(np.arange(257),256,p)*np.asarray(ex.sums[1])/(1<<40))
    miss=max(0.,1-e0-e1-e2)
    scal=32*(2+p**1.75+t**1.75)/(p**2.75+t**2.75)
    root=(p**(-.75)+t**(-.75))/(p**.25+t**.25)
    base=256-128*e0-64*e1
    return [base+miss*(scal+48*root),base+miss*(scal+48*root+63),scal,scal+63]


def rounded_suffix_difference(p, ex):
    """Range over the unknown first-block residue; NO reset/padding per block.

    For z at the 64th roots, G(z) is the PGF of one complete direct scalar.
    A_s(z),B_s(z) are the success/failure sub-PGFs of fractional_match
    on a fixed label of mass s: surviving j-1 consecutive nonmatches
    has factor (1-beta)_(j-1)/(j-1)!. Summing the binomial series gives
    A_s=s*z*(1-(1-s)*z)^(beta-1), B_s=1-(1-(1-s)*z)^beta.
    Renewing failed attempts gives G=success/(1-failure). All operations
    in this function are evaluated in double precision, not interval proofs.
    """
    if p in (0.,1.):
        # No routing trigger at deterministic endpoints, hence immaterial.
        return 0.,0.
    z=np.exp(2j*np.pi*np.arange(64)/64)
    a=np.zeros(64,dtype=complex);b=a.copy();ra=a.copy();rb=a.copy()
    for s in [p,1-p]:
        t=1-(1-s)*z
        a+=s**3*z**3*t**(-.25)
        b+=s*z**2*(1-s*t**.75)
        ra+=.5*s*z*t**(-.75)
        rb+=.5*(1-t**.25)
    direct=a/(1-b); root=ra/(1-rb)
    direct[0]=1;root[0]=1
    u0=p**88+(1-p)**88
    u1=float(np.sum(binom.pmf(np.arange(193),192,p)*np.array(ex.sums[0])/(1<<40)))
    u2=float(np.sum(binom.pmf(np.arange(257),256,p)*np.array(ex.sums[1])/(1<<40)))
    miss=max(0.,1-u0-u1-u2)
    joint=u0*z**88+u1*z**192+u2*z**256+miss*z**256*direct**32*root**48
    joint[0]=1
    suffixes=[]
    for cf in [direct**96,joint**3]: # three 32-label blocks after the paid first.
        pm=np.fft.fft(cf)/64
        assert max(abs(pm.imag))<1e-12 and min(pm.real)>-1e-11 and abs(sum(pm.real)-1)<1e-11
        suffixes.append(pm.real)
    dp=suffixes[0]-suffixes[1]
    pad=np.array([np.sum(((-r-np.arange(64))%64)*dp) for r in range(64)])
    return float(min(pad)-1e-8),float(max(pad)+1e-8)


def history_router(panel,ex):
    """Secondary exploration; not the prespecified allocation-fidelity endpoint."""
    good=[k for k in range(65) if cp(k,64,.05)[0]>=.33 and cp(k,64,.05)[1]<=.67]
    assert good==[30,31,32,33,34]
    out=[]
    for rec in panel:
        p=rec["p_finite_ensemble"]
        j0,_,s,_=finite_final_cost(p,ex)
        j=j0-40*(p**88+(1-p)**88) # 88 logical vs 128 paid for a unanimous block
        prob=float(binom.pmf(good,64,p).sum())
        saved=3*prob*(s-j)
        low,high=rounded_suffix_difference(p,ex)
        # Identical treatment on non-trigger paths; no conditional-independence
        # assumption between the trigger and cost of the initial scalar block.
        out.append([4*s,4*s-saved,prob,saved+prob*low,saved+prob*high])
    out=np.asarray(out); means=out.mean(axis=0)
    return {"status":"Secondary exploratory extension, rule frozen relative to prior universal cost band, NOT preregistered public cohort validation.",
            "quantity":"128 powered labels, four 32-label blocks, same fixed history; all methods use one persistent FIFO and round ONLY at the end. Cost bounds evaluated numerically.",
            "first_block":"direct exact; inevitably consumes at least 96 raw labels; first 64 are already available and determine the rule",
            "gate_success_counts_out_of_64":good,
            "gate":"Use joint exact on remaining 3 fresh blocks iff the 95% two-sided Clopper-Pearson interval lies inside [.33,.67]; otherwise use direct; no extra oracle calls.",
            "cost_columns":["direct_logical","routed_logical","route_probability","pooled_paid_saving_lower","pooled_paid_saving_upper"],
            "cost_rows":out.tolist(),"all18_macro":means.tolist(),
            "logical_macro_saving_pct":float(100*(1-means[1]/means[0])),
            "proof":"Given the first complete block and its raw history, each chosen exact kernel on future IID raw draws returns the same target product law. Iterate conditional distributions. First 64 raw draws are unconditionally IID, although the routing decision may be correlated with the first block's total cost/labels."}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data",type=Path,help="path to public checksum-pinned .csv.gz")
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    panel=posterior_panel(read_data(args.data))
    mats=build_kernels()
    p=np.array([x["p_finite_ensemble"] for x in panel])
    pv=np.array([x["p_independent_validation"] for x in panel])
    gap=np.array([x["evaluation_mean_spend_gap"] for x in panel])
    se=np.array([x["evaluation_gap_se"] for x in panel])
    from rational_275_three_checkpoint import ThreeCheckpointExact275
    exact=ThreeCheckpointExact275()
    report={"source_url":SOURCE,"source_sha256":SOURCE_SHA,"version":1,"gate_notes":{
        "decision":"offline pilot; no normalized business gain or GPU promotion assumed",
        "prelisted_primary":"absolute error in P(min(N_A,N_B)<=m/4) on all 18 fixed strata",
        "separate_cash_metric":"observed evaluation-half unweighted dollars per whole cohort minus exact h-TS, not currency improvement over actual historical policy",
        "population":"one randomized trial; 18 fixed segments, not 18 independent field trials",
        "posteriors":"train-half independent Bayesian-bootstrap uniforms; primary ensemble sample WITH replacement; second independent ensemble approximates continuous-p uncertainty",
        "continuous_coverage":"validation-only simultaneous 95% Clopper-Pearson across 18 p's and Lipschitz propagation (numerically evaluated; not a mechanized interval proof)",
        "offline_skip":"if best pinned fixed-cap policy misstates quarter-shortfall chance by <1pp in all strata, do not launch GPU for an alleged reward benefit",
        "money_interval":"normal 95%, conditional on fixed train ensemble and disjoint evaluation cohorts; not a sequential regret estimate",
        "equal_budget":"bounded first policies matched on maximum physical queries, not equal mean queries; eventual exact rows separately priced",
        "uninformative_negative_control":"direct beta-vs-beta computation if using conjugate binary outcomes; if ensemble is inspectable, enumerate once instead of compiling a drawn label",
    },"ensemble_draws_each":K,"independent_seeds":SEEDS,"strata":panel,"panels":{}}
    for h,m,band in [(2.75,32,(.33,.67)),(1.5,128,(.45,.55))]:
        mask=(p>=band[0])&(p<=band[1])
        data={}
        for name,(table,cost) in mats[h].items():
            r=eval_policy(p,h,m,table,cost)
            v=eval_policy(pv,h,m,table,cost)
            e=r["abs_quarter_shortfall_risk_error"]
            delta=r["expected_mens_count_minus_target"]
            money=float(np.mean(delta*gap))
            sem=float(np.sqrt(np.sum((delta*se)**2))/len(gap))
            item={"all18_mean":{k:float(z.mean()) for k,z in r.items()},
                  "all18_primary_max":float(e.max()),"strata_primary_gt_or_eq_1pp":int((e>=.01).sum()),
                  "in_band_mean":{k:float(z[mask].mean()) for k,z in r.items()} if mask.any() else None,
                  "validation_all18_primary_mean":float(v["abs_quarter_shortfall_risk_error"].mean()),
                  "continuous_95_macro_primary_interval":continuous_error_bound(panel,h,m,table),
                  "heldout_revenue_diff_vs_target":money,"heldout_revenue_diff_95_normal":[money-1.96*sem,money+1.96*sem],"money_unit":MONEY_UNIT,
                  "by_stratum":{k:z.tolist() for k,z in r.items()}}
            data[name]=item
        report["panels"][str(h)]={"h":h,"m":m,"registered_band":list(band),
            "n_finite_ensemble_in_band":int(mask.sum()),"n_validation_CI_inside_band":sum(r["validation_continuous_p_simultaneous_95"][0]>=band[0] and r["validation_continuous_p_simultaneous_95"][1]<=band[1] for r in panel),
            "methods":data}
        if h==2.75:
            onband=np.asarray([finite_final_cost(float(z),exact) for z in p])
            report["panels"][str(h)]["separate_eventual_exact_work"]={"pointwise_interval_columns":["joint_paid_lower","joint_paid_upper","direct_scalar_paid_lower","direct_scalar_paid_upper"],
                "mean_over_18":onband.mean(axis=0).tolist(),"mean_in_registered_band":onband[mask].mean(axis=0).tolist(),
                "n_joint_definitely_cheaper_than_pinned_scalar":int(sum(onband[:,1]<onband[:,2])),
                "n_scalar_definitely_cheaper_than_joint":int(sum(onband[:,3]<onband[:,0])),
                "rows":onband.tolist(),"warning":"Matched no-deadline semantics only; these are cost envelopes (up to 63 unused rows), not native timings or claims against every exact compiler."}
            report["panels"][str(h)]["secondary_no_extra_pilot_router"]=history_router(panel,exact)
    result=json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n"
    if args.out:args.out.write_text(result)
    else:print(result,end="")


if __name__=="__main__":
    main()
