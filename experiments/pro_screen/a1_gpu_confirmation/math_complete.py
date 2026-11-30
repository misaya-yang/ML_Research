"""Score both frozen sources on the previously interrupted full-answer panel."""

import csv
import gzip
import json
import math
import os
from pathlib import Path
import statistics

for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[env] = "1"
import numpy as np

from evaluate import OUT, costs, file_hash, summarize, write_csv

DRAFTS = OUT.parent / "a1_answers/drafts"


def load_trees(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(line) for line in f]


def main():
    policy = json.loads((OUT/"dev_policy_lock.json").read_text())["policy"]
    previous = json.loads((DRAFTS/"draft_lock.json").read_text())
    assert file_hash(DRAFTS/"documents.csv") == previous["documents_sha256"]
    with (DRAFTS/"documents.csv").open() as f:
        docs = list(csv.DictReader(f))
    assert len(docs) == 64
    rows, arms, law_hashes = [], {}, {}
    for arm in ("direct", "draft"):
        paths = [DRAFTS / f"{arm}_laws_{s}.jsonl.gz" for s in ("p","q")]
        law_hashes.update({p.name:file_hash(p) for p in paths})
        sources = [load_trees(p) for p in paths]
        subset = []
        for doc, p0, q0 in zip(docs, *sources, strict=True):
            assert doc["title"] == p0["unique_id"] == q0["unique_id"]
            p,q = (np.asarray(x["complete_answer_weights"]) for x in (p0,q0))
            assert p.shape == q.shape == (100,) and np.all((p>0) & (q>0))
            assert max(abs(math.fsum(p)-1), abs(math.fsum(q)-1)) < 2e-14
            target = p*q
            target /= target.sum()
            gold = int(doc["observed_answer"])
            subset.append(dict(panel=arm, doc=doc["doc"], title=doc["title"], p_mode=f"{p.argmax():02d}",
                q_mode=f"{q.argmax():02d}", p_correct=int(p.argmax()==gold), q_correct=int(q.argmax()==gold),
                target_correct=int(target.argmax()==gold), target_gold=float(target[gold]), **costs(p,q,policy)))
        rows.extend(subset)
        arms[arm] = summarize(subset)
    old = json.loads((DRAFTS/"matched_gold_comparisons.json").read_text())
    assert old["questions"] == len(docs) and old["sampler_outputs"] == 0
    for model, rec in old["by_source"].items():
        for arm in ("direct","draft"):
            assert sum(r[model+"_correct"] for r in rows if r["panel"] == arm) == rec[arm]["correct"]
        diff = rec["correct_difference"]
        wins, losses = diff["increases"], diff["decreases"]
        n = wins+losses
        diff["two_sided_exact_mcnemar_p"] = min(1., 2*sum(math.comb(n,i) for i in range(min(wins,losses)+1)) / 2**n)
    # Z = ||p||_2 ||q||_2 cos(p,q). This decomposes the paired within-question
    # log-cost change exactly; it is separate from a ratio of arithmetic means.
    direct = {r["title"]: r for r in rows if r["panel"]=="direct"}
    changes = []
    for after in (r for r in rows if r["panel"]=="draft"):
        before = direct[after["title"]]
        norm_p_cost = -.5*math.log(after["p2"]/before["p2"])
        norm_q_cost = -.5*math.log(after["q2"]/before["q2"])
        cosines = [r["Z"]/math.sqrt(r["p2"]*r["q2"]) for r in (before,after)]
        alignment_cost = -math.log(cosines[1]/cosines[0])
        total = math.log(after["paired"]/before["paired"])
        assert abs(norm_p_cost+norm_q_cost+alignment_cost-total) < 1e-12
        changes.append({"question":after["title"],"direct_Z":before["Z"],"draft_Z":after["Z"],
                        "p_norm_log_cost":norm_p_cost,"q_norm_log_cost":norm_q_cost,"alignment_log_cost":alignment_cost,
                        "total_log_cost":total,"direct_same_mode":int(before["p_mode"]==before["q_mode"]),
                        "draft_same_mode":int(after["p_mode"]==after["q_mode"])})
    terms = {key:statistics.fmean(r[key] for r in changes) for key in
             ("p_norm_log_cost","q_norm_log_cost","alignment_log_cost","total_log_cost")}
    mechanism = {"lower_overlap_after_draft":sum(r["draft_Z"] < r["direct_Z"] for r in changes),
                 "same_mode_direct":sum(r["direct_same_mode"] for r in changes),
                 "same_mode_draft":sum(r["draft_same_mode"] for r in changes),
                 "mean_paired_log_cost_terms":terms,"geometric_mean_cost_ratio":math.exp(terms["total_log_cost"]),
                 "arithmetic_mean_cost_ratio":arms["draft"]["means"]["paired"]/arms["direct"]["means"]["paired"]}
    result = {"panel_sha256":previous["documents_sha256"],"law_sha256":law_hashes,"arms":arms,"overlap_change":mechanism,
              "gold":old["by_source"],"q_reference_check":json.loads((DRAFTS/"q_checkpoints_prefill/prefix_validation.json").read_text()),
              "new_stochastic_samples":0,"measurement":"Analytical full-answer product query costs; gold only for scoring."}
    write_csv(OUT/"second_math_costs.csv", rows)
    write_csv(OUT/"math_overlap_changes.csv", changes)
    (OUT/"second_math_summary.json").write_text(json.dumps(result,indent=2)+"\n")
    for arm, val in arms.items():
        print(arm, val["n"], val["means"]["paired"], val["means"]["routed"], val["savings_vs_pair"])
    print({k:[v[a]["correct"] for a in ("direct","draft")] for k,v in old["by_source"].items()})


if __name__ == "__main__":
    main()
