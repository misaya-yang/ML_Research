"""Nested-bank sufficient statistics, matched-cost units and paired cluster intervals."""
from collections import Counter,defaultdict
import json
from math import comb
from pathlib import Path
import numpy as np

from bank_common import digest,guard,load_manifest,resolved_run,verify_extension_parent
from run_state import save


def load_bank(run,split):
    if split=="test":
        guard.require_prediction_freeze()
    run=resolved_run(run)
    folder=guard.run_dir(run)
    job=json.loads((folder/"job.json").read_text())
    manifest_path=Path(job["cmd"][job["cmd"].index("--manifest")+1])
    m=load_manifest(manifest_path)
    if m["split"]!=split:
        raise ValueError("Wrong requested split, refusing to read outcomes")
    rows=guard.load_sealed_rows(run)
    guard.assert_split(rows,split)
    sha=guard.sha256_file(manifest_path)
    seal=json.loads((folder/"SEALED").read_text())
    assert len(rows)==m["expect_rows"]==job["expect_rows"]==seal["expect_rows"]
    assert all(r["manifest_sha"]==sha and r["sampler_hash"]==m["sampler_hash"] and
               r["grader_hash"]==m.get("grader_sha",m.get("event_hash")) for r in rows)
    groups=defaultdict(list)
    for r in rows:
        groups[r["problem_id"]].append(r)
    assert list(groups)==m["problem_ids"] and all(len(g)==m["rows_per_problem"] for g in groups.values())
    source=dict(run_id=run,rows_sha256=seal["rows_sha256"],manifest_sha256=sha,
                wrapper_elapsed_s=seal["elapsed_s"],attempt=seal["attempt"])
    if split=="test":source.update(started_utc=job["started_utc"],ended_utc=seal["ended_utc"])
    if m["purpose"]=="atlas_extension":
        parent=guard.load_sealed_rows(verify_extension_parent(m));guard.assert_split(parent,"dev")
        assert len(parent)==m["parent_n"]*m["rows_per_problem"]
        for old,copy in zip(parent,rows[:len(parent)],strict=True):
            assert copy["origin_run"]==m["parent_run"] and copy["origin_row_sha"]==digest(old)
            assert all(copy.get(k)==v for k,v in old.items() if k not in ("manifest_sha","purpose"))
        source["parent"]=dict(run_id=m["parent_run"],rows_sha256=m["parent_rows_sha"],
                              manifest_sha256=m["parent_manifest_sha"])
    return m,groups,source


def factorial(s,k,m):
    return comb(s,m)/comb(k,m)


def pairs_duplicate(seqs):
    counts=Counter(tuple(s) for s in seqs)
    return sum(comb(n,2) for n in counts.values())/comb(len(seqs),2)


def area(cost,g):
    x=np.asarray(cost);y=np.asarray(g)
    if np.any(np.diff(x)<-1e-12):
        raise ValueError("Expected stopping costs must be nondecreasing")
    xx=np.unique(np.r_[.1,x[(x>.1)&(x<.9)],.9])
    excess=np.interp(xx,x,y)-xx
    return float(np.sum(np.diff(xx)*(excess[:-1]+excess[1:])*.5))


