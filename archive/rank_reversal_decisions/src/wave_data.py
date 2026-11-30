"""Prepare October A/B panels and a separate November LiveBench target wave."""
from collections import Counter, defaultdict
import hashlib
import html
import io
import json
from math import isfinite
import os
import re
import tempfile
import unicodedata

import numpy as np
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from study import DESIGN, FIRST_SRC, OLD, REPO, WAVE, WS, locked, module, protocol, read, relative, require_stage, sha, write


TASKS = ("instruction_following/paraphrase", "language/connections")
RELEASE = "2024-11-25"
HISTORICAL_SIZE = 1_136
EXPECTED_PER_ROLE = 24
TARGET_SIZE = 50
EXPECTED_MODELS = 22
OCTOBER_REVISION = "5896e3b11081702c7f93f4733605fa4f5a072a11"
APRIL_REVISION = "9704e5da7bfbefe75ac1482a13de827127295993"
JUDGMENT = "leaderboard-00000-of-00001.parquet"
TEST = "test-00000-of-00001.parquet"
FIRST = REPO / "results/local_runs/independent_directions_20261128/witness_transfer/raw/source"
AXES = ("question_id", "category", "task", "model", "turn", "tstamp")
SOURCES = {
    "october": (OLD / "input/livebench_2024-10-22/model_judgment" / JUDGMENT,
                "8f490d557d86b5dab0da9db1169142f69ebe69907fbaba361b4f00e4fe4f171d", OCTOBER_REVISION),
    "april": (OLD / "input/model_judgment" / JUDGMENT,
              "35ad896970151776145c96b31c5ddb3a2749ea9a1d91e6b7f1a4c4c04735182a", APRIL_REVISION),
    "language": (OLD / "input/language" / TEST,
                 "76ba142afd242ca02d6baa8bb737608d2b416674f311d8f9d798b4e3908a499c",
                 "3ada32a2e53d5e04e57fa503384cb85ce9116c40"),
    "instruction_following": (OLD / "input/instruction_following" / TEST,
                               "a9bb97bbaf8788142c310bcb33d50e2f6f5df8cbd8b8c3db677816b06f0f4f25",
                               "0868379c4b5cf62aeacaf8be4f08fced815c81bb"),
    "mmlu_pro": (FIRST / "mmlu_pro_test.parquet",
                 "0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8",
                 "b189ec765aa7ed75c8acfea42df31fdae71f97be"),
    "bbh": (FIRST / "bbh/meta-llama__Llama-3.1-8B-Instruct-details_3245.zip",
            "f2bb4327cd42e059a0d5a0ea20106c905e327134b44d901a30d0ad3109671ae3",
            "0ee4de2661854b588474c211bebe97dc1e434237"),
}


def checked_source(name):
    path, digest, revision = SOURCES[name]
    if sha(path) != digest:
        raise ValueError(f"Pinned source {name} changed")
    return path, dict(file=relative(path), sha256=digest, revision=revision)


def old_panels(path):
    """Read only the A/B projections from the old immutable pretty-printed cohort."""
    selected = {}
    with path.open("rb", buffering=0) as stream:
        for line in stream:
            if line.rstrip() == b'  "roles": {':
                break
        else:
            raise ValueError("Frozen October cohort has no role block")
        for role in ("A", "B"):
            if stream.readline().strip() != b'"' + role.encode() + b'": {':
                raise ValueError("Expected October roles in frozen A/B order")
            allowed = {}
            for line in stream:
                if line.rstrip() in (b"    },", b"    }"):
                    break
                if line.startswith(b'      "'):
                    task = line.split(b'"', 2)[1].decode()
                    if task in TASKS:
                        items = []
                        for value in stream:
                            if value.rstrip() in (b"      ],", b"      ]"):
                                break
                            items.append(json.loads(value.strip().rstrip(b",")))
                        allowed[task] = items
            else:
                raise ValueError("October role block is truncated")
            if set(allowed) != set(TASKS) or sum(map(len, allowed.values())) != EXPECTED_PER_ROLE:
                raise ValueError(f"Unexpected October {role} size or task coverage")
            selected[role] = {task: allowed[task] for task in TASKS}
    return selected


