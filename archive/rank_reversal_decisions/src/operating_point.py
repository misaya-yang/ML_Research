"""What the probability model promises at a specified alert budget and precision target."""
import argparse
import json
from pathlib import Path


def operating_point(frozen,target):
    if not 0<target<=1:raise ValueError("target must be in (0,1]")
    method=frozen["primary"];ix=frozen["selected"][method]
    p=[frozen["rows"][i]["scores"][method] for i in ix]
    if any(a<b for a,b in zip(p,p[1:])):raise ValueError("The list is not ranked by probability")
    cum=0.;longest=0
    for k,value in enumerate(p,1):
        cum+=value
        if cum/k>=target:longest=k
    return dict(fixed_calls=len(ix),estimated_hits=cum,estimated_precision=cum/len(ix),required_precision=target,
                fixed_budget_clears_model_expectation=cum/len(ix)>=target,
                individually_above_target=[i for i,v in zip(ix,p) if v>=target],
                max_mean_precision_prefix=longest,prefix_indices=ix[:longest],
                prefix_model_precision=sum(p[:longest])/longest if longest else None,
                scope="Decision under the fitted predictive model. This changes neither the registered K nor the scoring gate; no distribution-free guarantee.")


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("forecast",type=Path);parser.add_argument("--precision",type=float,default=.5)
    a=parser.parse_args();print(json.dumps(operating_point(json.loads(a.forecast.read_text()),a.precision),indent=2))
