"""Reproduce the forecast, bound, and charged-allocator figures from audited JSON."""
import argparse
import json
import os
import numpy as np
from bank_common import guard

OUT=guard.RUNS/"analysis"


def pyplot():
    os.environ.setdefault("MPLCONFIGDIR",str(OUT/".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size":9,"axes.spines.right":False,"axes.spines.top":False})
    return plt


def confidence(ax,x,y,lo,hi,color,marker):
    ax.vlines(x,lo,hi,color=color,alpha=.36,lw=.8)
    ax.scatter(x,y,s=23,marker=marker,color=color,edgecolor="white",lw=.35,zorder=3)


def limits(rows,xkey):
    values=[1.]
    for r in rows:
        values.extend([r[xkey],r["gamma_real"],*r["gamma_ci95"]])
        if xkey=="gamma_pred":values.extend(r["dev_ci95"])
    lo,hi=min(values),max(values);pad=max(.035,.05*(hi-lo))
    return max(0,lo-pad),hi+pad


def prediction_figure(plt,points):
    families={"resume_after_checked_failure":("Checked resume · oracle on MATH","#14657a"),"branch2_fixed_t":("Fixed pair branch","#9b5222"),
              "branchM_dev_optimal":("Dev-selected branching","#386642"),
              "entropy_branch_fixed_t_approximation":("Entropy-triggered branch","#775389")}
    markers={"L1":"o","L2":"s","L3":"^","L3b":"v","L4":"P","L5":"D","D1.E1":"X","D1.E2":"<","D2.E1":">"}
    present=[family for family in families if any(r["family"]==family for r in points)]
    n=len(present)
    fig=plt.figure(figsize=(max(5,3.1*n),3.8),constrained_layout=True)
    grid=fig.add_gridspec(2,n,height_ratios=[5,1])
    lo,hi=limits(points,"gamma_pred")
    for i,family in enumerate(present):
        ax=fig.add_subplot(grid[0,i]);title,color=families[family]
        ax.plot([lo,hi],[lo,hi],"--",color="#888d94",lw=1)
        ax.axhline(1,color="#d7dadc",lw=.7);ax.axvline(1,color="#d7dadc",lw=.7)
        for r in (r for r in points if r["family"]==family):
            ax.hlines(r["gamma_real"],*r["dev_ci95"],color=color,alpha=.35,lw=.8)
            confidence(ax,r["gamma_pred"],r["gamma_real"],*r["gamma_ci95"],color,markers[r["cell"]])
        ax.set_title(title,color=color,loc="left")
        ax.set(xlabel="Frozen predicted gain",xlim=(lo,hi),ylim=(lo,hi),aspect="equal")
        if i==0:ax.set_ylabel("Held-out gain")
    legend=fig.add_subplot(grid[1,:]);legend.axis("off")
    cells=[c for c in markers if any(r["cell"]==c for r in points)]
    for c in cells:legend.scatter([],[],color="#434a50",marker=markers[c],label=c,s=25)
    legend.legend(loc="upper center",ncol=min(len(cells),max(4,3*n)),frameon=False,fontsize=8)
    legend.text(.5,.04,"Horizontal bars show uncertainty in the dev estimate. Vertical bars show uncertainty in the held-out gain.",
                ha="center",transform=legend.transAxes,fontsize=8)
    return fig