def october_panels():
    folder = OLD / "design"
    cohort = folder / "cohort.json"
    receipt = read(folder / "cohort_lock.json")
    checksum = sha(cohort)
    if receipt["files"][relative(cohort)] != checksum:
        raise ValueError("October A/B assignment changed")
    inputs = read(folder / "external_sources.json")
    questions = folder / "questions.json"
    checksum_questions = sha(questions)
    if inputs["questions"]["sha256"] != checksum_questions:
        raise ValueError("October question index changed")
    return old_panels(cohort), read(questions), {
        "assignment": dict(file=relative(cohort), sha256=checksum, projected_roles=["A", "B"]),
        "questions": dict(file=relative(questions), sha256=checksum_questions, scope="whole historical text reference"),
    }


def axes(path):
    return pq.ParquetFile(path).read(columns=list(AXES), use_threads=False).to_pylist()


def latest_lanes(rows, selected):
    """Index single-turn cells by greatest timestamp and reject ties at that timestamp."""
    found = defaultdict(dict)
    tied = defaultdict(set)
    counts = Counter()
    for index, row in enumerate(rows):
        qid = str(row["question_id"])
        task = f'{row["category"]}/{row["task"]}'
        if selected.get(qid) != task:
            continue
        ts, name = row["tstamp"], row["model"]
        if row["turn"] != 1 or not isinstance(ts, (int, float)) or not isfinite(ts) or not name:
            counts["invalid_axis_rows"] += 1
            continue
        prev = found[qid].get(name)
        if prev is not None:
            counts["repeated_model_item_rows"] += 1
        if prev is None or ts > prev[0]:
            found[qid][name] = (ts, index)
            tied[qid].discard(name)
        elif ts == prev[0]:
            tied[qid].add(name)
    for qid, names in tied.items():
        for name in names:
            del found[qid][name]
    counts["tied_latest"] = sum(map(len, tied.values()))
    return found, dict(counts)


def day(value):
    return str(value)[:10] if value is not None else None


def future_items(historical_ids, apr_rows):
    judged = {(str(r["question_id"]), f'{r["category"]}/{r["task"]}') for r in apr_rows if r["turn"] == 1}
    items, receipts = {}, {}
    for key in TASKS:
        category, task = key.split("/", 1)
        path, receipts[category] = checked_source(category)
        frame = pq.ParquetFile(path)
        required = ("question_id", "category", "task", "turns", "livebench_release_date")
        optional = ("release_date", "livebench_removal_date", "citation", "raw_id", "task_prompt", "instruction_id_list")
        columns = [name for name in required + optional if name in frame.schema_arrow.names]
        if set(required) - set(columns):
            raise ValueError(f"Missing required question identity metadata in {category}")
        records = frame.read(columns=columns, use_threads=False).to_pylist()
        dates = defaultdict(set)
        for row in records:
            if row["category"] == category and row["task"] == task:
                dates[str(row["question_id"])].add(day(row["livebench_release_date"]))
        retained = {}
        for index, row in enumerate(records):
            qid = str(row["question_id"])
            if row["category"] != category or row["task"] != task or day(row["livebench_release_date"]) != RELEASE:
                continue
            turns = row["turns"]
            if qid in historical_ids or dates[qid] != {RELEASE} or (qid, key) not in judged:
                raise ValueError(f"November candidate {qid} is not a unique first-release April judgment item")
            if not turns or not all(isinstance(text, str) and text.strip() for text in turns):
                raise ValueError(f"November candidate {qid} lacks its official prompt")
            if qid in retained:
                raise ValueError(f"Ambiguous provider question {qid}")
            item = {name: row[name] for name in optional if name in row and row[name] is not None}
            item.update(question_id=qid, category=category, task=task, turns=turns,
                        livebench_release_date=RELEASE, question_source_row=index)
            for name in ("release_date", "livebench_removal_date"):
                if name in item:
                    item[name] = str(item[name])
            retained[qid] = item
        if len(retained) != TARGET_SIZE:
            raise ValueError(f"Natural target wave {key} does not contain {TARGET_SIZE} official items")
        items[key] = retained
    return items, receipts


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", html.unescape(text)).casefold().split())


def text_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()


def all_prompts(question):
    variants = question.get("variants") or [question]
    out = set()
    for variant in variants:
        turns = [normalized(t) for t in variant.get("turns", []) if isinstance(t, str) and t.strip()]
        out.update(turns)
        if turns:
            out.add(" ".join(turns))
    return out


