"""Build a deterministic upload containing only the runner, public questions and run settings."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import zipfile


HERE = Path(__file__).resolve().parent


def runtime_sources():
    source = {n:(HERE/n).read_bytes() for n in ("pool.py","live.py","requirements.txt")}
    local = HERE.parents[1]/"results/local_runs"
    for name,digest in (("power_prefix.py","8d9bda592a495790ace412ee90a2abbeba9f670845eae20f3719de0edeeadf6d"),
                        ("exact_blocks.py","7f6f7c250125dfb324ab3e0078e564500cf8f672905cb5c9c42d01538ad2038b")):
        raw=(local/"parallel-nonagent-a1-theory-20261202"/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError(f"Source revision changed: {name}")
        source[name]=raw
    score=(local/"parallel-nonagent-a1-7b-prefix-20261202/score_pool.original.py").read_bytes()
    if hashlib.sha256(score).hexdigest()!="7c69deb14a79aca12f85022d7285dec785d5e720bb98de6d8eb6b0120ad1b5b2":
        raise ValueError("Original scorer changed")
    text=score.decode()
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=="last_boxed")
    source["boxed.py"]=(ast.get_source_segment(text,node)+"\n").encode()
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_jsonl", type=Path)
    parser.add_argument("output_zip", type=Path)
    args = parser.parse_args()
    panel = json.loads((HERE / "panel.json").read_text())
    raw = args.public_jsonl.read_bytes()
    if hashlib.sha256(raw).hexdigest() != panel["public_file_sha256"]:
        raise SystemExit("Public MATH-500 bytes differ from the pinned revision.")
    questions = {r["unique_id"]: r["problem"] for r in map(json.loads,raw.splitlines())}
    dev, reserve = map(set, (panel["development"], panel["reserve"]))
    seen = set(panel["previous_cost_ids"] + panel["previous_short_ids"] + panel["previous_direct_ids"])
    if not (len(dev)==len(reserve)==250 and dev.isdisjoint(reserve) and seen <= dev
            and set(panel["smoke"]) <= set(panel["pilot"]) <= dev-seen and set(questions)==dev|reserve):
        raise SystemExit("Panel membership check failed.")
    remote = {k:v for k,v in panel.items() if not k.startswith("previous_") and k != "source_files"}
    config = json.dumps(remote,sort_keys=True,ensure_ascii=False).encode()
    public = json.dumps(questions,sort_keys=True,ensure_ascii=False).encode()
    with zipfile.ZipFile(args.output_zip, "x") as archive:
        for name, data in {**runtime_sources(),"panel.json":config,"questions.json":public}.items():
            info=zipfile.ZipInfo(name, date_time=(2026,12,2,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data)
    print(f"{len(questions)} questions, {len(dev)} development, {len(reserve)} reserved, {len(seen)} previously inspected IDs")
    print(hashlib.sha256(args.output_zip.read_bytes()).hexdigest(),args.output_zip)


if __name__ == "__main__":
    main()
