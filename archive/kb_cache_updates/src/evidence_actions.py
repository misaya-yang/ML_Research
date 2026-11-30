"""Development action menu with costs and explicit abstention on inconclusive sources."""
import argparse
import os
import numpy as np
from build_cases import jl
from study import DEV, finished, protocol, read, sha, write


def main(panel, planner, reader, judge):
    stage = f"evidence_actions_{panel}_{planner}_{reader}_{judge}"
    if os.environ.get("WITNESS_STAGE") != stage:
        raise PermissionError("Use the registered CPU slot")
    protocol()
    root = DEV / panel
    folder = root / ("slot_" + planner)
    probe = folder / f"evidence_{reader}_{judge}.json"
    finished(f"evidence_{panel}_{planner}_{reader}_{judge}")
    src = read(probe)
    cases = {x["item_id"]: x for x in read(root / "cases.json")}
    responses = {}
    for source in (root, folder):
        gen = source / ("reader_" + reader)
        if sha(gen / "rows.jsonl") != read(gen / "SEALED.json")["rows_sha256"]:
            raise ValueError("Reader bank changed")
        responses.update({x['id']: x for x in jl(gen / "rows.jsonl")})
    rows = []
    contexts = ("new", "new_only", "version_pair", "neutral_pair")
    for x in src["items"]:
        case = cases[x["item_id"]]
        old, fresh = (responses[case[a]]["answer"] for a in ("old_call", "fresh_call"))
        actions = {}
        for context in contexts:
            for use_prior in (False, True):
                for fallback, answer in (("keep", old), ("fresh", fresh)):
                    name = f"{context}_{'centered' if use_prior else 'direct'}_{fallback}"
                    needed = []
                    generations = []
                    decision = None
                    if x["eligible"]:
                        which = x["requests"]
                        needed.append(which[context])
                        measure = src["choices"][which[context]]
                        logits = np.asarray(measure["logits"]).mean(0)
                        if use_prior:
                            needed.append(which["without_evidence"])
                            prior = np.asarray(src["choices"][which["without_evidence"]]["logits"]).mean(0)
                            # The evidence-only change is diagnostic. Preserve the judge's
                            # uncertainty when it actually regards the input as insufficient.
                            index = int(np.argmax(logits[:2] - prior[:2])) if measure["label"] != 2 else 2
                        else:
                            index = measure["label"]
                        if index in (0, 1):
                            decision = x["values"][index]
                    if not x["binary"]:
                        # Even discovering that the open candidates coincide requires the
                        # current-value read. The serialized eligibility flag cannot be free.
                        if x.get("paid_open_candidate"):
                            generations.append(x["paid_open_candidate"])
                        else:
                            generations.append(None)
                    if decision is None and fallback == "fresh":
                        generations.append(case["fresh_call"])
                    actions[name] = dict(answer=answer if decision is None else decision,
                        used_fallback=decision is None, probes=needed, generations=generations)
        rows.append(dict(item_id=x['item_id'], actions=actions, binary=x["binary"], eligible=x["eligible"]))
    path = folder / f"evidence_actions_{reader}_{judge}.json"
    write(path, dict(rows=rows, probe_sha256=sha(probe),
          note="None denotes a paid open-candidate read for an ineligible open question; resolve from slot mapping for costs."), immutable=True)
    print(len(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for key in ("panel", "planner", "reader", "judge"):
        ap.add_argument("--" + key, default="pilot" if key == "panel" else "small")
    a = ap.parse_args()
    main(a.panel, a.planner, a.reader, a.judge)