def substantive(task, turns):
    if len(turns) != 1:
        raise ValueError(f"Unexpected official turn count for {task}")
    text = turns[0]
    if task.endswith("/connections"):
        fields = re.split(r"the items are\s*:\s*", text, flags=re.I)
        if len(fields) == 2:
            terms = [normalized(t.strip(" .\n\t")) for t in fields[1].split(",")]
            if len(terms) in (8, 12, 16) and all(terms):
                return tuple(sorted(terms))
    else:
        fields = re.split(r"(?m)^\s*-{5,}\s*$", text)
        if len(fields) >= 3 and normalized(fields[1]):
            return normalized(fields[1])
    raise ValueError(f"Unrecognized publisher prompt structure for {task}")


def old_benchmarks():
    mmlu, mmlu_source = checked_source("mmlu_pro")
    bbh, bbh_source = checked_source("bbh")
    questions = pq.ParquetFile(mmlu).read(columns=["question"], use_threads=False)["question"].to_pylist()
    original = module(FIRST_SRC / "ingest.py")
    meta = original.read_member(bbh, bbh.with_suffix(".pkl").name, original.DetailReader)
    inputs = [doc["input"] for task in meta.values() for doc in task["doc"]]
    if (len(questions), len(inputs)) != (12_032, 5_761):
        raise ValueError("The full MMLU-Pro and BBH original question corpora are required")
    return {"mmlu_pro": questions, "bbh": inputs}, {"mmlu_pro": mmlu_source, "bbh": bbh_source}


def embedded(needles, haystacks):
    """Report exact containment of complete nontrivial reference texts in either role."""
    prefixes = defaultdict(list)
    for key, text in needles:
        if len(text) >= 64:
            prefixes[text[:32]].append((key, text))
    for other, text in haystacks:
        for i in range(max(0, len(text) - 63)):
            for key, full in prefixes.get(text[i:i + 32], ()):
                if len(full) < len(text) and text.startswith(full, i):
                    yield key, other, text_hash(full)


def compare_texts(future, references):
    future = sorted(future)
    references = sorted(references)
    reference_exact = defaultdict(list)
    for key, text in references:
        reference_exact[text].append(key)
    exact = {(key, hit, text_hash(text)) for key, text in future for hit in reference_exact[text]}
    shorter = set(embedded(future, references))
    longer = {(b, a, digest) for a, b, digest in embedded(references, future)}
    return dict(exact=sorted(exact), target_embedded_in_reference=sorted(shorter),
                reference_embedded_in_target=sorted(longer))


def payload_audit(items, historical, historical_ids):
    """Compare actual puzzle items or article passages after stripping the common instruction."""
    receipts = {}
    for task in TASKS:
        source_task = task.split("/", 1)[1]
        previous = []
        for qid in sorted(historical_ids):
            question = historical[qid]
            for variant in question.get("variants") or [question]:
                if variant.get("task") == source_task:
                    previous.append((qid, substantive(task, variant["turns"])))
        target = [(qid, substantive(task, item["turns"])) for qid, item in sorted(items[task].items())]
        pairs = [(a, x, b, y, "october") for a, x in target for b, y in previous]
        pairs.extend((a, x, b, y, "november") for i, (a, x) in enumerate(target) for b, y in target[i + 1:])
        exact, containment, near = [], [], []
        for a, x, b, y, source in pairs:
            match = dict(target_id=a, comparison_id=b, comparison_wave=source)
            if x == y:
                exact.append(match)
            elif source_task == "connections":
                common = sum((Counter(x) & Counter(y)).values())
                if len(x) == len(y) and common >= len(x) - 1:
                    near.append(dict(**match, common_items=common, items=len(x)))
            else:
                small, large = sorted((x, y), key=len)
                if len(small) >= 64 and small in large:
                    containment.append(match)
                    continue
                def grams(text):
                    words = text.split()
                    return {tuple(words[k:k + 5]) for k in range(len(words) - 4)}
                left, right = grams(x), grams(y)
                overlap, smaller = len(left & right), min(len(left), len(right))
                if overlap >= 8 and 4 * overlap >= 3 * smaller:
                    near.append(dict(**match, shared_five_grams=overlap, smaller_five_gram_set=smaller))
        raw_field = "raw_id" if source_task == "connections" else "citation"
        source_ids = [item[raw_field] for item in items[task].values() if item.get(raw_field) is not None]
        templates = {normalized(item["task_prompt"]) for item in items[task].values() if item.get("task_prompt")}
        receipts[task] = dict(old_payloads=len(previous), target_payloads=len(target), exact=exact,
                              meaningful_containment=containment, near_repeat_candidates=near,
                              source_identity_field=raw_field, source_ids=len(source_ids),
                              distinct_source_ids=len(set(source_ids)), distinct_supplied_templates=len(templates),
                              rule=("sorted puzzle item multiset; near means one item differs at the same length"
                                    if source_task == "connections" else
                                    "normalized article text between the publisher's separators; 64-character "
                                    "containment or at least eight shared five-grams and 75% of the smaller set"))
    return receipts