def validation():
    sha=guard.require_prediction_freeze()
    data=json.loads((OUT/"validation/validation.json").read_text())
    assert data["prediction_sha256"]==sha
    plt=pyplot()
    fig=prediction_figure(plt,data["points"])
    folder=OUT/"figures";folder.mkdir(parents=True,exist_ok=True)
    fig.savefig(folder/"pred_vs_real.png",dpi=210);plt.close(fig)
    rows=[r for r in data["bounds"] if not r["reference_only"]]
    fig,ax=plt.subplots(figsize=(5.6,4.3),constrained_layout=True)
    lo,hi=limits(rows,"gamma_bound")
    ax.fill_between([lo,hi],[lo,lo],[lo,hi],color="#e9f1ed",alpha=.8)
    ax.plot([lo,hi],[lo,hi],"--",color="#686e73",lw=1)
    for r in rows:
        fk=r["family"]=="selection_smc_fk"
        confidence(ax,r["gamma_bound"],r["gamma_real"],*r["gamma_ci95"],"#a85a30" if fk else "#175f76","^" if fk else "o")
    for label,color,marker in [("Early coupling","#175f76","o"),("FK resampling","#a85a30","^")]:
        ax.scatter([],[],color=color,marker=marker,label=label,s=23)
    ax.legend(frameon=False);ax.set(xlabel="Frozen upper bound on gain",ylabel="Held-out gain",xlim=(lo,hi),ylim=(lo,hi))
    fig.savefig(folder/"bounds.png",dpi=210);plt.close(fig)


def allocator():
    sha=guard.require_prediction_freeze()
    data=json.loads((OUT/"allocator/allocator.json").read_text())
    assert data["prediction_sha256"]==sha
    plt=pyplot();fig,axes=plt.subplots(3,1,figsize=(8.5,7.5),constrained_layout=True)
    for ax,mul in zip(axes,[2,4,8]):
        rows=[r for r in data["cells"] if r["multiplier"]==mul]
        ax.axhline(1,color="#7c858a",ls="--",lw=.9)
        for i,r in enumerate(rows):
            ax.scatter(i+.13,r["oracle"]["gamma"],s=22,marker="D",facecolor="none",edgecolor="#ad6a38")
            if r["gamma"] is None:
                ax.annotate("infeasible",(i-.11,0),xytext=(0,4),textcoords="offset points",
                            ha="center",va="bottom",fontsize=7,rotation=45,color="#853e30")
            else:
                confidence(ax,i-.1,r["gamma"],*r["gamma_ci95"],"#175f76","o")
        ax.set_xticks(range(len(rows)),[r["cell"] for r in rows])
        ax.set_ylabel("Gain");ax.set_title(f"Budget of {mul} mean dev trajectory lengths",loc="left",fontsize=10)
        ax.set_ylim(bottom=0);ax.grid(axis="y",alpha=.12)
    axes[0].scatter([],[],label="Charged allocator",color="#175f76",s=24)
    axes[0].scatter([],[],label="Held-out oracle ceiling",facecolor="none",edgecolor="#ad6a38",marker="D",s=23)
    axes[0].legend(frameon=False,ncol=2,fontsize=8)
    fig.savefig(OUT/"figures/allocator.png",dpi=210);plt.close(fig)


def prefix_archive():
    doc=json.loads((OUT/"archives/prefix_consistency.json").read_text())
    seal=guard.require_sealed(doc["run_id"])[0]
    assert seal["rows_sha256"]==doc["rows_sha256"]
    rows=doc["statistics"]
    plt=pyplot()
    fig,axes=plt.subplots(1,2,figsize=(9.4,max(3.6,.41*len(rows)+1.25)),sharey=True,constrained_layout=True)
    labels=[f"{r['model']} / {r['dataset']}   {r['prefix_kept']:.0%}" for r in rows]
    for ax,title,left,right,band,color in [
        (axes[0],"Repeating the original wrong answer","same_wrong","fresh_same","same_difference_ci95","#7d5937"),
        (axes[1],"Reaching a correct answer","rescue","fresh_success","rescue_difference_ci95","#266372")]:
        ax.axvline(0,color="#798187",lw=.9,ls="--")
        for i,r in enumerate(rows):
            y=len(rows)-1-i;lo,hi=r[band]
            ax.hlines(y,lo,hi,color=color,lw=1.6)
            ax.plot(r[left]-r[right],y,"o",color=color,ms=4)
        ax.set_title(title,loc="left",fontsize=10)
        ax.set_xlabel("Regeneration minus fresh probability")
        ax.grid(axis="x",alpha=.14)
    axes[0].set_yticks(np.arange(len(rows))[::-1],labels,fontsize=8)
    fig.suptitle("Prefix Consistency archive · fraction of realized output retained",fontsize=11)
    folder=OUT/"figures";folder.mkdir(exist_ok=True,parents=True)
    fig.savefig(folder/"archive_prefix_consistency.png",dpi=210);plt.close(fig)


