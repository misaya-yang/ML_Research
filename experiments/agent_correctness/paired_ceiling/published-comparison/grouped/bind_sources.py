"""Which submitted sources can map to which displayed patches, without using grades?"""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from urllib.error import HTTPError

from known_records import BOARD, OLD, OLD_DIGEST, read
from read_counts import RUNS


def digest(data):
    return sha256(data).hexdigest()


def feasible(choices, offered_count):
    required = set(range(offered_count))
    names = list(choices)
    return [dict(zip(names, row)) for row in product(*(choices[n] for n in names))
            if set(x for x in row if x is not None) == required]


def fallback_choices(maps, name, incumbent):
    return sorted({incumbent if m[name] is None else m[name] for m in maps})


def case(task):
    tid = task["id"]
    fname = "10_selection_state_machine_with_ensembled_solutions/0.json"
    url = ("https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/"
           "592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/"
           f"{tid}/{fname}")
    raw = read(url)
    assert digest(raw) == task["files_at_fixed_revision"][fname]
    candidates = json.loads(raw)["candidates"]
    hashes = [digest(c["patch"].encode()) for c in candidates]
    assert len(set(hashes)) == len(hashes)
    inc = hashes.index(task["incumbent_sha256"])
    all_options = [None, *range(len(hashes))]
    from_exact = {"codemonkeys": [inc]}
    from_logs = {"codemonkeys": [inc]}
    evidence = {}
    for name, (_, run) in RUNS.items():
        if name == "codemonkeys":
            continue
        link = f"{BOARD}{run}/logs/{tid}/patch.diff"
        try:
            patch = read(link)
        except HTTPError as err:
            if err.code not in (403, 404):
                raise
            evidence[name] = {"url": link, "http_status": err.code, "status": "unavailable_log"}
            from_exact[name] = from_logs[name] = all_options
            continue
        h = digest(patch)
        record = {"url": link, "sha256": h, "bytes": len(patch)}
        if h in hashes:
            index = hashes.index(h)
            from_exact[name] = from_logs[name] = [index]
            record.update(status="exact_offered_text", index=index)
        elif not patch or len(patch.decode().split("\n")) == 1:
            # The builder filters the original prediction. An empty evaluation
            # log patch is evidence for that status only under a log/prediction match.
            from_exact[name] = all_options
            from_logs[name] = [None]
            record["status"] = "logged_text_fails_construction_filter"
        else:
            from_exact[name] = from_logs[name] = all_options
            record["status"] = "log_text_not_joined"
        evidence[name] = record
    a, b = feasible(from_exact, len(hashes)), feasible(from_logs, len(hashes))
    assert a and b
    return {"id": tid, "offered_sha256_in_presentation_order": hashes, "incumbent_index": inc,
            "log_evidence": evidence, "valid_assignments_using_matched_text": len(a),
            "valid_assignments_if_filtered_log_equals_original_prediction": len(b),
            "example_interact_to_incumbent_choices_using_matched_text": fallback_choices(a, "interact", inc),
            "example_interact_to_incumbent_choices_if_log_matches": fallback_choices(b, "interact", inc)}


if __name__ == "__main__":
    old = OLD.read_bytes()
    assert digest(old) == OLD_DIGEST
    cases = [t for t in json.loads(old)["tasks"] if t["id"] in ("astropy__astropy-13033", "astropy__astropy-13453")]
    assert len(cases) == 2
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(case, cases))
    print(json.dumps(result, indent=2, sort_keys=True))
