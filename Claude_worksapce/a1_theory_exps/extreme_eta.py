"""Read-only, phase-aware speed snapshot for the extreme CPU run."""
import argparse, datetime as dt, json, math, os, re
from pathlib import Path
import exp1_fractional_separation as e1
import exp2_eta_exponent as e2
import exp3_k_dependence as e3
import exp6_phase_diagram as e6
import exp7_constant_gap as e7
from common import split_alpha

def read_cells(path):
    rows={}
    if path.exists():
        for l in path.read_text().splitlines():
            try:
                row=json.loads(l)
                rows[row["key"]]=row
            except (ValueError, KeyError):
                pass
    return rows

def plan():
    al,fs=e1.grid(False,True)
    n1=5*sum(1 for f,sizes in fs.items() for a in al for m in sizes
             if f!="two_heads_tail" or math.ceil(m**e1.fam_kw(f,a)["d"])<=2**60)
    al=["9/4","11/4","7/2","15/4","17/4","9/2","11/2"]
    keys={(a,r,f"{h:.4g}",n) for a in al for r in range(1,split_alpha(a)[1]+2)
          for _,h,n,_ in e2.worst_configs(a,r,1e7,16)}
    n3=3+62*len(e3.families(False,[],True))
    return {e1.EXP:n1,e2.EXP:len(keys),e3.EXP:n3}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--save",type=Path)
    a=p.parse_args(); d=a.out
    started=dt.datetime.fromisoformat((d/"started_at_utc").read_text().strip())
    now=dt.datetime.now(dt.timezone.utc); hh=(now-started).total_seconds()/3600
    totals=plan()
    names=[e1.EXP,e2.EXP,e3.EXP,"exp4_exactness",e6.EXP,e7.EXP]
    lines=[f"# Extreme CPU throughput snapshot ({now.isoformat(timespec='seconds')})",
           "",f"Wall time since launch: {hh:.3f} h. Rates count unique persisted records.",
           "ETAs are linear projections for active phases, not deadlines; later cells are heterogeneous.",
           "", "| Experiment / timed phase | Finished / scheduled | Cells/h | Remaining h by observed mean rate |",
           "|---|---:|---:|---:|"]
    for name in names:
        rows=read_cells(d/name/"cells.jsonl")
        log=d/(name+".log"); lg=log.read_text(errors="replace") if log.exists() else ""
        tag=name
        if name=="exp4_exactness":
            m=re.search(r"(\d+) chunks to run",lg);total=int(m.group(1)) if m else None
        elif name==e6.EXP:
            if len([k for k in rows if k.startswith("ETk|") and not k.endswith("k=1")])<68:
                tag+=" (MC phase; analytic phase follows)";total=68
            else:
                total=17*(5+len(e6.alphas(False,True)))
        elif name==e7.EXP:
            phase1=[v for k,v in rows.items() if k.startswith("phase1|")]
            p1=len(e7.alpha_grid(False,True))
            if len(phase1)<p1:
                tag+=" (search phase only; MC ETA unknown)";total=p1
            else:
                total=p1+sum(len(x["top"]) for x in phase1)
                tag+=" (search + MC; phases not comparable)"
        else: total=totals.get(name)
        done=len(rows)
        rate=done/hh if hh>0 else 0
        eta=(total-done)/rate if total is not None and rate>0 else None
        estr=f"{max(0,eta):.2f}" if eta is not None else "unknown"
        if name==e7.EXP and "search + MC" in tag and done<total: estr="unknown (mixed phases)"
        lines.append(f"| {tag} | {done} / {total if total is not None else '?'} | {rate:.1f} | {estr} |")
    lines+=["","Large jobs may be skipped by their declared draw ceiling; a saved cell is not necessarily an uncensored MC result.",
            "A failed runner or unfinished phase should be read alongside runner.log and experiment logs."]
    report="\n".join(lines)+"\n"
    if a.save:a.save.write_text(report)
    print(report,end="")
if __name__=="__main__": main()