def novelty(items, historical, historical_ids):
    texts, reference_receipts = old_benchmarks()
    past = [(qid, text) for qid in sorted(historical_ids) for text in sorted(all_prompts(historical[qid]))]
    target = []
    for task in TASKS:
        for qid, item in items[task].items():
            prompts = all_prompts(item)
            payload = substantive(task, item["turns"])
            if isinstance(payload, str):
                prompts.add(payload)
            target.extend((qid, text) for text in sorted(prompts))
    verdicts = {"livebench_october": compare_texts(target, past)}
    for dataset, questions in texts.items():
        old = [(str(i), normalized(text)) for i, text in enumerate(questions) if isinstance(text, str) and text.strip()]
        verdicts[dataset] = compare_texts(target, old)
    payloads = payload_audit(items, historical, historical_ids)
    strict_duplicates = any(hits for corpus in verdicts.values() for hits in corpus.values()) or any(
        audit["exact"] or audit["meaningful_containment"] for audit in payloads.values())
    return dict(evidence=reference_receipts, complete_reference_items={key: len(value) for key, value in texts.items()},
                normalized_october_item_ids=len(historical_ids), cross_corpus=verdicts, substantive=payloads,
                exact_or_embedded_conflicts=bool(strict_duplicates),
                normalization="HTML unescape, Unicode NFKC, casefold and collapse whitespace; exact full or turn matches; "
                              "embedded complete-text matches require 64 characters. Only substantive content is compared "
                              "for template-specific near repeats. The target is never thinned by score.")


def task_map(items):
    return {qid: task for task in TASKS for qid in items[task]}


