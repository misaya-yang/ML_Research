"""Open the registered November bank once; apply the common item-level missingness rule."""
import numpy as np
from study import WAVE, protocol, read, require_stage, sha, write
from wave_data import project_scores, seal_matrix


def main():
    require_stage("wavejudge");cfg=protocol()["wave"];d=read(WAVE/"design.json")
    raw,r=project_scores(d,"target")
    mats={};kept={};dropped={}
    for i,task in enumerate(d["tasks"]):
        key=f"t{i:03d}";a=raw[key];valid=np.isfinite(a).all(axis=1)&((a>=0)&(a<=1)).all(axis=1)
        ids=d["ids"]["target"][task]
        kept[task]=[q for q,y in zip(ids,valid,strict=True) if y]
        dropped[task]=[q for q,y in zip(ids,valid,strict=True) if not y]
        mats[key]=a[valid]
    eligible=all(len(dropped[t])<=.05*len(d["ids"]["target"][t]) and
                 len(kept[t])>=cfg["minimal_geometry"]["minimum_target_per_task"] for t in d["tasks"])
    r.update(kept_ids=kept,dropped_ids=dropped,eligible=eligible,design_sha256=sha(WAVE/"design.json"))
    if eligible:r["npz_sha256"]=seal_matrix(WAVE/"target.npz",mats)
    write(WAVE/"quality.json",r,immutable=True)
    if not eligible:raise ValueError("Target does not meet the registered data quality gate")


if __name__=="__main__":main()
