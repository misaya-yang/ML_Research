#!/usr/bin/env python3
"""Draw the primary native figure from the exact checked-in compact receipts.

Usage: python3 render_finite_deadline_figures.py <output.svg|output.pdf>
No logs, evaluation estimates, or untimed reruns feed this figure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = Path(__file__).resolve().parent / "colab_pipeline"
    exact = json.loads((data / "ORAL_ALPHA275_I_HOLDOUT_RECEIPT.json").read_text())
    hybrid = json.loads((data / "ORAL_ALPHA275_HYBRID_HOLDOUT_RECEIPT.json").read_text())
    assert exact["mock"] is False and hybrid["mock"] is False
    pool = exact["scope_reports"]["all"]
    assert pool["contexts"] == 32 and hybrid["paired_requests_checked"] == 288
    assert hybrid["matched_final_mark_and_physical_path"] is True
    methods = pool["per_arm"]
    three, serial = (methods[k] for k in (
        "three_checkpoint_exact_275", "scalar_exact_275"
    ))
    assert three["completed_exact"] == three["requests"] == 384
    assert serial["completed_exact"] == serial["requests"] == 384

    plt.rcParams.update({"font.size": 10, "svg.hashsalt": "finite-deadline-v1", "svg.fonttype": "none"})
    fig, (ax, ay) = plt.subplots(1, 2, figsize=(9.1, 3.45), layout="constrained")
    blue, orange, gray = "#2563a5", "#ba5940", "#5f6772"
    pos = np.arange(2)
    for method, label, dx, color in (
        (three, "Three-checkpoint exact", -0.20, blue),
        (serial, "Serial exact", 0.20, gray),
    ):
        pct = [100 * method[f"by_{n}_paid"] / method["requests"] for n in (192, 256)]
        bars = ax.bar(pos + dx, pct, width=0.37, label=label, color=color)
        ax.bar_label(bars, fmt="%.1f%%", padding=2, fontsize=9)
    ax.set(
        xticks=pos, xticklabels=("192", "256"), xlabel="Paid raw-label budget",
        ylabel="Requests delivered (%)", ylim=(0, 106),
        title="A  Exact delivery on all 32 prompts",
    )
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)

    arm = hybrid["per_arm"]
    hh = arm["hybrid_first_final"]
    base = arm["three_checkpoint_exact_only"]
    approx = arm["pure_approx256"]
    native = [
        hh["first"], approx["first"], hh["final"], base["final"]
    ]
    names = ["Hybrid first", "Approx. only", "Hybrid final", "Exact only"]
    yy = np.array([3, 2, 0.8, -0.2])
    for y, obj, color in zip(yy, native, (blue, gray, blue, orange)):
        mean, tail = obj["full_mean_ms"], obj["p95_ms"]
        ay.plot([mean, tail], [y, y], lw=2, color=color, alpha=0.7)
        ay.scatter(mean, y, color=color, marker="o", zorder=3)
        ay.scatter(tail, y, color=color, marker="|", s=110, zorder=3)
    ay.set(
        yticks=yy, yticklabels=names, xlabel="Warm elapsed time (ms)",
        xlim=(3.25, 9.65), ylim=(-0.75, 3.5),
        title="B  First and final on a separate holdout",
    )
    ay.text(7.05, 2.57, "• mean    | p95", color=gray, fontsize=9)
    for a in (ax, ay):
        a.spines[["right", "top"]].set_visible(False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metadata = {"Title": "Native finite-deadline probability powering"}
    metadata["Date" if args.output.suffix == ".svg" else "CreationDate"] = None
    fig.savefig(args.output, metadata=metadata)
    if args.output.suffix == ".svg":
        svg = args.output.read_text()
        args.output.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n")


if __name__ == "__main__":
    main()
