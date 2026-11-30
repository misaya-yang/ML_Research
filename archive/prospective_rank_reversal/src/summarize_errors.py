"""Describe evaluation outcomes of the locked list without refitting a rule."""
import math
from collections import Counter
from study import DISC, EVAL, job_receipt, read, sha, stage, write


def main():
    stage("descriptions");job_receipt("evaluate")
    f=read(DISC/"predictions_frozen.json");truth=read(EVAL/"truth.json")["rows"]
    r=read(EVAL/"results.json")
    if r["predictions_sha256"]!=sha(DISC/"predictions_frozen.json") or r["truth_sha256"]!=sha(EVAL/"truth.json"):
        raise ValueError("Gate inputs no longer agree")
    selected=f["selected"]["heldout_increment"];out=[];fail=Counter()
    for rank,i in enumerate(selected,1):
        row=f["rows"][i];actual=truth[i];s=row["direction"]
        uniform=actual["uniform_gap"]*s;weighted=actual["weighted_gap"]*s
        if actual["truth"]: tag="confirmed"
        elif uniform>=0:tag="already_ahead_or_tied_under_uniform"
        else:tag="still_behind_or_tied_after_reweighting"
        fail[tag]+=1
        left,right=f["models"][row["left"]],f["models"][row["right"]]
        overtaken=(left,right) if s==1 else (right,left)
        out.append(dict(rank=rank,forecast_row=i,overtaker=overtaken[0],opponent=overtaken[1],
                        uniform_gap_for_overtaker=uniform,weighted_gap_for_overtaker=weighted,
                        observed=actual["truth"],failure_class=tag))
    positives=r["actual_positive_pairs"];k=r["alert_budget"]
    write(EVAL/"diagnosis.json",dict(calls=out,outcome_counts={s:fail[s] for s in ("confirmed","already_ahead_or_tied_under_uniform","still_behind_or_tied_after_reweighting")},
          maximum_possible_recall_at_K=min(k,positives)/positives if positives else None,
          registered_recall_implied_hits=math.ceil(.2*positives),registered_precision_implied_hits=math.ceil(.5*k),
          heldout_questions=r["holdout_access"]["valid_questions"],primary_below_zero_scores=sum(f["rows"][i]["scores"]["heldout_increment"]<=0 for i in selected),
          primary_estimate_strict_flips=sum(f["rows"][i]["scores"]["heldout_increment"]>0 for i in selected),
          sources={"results":sha(EVAL/"results.json"),"truth":sha(EVAL/"truth.json"),"forecasts":sha(DISC/"predictions_frozen.json")}),immutable=True)


if __name__=="__main__":main()