def cell_stats(m,groups,event):
    is_diff=event is not None
    depths=[0,*[t for t in m["depths"] if t]]
    k=m["K"]
    unit_names=["iid"]+[f"{family}@{t}" for t in depths for family in
               ["resume",*[f"branch{j}" for j in range(2,k+2)]]]
    data=[]
    dupe=[]
    duplicate_depth=defaultdict(list)
    flags=Counter()
    depth_zero=[]
    all_seeds=set()
    for pid,rows in groups.items():
        def y(r):
            return r["events"][event] if is_diff else r["correct"]
        def cost(r):
            return r["nfe_spent"] if is_diff else r["gen_len"]
        bases=[r for r in rows if r["kind"]=="base"]
        fresh=[r for r in rows if r["kind"]=="fresh"]
        assert len(fresh)==k and len(bases)==m["B"]
        iid=fresh+bases
        p=sum(map(y,iid))/len(iid)
        p2=factorial(sum(map(y,iid)),len(iid),2)
        ell=np.mean([cost(r) for r in iid])
        s=[p]; c=[ell]
        prefixes=[];moments=[];all_phi=[];prefix_values=[]
        by=defaultdict(list)
        for r in rows:
            if r["seed"] is not None:
                if r["seed"] in all_seeds: raise ValueError("Duplicate sampled trajectory key")
                all_seeds.add(r["seed"])
            if r["kind"] in ("resolved","cont"):
                by[(r.get("base_id",0),r.get("tau",r.get("step")))].append(r)
        if is_diff:
            depth_zero.append((np.mean(list(map(y,fresh))),y(bases[0])))
        else:
            prompt=bases[0]["prompt_ids"]
            assert all(b["prompt_ids"]==prompt for b in bases)
            for r in iid:
                flags["prefix_total"]+=1
                flags["prefix_good"]+=int(r["prefix_sha"]==r["prompt_hash"]==digest(prompt) and r["prefix_len"]==0)
                flags["cap_good"]+=int(r["max_tokens"]==m["cap"] and 0<r["gen_len"]==len(r["gen_ids"])<=m["cap"]
                                       and r["finished"]!=r["truncated"])
        for tau in depths:
            prefixes.append(np.mean([min(tau,cost(r)) for r in iid]))
            em=[];qs=[];cs=[];rs=[];rc=[];vhat=[]
            for b in bases:
                lanes=fresh if tau==0 else by[(b.get("base_id",0),tau)]
                assert len(lanes)==k
                if not is_diff and tau:
                    prefix=b["gen_ids"][:tau]
                    expected_sha=digest(prompt+prefix)
                    for r in lanes:
                        flags["prefix_total"]+=1
                        flags["prefix_good"]+=int(r["prefix_sha"]==expected_sha and r["prefix_len"]==len(prefix))
                        absorbing=tau>0 and b["gen_len"]<=tau
                        valid=(r["kind"]=="resolved" and r["max_tokens"]==r["gen_len"]==0 and y(r)==y(b)) if absorbing else (
                            r["kind"] in ("fresh","cont") and r["max_tokens"]==m["cap"]-tau and
                            0<r["gen_len"]==len(r["gen_ids"])<=r["max_tokens"])
                        flags["cap_good"]+=int(valid)
                    if tau and len(prefix)==tau and b["gen_len"]>tau:
                        sibling=pairs_duplicate([r["gen_ids"] for r in lanes])
                        ref=pairs_duplicate([r["gen_ids"] for r in fresh])
                        dupe.append((sibling,ref))
                        duplicate_depth[tau].append((sibling,ref,np.mean([r["gen_len"] for r in lanes])))
                elif is_diff:
                    assert all(cost(r)==m["cap"]-tau for r in lanes)
                nsuccess=sum(map(y,lanes))
                vhat.append(nsuccess/k)
                mean_cost=np.mean([cost(r) for r in lanes])
                em.append(factorial(nsuccess,k,2))
                # The independent base suffix is an additional draw after conditioning.
                # At depth zero the same fresh rows can be used with each independent base.
                fail=k+1-nsuccess-y(b)
                qs.append([factorial(fail,k+1,n) for n in range(1,k+2)])
                cs.append([cost(b)+(n-1)*mean_cost for n in range(1,k+2)])
                rs.append(y(b)+(1-y(b))*nsuccess/k)
                rc.append(cost(b)+(1-y(b))*mean_cost)
            phi=np.mean(qs,axis=0)
            moments.append(p2 if tau==0 else np.mean(em))
            all_phi.append(phi)
            prefix_values.append(vhat)
            s.extend([np.mean(rs),*(1-phi[1:])]);c.extend([np.mean(rc),*np.mean(cs,axis=0)[1:]])
        data.append(dict(id=pid,p=p,p2=p2,ell=ell,prefix=prefixes,e2=moments,phi=all_phi,Vhat=prefix_values,S=s,C=c))
    arr={k:np.asarray([d[k] for d in data],dtype=float) for k in ("p","p2","ell","prefix","e2","phi","Vhat","S","C")}
    elapsed=sum(float(r.get("decode_batch_s_share",r.get("wall_s_share",0))) for g in groups.values() for r in g)
    decode=sum(float(r.get("decode_only_s_share",0)) for g in groups.values() for r in g)
    tokens=sum(cost(r) for g in groups.values() for r in g)
    duplicate=np.mean(dupe,axis=0) if dupe else None
    checks=dict(prefix_total=flags["prefix_total"],prefix_exact=flags["prefix_good"],cap_good=flags["cap_good"],
                sibling_duplicate=float(duplicate[0]) if dupe else None,iid_duplicate=float(duplicate[1]) if dupe else None,
                duplicate_excess=float(duplicate[0]-duplicate[1]) if dupe else None,
                tokens_or_nfe=tokens,engine_decode_s=decode,batch_wall_s=elapsed,
                decode_or_nfe_per_s=tokens/(elapsed if is_diff else decode))
    checks["duplicates_by_depth"]={str(t):dict(groups=len(a),sibling=float(np.mean(a,0)[0]),
              fresh=float(np.mean(a,0)[1]),mean_suffix_tokens=float(np.mean(a,0)[2]))
              for t,a in duplicate_depth.items()}
    if not is_diff:
        checks["prefill_tokens"]=sum(r["prefill_tokens"] for rr in groups.values() for r in rr)
        checks["truncation"]={}
        for kind in ("fresh","base","cont"):
            selected=[r for rr in groups.values() for r in rr if r["kind"]==kind]
            checks["truncation"][kind]=dict(n=len(selected),truncated=sum(r["truncated"] for r in selected),
                    rate=sum(r["truncated"] for r in selected)/len(selected) if selected else None)
    return dict(cell=m["cell"]+("."+event if event else ""),split=m["split"],ids=list(groups),depths=depths,
                units=unit_names,arrays=arr,checks=checks,depth_zero=np.asarray(depth_zero),diff=is_diff)