def encode_design():
    old_path, october = checked_source("october")
    new_path, april = checked_source("april")
    prior_roles, historical, historical_receipts = october_panels()
    old_rows, new_rows = axes(old_path), axes(new_path)
    historical_ids = {str(row["question_id"]) for row in old_rows}
    if len(historical_ids) != HISTORICAL_SIZE or not historical_ids <= set(historical):
        raise ValueError("October full text corpus differs from the fixed judgment IDs")
    items, current_receipts = future_items(historical_ids, new_rows)
    ids = dict(**prior_roles, target={task: sorted(items[task]) for task in TASKS})
    old_items = {task: [*ids["A"][task], *ids["B"][task]] for task in TASKS}
    old_keys, future_keys = task_map(old_items), task_map(ids["target"])
    if len(old_keys) != 2 * EXPECTED_PER_ROLE or len(future_keys) != len(TASKS) * TARGET_SIZE:
        raise ValueError("Repeated A, B or target IDs")
    for qid, task in old_keys.items():
        item = historical[qid]
        release = day(item.get("release"))
        if not release or qid not in historical_ids or f'{item.get("category")}/{item.get("task")}' != task or release >= RELEASE:
            raise ValueError("October panel manifest and official question identity disagree")
    old_lanes, old_audit = latest_lanes(old_rows, old_keys)
    new_lanes, new_audit = latest_lanes(new_rows, future_keys)
    availability = [set(bank[qid]) for bank, keys in ((old_lanes, old_keys), (new_lanes, future_keys)) for qid in keys]
    models = sorted(set.intersection(*availability))
    model_history = sorted(set.intersection(*(set(old_lanes[qid]) for qid in old_keys)))
    model_target = sorted(set.intersection(*(set(new_lanes[qid]) for qid in future_keys)))
    sizes, rows, timestamps = {}, {}, {}
    for role, tasks in ids.items():
        bank = new_lanes if role == "target" else old_lanes
        sizes[role], rows[role], timestamps[role] = {}, {}, {}
        for task, questions in tasks.items():
            sizes[role][task] = len(questions)
            rows[role][task] = [[bank[qid][model][1] for model in models] for qid in questions]
            timestamps[role][task] = [[bank[qid][model][0] for model in models] for qid in questions]
    target_identity = {qid: dict(**item, prompt_sha256=text_hash(json.dumps(item["turns"], ensure_ascii=False)))
                       for task in TASKS for qid, item in items[task].items()}
    old_release_dates = sorted({day(historical[qid]["release"]) for qid in old_keys})
    timing = {role: dict(earliest=min(values), latest=max(values)) if values else None
              for role in ids for values in [[ts for matrix in timestamps[role].values() for row in matrix for ts in row]]}
    checks = novelty(items, historical, historical_ids)
    return dict(tasks=list(TASKS), models=models, ids=ids, sizes=sizes, rows=rows, timestamps=timestamps,
                target_identity=target_identity, novelty=checks, target_release_date=RELEASE,
                october_question_releases=old_release_dates, judgment_timestamp_extents=timing,
                coverage=dict(complete_history_models=model_history, complete_target_models=model_target,
                              common_complete_models=len(models), expected_common_models=EXPECTED_MODELS),
                source_axes=dict(october=old_audit, april=new_audit),
                sources=dict(october=october, april=april, historical=historical_receipts, questions=current_receipts),
                assignment_rule="A/B are the exact previous October role lists, restricted to the two named tasks. "
                                "Target is all officially text-backed first-release November items in the April archive. "
                                "Model names are native and must cover all A, B and target items. For repeated native score "
                                "cells use the greatest metadata timestamp and exclude tied latest cells from coverage.")


def prior_role_check(design, role):
    ids = old_panels(OLD / "design/cohort.json")[role]
    if ids != design["ids"][role]:
        raise ValueError(f"The approved October {role} ID projection has changed")


def forecast_lock():
    path = WAVE / "FORECAST_LOCK.json"
    preview = read(path)
    roots = (WAVE.resolve(), WS.resolve(), DESIGN.resolve())
    if any(not any((REPO / file).resolve().is_relative_to(root) for root in roots) for file in preview["files"]):
        raise ValueError("The forecast lock points outside this study's authorized evidence")
    evidence = locked(path)
    bound = set(evidence["files"])
    required = {relative(WAVE / name) for name in ("design.json", "A.npz", "B.npz")}
    if not required <= bound or not any(
            (REPO / file).parent == WAVE and (REPO / file).suffix == ".json" and
            any(word in (REPO / file).stem.casefold() for word in ("forecast", "predict")) and
            (REPO / file) != path for file in bound - required):
        raise ValueError("The forecast lock must bind the design, October A/B projections and forecasts")
    return sha(path)