def precision_figure(plt,final,initial):
    from matplotlib.lines import Line2D
    from report_tables import CELL_NAMES
    rows=[c for c in final["cells"] if c["split"]=="dev"]
    original={c["cell"]:c for c in initial["cells"] if c["split"]=="dev"}
    fig,(ax,status)=plt.subplots(1,2,sharey=True,figsize=(8.7,.6*len(rows)+1.35),
                                gridspec_kw={"width_ratios":[4.6,1.15]},constrained_layout=True)
    ax.axvline(0,color="#6a7278",ls="--",lw=1)
    for i,r in enumerate(rows):
        y=len(rows)-1-i
        old=original[r["cell"]]
        extended=old["run_ids"]!=r["run_ids"]
        if extended and old["A_ci"] is not None:
            ax.hlines(y+.12,*old["A_ci"],color="#92999b",lw=1)
            ax.plot(old["A"],y+.12,"o",ms=4.5,mec="#73797b",mfc="white")
        if r["A_ci"] is not None:
            offset=-.12 if extended else 0.
            ax.hlines(y+offset,*r["A_ci"],color="#206578",lw=1.8)
            ax.plot(r["A"],y+offset,"o",color="#206578",ms=5)
        label=r["regime"] if r["A_ci"] is not None else ("interval unidentified" if r["A"] is not None else "area unidentified")
        status.text(0,y,label,va="center",fontsize=9,color="#183f48" if r["classified"] else "#5c6265")
    ax.set_yticks(np.arange(len(rows))[::-1],[r["cell"]+"  "+CELL_NAMES[r["cell"]] for r in rows],fontsize=8)
    ax.set_ylim(-.5,len(rows)-.5);ax.grid(axis="x",alpha=.15)
    ax.set_xlabel("Signed area between the resolution curve and the compute diagonal")
    ax.set_title("Paired 95% intervals",loc="left",fontsize=10)
    status.set_title("G1 class",loc="left",fontsize=10);status.axis("off")
    handles=[Line2D([],[],color="#206578",marker="o",lw=1.8,ms=4.5,label="Final dev estimate")]
    if any(original[r["cell"]]["run_ids"]!=r["run_ids"] for r in rows):
        handles.append(Line2D([],[],color="#92999b",marker="o",mfc="white",lw=1,ms=4,label="Before extension"))
    ax.legend(handles=handles,loc="lower center",bbox_to_anchor=(.5,1.03),frameon=False,ncol=2,fontsize=8)
    return fig


def precision():
    path=OUT/"atlas/atlas.json"
    decision=json.loads((OUT/"gates/G1.json").read_text())
    assert decision["verdict"] and decision["atlas_sha256"]==guard.sha256_file(path)
    final=json.loads(path.read_text());initial=final
    if decision["extension_usage"] is not None:
        design=json.loads((OUT/"gates/G1_extension_plan.json").read_text())
        pre=OUT/"atlas/pre_extension/atlas.json"
        assert guard.sha256_file(pre)==design["original_atlas_files"]["atlas.json"]
        initial=json.loads(pre.read_text())
    for src in decision["inputs"]:
        assert guard.require_sealed(src["run_id"])[0]["rows_sha256"]==src["rows_sha256"]
    plt=pyplot();fig=precision_figure(plt,final,initial)
    fig.savefig(OUT/"figures/atlas_precision.png",dpi=210);plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("figure",choices=["validation","allocator","prefix_archive","precision"])
    {"validation":validation,"allocator":allocator,"prefix_archive":prefix_archive,"precision":precision}[p.parse_args().figure]()