def cluster_indices(cell,nboot=2000,seed=63917):
    n=len(cell["ids"])
    size=32 if cell["diff"] else 1
    assert n%size==0
    groups=np.arange(n).reshape(n//size,size)
    rng=np.random.default_rng(seed)
    return groups[rng.integers(len(groups),size=(nboot,len(groups)))].reshape(nboot,n)


def ci(x):
    a=np.asarray(x,dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Unidentified bootstrap replicate")
    return np.quantile(a,[.025,.975],axis=0).T.tolist()


def cost_band(x,y,bx,by):
    grid=np.unique(np.r_[np.linspace(0,max(.9,float(x[-1])),101),x])
    curves=np.array([np.interp(grid,xx,yy) for xx,yy in zip(bx,by,strict=True)])
    return dict(cost_grid=grid.tolist(),G_grid=np.interp(grid,x,y).tolist(),G_grid_ci=ci(curves))


def curve(cell,idx):
    a=cell["arrays"]
    p=a["p"][idx].mean(axis=-1);p2=a["p2"][idx].mean(axis=-1)
    denom=p-p2
    if np.any(denom<=0):
        raise ValueError("Unidentified task variance")
    x=a["prefix"][idx].mean(axis=-2)/a["ell"][idx].mean(axis=-1)[...,None]
    y=(a["e2"][idx].mean(axis=-2)-p2[...,None])/denom[...,None]
    return x,y


def summarize(cell,source):
    bs=cluster_indices(cell)
    all_rows=np.arange(len(cell["ids"]))
    a=cell["arrays"]
    observed_den=a["p"].mean()-a["p2"].mean()
    boot_den=a["p"][bs].mean(1)-a["p2"][bs].mean(1)
    if observed_den<=0 or np.any(boot_den<=0):
        # Preserve all measured problems. An undefined normalization cannot
        # supply a finite registered CI or a classified dev cell.
        x=a["prefix"].mean(0)/a["ell"].mean()
        y=None if observed_den<=0 else curve(cell,all_rows)[1]
        return dict(cell=cell["cell"],split=cell["split"],depths=cell["depths"],c=x.tolist(),
               G=None if y is None else y.tolist(),A=None if y is None else area(x,y),G_ci=None,
               G_grid_ci=None,A_ci=None,regime="unclassified",classified=False,mean_length=float(a["ell"].mean()),
               n_problems=len(cell["ids"]),clusters=len(all_rows)//(32 if cell["diff"] else 1),
               n_bootstrap=len(bs),undefined_bootstrap=int(np.sum(boot_den<=0)),variance_denominator=float(observed_den),
               identifiability="zero task variance denominator in point or bootstrap; all clusters retained",
               run_ids=[source["run_id"]],inputs=[source],checks=cell["checks"],phi_by_depth=a["phi"].mean(0).tolist())
    x,y=curve(cell,all_rows)
    bx,by=curve(cell,bs)
    areas=[area(xx,yy) for xx,yy in zip(bx,by)]
    interval=ci(areas)
    qualified=(interval[1]-interval[0])/2<=guard.prereg()["G1"]["ci_halfwidth_max_for_classification"]
    regime=("below" if interval[1]<0 else "above" if interval[0]>0 else "diagonal") if qualified else "unclassified"
    checks=dict(cell["checks"])
    if cell["diff"]:
        fresh,base=cell["depth_zero"].T
        contrast=fresh-base
        bounds=ci(contrast[bs].mean(1))
        iid_ci=ci(base[bs].mean(1))
        checks.update(depth_zero_iid_difference=float(contrast.mean()),depth_zero_difference_ci95=bounds,
                      iid_rate=float(base.mean()),iid_ci95=iid_ci,depth_zero_rate=float(fresh.mean()),
                      depth_zero_agrees=bool(iid_ci[0]<=fresh.mean()<=iid_ci[1]),
                      paired_difference_covers_zero=bounds[0]<=0<=bounds[1])
    return dict(cell=cell["cell"],split=cell["split"],depths=cell["depths"],c=x.tolist(),G=y.tolist(),
                G_ci=ci(by),c_ci=ci(bx),A=area(x,y),A_ci=interval,regime=regime,classified=qualified,
                mean_length=float(a["ell"].mean()),n_problems=len(cell["ids"]),
                clusters=bs.shape[1]//(32 if cell["diff"] else 1),n_bootstrap=len(bs),
                run_ids=[source["run_id"]],inputs=[source],checks=checks,
                phi_by_depth=a["phi"].mean(0).tolist(),**cost_band(x,y,bx,by))


def extract(run,split):
    m,groups,source=load_bank(run,split)
    for event in (list(m["events"]) if m["cell"].startswith("D") else [None]):
        yield cell_stats(m,groups,event),source,m


def diagnostic_slice(run):
    m,groups,source=load_bank(run,"dev")
    design=json.loads((guard.RUNS/"analysis/bootstrap/smoke_diagnostic_design.json").read_text())
    spec=next(x for x in design["slices"] if x["cell"]==m["cell"])
    cohort=m["problem_ids"][:spec["first_n_dev_ids"]]
    b,k=spec["first_B_base_indices"],spec["first_K_sibling_indices"]
    slots=spec["depth_indices_LLM_or_steps_diffusion"]
    is_diff=m["cell"].startswith("D")
    depths=slots if is_diff else [m["depths"][s] for s in slots]
    selected={}
    for pid in cohort:
        selected[pid]=[r for r in groups[pid] if r.get("base_id",0)<b and r["cont_id"]<k and
                       (r["kind"] in ("base","fresh") or r.get("tau",r.get("step")) in depths)]
    sub=dict(m,B=b,K=k,depths=depths)
    for event in (list(m["events"]) if is_diff else [None]):
        cell=cell_stats(sub,selected,event)
        summary=summarize(cell,source)
        summary["scope"]="Prespecified diagnostic slice; excluded from G0 verdict and atlas."
        save(guard.RUNS/f"analysis/smoke/diagnostic_{cell['cell']}.json",summary)


def write_profile(cell,source,m):
    summary=summarize(cell,source)
    subdir="smoke" if m["purpose"]=="gate_smoke" else "atlas"
    save(guard.RUNS/f"analysis/{subdir}/{cell['cell']}_{cell['split']}.json",summary)
    if m["purpose"] in ("atlas","atlas_extension"):
        a=cell["arrays"]
        if cell["diff"]:
            ids=["pooled_roots"]
            p,p2,e2,phi,ell,prefix=[a[k].mean(axis=0,keepdims=True) for k in ["p","p2","e2","phi","ell","prefix"]]
        else:
            ids=cell["ids"]
            p,p2,e2,phi,ell,prefix=[a[k] for k in ["p","p2","e2","phi","ell","prefix"]]
        values=[]
        for i,pid in enumerate(ids):
            var=e2[i]-p2[i];denom=p[i]-p2[i]
            values.append(dict(id=pid,p=float(p[i]),p2=float(p2[i]),e_v2=e2[i].tolist(),mean_fresh_cost=float(ell[i]),
                mean_prefix_cost=prefix[i].tolist(),cost_fraction=(prefix[i]/ell[i]).tolist(),
                var=var.tolist(),g=(var/denom).tolist() if denom>0 else [None]*len(var),phi=phi[i].tolist()))
        independent_second=float(a["p2"].mean())
        denominator=float(a["p"].mean()-independent_second)
        shared=a["e2"].mean(axis=0)
        components=dict(mean_independent_success=float(a["p"].mean()),
            mean_independent_pair_success=independent_second,within_problem_denominator=denominator,
            mean_same_prefix_pair_success=shared.tolist(),resolved_variance=(shared-independent_second).tolist(),
            explanation="Resolved variance subtracts independent-pair success from same-prefix pair success. "
                        "These are finite-bank estimates; their observed difference can be negative. "
                        "The registered curve and interval retain the full difference.")
        save(guard.RUNS/f"analysis/{subdir}/{cell['cell']}_{cell['split']}_moments.json",
             dict(inputs=[source],depths=cell["depths"],moments=values,resolution_components=components))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("run");parser.add_argument("--split",choices=["dev","test"],required=True)
    args=parser.parse_args()
    for cell,source,m in extract(args.run,args.split):
        write_profile(cell,source,m)
