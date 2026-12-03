"""Read official single-instance logs only for the six previously archived empty-of-success pools."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import product
import json
from urllib.request import Request, urlopen


BUCKET = "https://swe-bench-submissions.s3.amazonaws.com/verified/"
REPORT_PATH = "{run}/logs/{task}/report.json"
EXAMPLE = "astropy__astropy-14369"


def read_bytes(cache, key, url):
    if cache:
        return (cache / key).read_bytes()
    request = Request(url, headers={"User-Agent": "six-previously-seen-tasks"})
    with urlopen(request, timeout=25) as reply:
        return reply.read()


def inspect(known, run_names, cache):
    tasks = {row["id"]: row for row in known["tasks"] if row["expanded_good"] == 0}
    assert len(known["tasks"]) == 13 and len(tasks) == 6 and EXAMPLE in tasks

    def read_report(pair):
        task, name = pair
        url = BUCKET + REPORT_PATH.format(run=run_names[name], task=task)
        body = read_bytes(cache, f"{name}-{task}.json", url)
        report = json.loads(body)
        assert set(report) == {task}
        result = report[task]
        assert result["patch_exists"] and result["patch_successfully_applied"]
        assert isinstance(result["resolved"], bool)
        return task, name, result, hashlib.sha256(body).hexdigest()

    reports = {task: {} for task in tasks}
    positives = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        for task, name, result, digest in executor.map(read_report, product(tasks, run_names)):
            reports[task][name] = {"resolved": result["resolved"], "sha256": digest}
            if result["resolved"]:
                positives.append((task, name))
    assert positives == [(EXAMPLE, "open_hands")]
    patch_url = BUCKET + f"{run_names['open_hands']}/logs/{EXAMPLE}/patch.diff"
    patch = read_bytes(cache, "open_hands-14369.diff", patch_url)
    pool_path = f"evaluation/verified/20250126_codemonkeys/trajs/{EXAMPLE}/09_solution_ensemble.json"
    pool_url = f"https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/{known['archive_commit']}/{pool_path}"
    pool_bytes = read_bytes(cache, "old_14369_pool", pool_url)
    assert hashlib.sha256(pool_bytes).hexdigest() == tasks[EXAMPLE]["files_at_fixed_revision"]["09_solution_ensemble.json"]
    pool = json.loads(pool_bytes)["patch_to_results"]
    assert len(pool) == 5 and sum(pool.values()) == 0
    assert patch and all(patch.decode().strip() != candidate.strip() for candidate in pool)
    assert (tasks[EXAMPLE]["final_distinct"], tasks[EXAMPLE]["final_good"]) == (10, 0)
    return {
        "run_names": run_names,
        "report_url_template": BUCKET + REPORT_PATH,
        "per_task_reports": reports,
        "verified_wide_only_tasks": sorted({task for task, _ in positives}),
        "example_extra_patch_url": patch_url,
        "example_extra_patch_sha256": hashlib.sha256(patch).hexdigest(),
        "example_actual_pool_url": pool_url,
        "example_extra_patch_present_in_actual_pool": False,
    }
