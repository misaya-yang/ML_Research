"""Resume a public pinned model weight with verified parallel HTTP byte ranges."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import time
import urllib.error
import urllib.request

SIZE = 4607835174
SHA = "f2d29621aab300336ad645567ff38c42aac755513006ef4e8a579cf7ef5256d8"
URL = "https://huggingface.co/mlx-community/Qwen3-8B-4bit/resolve/545dc4251c05440727734bcd94334791f6ab0192/model.safetensors"


def sha_file(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for buf in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(buf)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--directory", required=True, type=Path)
    ap.add_argument("--workers", default=4, type=int)
    a = ap.parse_args()
    dest = a.directory / "model.safetensors"
    started = time.monotonic()
    if dest.exists() and dest.stat().st_size == SIZE and sha_file(dest) == SHA:
        print(json.dumps({"event": "already_verified"}), flush=True)
        return
    work = a.directory / ".range_download"
    work.mkdir(exist_ok=True)
    manifest = work / "manifest.json"
    if manifest.exists():
        md = json.loads(manifest.read_text())
    else:
        incomplete = sorted(a.directory.rglob("*.incomplete"), key=lambda p: p.stat().st_size, reverse=True)
        prefix = next((p for p in incomplete if SHA in p.name and 0 < p.stat().st_size < SIZE), None)
        md = {"prefix": str(prefix) if prefix else None, "prefix_size": prefix.stat().st_size if prefix else 0,
              "size": SIZE, "sha256": SHA, "chunk_bytes": 128 * 1024 * 1024}
        manifest.write_text(json.dumps(md, indent=2) + "\n")
    assert md["size"] == SIZE and md["sha256"] == SHA
    if md["prefix"]:
        assert Path(md["prefix"]).stat().st_size == md["prefix_size"]
    chunks = [(start, min(SIZE - 1, start + md["chunk_bytes"] - 1))
              for start in range(md["prefix_size"], SIZE, md["chunk_bytes"])]
    print(json.dumps({"event": "start", "prefix_bytes": md["prefix_size"], "chunks": len(chunks), "workers": a.workers}), flush=True)

    def fetch(bounds):
        start, end = bounds
        file = work / f"{start}-{end}.part"
        done = file.stat().st_size if file.exists() else 0
        assert 0 <= done <= end - start + 1
        for retry in range(4):
            if done == end - start + 1:
                return file
            left = start + done
            req = urllib.request.Request(URL + f"?download=true&range_start={left}",
                                         headers={"Range": f"bytes={left}-{end}", "Accept-Encoding": "identity"})
            try:
                with urllib.request.urlopen(req, timeout=45) as response:
                    expected = f"bytes {left}-{end}/{SIZE}"
                    assert response.status == 206 and response.headers.get("Content-Range") == expected, (
                        response.status, response.headers.get("Content-Range"), expected)
                    with file.open("ab") as out:
                        while True:
                            block = response.read(min(1024 * 1024, end - start + 1 - done))
                            if not block:
                                break
                            out.write(block)
                            done += len(block)
                            if done == end - start + 1:
                                break
                if done == end - start + 1:
                    print(json.dumps({"event": "chunk", "start": start, "end": end, "wall_seconds": time.monotonic() - started}), flush=True)
                    return file
            except Exception as exc:
                # Never echo a temporary signed CDN URL from an exception.
                print(json.dumps({"event": "retry", "start": start, "have_bytes": done, "type": type(exc).__name__, "status": getattr(exc, "code", None)}), flush=True)
                time.sleep(min(2 ** retry, 8))
        raise RuntimeError(f"Could not fetch verified range starting at {start}")

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        parts = list(ex.map(fetch, chunks))
    assembled = work / "assembled.safetensors"
    with assembled.open("wb") as out:
        if md["prefix"]:
            with Path(md["prefix"]).open("rb") as inp:
                shutil.copyfileobj(inp, out, 8 * 1024 * 1024)
        for file in parts:
            with file.open("rb") as inp:
                shutil.copyfileobj(inp, out, 8 * 1024 * 1024)
    assert assembled.stat().st_size == SIZE
    actual_sha = sha_file(assembled)
    assert actual_sha == SHA, f"Weight SHA mismatch: {actual_sha}"
    assembled.replace(dest)
    receipt = {"event": "verified", "sha256": actual_sha, "bytes": SIZE, "wall_seconds": time.monotonic() - started,
               "reused_prefix_bytes": md["prefix_size"], "workers": a.workers}
    (a.directory / "weight_download_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
