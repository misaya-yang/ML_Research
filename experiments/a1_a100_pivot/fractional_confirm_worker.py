"""M4-mirrored wrapper for the frozen CALM-L fractional confirmation protocol.

Imports the untouched frozen protocol/samplers/runner functions from a1_fractional/
without altering any mathematical, timing, seeding, or kernel-width semantics.
Instead of requiring a personal Google Drive mount on a rented Colab runtime,
atomically persists every manifest, cell, population, and tuning artifact both on
the VM and streamed with SHA-256 verification directly to M4 durable storage.
"""

import collections
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
GPU_DIR = HERE / "gpu"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(GPU_DIR))

import protocol
import runner
import analysis


def emit_file(nonce: str, relpath: str, obj: dict, local_root: Path):
    dest = local_root / relpath
    protocol.atomic(dest, obj)
    raw = dest.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    # Compact single-line JSON for reliable line-based streaming back to M4
    compact = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    c_sha = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    print(f"FRAC_FILE {nonce} {relpath} {c_sha} {compact}", flush=True)
    return sha


def run_job(job: dict):
    nonce = job["nonce"]
    through = job.get("through", "holdout")
    out = Path("/content/a1-frac-confirm-v1")
    out.mkdir(parents=True, exist_ok=True)

    # Restore any pre-mirrored files passed from M4 on resume
    for relpath, content_str in job.get("restore_files", {}).items():
        dst = out / relpath
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content_str)

    m, tk, sign = runner.model_setup(out)
    emit_file(nonce, "manifest.json", sign, out)

    import torch
    choices = None
    all_summaries = {}
    for stage in ["canary", "dev", "holdout"]:
        trialrows = []
        cur_idx = -1
        for c in protocol.plan(stage, choices):
            rel = f"cells/{protocol.cell_id(c)}.json"
            dest = out / rel
            if dest.exists():
                row = json.loads(dest.read_text())
                assert row["id"] == protocol.cell_id(c)
            else:
                if cur_idx != c["idx"]:
                    cur_idx = c["idx"]
                    gen, ch = runner.context_gen(m, tk, protocol.CTX[stage][cur_idx])
                    gen(protocol.MICRO)
                    torch.cuda.synchronize()
                    if stage == "holdout":
                        pop_rel = f"populations/{cur_idx:02d}.json"
                        fp = out / pop_rel
                        if not fp.exists():
                            torch.manual_seed(protocol.seed("population", cur_idx))
                            t = time.perf_counter()
                            raw = [x for _ in range(32) for x in gen(protocol.MICRO)]
                            pop_obj = dict(
                                context=cur_idx,
                                hash=ch,
                                descriptive_only=True,
                                all=runner.metrics(raw),
                                halves=[runner.metrics(raw[:2048]), runner.metrics(raw[2048:])],
                                sec=time.perf_counter() - t,
                                counts={",".join(map(str, k)): v for k, v in collections.Counter(raw).items()},
                            )
                            emit_file(nonce, pop_rel, pop_obj, out)
                row = runner.run_trial(c, gen, ch)
                emit_file(nonce, rel, row, out)
            trialrows.append(row)

        assert len(trialrows) == len(protocol.plan(stage, choices))
        delivered = sum(row["done"] for row in trialrows)
        print(f"A2_STAGE_DONE {stage} delivered {delivered} of {len(trialrows)}", flush=True)
        all_summaries[stage] = analysis.analyze(trialrows, stage)

        if stage == "canary" and not any(r["done"] for r in trialrows):
            print("A2_STOP all eight canaries censored; heldout unopened", flush=True)
            break
        if stage == "dev":
            choices = protocol.options(trialrows)
            emit_file(nonce, "tuning.json", choices, out)
        if stage == "holdout":
            labels = {p.stem: json.loads(p.read_text()) for p in (out / "populations").glob("*.json")}
            subset = [r for r in trialrows if labels[f"{r['idx']:02d}"]["all"]["screen"]]
            all_summaries["holdout_screen_subgroup_n_contexts"] = len(subset) // (4 * 8)
            if subset:
                all_summaries["holdout_screen_subgroup"] = analysis.analyze(subset, "holdout")
        if stage == through:
            break

    emit_file(nonce, "analysis_summary.json", all_summaries, out)
    print(f"FRAC_DONE {nonce}", flush=True)


if __name__ == "__main__":
    run_job(json.loads(Path(sys.argv[1]).read_text()))
