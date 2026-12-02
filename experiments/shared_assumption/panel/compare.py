"""Two selectors consume identical public candidate predictions and reference records."""

import argparse
import itertools
import json
from fractions import Fraction
from pathlib import Path


def select(task, bank, source):
    # Ask a pair on which candidates predict different equality relations.
    options = task["candidates"]
    names = list(options)
    pairs = itertools.combinations(range(len(task["events"])), 2)
    for i, j in pairs:
        agrees = [options[n]["partition"][i] == options[n]["partition"][j] for n in names]
        if agrees[0] != agrees[1]:
            observed = bank[source]["traces"][task["id"]]
            return {"source": source, "events": [task["events"][i], task["events"][j]],
                    "selected": names[agrees.index(observed[i] == observed[j])]}
    return {"source": source, "selected": None}


def exhaustive(task, bank, source):
    # Generic version-space baseline. Check whether the full observation admits a
    # one-to-one relabeling of a candidate's predicted symbols.
    observed = bank[source]["traces"][task["id"]]
    survivors = []
    for name, info in task["candidates"].items():
        pairs = set(zip(info["partition"], observed))
        if len(pairs) == len(set(info["partition"])) == len(set(observed)):
            survivors.append(name)
    return survivors


def active_bayes(task, bank, source):
    # With arbitrary source-local renaming, the first token has one possible
    # equality pattern. Enumerating every pair thus includes every two-step plan.
    options = task["candidates"]
    best_score = -1
    for i, j in itertools.combinations(range(len(task["events"])), 2):
        joint = {True: dict.fromkeys(options, 0), False: dict.fromkeys(options, 0)}
        for truth in options:
            for source_model, data in options.items():
                # An illustrative symmetric source; any reliability in (1/2,1)
                # gives the same query ranking and final selection in this panel.
                mass = Fraction(3 if truth == source_model else 1, 8)
                relation = data["partition"][i] == data["partition"][j]
                joint[relation][truth] += mass
        score = sum(max(p.values()) for p in joint.values())
        if score > best_score:
            best_score = score
            best_pair, best_joint = (i, j), joint
    i, j = best_pair
    values = bank[source]["traces"][task["id"]]
    posterior = best_joint[values[i] == values[j]]
    return {"source": source, "events": [task["events"][i], task["events"][j]],
            "selected": max(posterior, key=posterior.get)}


def version(text):
    return tuple(map(int, text.split()[-1].split(".")))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bank", type=Path)
    args = parser.parse_args()
    protocol = json.loads(Path(__file__).with_name("protocol.json").read_text())
    bank = json.loads(args.bank.read_text())
    out = {}
    for key in protocol["sources"]:
        assert version(protocol["sources"][key]) == version(bank[key]["python"])
    for task in protocol["tasks"]:
        target = version(task["target"])
        nearest = min(bank, key=lambda key: tuple(abs(x-y) for x, y in zip(target, version(bank[key]["python"]))))
        paired = select(task, bank, nearest)
        full = exhaustive(task, bank, nearest)
        out[task["id"]] = {"paired": paired, "generic_two_step": active_bayes(task, bank, nearest),
                           "generic_full_version_space": full,
                           "blue_only": select(task, bank, "blue")["selected"]}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
