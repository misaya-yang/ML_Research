"""Score frozen evidence actions on developer episodes. No held-out path is accepted."""
import argparse
from collections import Counter, defaultdict
import os
from build_cases import jl
from score_cases import correct
from study import DESIGN, DEV, finished, protocol, read, relative, sha, write


def main(panel, planner, reader, judge):
    if os.environ.get("WITNESS_STAGE") != f"score_evidence_{panel}_{planner}_{reader}_{judge}":
        raise PermissionError("Use the CPU scoring job")
    protocol()
    finished(f"evidence_actions_{panel}_{planner}_{reader}_{judge}")
    finished("clark_dev_gold")
    root = DEV / panel
    folder = root / ("slot_" + planner)
    output = folder / f"evidence_actions_{reader}_{judge}.json"
    probes = read(folder / f"evidence_{reader}_{judge}.json")["choices"]
    actions = read(output)["rows"]
    truth = {x['item_id']: x for x in jl(DESIGN / "clark/dev_gold.jsonl")}
    cases = {x['item_id']: x for x in read(root / "cases.json")}
    mappings = {x['item_id']: x for x in read(folder / "mapping.json")}
    samples = {}
    for base in (root, folder):
        samples.update({x['id']: x for x in jl(base / ("reader_" + reader) / "rows.jsonl")})
    metrics = defaultdict(Counter)
    deltas = []
    for row in actions:
        key = row["item_id"]
        case = cases[key]
        ref = truth[key]["new"]
        cached = samples[case["old_call"]]["answer"]
        fresh = samples[case["fresh_call"]]["answer"]
        eligible = ref["status"] == truth[key]["old"]["status"] == "unique"
        line = {}
        for name, result in row["actions"].items():
            counts = metrics[name]
            calls = {x or mappings[key]["modes"]["schema"]["neutral_with_update"] for x in result["generations"]}
            counts["requests"] += 1
            counts["additional_generations"] += len(calls)
            counts["probes"] += len(result["probes"])
            counts["fallbacks"] += result["used_fallback"]
            counts["probe_s"] += sum(probes[c]["cost_s"] for c in result["probes"])
            counts["generation_batch_s"] += sum(samples[c]["batch_model_s"] / samples[c]["batch_n"] for c in calls)
            if eligible:
                ok = bool(correct(result["answer"], ref))
                base = bool(correct(fresh, ref))
                keep = bool(correct(cached, ref))
                counts["graded"] += 1
                counts["correct"] += ok
                counts["ordinary_fresh_correct"] += base
                counts["rescued_vs_fresh"] += ok and not base
                counts["broke_vs_fresh"] += base and not ok
                counts["cached_right_broken"] += keep and not ok
                counts["cached_wrong_repaired"] += not keep and ok
                line[name] = ok
        if eligible:
            deltas.append(dict(item_id=key, outcomes=line))
    destination = folder / f"score_evidence_{reader}_{judge}"
    write(destination / "paired.json", deltas, immutable=True)
    write(destination / "metrics.json", dict(arms=metrics, sources={relative(x):sha(x) for x in
        (output, folder / f"evidence_{reader}_{judge}.json", DESIGN / "clark/dev_gold.jsonl",destination / "paired.json")},
        scope="Case-enriched developer panel. Total time and admission not measured by this component contrast."), immutable=True)
    print({k:[v['correct'],v['graded'],v['rescued_vs_fresh'],v['broke_vs_fresh']] for k,v in metrics.items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for key in ("panel", "planner", "reader", "judge"):
        ap.add_argument("--" + key, default="pilot" if key == "panel" else "small")
    a = ap.parse_args()
    main(a.panel, a.planner, a.reader, a.judge)
