"""Recover dates and source attribution only for the 13 previously opened tasks."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from read_counts import RUNS


OLD = Path(__file__).resolve().parents[2]/"edit-history/receipt.json"
OLD_DIGEST = "28f36cbc3edbeb77cc1ea05a511ef07c5a5c2884dbea949d9d0a0f580003fce8"
BOARD = "https://swe-bench-submissions.s3.amazonaws.com/verified/"


def read(url):
    with urlopen(Request(url, headers={"User-Agent": "previously-opened-13-only"}), timeout=30) as f:
        return f.read()


def one(old):
    tid = old["id"]
    query = urlencode({"dataset": "princeton-nlp/SWE-bench_Verified", "config": "default", "split": "test",
                       "where": "\"instance_id\" = '" + tid + "'", "length": 1})
    url = "https://datasets-server.huggingface.co/filter?" + query
    rows = json.loads(read(url))["rows"]
    assert len(rows) == 1 and rows[0]["row"]["instance_id"] == tid
    created = rows[0]["row"]["created_at"]
    incumbent = int(old["task_scores"]["incumbent_08"])
    good, size = old["expanded_good"], old["expanded_distinct"]
    external_good = good - incumbent
    checks = {}
    outcomes = {"codemonkeys": incumbent}
    for name, (_, run) in RUNS.items():
        if name == "codemonkeys":
            continue
        if size == 5 and external_good in (0, 4):
            outcomes[name] = int(external_good == 4)
            continue
        link = f"{BOARD}{run}/logs/{tid}/report.json"
        try:
            body = read(link)
            report = json.loads(body)
            assert set(report) == {tid}
            ok = report[tid]["resolved"]
            assert type(ok) is bool
            outcomes[name] = int(ok)
            checks[name] = {"url": link, "sha256": sha256(body).hexdigest(), "resolved": ok}
        except HTTPError as err:
            if err.code not in (403, 404) or good != 0:
                raise
            # A missing single-task log cannot certify that an omitted patch failed.
            outcomes[name] = None
            checks[name] = {"url": link, "http_status": err.code}
    if size == 5:
        assert sum(outcomes.values()) == good
    return {"id": tid, "year": str(created[:4]), "created_at": created, "date_url": url,
            "source_correct": outcomes, "checks": checks, "offered_any_correct": bool(good),
            "selected_correct": old["task_scores"]["expanded_actual_10"], "distinct_offered": size,
            "offered_correct_count": good}


def records():
    raw = OLD.read_bytes()
    assert sha256(raw).hexdigest() == OLD_DIGEST
    old = json.loads(raw)["tasks"]
    assert len(old) == 13 and all(t["id"].startswith("astropy__astropy-") for t in old)
    with ThreadPoolExecutor(max_workers=3) as pool:
        return {"old_receipt_sha256": OLD_DIGEST, "known": list(pool.map(one, old))}


if __name__ == "__main__":
    print(json.dumps(records(), indent=2, sort_keys=True))
