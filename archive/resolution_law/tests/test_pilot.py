"""Synthetic pilot fixtures never generate outcomes for a study split."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from allocator import identified_cell,pilot_data,pilot_indices
from profiles import cell_stats
from replay import policy_gamma


def test_masked_diffusion_pilot_charges_observed_paths():
    depths=[0,3,6,10,14,18,22];m=dict(cell="D1",split="synthetic",B=1,K=16,depths=depths,problem_ids=list(range(512)),cap=25)
    groups={}
    for pid in m["problem_ids"]:
        def row(kind,t,j):
            r=dict(problem_id=pid,root_id=pid,kind=kind,step=t,cont_id=j,events={"E":(pid+j+t)%3==0},
                   nfe_spent=25-t,wall_s_share=.1,seed=100000*pid+100*t+j+10,
                   row_index=1+t*20+j)
            if kind=="base":r.update(seed=100000*pid+99000,row_index=0)
            return r
        groups[pid]=[row("base",0,-1)]+[row("fresh" if t==0 else "cont",t,j) for t in depths for j in range(16)]
    sub,selected,clusters,charge,used=pilot_data(m,groups)
    assert charge==16*(6*25+8*sum(25-t for t in depths if t>0))
    assert len(set(clusters))==16 and all(len(x)==6+8*(len(depths)-1) for x in selected.values())
    assert pilot_indices(clusters,11).shape==(11,16)
    cell=cell_stats(sub,selected,"E");v=identified_cell(cell,"couple","couple",6)
    assert np.isfinite(policy_gamma(v,"couple",50))


if __name__=="__main__":
    test_masked_diffusion_pilot_charges_observed_paths()