def project_scores(design, role):
    if role in ("A", "B"):
        require_stage("wavedesign")
        prior_role_check(design, role)
        source_name = "october"
        lock_digest = None
    elif role == "target":
        require_stage("wavejudge")
        lock_digest = forecast_lock()
        source_name = "april"
        if design != read(WAVE / "design.json"):
            raise ValueError("Target stage must use the forecast-locked design from disk")
    else:
        raise PermissionError("Unavailable score role")
    models = design["models"]
    ids = design["ids"][role]
    source, receipt = checked_source(source_name)
    if receipt != design["sources"][source_name]:
        raise ValueError("Score source differs from the locked axes")
    positions = {model: i for i, model in enumerate(models)}
    tasks_by_id = task_map(ids)
    selected = {}
    for task, qids in ids.items():
        for qid, timestamps in zip(qids, design["timestamps"][role][task], strict=True):
            selected[qid] = timestamps
    task_filter = None
    for task in TASKS:
        category, name = task.split("/", 1)
        clause = (ds.field("category") == category) & (ds.field("task") == name)
        task_filter = clause if task_filter is None else task_filter | clause
    approved = task_filter & ds.field("question_id").isin(sorted(tasks_by_id))
    approved &= ds.field("model").isin(models) & (ds.field("turn") == 1)
    frame = ds.dataset(source, format="parquet").to_table(
        columns=["question_id", "category", "task", "model", "tstamp", "score"], filter=approved, use_threads=False)
    seen = {}
    for row in frame.to_pylist():
        qid, model = str(row["question_id"]), row["model"]
        task = f'{row["category"]}/{row["task"]}'
        if tasks_by_id.get(qid) != task or model not in positions:
            raise ValueError("Score projection returned a forbidden row")
        j = positions[model]
        if row["tstamp"] != selected[qid][j]:
            continue
        if (qid, model) in seen:
            raise ValueError("More than one value for the frozen item/model/timestamp")
        seen[qid, model] = row["score"]
    arrays, problems = {}, []
    for i, task in enumerate(TASKS):
        array = np.empty((len(ids[task]), len(models)), dtype=np.float64)
        for j, qid in enumerate(ids[task]):
            for k, model in enumerate(models):
                value = seen.get((qid, model))
                if not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 1:
                    problems.append(dict(task=task, question_id=qid, model=model,
                                         reason="missing_or_invalid_publisher_value"))
                    value = np.nan
                array[j, k] = value
        arrays[f"t{i:03d}"] = array
    n = sum(array.size for array in arrays.values())
    return arrays, dict(role=role, per_task={task: len(ids[task]) for task in TASKS},
                        expected_cells=n, valid_cells=n - len(problems), complete_valid_scores=not problems,
                        projected_physical_rows=frame.num_rows, invalid_cells=problems,
                        source=receipt, forecast_lock_sha256=lock_digest,
                        filter="Named task/category, authorized role question IDs, exact native roster, turn=1; "
                               "each value matches the frozen timestamp within its native cell.")


def seal_matrix(path, arrays):
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **arrays)
    content = buffer.getvalue()
    with tempfile.NamedTemporaryFile(dir=path.parent) as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
        try:
            os.link(file.name, path)
        except FileExistsError:
            if sha(path) != hashlib.sha256(content).hexdigest():
                raise ValueError(f"Refusing to change the sealed role {relative(path)}") from None
    return sha(path)


def build():
    require_stage("wavedesign")
    protocol()
    design = encode_design()
    path = WAVE / "design.json"
    write(path, design, immutable=True)
    if not design["models"] or design["novelty"]["exact_or_embedded_conflicts"]:
        raise ValueError("The fixed full wave did not meet name coverage or document disjointness; inspect design.json")
    prepared = {role: project_scores(design, role) for role in ("A", "B")}
    quality = {role: rec for role, (_, rec) in prepared.items()}
    if not all(record["complete_valid_scores"] for record in quality.values()):
        write(WAVE / "discovery_quality.json", quality, immutable=True)
        raise ValueError("The existing October panels have incomplete publisher values")
    for role, (arrays, record) in prepared.items():
        record["npz_sha256"] = seal_matrix(WAVE / f"{role}.npz", arrays)
    write(WAVE / "discovery_quality.json", quality, immutable=True)
    print(json.dumps(dict(design_sha256=sha(path), models=len(design["models"]), sizes=design["sizes"],
                          ab={role: rec["npz_sha256"] for role, rec in quality.items()}), ensure_ascii=False))


def evaluate():
    require_stage("wavejudge")
    protocol()
    design_path = WAVE / "design.json"
    design = read(design_path)
    if not design["models"] or design["novelty"]["exact_or_embedded_conflicts"]:
        raise ValueError("Frozen target design did not establish the entire disjoint wave")
    arrays, receipt = project_scores(design, "target")
    if receipt["complete_valid_scores"]:
        receipt["npz_sha256"] = seal_matrix(WAVE / "target.npz", arrays)
    receipt["design_sha256"] = sha(design_path)
    write(WAVE / "quality.json", receipt, immutable=True)
    if not receipt["complete_valid_scores"]:
        raise ValueError("The fixed target has incomplete publisher values")
    print(json.dumps(dict(target_sha256=receipt["npz_sha256"], quality_sha256=sha(WAVE / "quality.json"))))


if __name__ == "__main__":
    stage = os.environ.get("WITNESS_STAGE")
    if stage == "wavedesign":
        build()
    elif stage == "wavejudge":
        evaluate()
    else:
        raise PermissionError("Use the registered wavedesign or wavejudge job")
