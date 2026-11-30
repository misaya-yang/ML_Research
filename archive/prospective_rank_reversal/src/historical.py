"""Prepare the official LiveBench 2024-10-22 historical source without reading judgments."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import time

import pyarrow as pa
import pyarrow.parquet as pq
import requests

from study import DESIGN, INPUT, WS, relative, sha, stage, write


RELEASE = "2024-10-22"
CACHE = INPUT / ("livebench_" + RELEASE)
CHUNK = 90_000
JUDGMENT_ROWS = 93_624
JUDGMENT_FIELDS = {"question_id", "task", "category", "model", "turn", "tstamp", "score"}
DATE_FIELDS = ("livebench_release_date", "livebench_release", "livebench_removal_date", "release_date")
TEXT_FIELDS = ("turns", "prompt", "question")
ORIGINAL_FIELDS = ("platform", "question_id", "contest_id", "question_title", "contest_date")
IDENTITY_FIELDS = (
    "source", "problem_id", "contest_id", "question_title", "original_question_id", "id",
    "problem_slug", "slug", "contest_slug", "dataset", "dataset_id", "dataset_source",
    "source_id", "source_question_id", "source_problem_id", "leetcode_id", "question_slug",
    "contest", "problem_number", "question_number", "url", "source_url", "problem_url",
)


@dataclass(frozen=True)
class Source:
    name: str
    revision: str
    split: str
    size: int
    digest: str

    @property
    def repo(self):
        return "livebench/" + self.name

    @property
    def filename(self):
        return f"{self.split}-00000-of-00001.parquet"

    @property
    def member(self):
        return "data/" + self.filename

    @property
    def url(self):
        return f"https://huggingface.co/datasets/{self.repo}/resolve/{self.revision}/{self.member}"

    @property
    def folder(self):
        return CACHE / self.name


JUDGMENT = Source("model_judgment", "5896e3b11081702c7f93f4733605fa4f5a072a11", "leaderboard", 1_152_090,
                  "8f490d557d86b5dab0da9db1169142f69ebe69907fbaba361b4f00e4fe4f171d")
QUESTIONS = (
    Source("reasoning", "2335f69aecfbe07126abe9b333ba04def8515c9c", "test", 62_245,
           "34dcd385699f228830786877d8dcd0c0728302e381a795a4dbe7108b0bb4114d"),
    Source("coding", "204020a05f23d75e8a61d3e0373bdc9ee9f12bb0", "test", 244_817_574,
           "2f8abcb21cd0610eaa79ae02ad2da13c4ed2865943ac9468461ea54cd6c1b69f"),
    Source("math", "17808a1857c4504ca390b380c40ab6dc604fd8c4", "test", 199_809,
           "403e9ff7a0d33820c963ea947148c7a4aa45618aeb7b4331ca0e7999d937f6d3"),
    Source("data_analysis", "9b73ab813303e71fa34e71598e3108df14c1222c", "test", 149_433,
           "f089c2260f8eb75a58a5021824c85c931e013950c7c130ef3ba005cf42d7418a"),
    Source("language", "1561feebcfa3a5adaf8ecb3a0bc3b01536af5710", "test", 278_655,
           "472715184703d5fcbba9798b7e07ceb2076fa2cc92f9f9cbe7ee78ba99ad528f"),
    Source("instruction_following", "4f7ab12f0d47848da31de92bd7cc3d7d4acfe695", "test", 277_319,
           "57cbc3a738f7a95b234125965929247e7781ce6c5216bdea1d18548f4b10e98c"),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_digest(data):
    return digest(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode())


def keep_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.stat().st_size != len(data) or sha(path) != digest(data):
            raise ValueError(f"Immutable local artifact differs: {relative(path)}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
        os.link(temp.name, path)


class Transport:
    """Check the pinned origin response and the signed range response separately."""

    def __init__(self, spec, session):
        self.spec = spec
        self.session = session
        self.response_etag = None
        self.origin = self.call(self.head)

    def call(self, operation):
        for pause in (0, 1, 3, 6):
            if pause:
                time.sleep(pause)
            try:
                return operation()
            except requests.RequestException:
                continue
        raise RuntimeError(f"Acquisition failed for {self.spec.repo}/{self.spec.member}")

    def check_origin(self, response):
        headers = response.headers
        if headers.get("X-Repo-Commit") != self.spec.revision:
            raise ValueError(f"Resolve commit differs for {self.spec.repo}")
        if headers.get("X-Linked-Etag", "").strip('"') != self.spec.digest:
            raise ValueError(f"Resolve linked digest differs for {self.spec.repo}")
        if headers.get("X-Linked-Size") != str(self.spec.size):
            raise ValueError(f"Resolve linked size differs for {self.spec.repo}")

    def head(self):
        with self.session.head(self.spec.url, allow_redirects=False, timeout=(12, 18)) as response:
            response.raise_for_status()
            self.check_origin(response)
            return dict(repo_commit=self.spec.revision, linked_etag=self.spec.digest, linked_size=self.spec.size,
                        resolve_status=response.status_code)

    def note_etag(self, etag):
        if not etag:
            if self.spec.name == "coding":
                raise ValueError("Selected coding range has no signed CDN ETag")
            return
        if self.response_etag and self.response_etag != etag:
            raise ValueError(f"Signed CDN ETag changed for {self.spec.repo}")
        self.response_etag = etag

    def range(self, start, stop):
        if not (0 <= start < stop <= self.spec.size and stop - start <= CHUNK):
            raise ValueError("Unexpected range geometry")

        def fetch():
            headers = {"Range": f"bytes={start}-{stop - 1}", "Accept-Encoding": "identity"}
            with self.session.get(self.spec.url, headers=headers, stream=True, timeout=(12, 25)) as response:
                response.raise_for_status()
                origin = response.history[0] if response.history else response
                self.check_origin(origin)
                expected = f"bytes {start}-{stop - 1}/{self.spec.size}"
                content_range = response.headers.get("Content-Range")
                entire = response.status_code == 200 and (start, stop) == (0, self.spec.size)
                if not (entire or (response.status_code == 206 and content_range == expected)):
                    raise ValueError(f"Unexpected HTTP range for {self.spec.repo}: {response.status_code} {content_range}")
                if not response.url.startswith("https://") or response.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("Required uncompressed HTTPS range response")
                declared_size = response.headers.get("Content-Length")
                if declared_size is not None and declared_size != str(stop - start):
                    raise ValueError("Unexpected Content-Length on verified range")
                data = response.content
                if len(data) != stop - start:
                    raise requests.exceptions.ChunkedEncodingError("Truncated validated range")
                etag = response.headers.get("ETag")
                self.note_etag(etag)
                return data, dict(status=response.status_code, content_range=content_range, response_etag=etag)

        return self.call(fetch)


def full_source(spec, transport):
    target = spec.folder / spec.filename
    if not target.exists():
        content = b"".join(transport.range(start, min(start + CHUNK, spec.size))[0]
                           for start in range(0, spec.size, CHUNK))
        if len(content) != spec.size or digest(content) != spec.digest:
            raise ValueError(f"Whole source digest differs for {spec.repo}")
        keep_bytes(target, content)
    if target.stat().st_size != spec.size or sha(target) != spec.digest:
        raise ValueError(f"Pinned original differs at {relative(target)}")
    return target


class RangeCache:
    """Retain exact, individually verifiable source ranges of the coding artifact."""

    def __init__(self, transport):
        self.transport = transport
        self.spec = transport.spec
        self.folder = self.spec.folder / "ranges"
        self.receipts = {}

    def block(self, start, stop):
        stem = f"{start:012d}-{stop:012d}"
        path = self.folder / (stem + ".bin")
        sidecar = self.folder / (stem + ".json")
        if sidecar.exists():
            receipt = json.loads(sidecar.read_bytes())
            data = path.read_bytes()
            if (receipt["start"], receipt["end_exclusive"], receipt["source_sha256"], receipt["repo_commit"]) != (
                    start, stop, self.spec.digest, self.spec.revision) or len(data) != stop - start or digest(data) != receipt["sha256"]:
                raise ValueError("Cached byte range failed its receipt check")
            self.transport.note_etag(receipt["response_etag"])
        else:
            data, net = self.transport.range(start, stop)
            receipt = dict(file=relative(path), start=start, end_exclusive=stop, bytes=len(data),
                           sha256=digest(data), source_sha256=self.spec.digest, repo_commit=self.spec.revision, **net)
            keep_bytes(path, data)
            write(sidecar, receipt, immutable=True)
        self.receipts[start, stop] = receipt
        return data

    def read(self, start, stop):
        return b"".join(self.block(offset, min(offset + CHUNK, stop)) for offset in range(start, stop, CHUNK))


class ColumnFile(io.RawIOBase):
    """A seekable virtual Parquet file that refuses reads outside the approved columns."""

    def __init__(self, read, size, allowed):
        self.fetch = read
        self.size = size
        self.allowed = sorted(allowed)
        self.position = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        origin = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        new_position = offset + origin
        if not 0 <= new_position <= self.size:
            raise ValueError("Parquet reader seek is outside the source file")
        self.position = new_position
        return new_position

    def read(self, size=-1):
        start = self.position
        stop = self.size if size < 0 else min(self.size, start + size)
        if start == stop:
            return b""
        if not any(lo <= start < stop <= hi for lo, hi in self.allowed):
            raise ValueError(f"Parquet reader attempted an unprojected byte interval [{start},{stop})")
        content = self.fetch(start, stop)
        if len(content) != stop - start:
            raise ValueError("Virtual file read is truncated")
        self.position = stop
        return content


def simple_identity_type(dtype):
    return (pa.types.is_string(dtype) or pa.types.is_large_string(dtype) or pa.types.is_integer(dtype)
            or pa.types.is_date(dtype) or pa.types.is_timestamp(dtype))


def projection_columns(schema):
    names = set(schema.names)
    text = [name for name in TEXT_FIELDS if name in names]
    if not {"question_id", "task"} <= names or not text:
        raise ValueError("Question source lacks ID, task or prompt fields")
    columns = [name for name in ("question_id", "category", "task", *text, *DATE_FIELDS) if name in names]
    columns.extend(name for name in IDENTITY_FIELDS if name in names and simple_identity_type(schema.field(name).type))
    if "original_json" in names:
        dtype = schema.field("original_json").type
        if pa.types.is_struct(dtype):
            children = {field.name: field.type for field in dtype}
            columns.extend(f"original_json.{name}" for name in ORIGINAL_FIELDS
                           if name in children and simple_identity_type(children[name]))
    return columns


def safe_intervals(metadata, columns, size, footer_start):
    intervals = [(0, 4), (footer_start, size)]
    for group_index in range(metadata.num_row_groups):
        group = metadata.row_group(group_index)
        for index in range(group.num_columns):
            col = group.column(index)
            name = col.path_in_schema
            if not any(name == wanted or name.startswith(wanted + ".") for wanted in columns):
                continue
            start = col.dictionary_page_offset if col.has_dictionary_page else col.data_page_offset
            stop = start + col.total_compressed_size
            if not (4 <= start <= stop <= footer_start) or col.file_path:
                raise ValueError(f"Unsupported chunk location for {name}")
            if start < stop:
                intervals.append((start, stop))
    merged = []
    for start, stop in sorted(intervals):
        if merged and start <= merged[-1][1]:
            old_start, old_end = merged[-1]
            merged[-1] = (old_start, max(old_end, stop))
        else:
            merged.append((start, stop))
    return merged


def read_coding_projection(cache, size):
    trailer = cache.read(size - 8, size)
    footer_size, magic = struct.unpack("<I4s", trailer)
    footer_start = size - 8 - footer_size
    if magic != b"PAR1" or not (4 <= footer_start < size - 8) or footer_size > 8 << 20:
        raise ValueError("Unexpected coding Parquet footer")
    footer = cache.read(footer_start, size - 8)
    metadata = pq.read_metadata(pa.BufferReader(b"PAR1" + footer + trailer))
    columns = projection_columns(metadata.schema.to_arrow_schema())
    allowed = safe_intervals(metadata, columns, size, footer_start)
    with pa.PythonFile(ColumnFile(cache.read, size, allowed), mode="r") as virtual:
        frame = pq.ParquetFile(virtual, metadata=metadata, pre_buffer=False)
        table = frame.read(columns=columns, use_threads=False)
    if not 0 < table.num_rows == metadata.num_rows:
        raise ValueError("Coding column projection produced an inconsistent number of rows")
    return table, columns, footer_start


def source_record(spec, transport):
    return dict(member=spec.member, split=spec.split, url=spec.url, bytes=spec.size,
                publisher_sha256=spec.digest, resolve_head=transport.origin)


def acquire_question(spec):
    with requests.Session() as session:
        transport = Transport(spec, session)
        info = source_record(spec, transport)
        if spec.name == "coding":
            cache = RangeCache(transport)
            table, columns, footer_start = read_coding_projection(cache, spec.size)
            ranges = [cache.receipts[key] for key in sorted(cache.receipts)]
            info.update(integrity="pinned resolve headers and individually hashed selected ranges",
                        raw_ranges=ranges, raw_range_bytes=sum(r["bytes"] for r in ranges),
                        footer_start=footer_start, cdn_etag=transport.response_etag,
                        whole_file_cached=False)
        else:
            original = full_source(spec, transport)
            frame = pq.ParquetFile(original)
            columns = projection_columns(frame.schema_arrow)
            table = frame.read(columns=columns, use_threads=False)
            info.update(file=relative(original), sha256=sha(original), whole_file_cached=True,
                        integrity="whole-file SHA-256")
        projection = spec.folder / (spec.split + ".projection.parquet")
        sink = io.BytesIO()
        pq.write_table(table, sink, compression="zstd")
        keep_bytes(projection, sink.getvalue())
        info.update(projection=dict(file=relative(projection), bytes=projection.stat().st_size,
                                    sha256=sha(projection), columns=columns, rows=table.num_rows))
    return spec, info, table.to_pylist()


def acquire_judgment(spec):
    with requests.Session() as session:
        transport = Transport(spec, session)
        path = full_source(spec, transport)
        frame = pq.ParquetFile(path)
        if frame.metadata.num_rows != JUDGMENT_ROWS or not JUDGMENT_FIELDS <= set(frame.schema_arrow.names):
            raise ValueError("Historical judgment has unexpected row count or fields")
        return dict(**source_record(spec, transport), file=relative(path), sha256=sha(path),
                    rows=frame.metadata.num_rows, columns=frame.schema_arrow.names,
                    integrity="whole-file SHA-256; only footer schema and physical row count inspected")


def render_date(value):
    if isinstance(value, date):
        return value.isoformat()[:10]
    if value is None or value == "":
        return None
    return str(value)


def source_value(value):
    if isinstance(value, date):
        return render_date(value)
    if type(value) is int:
        return value
    if type(value) is str and value.strip():
        if len(value) <= 512 and "\n" not in value and "\r" not in value and not value.startswith(("{", "[")):
            return value
        return {"sha256": digest(value.encode())}
    return None


def question_payload(row, spec):
    native_id = row["question_id"]
    if type(native_id) not in {str, int} or str(native_id) == "" or not row["task"]:
        raise ValueError(f"Missing question identity in {spec.repo}")
    turns = row.get("turns")
    if turns is None:
        prompt = next((row[name] for name in ("prompt", "question") if isinstance(row.get(name), str)), None)
        turns = [prompt] if prompt is not None else []
    if not isinstance(turns, list) or not all(isinstance(turn, str) for turn in turns):
        raise ValueError(f"Unexpected turn structure in {spec.repo}")
    dates = {name: render_date(row[name]) for name in DATE_FIELDS if name in row and row[name] is not None}
    release = next((dates[name] for name in ("livebench_release_date", "livebench_release", "release_date")
                    if dates.get(name)), None)
    candidates = {name: row.get(name) for name in IDENTITY_FIELDS}
    original = row.get("original_json") or {}
    candidates.update({f"original_json.{name}": original.get(name) for name in ORIGINAL_FIELDS})
    source_ids = {name: label for name, value in candidates.items() if (label := source_value(value)) is not None}
    category = row.get("category") or spec.name
    return dict(native_id=native_id, task=str(row["task"]), category=str(category), turns=turns,
                release=release, source_release=dates.get("release_date"),
                removal_date=dates.get("livebench_removal_date"), source_dates=dates,
                source_identity=source_ids, prompt_sha256=json_digest(turns))


def merge_questions(acquired):
    by_id = defaultdict(dict)
    for spec, info, rows in acquired:
        for position, row in enumerate(rows):
            payload = question_payload(row, spec)
            qid = str(payload["native_id"])
            variant_id = json_digest(payload)
            locator = dict(repo=spec.repo, revision=spec.revision, member=spec.member, split=spec.split,
                           source_row=position, projection=info["projection"]["file"])
            group = by_id[qid]
            if variant_id not in group:
                group[variant_id] = dict(**payload, locators=[])
            group[variant_id]["locators"].append(locator)
    index = {}
    for qid, group in sorted(by_id.items()):
        variants = [group[key] for key in sorted(group)]
        if len(variants) == 1:
            index[qid] = dict(**variants[0], ambiguous=False)
            continue
        fields = [key for key in variants[0] if key != "locators"]
        consistent = {key: variants[0][key] for key in fields if all(v[key] == variants[0][key] for v in variants)}
        conflict = sorted(set(fields) - set(consistent))
        entry = dict(consistent, ambiguous=True, conflict_fields=conflict, variants=variants,
                     locators=[loc for variant in variants for loc in variant["locators"]])
        if "turns" in conflict:
            ordered_prompts = {v["prompt_sha256"]: v["turns"] for v in variants}
            entry["prompt_texts"] = [ordered_prompts[key] for key in sorted(ordered_prompts)]
        index[qid] = entry
    return index


def judgment_path(sources):
    """Resolve and re-verify the pinned original before a downstream projected read."""
    info = sources["judgment_parquet"]
    path = WS.parents[1] / info["file"]
    if (path != JUDGMENT.folder / JUDGMENT.filename or info["sha256"] != JUDGMENT.digest
            or path.stat().st_size != JUDGMENT.size or sha(path) != JUDGMENT.digest):
        raise ValueError("Historical judgment locator disagrees with the pinned original")
    return path


def main():
    stage("archive")
    with ThreadPoolExecutor(max_workers=4) as pool:
        future_judgment = pool.submit(acquire_judgment, JUDGMENT)
        acquired = list(pool.map(acquire_question, QUESTIONS))
        judgment = future_judgment.result()
    questions = merge_questions(acquired)
    inventory = {
        "release": RELEASE,
        "judgment_parquet": judgment,
        "model_judgment": dict(repo=JUDGMENT.repo, revision=JUDGMENT.revision, files={JUDGMENT.filename: judgment}),
        "question_sources": {},
        "judgment_values_decoded": False,
    }
    for spec, info, _ in acquired:
        dataset = inventory["question_sources"].setdefault(spec.name, dict(repo=spec.repo, revision=spec.revision, files={}))
        dataset["files"][spec.filename] = info
    questions_file = DESIGN / "questions.json"
    write(questions_file, questions, immutable=True)
    inventory["questions"] = dict(file=relative(questions_file), sha256=sha(questions_file),
                                  unique_native_ids=len(questions), ambiguous_ids=sum(q["ambiguous"] for q in questions.values()))
    inventory_file = DESIGN / "external_sources.json"
    write(inventory_file, inventory, immutable=True)
    print(json.dumps(dict(external_sources_sha256=sha(inventory_file), questions_sha256=sha(questions_file),
                          judgment_rows=judgment["rows"], question_ids=len(questions),
                          ambiguous_question_ids=inventory["questions"]["ambiguous_ids"])))


if __name__ == "__main__":
    main()
