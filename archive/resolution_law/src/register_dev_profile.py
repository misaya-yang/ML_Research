"""Pin individual dev estimates before the evolving atlas is extended or merged."""
import argparse
import json
from bank_common import guard,resolved_run
from register_claims import field,register
from run_state import ledger


def register_run(logical):
    run=resolved_run(logical);seal=guard.require_sealed(run)[0]
    folder=guard.RUNS/"analysis/atlas";entries=[]
    for p in sorted(folder.glob("*_dev.json")):
        s=json.loads(p.read_text())
        if s["run_ids"]!=[run]:continue
        assert s["inputs"][0]["rows_sha256"]==seal["rows_sha256"] and s["split"]=="dev"
        dst=folder/"by_run"/run/p.name;dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():dst.open("xb").write(p.read_bytes())
        assert guard.sha256_file(p)==guard.sha256_file(dst)
        label=s["cell"]
        for k,phrase in [("n_problems","measured dev problems or roots"),("A","dev signed area"),
                         ("A_ci","dev signed-area interval"),("regime","dev classification")]:
            entries.append((run+"_"+label.replace(".","_")+"_"+k,dst,k,f"{label} {phrase} is {field(s,k)}."))
        baseline=guard.RUNS/"analysis/baselines"/p.name
        if baseline.is_file():
            controls=json.loads(baseline.read_text())
            assert controls["inputs"][0]["rows_sha256"]==seal["rows_sha256"] and controls["split"]=="dev"
            frozen=baseline.parent/"by_run"/run/baseline.name
            frozen.parent.mkdir(parents=True,exist_ok=True)
            if not frozen.exists():frozen.open("xb").write(baseline.read_bytes())
            assert guard.sha256_file(frozen)==guard.sha256_file(baseline)
            if label=="L2":
                for key,words in [("truncation_fraction","cap-hit fraction"),("truncation_ci95","cap-hit interval")]:
                    entries.append((run+"_L2_"+key,frozen,key,f"L2 independent dev samples' {words} is {controls[key]}."))
    if not entries:raise ValueError("No dev profile is available for this sealed run")
    title=run+" profile · ANALYZED"
    if title not in guard.LEDGER.read_text():
        ledger(title,["sealed source: "+run+" sha256 "+seal["rows_sha256"],*[e[-1] for e in entries]])
    for cid,src,key,words in entries:register(cid,src,key,guard.LEDGER,words)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run");register_run(p.parse_args().run)
