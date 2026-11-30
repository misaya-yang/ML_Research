"""Prepare the frozen RouterEval study in separate design and role stages."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import os
from pathlib import Path
import pickle
import re
import struct
import tempfile
import unicodedata
from zipfile import ZipFile

import numpy as np
import pyarrow.parquet as parquet
import requests


EXPERIMENT = Path(__file__).resolve().parents[1]
REPO = EXPERIMENT.parents[1]
RUNS = REPO / "results/local_runs/independent_directions_20261128"
ROOT = RUNS / "witness_transfer"
DESIGN = ROOT / "design"
RAW = ROOT / "raw"
SOURCE_CACHE = RAW / "source"
PREREG_SHA = "9ce7b9dddf34eea5d8ed06ea2b4dcb839d82a27dde6ee8aafba205db33bae51b"
ROSTER_SALT = "witness-roster-20261128-v1|"
SUITES = {"bbh": "new", "mmlu_pro": "mmlu_pro"}
METRICS = {"bbh": "acc_norm", "mmlu_pro": "acc"}
ROLES = ("probe", "A", "B", "H", "R")
BBH_TASKS = tuple("bbh_" + name for name in (
    "boolean_expressions", "causal_judgement", "date_understanding", "disambiguation_qa",
    "formal_fallacies", "geometric_shapes", "hyperbaton", "logical_deduction_five_objects",
    "logical_deduction_seven_objects", "logical_deduction_three_objects", "movie_recommendation",
    "navigate", "object_counting", "penguins_in_a_table", "reasoning_about_colored_objects",
    "ruin_names", "salient_translation_error_detection", "snarks", "sports_understanding",
    "temporal_sequences", "tracking_shuffled_objects_five_objects",
    "tracking_shuffled_objects_seven_objects", "tracking_shuffled_objects_three_objects", "web_of_lies",
))
ANCHORS = {
    "meta-llama/Llama-3.1-8B-Instruct": (
        3245, {
            "bbh": "f2bb4327cd42e059a0d5a0ea20106c905e327134b44d901a30d0ad3109671ae3",
            "mmlu_pro": "038af77aa52691ca1ed95a3b2a1798da9ef5ca14012871f4668e92cbb67aba68",
        },
    ),
    "HuggingFaceTB/SmolLM2-1.7B-Instruct": (
        3686, {
            "bbh": "3d3f5e2a3480a99c87b4e9b9d66ee7b514c193c74cf97a81f538947b2b842814",
            "mmlu_pro": "ac944b63c215fe775d3cd86800c6bd7d4ae2353f00661ee9e86ce0350bf007f6",
        },
    ),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent) as pending:
        pending.write(data)
        pending.flush()
        os.fsync(pending.fileno())
        try:
            os.link(pending.name, path)
        except FileExistsError:
            if file_sha(path) != sha(data):
                raise ValueError(f"Refusing to replace existing artifact {path}") from None


def pinned_source(repo_id, revision, member, digest, target):
    url = f"https://huggingface.co/datasets/{repo_id}/resolve/{revision}/{member}"
    if not target.exists():
        failure = None
        for _ in range(3):
            try:
                response = requests.get(url, timeout=(15, 75))
                response.raise_for_status()
                data = response.content
                if sha(data) != digest:
                    raise ValueError(f"Pinned upstream digest mismatch for {member}")
                write_once(target, data)
                break
            except requests.RequestException as exc:
                failure = exc
        if not target.exists():
            raise RuntimeError(f"Could not acquire {member}") from failure
    if file_sha(target) != digest:
        raise ValueError(f"Cached digest mismatch for {member}")
    return target, dict(repo=repo_id, revision=revision, member=member, sha256=digest,
                        local_path=str(target.relative_to(REPO)))


def sources(config):
    source = config["source"]
    locators = {}
    for kind in ("score", "prompt"):
        name = f"leaderboard_{kind}.zip"
        locators[kind] = pinned_source(source["release"], source["revision"], name,
                                       source[f"{kind}_zip_sha256"], RUNS / "selection/input_cache" / name)
    locators["anchors"] = {}
    for suite in SUITES:
        for model in source["anchors"]:
            number, digests = ANCHORS[model]
            name = f"{model.replace('/', '__')}-details_{number}.zip"
            member = f"full_data/{suite}/{name}"
            locators["anchors"][suite, model] = pinned_source(
                source["release"], source["revision"], member, digests[suite], SOURCE_CACHE / suite / name)
    tiger = source["mmlu_metadata"]
    locators["mmlu_metadata"] = pinned_source(
        tiger["release"], tiger["revision"], "data/test-00000-of-00001.parquet",
        tiger["test_parquet_sha256"], SOURCE_CACHE / "mmlu_pro_test.parquet")
    return locators


class Omitted:
    """Marker for payloads the current stage cannot interpret."""


class Array:
    def __init__(self, *_):
        pass

    def __setstate__(self, state):
        _, self.shape, self.dtype, self.fortran, self.data = state

    def values(self):
        return np.frombuffer(self.data, dtype=self.dtype).reshape(self.shape, order="F" if self.fortran else "C")


class ArchiveReader(pickle._Unpickler):
    """Interpret release containers without invoking NumPy reconstruction or live pickled globals."""

    dispatch = pickle._Unpickler.dispatch.copy()

    def __init__(self, stream, *, numeric=False):
        super().__init__(stream)
        self.numeric = numeric

    def find_class(self, module, name):
        if module == "numpy" and name == "dtype":
            return np.dtype
        if (module, name) in {
            ("numpy", "ndarray"), ("numpy.core.multiarray", "_reconstruct"),
            ("numpy._core.multiarray", "_reconstruct"),
        }:
            return Array
        raise ValueError(f"Unexpected pickle global {module}.{name}")

    def buffer(self, format):
        count = struct.unpack(format, self.read(struct.calcsize(format)))[0]
        unicode_array = any(isinstance(v, np.dtype) and v.kind == "U" for v in self.stack[-4:])
        if self.numeric or unicode_array:
            return self.read(count)
        while count:
            chunk = self.read(min(count, 1 << 20))
            if not chunk:
                raise ValueError("Truncated pickle buffer")
            count -= len(chunk)
        return Omitted()

    def bytes1(self):
        self.append(self.buffer("<B"))

    def bytes4(self):
        self.append(self.buffer("<I"))

    def bytes8(self):
        self.append(self.buffer("<Q"))

    for opcode, implementation in (
        (pickle.SHORT_BINBYTES, bytes1), (pickle.BINBYTES, bytes4),
        (pickle.BINBYTES8, bytes8), (pickle.BYTEARRAY8, bytes8),
    ):
        dispatch[opcode[0]] = implementation


class DetailReader(ArchiveReader):
    """Project author detail pickles onto identity columns and the authorized raw metric."""

    dispatch = ArchiveReader.dispatch.copy()
    visible = {"doc_id", "doc", "arguments", "doc_hash", "prompt_hash"}
    ignored_doc_fields = {"answer", "answer_index", "target", "cot_content", "gold", "solution", "rationale"}

    def __init__(self, stream, metric=None):
        super().__init__(stream)
        self.metric = metric

    def include(self):
        for frame in self.metastack:
            if len(frame) >= 2 and isinstance(frame[-1], list) and isinstance(frame[-2], str):
                field = frame[-2]
                if field == "doc" and self.stack and isinstance(self.stack[-1], str):
                    return self.stack[-1] not in self.ignored_doc_fields
                return field in self.visible or field == self.metric
        return True

    def integer(self, format):
        data = self.read(struct.calcsize(format))
        self.append(struct.unpack(format, data)[0] if self.include() else Omitted())

    def unicode(self, format):
        count = struct.unpack(format, self.read(struct.calcsize(format)))[0]
        data = self.read(count)
        self.append(data.decode("utf-8", "surrogatepass") if self.include() else Omitted())

    def int1(self): self.integer("<B")
    def int2(self): self.integer("<H")
    def int4(self): self.integer("<i")
    def float8(self): self.integer(">d")
    def str1(self): self.unicode("<B")
    def str4(self): self.unicode("<I")
    def str8(self): self.unicode("<Q")
    def boolean_true(self): self.append(True if self.include() else Omitted())
    def boolean_false(self): self.append(False if self.include() else Omitted())

    for opcode, implementation in (
        (pickle.BININT, int4), (pickle.BININT1, int1), (pickle.BININT2, int2),
        (pickle.BINFLOAT, float8), (pickle.SHORT_BINUNICODE, str1), (pickle.BINUNICODE, str4),
        (pickle.BINUNICODE8, str8), (pickle.NEWTRUE, boolean_true), (pickle.NEWFALSE, boolean_false),
    ):
        dispatch[opcode[0]] = implementation


def read_member(path, filename, reader, **options):
    with ZipFile(path) as archive:
        files = [member for member in archive.infolist() if Path(member.filename).name == filename]
        if len(files) != 1:
            raise ValueError(f"Expected one entry called {filename} in {path.name}")
        with archive.open(files[0]) as stream:
            result = reader(stream, **options).load()
            if stream.read(1):
                raise ValueError(f"Trailing bytes after pickle {filename}")
    return result


def load_score(path, name, *, numeric=False):
    return read_member(path, f"leaderboard_{name}.pkl", ArchiveReader, numeric=numeric)


def load_details(locators, suite, model, *, score=False):
    path, _ = locators["anchors"][suite, model]
    return read_member(path, path.with_suffix(".pkl").name, DetailReader, metric=METRICS[suite] if score else None)


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def text_sha(text):
    return sha(text.encode("utf-8"))


def native_name(repo):
    return repo.replace("/", "__") + "-details"


def choose_models(axes, config):
    model_indexes = {}
    for suite, names in axes.items():
        index = {name: row for row, name in enumerate(names)}
        if len(index) != len(names):
            raise ValueError(f"Duplicate names in {suite} model axis")
        model_indexes[suite] = index
    common = set.intersection(*(set(names) for names in axes.values()))
    groups = config["groups"]
    preference = {native_name(name): rank for rank, name in enumerate(config["prefer_if_common"])}
    candidates = defaultdict(list)
    for name in common:
        if not name.endswith("-details") or "__" not in name:
            continue
        owner, model = name.removesuffix("-details").split("__", 1)
        memberships = [group for group, patterns in groups.items() if any(p in model.casefold() for p in patterns)]
        if len(memberships) == 1:
            candidates[memberships[0]].append((name, owner.casefold()))
    models = []
    selected_groups = []
    for group in groups:
        used = set()
        ranked = sorted(candidates[group], key=lambda pair: (
            preference.get(pair[0], len(preference)), text_sha(ROSTER_SALT + pair[0]), pair[0]))
        for name, owner in ranked:
            if owner in used:
                continue
            used.add(owner)
            models.append(name)
            selected_groups.append(group)
            if len(used) == config["max_per_group"]:
                break
    indexes = {suite: [index[name] for name in models] for suite, index in model_indexes.items()}
    return models, selected_groups, indexes, len(common)


def original_tasks(suite):
    return BBH_TASKS if suite == "bbh" else ("mmlu_pro",)


def locate_raw(columns):
    kinds = ("doc_id", "doc_hash", "prompt_hash", "doc", "arguments")
    size = len(columns["doc_id"])
    if any(len(columns[key]) != size for key in kinds):
        raise ValueError("Author detail columns have unequal lengths")
    if len(set(columns["doc_id"])) != size:
        raise ValueError("Author detail doc_id is repeated inside a task")
    return {(row, digest): index for index, (row, digest) in enumerate(zip(columns["doc_id"], columns["doc_hash"]))}


def tiger_questions(path):
    table = parquet.read_table(path, columns=["question_id", "category", "question"])
    official = {}
    for row in table.to_pylist():
        question_id = row["question_id"]
        if question_id in official:
            raise ValueError("Duplicate original MMLU-Pro question ID")
        official[question_id] = (row["category"], normalized(row["question"]))
    return official


def task_rows(suite, subtask, prompts, reference, second, official):
    ref_locations = locate_raw(reference)
    second_locations = locate_raw(second)
    if len(prompts) != len(ref_locations) or len(second_locations) != len(ref_locations):
        raise ValueError(f"Unexpected author detail task length for {suite}/{subtask}")
    label = "input" if suite == "bbh" else "question"
    by_prompt = defaultdict(list)
    for row, arg in enumerate(reference["arguments"]):
        rendered = arg["gen_args_0"]["arg_0"]
        digest = reference["prompt_hash"][row]
        if text_sha(rendered) != digest:
            raise ValueError(f"Publisher prompt hash differs from its source text in {suite}/{subtask}")
        by_prompt[digest].append(row)
    stimuli = [normalized(doc[label]) for doc in reference["doc"]]
    drops = Counter()
    out = []
    for score_row, prompt in enumerate(prompts):
        prompt_hash = text_sha(prompt)
        matches = by_prompt[prompt_hash]
        if len(matches) != 1:
            drops["ambiguous_compact_prompt" if matches else "unmatched_compact_prompt"] += 1
            continue
        row, = matches
        ref_doc = reference["doc"][row]
        doc_id, doc_hash = reference["doc_id"][row], reference["doc_hash"][row]
        mate = second_locations.get((doc_id, doc_hash))
        if mate is None or normalized(second["doc"][mate][label]) != stimuli[row]:
            drops["unmatched_second_anchor_document"] += 1
            continue
        if not stimuli[row]:
            drops["empty_stimulus"] += 1
            continue
        record = dict(item_id=text_sha(stimuli[row]), score_subtask=subtask, source_index=score_row,
                      doc_id=doc_id, doc_hash=doc_hash, prompt_sha256=prompt_hash,
                      anchor_rows=[row, mate])
        if suite == "mmlu_pro":
            question_id, category = ref_doc["question_id"], ref_doc["category"]
            if official.get(question_id) != (category, stimuli[row]):
                drops["unmatched_official_question"] += 1
                continue
            record.update(question_id=question_id, task=category)
        else:
            record["task"] = subtask
        out.append(record)
    return out, Counter(text_sha(stimulus) for stimulus in stimuli if stimulus), drops


def partition(records, suite, split):
    by_task = defaultdict(list)
    ordered_tasks = {}
    for row in records:
        task, key = row["task"], row["item_id"]
        row["rank_sha256"] = text_sha(f"{split['salt']}|{suite}|{task}|{key}")
        by_task[task].append(row)
    settings = {role: split[role] for role in ROLES if role != "R"}
    eligible_counts = {task: len(by_task[task]) for task in sorted(by_task)}
    for task, count in eligible_counts.items():
        if count < split["minimum_task_items"]:
            continue
        rows = sorted(by_task[task], key=lambda row: (row["rank_sha256"], row["item_id"]))
        position = 0
        panels = {}
        for role, size in settings.items():
            panels[role] = rows[position:position + size]
            position += size
        panels["R"] = rows[position:]
        if len(panels["R"]) < split["minimum_reserve"]:
            raise ValueError("An eligible task has too few reserve items")
        ordered_tasks[task] = panels
    return ordered_tasks, eligible_counts


def provenance(locators, models):
    return dict(score=locators["score"][1], prompt=locators["prompt"][1],
                mmlu_metadata=locators["mmlu_metadata"][1],
                anchors={suite: {native_name(model): locators["anchors"][suite, model][1] for model in models}
                         for suite in SUITES})


def design(config):
    locators = sources(config)
    split, source = config["split"], config["source"]
    axes, collections, drops, totals, axis_shapes = {}, {}, {}, {}, {}
    all_content = Counter()
    official = tiger_questions(locators["mmlu_metadata"][0])
    for suite, matrix in SUITES.items():
        score = load_score(locators["score"][0], matrix)
        prompts = read_member(locators["prompt"][0], f"leaderboard_{matrix}_prompt.pkl", ArchiveReader)
        first, second = [load_details(locators, suite, model) for model in source["anchors"]]
        subtasks = original_tasks(suite)
        if set(first) != set(second) or set(first) != set(subtasks):
            raise ValueError(f"Author raw task inventory differs for {suite}")
        axes[suite] = score["model"].values().tolist()
        collections[suite], drops[suite], totals[suite], axis_shapes[suite] = [], Counter(), 0, {}
        for subtask in subtasks:
            if set(score["data"][subtask]) != {"correctness"}:
                raise ValueError(f"Unexpected compact fields in {suite}/{subtask}")
            payload = score["data"][subtask]["correctness"]
            array = prompts[subtask].values()
            if payload.shape != (len(array), len(axes[suite])) or payload.dtype != np.dtype("float64"):
                raise ValueError(f"Wrong matrix shape or dtype in {suite}/{subtask}")
            if not isinstance(payload.data, Omitted):
                raise ValueError("Design may not decode score buffers")
            rows, counts, rejected = task_rows(suite, subtask, array, first[subtask], second[subtask], official)
            collections[suite].extend(rows)
            all_content.update(counts)
            drops[suite].update(rejected)
            totals[suite] += len(array)
            axis_shapes[suite][subtask] = list(payload.shape)
        del score, prompts, first, second

    models, groups, columns, num_common = choose_models(axes, source["names"])
    issues = []
    if len(models) < source["names"]["min_models"] or len(set(groups)) < source["names"]["min_name_groups"]:
        issues.append("roster_minimum")
    if not set(map(native_name, source["anchors"])) <= set(models):
        issues.append("missing_anchor_from_roster")
    items, suites = {}, {}
    for suite in SUITES:
        accepted = [row for row in collections[suite] if all_content[row["item_id"]] == 1]
        drops[suite]["duplicate_normalized_stimulus"] = len(collections[suite]) - len(accepted)
        removed = sum(drops[suite].values())
        if totals[suite] != len(accepted) + removed:
            raise ValueError(f"Unaccounted prepared rows in {suite}")
        if removed / totals[suite] > source["allowable_content_loss_fraction_per_suite"]:
            issues.append(f"{suite}_content_loss")
        items[suite], counts = partition(accepted, suite, split)
        if len(items[suite]) < split["minimum_tasks"][suite]:
            issues.append(f"{suite}_task_minimum")
        names = list(items[suite])
        suites[suite] = dict(tasks=names, N_remaining=[len(items[suite][t]["H"]) + len(items[suite][t]["R"]) for t in names],
                             compact_shape_by_subtask=axis_shapes[suite], total_rows=totals[suite],
                             accepted_content_rows=len(accepted), discarded_content_rows=dict(drops[suite]),
                             task_counts_before_eligibility=counts,
                             ineligible_tasks={task: n for task, n in counts.items() if task not in items[suite]},
                             model_axis_count=len(axes[suite]), model_axis_sha256=sha(json_bytes(axes[suite])))
    ids = [row["item_id"] for tasks in items.values() for task in tasks.values() for role in task.values() for row in role]
    if len(ids) != len(set(ids)):
        raise ValueError("Design includes a duplicate stimulus or shared split ID")
    items_data = json_bytes({"suites": items})
    manifest = dict(prereg_sha256=PREREG_SHA, sources=provenance(locators, source["anchors"]),
                    author_code_revision=source["author_code_revision"], model_columns=columns,
                    models=models, groups=groups, common_axis_models=num_common, suites=suites,
                    design_qualified=not issues, design_issues=issues, items_sha256=sha(items_data),
                    source_anchor_order=list(map(native_name, source["anchors"])),
                    items_schema="items['suites'][suite][task][role] is an ordered list. item_id is SHA-256 of the normalized "
                                 "bare stimulus. score_subtask and source_index locate the published compact score. "
                                 "doc_id and doc_hash are author raw identifiers. anchor_rows follow source_anchor_order. "
                                 "question_id is the canonical MMLU-Pro ID. rank_sha256 records frozen split ordering.")
    write_once(DESIGN / "items.json", items_data)
    manifest_data = json_bytes(manifest)
    write_once(DESIGN / "manifest.json", manifest_data)
    print(json.dumps(dict(manifest_sha256=sha(manifest_data), items_sha256=sha(items_data),
                          design_qualified=manifest["design_qualified"], design_issues=issues)))


def read_design():
    lock = json.loads((DESIGN / "INPUT_LOCK.json").read_bytes())
    manifest_file, items_file = DESIGN / "manifest.json", DESIGN / "items.json"
    manifest_sha = file_sha(manifest_file)
    items_sha = file_sha(items_file)
    if lock["manifest_sha256"] != manifest_sha or lock["items_sha256"] != items_sha:
        raise ValueError("Design lock does not match the content-only files")
    if "prereg_sha256" in lock and lock["prereg_sha256"] != PREREG_SHA:
        raise ValueError("Design lock refers to a different preregistration")
    manifest = json.loads(manifest_file.read_bytes())
    if manifest["items_sha256"] != items_sha or manifest["prereg_sha256"] != PREREG_SHA:
        raise ValueError("Design manifest identifiers disagree")
    if not manifest["design_qualified"]:
        raise ValueError("Content-only design did not meet the preregistered structural requirements")
    return manifest, json.loads(items_file.read_bytes())["suites"], manifest_sha


def binary(value):
    return type(value) in (int, float, bool) and value in (0, 1)


def score_roles(config):
    manifest, items, manifest_sha = read_design()
    source = config["source"]
    locators = sources(config)
    if manifest["sources"] != provenance(locators, source["anchors"]):
        raise ValueError("Current source verification disagrees with the frozen design")
    artifacts = {}
    probes = []
    failures = []
    publisher = {}
    for suite, matrix in SUITES.items():
        suite_data = load_score(locators["score"][0], matrix, numeric=True)
        names = suite_data["model"].values().tolist()
        columns = manifest["model_columns"][suite]
        if [names[i] for i in columns] != manifest["models"]:
            raise ValueError(f"Frozen model columns changed for {suite}")
        if sha(json_bytes(names)) != manifest["suites"][suite]["model_axis_sha256"]:
            raise ValueError(f"Frozen model axis changed for {suite}")
        task_names = manifest["suites"][suite]["tasks"]
        if task_names != sorted(items[suite]):
            raise ValueError(f"Frozen task order changed for {suite}")
        source_count = 0
        source_correct = np.zeros(len(columns), dtype=np.int64)
        for subtask in original_tasks(suite):
            values = suite_data["data"][subtask]["correctness"].values()[:, columns]
            binary_cells = (values == 0) | (values == 1)
            source_count += len(values)
            source_correct += np.count_nonzero(values == 1, axis=0)
            if not np.all(binary_cells):
                failures.append(dict(source="compact", suite=suite, task=subtask, role="publisher",
                                     invalid_cells=int(binary_cells.size - np.count_nonzero(binary_cells))))
        if source_count != manifest["suites"][suite]["total_rows"]:
            raise ValueError(f"Original publisher row count changed for {suite}")
        publisher[suite] = dict(models=manifest["models"], item_weighted_accuracy=(source_correct / source_count).tolist(),
                                source_rows=source_count, source_metric=METRICS[suite],
                                scope="Item-weighted mean of the published binary correctness before content exclusions. "
                                      "No chance adjustment or leaderboard display transformation.")
        for role in ROLES:
            panels = {}
            for t, task in enumerate(task_names):
                subtask = task if suite == "bbh" else "mmlu_pro"
                records = items[suite][task][role]
                if any(row["score_subtask"] != subtask for row in records):
                    raise ValueError(f"Frozen subtask locator differs for {suite}/{task}")
                source_rows = [row["source_index"] for row in records]
                published = suite_data["data"][subtask]["correctness"].values()
                data = published[np.ix_(source_rows, columns)]
                valid = (data == 0) | (data == 1)
                if not np.all(valid):
                    failures.append(dict(source="compact", suite=suite, task=task, role=role,
                                         invalid_cells=int(valid.size - np.count_nonzero(valid))))
                    continue
                panels[f"t{t:03d}"] = data.astype(np.uint8)
            buffer = io.BytesIO()
            np.savez_compressed(buffer, **panels)
            artifacts[f"{suite}.{role}.npz"] = buffer.getvalue()
        del suite_data

        for anchor_index, model in enumerate(source["anchors"]):
            axis_name = native_name(model)
            detail = load_details(locators, suite, model, score=True)
            metric = METRICS[suite]
            receipt = locators["anchors"][suite, model][1]
            for task in task_names:
                for position, row in enumerate(items[suite][task]["probe"]):
                    subtask = row["score_subtask"]
                    record = detail[subtask]
                    i = row["anchor_rows"][anchor_index]
                    if (record["doc_id"][i], record["doc_hash"][i]) != (row["doc_id"], row["doc_hash"]):
                        raise ValueError(f"Frozen raw document locator differs for {suite}/{task}")
                    document = record["doc"][i]
                    bare = document["input"] if suite == "bbh" else document["question"]
                    if text_sha(normalized(bare)) != row["item_id"]:
                        raise ValueError(f"Frozen raw stimulus differs for {suite}/{task}")
                    value = record[metric][i]
                    if not binary(value):
                        failures.append(dict(source="anchor", suite=suite, task=task, role="probe",
                                             item_id=row["item_id"], model=axis_name,
                                             invalid_cells=1))
                        continue
                    probes.append(dict(suite=suite, task=task, item_id=row["item_id"], probe_index=position,
                                       model=axis_name, score=int(value),
                                       source_locator=dict(**receipt, task=subtask, row=i, doc_id=row["doc_id"],
                                                           doc_hash=row["doc_hash"], metric=metric)))
            del detail

    if failures:
        write_once(RAW / "INTEGRITY_FAILURE.json", json_bytes(dict(manifest_sha256=manifest_sha, failures=failures)))
        raise ValueError("Nonbinary or missing values in the selected source cells")
    artifacts["anchor_probes.json"] = json_bytes(probes)
    artifacts["publisher_item_weighted.json"] = json_bytes(publisher)
    for name, payload in artifacts.items():
        write_once(RAW / name, payload)
    hashes = {name: sha(data) for name, data in artifacts.items()}
    receipt = dict(files=hashes, manifest_sha256=manifest_sha, items_sha256=manifest["items_sha256"],
                   prereg_sha256=PREREG_SHA, sources=manifest["sources"],
                   raw_anchors={suite: {"metric": METRICS[suite], "models": manifest["source_anchor_order"]}
                                for suite in SUITES})
    write_once(RAW / "SEALED.json", json_bytes(receipt))
    print(json.dumps(dict(manifest_sha256=manifest_sha, files=sorted(hashes))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("design", "roles"))
    command = parser.parse_args()
    prereg = (EXPERIMENT / "PREREG_GATES.json").read_bytes()
    if sha(prereg) != PREREG_SHA:
        raise ValueError("Preregistered contract hash changed")
    config = json.loads(prereg)
    if command.stage == "design":
        design(config)
    else:
        score_roles(config)


if __name__ == "__main__":
    main()
