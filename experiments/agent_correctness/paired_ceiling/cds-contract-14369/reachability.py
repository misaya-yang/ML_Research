"""Exact active-query calculation on recorded returns. No model or network access."""

from collections import deque
import json
import sys
from pathlib import Path


def observable(result):
    return tuple(sorted((key, value) for key, value in result.items() if key != "matches_expected"))


def graph(results, initial, require_disagreement):
    queries = sorted(results[initial[0]])
    todo = deque([initial])
    paths = {initial: []}
    states = []
    while todo:
        state = todo.popleft()
        children = {}
        for text in queries:
            observations = {observable(results[name][text]) for name in state}
            if require_disagreement and len(observations) < 2:
                continue
            child = tuple(name for name in state if results[name][text]["matches_expected"])
            if child == state:
                continue
            children.setdefault(child, []).append(text)
            if child not in paths:
                paths[child] = paths[state] + [text]
                todo.append(child)
        states.append({"survivors": state, "transitions": [
            {"to": child, "queries": inputs} for child, inputs in children.items()]})
    return {"num_states": len(states), "shortest_path_to_empty": paths.get(()),
            "terminal": [s["survivors"] for s in states if not s["transitions"]], "states": states}


def fixed_pair(results, initial):
    state = initial
    trace = []
    for text in ("10-26W/m2/s-1", "J/(m/s)"):
        obs = {name: dict(observable(results[name][text])) for name in state}
        different = len({observable(results[name][text]) for name in state}) > 1
        state = tuple(name for name in state if results[name][text]["matches_expected"])
        trace.append({"query": text, "returns_before_query": obs, "disagreement": different, "survivors": state})
    assert not state
    return trace


def audit(receipt):
    archived = tuple("ABCDE")
    panels = {"archived_five": archived, "five_plus_open_hands": archived + ("open_hands",)}
    out = {}
    for field in ("mrt_queries", "queries"):
        out[field] = {}
        results = {name: row[field] for name, row in receipt["variants"].items()}
        for label, panel in panels.items():
            restricted = graph(results, panel, True)
            free = graph(results, panel, False)
            assert len(free["shortest_path_to_empty"]) == 2
            restricted_path = restricted["shortest_path_to_empty"]
            if field == "mrt_queries":
                assert restricted_path is None
            else:
                assert len(restricted_path) == 2
            out[field][label] = {
                "only_current_disagreements": restricted,
                "unrestricted_shortest_path_to_empty": free["shortest_path_to_empty"],
                "public_two_query_trace": fixed_pair(results, panel),
            }
    return out


if __name__ == "__main__":
    receipt = json.loads(Path(sys.argv[1]).read_bytes())
    print(json.dumps(audit(receipt), ensure_ascii=False, indent=2, sort_keys=True))
