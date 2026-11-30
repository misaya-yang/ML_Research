"""Assemble audited live dev profiles with explicitly identified historical comparisons."""
import json
from pathlib import Path
import numpy as np
from bank_common import guard
from profiles import area,ci,cost_band
from run_state import save


def archive_curves():
    rows=guard.load_sealed_rows("CPU_thought_anchors_v1")
    guard.assert_split(rows,"archive")
    result=[]
    for model in sorted({r["model"] for r in rows}):
        pairs={}
        for r in rows:
            if r["model"]==model:pairs.setdefault(r["problem_id"],{})[r["correct"]]=r
        grid=[0,1,2,3,5,10,15,20,30,40,60,80,120,200]
        den=[];prefix=[];total=[];numer=[]
        for pair in pairs.values():
            fail,yes=pair[0],pair[1];a,b=fail["accuracy"],yes["accuracy"]
            p=(a[0]+b[0])/2
            if not 0<p<1:continue
            den.append(p*(1-p))
            fl=np.r_[0,np.cumsum(fail["chunk_chars"])];yl=np.r_[0,np.cumsum(yes["chunk_chars"])]
            total.append((1-p)*fl[-1]+p*yl[-1])
            prefix.append([(1-p)*fl[min(t,len(fl)-1)]+p*yl[min(t,len(yl)-1)] for t in grid])
            numer.append([0 if t==0 else .5*((1-p)*(p-(a[t] if t<len(a) else 0))+
                                              p*((b[t] if t<len(b) else 1)-p)) for t in grid])
        den=np.asarray(den);total=np.asarray(total);prefix=np.asarray(prefix);numer=np.asarray(numer)
        bs=np.random.default_rng(230117).integers(len(den),size=(2000,len(den)))
        x=prefix.sum(0)/sum(total);y=numer.sum(0)/sum(den)
        bx=prefix[bs].sum(1)/total[bs].sum(1)[:,None];by=numer[bs].sum(1)/den[bs].sum(1)[:,None]
        result.append(dict(cell="A-TA14" if "14b" in model else "A-TA8",model=model,split="archive",G=y.tolist(),
           c=x.tolist(),G_ci=ci(by),A=area(x,y),A_ci=ci([area(a,b) for a,b in zip(bx,by)]),n_problems=len(den),
           regime="archive descriptive",causal_gate_eligible=False,blind_test_eligible=False,depths=grid,
           run_ids=["CPU_thought_anchors_v1"],cost_unit="fraction of annotated reasoning characters",
           limitation="Archive string replacement, full resample caps and post-reasoning answer text prevent validation of the live conditional kernel.",
           **cost_band(x,y,bx,by)))
    return result


def merge():
    folder=guard.RUNS/"analysis/atlas";folder.mkdir(exist_ok=True,parents=True)
    cells=[]
    for p in sorted(folder.glob("*_dev.json")):
        r=json.loads(p.read_text())
        if r["split"]!="dev":raise ValueError(p)
        for inp in r["inputs"]:
            seal,job,_=guard.require_sealed(inp["run_id"])
            assert seal["rows_sha256"]==inp["rows_sha256"]
            manifest=Path(job["cmd"][job["cmd"].index("--manifest")+1])
            m=json.loads(manifest.read_text())
            assert m["purpose"] in ("atlas","atlas_extension") and m["split"]=="dev" and guard.sha256_file(manifest)==inp["manifest_sha256"]
        cells.append(dict(r,causal_gate_eligible=r["G"] is not None,blind_test_eligible=r["A_ci"] is not None))
    if not cells:raise ValueError("No live dev atlas profile")
    cells+=archive_curves()
    assert len(cells)==len({c["cell"] for c in cells})
    data=dict(cells=cells,descriptive_prefix_archive="analysis/archives/prefix_consistency.json",
              live_cost="expected generated tokens or image-NFE",
              archive_role="Plotted separately with a character axis; causal live-bank classifications alone feed G1.")
    save(folder/"atlas.json",data)
    return data


def plot(data):
    import os
    os.environ.setdefault("MPLCONFIGDIR",str(guard.RUNS/"analysis/.mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from math import ceil
    cells=data["cells"];cols=3
    names={"D1.E1":"CIFAR luminance","D1.E2":"CIFAR red–green variability","D2.E1":"Butterfly luminance",
           "L1":"QM15 math","L2":"Q3 thinking math","L3":"Direct Countdown","L3b":"Countdown with reasoning",
           "L4":"Q3 MBPP","L5":"Q3 non-thinking math","A-TA8":"Llama-8B archive","A-TA14":"Qwen-14B archive"}
    nrows=ceil(len(cells)/cols)
    fig=plt.figure(figsize=(10.1,2.85*nrows+.45),constrained_layout=True)
    grid=fig.add_gridspec(nrows+1,cols,height_ratios=[1.]*nrows+[.12])
    for i,s in enumerate(cells):
        ax=fig.add_subplot(grid[i//cols,i%cols])
        archived=s["split"]=="archive"
        color="#6F7479" if archived else "#ab572d" if s["cell"].startswith("D") else "#175f76"
        x=np.asarray(s["c"])
        limits=[-.25,1.25]
        ax.plot([0,1],[0,1],lw=1,color="#8f969a",ls="--")
        if s["G_grid_ci"] is not None:
            band=np.asarray(s["G_grid_ci"]);cx=np.asarray(s["cost_grid"])
            ax.fill_between(cx,band[:,0],band[:,1],color=color,alpha=.18,lw=0)
            limits.extend([float(band[:,0].min()),float(band[:,1].max())])
        if s["G"] is not None:
            g=np.asarray(s["G"]);ax.plot(x,g,"o-",color=color,lw=1.6,ms=3.6)
            limits.extend([float(g.min()),float(g.max())])
            if x[-1]<.9:ax.plot([x[-1],.9],[g[-1],g[-1]],":",color=color,lw=1)
        else:
            ax.text(.05,.85,"Outcome variance unidentified",transform=ax.transAxes,fontsize=8)
        low,high=np.floor(min(limits)*4)/4,np.ceil(max(limits)*4)/4
        ax.set(xlim=(0,1),ylim=(low,high),xlabel="Reasoning character fraction" if archived else "Expected compute fraction",
               ylabel="Estimated outcome resolution")
        subtitle="Descriptive archive" if archived else {"above":"Above diagonal","below":"Below diagonal",
                "diagonal":"Diagonal","unclassified":"Unclassified"}[s["regime"]]
        if low<-.25 or high>1.25:subtitle+=" · expanded y-axis"
        ax.set_title(s["cell"]+"  "+names.get(s["cell"],"")+"\n"+subtitle,loc="left",fontsize=10)
        ax.grid(alpha=.14);ax.spines[["right","top"]].set_visible(False)
    note=fig.add_subplot(grid[-1,:]);note.axis("off")
    note.text(.5,.5,"Shading shows pointwise 95% cluster intervals. Dotted tails show flat extrapolation.\n"
              "Panels use a common vertical scale unless marked. Expanded axes show the full empirical uncertainty.",
              transform=note.transAxes,ha="center",va="center",fontsize=8)
    dest=guard.RUNS/"analysis/figures/atlas_dev.png";dest.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(dest,dpi=210);plt.close(fig)


if __name__=="__main__":
    plot(merge())
