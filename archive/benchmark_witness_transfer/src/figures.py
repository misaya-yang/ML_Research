"""Render the audited PASS result as a publication figure and source manifest."""

import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile
import time

from study import ANALYSIS, LEDGER, PORTFOLIO, RUN, STATE, read, relative, sha, write


SUITES = {"mmlu_pro": "MMLU-Pro", "bbh": "BBH"}
DPI = 300
PHASES = (
    ("Own-panel discovery", "#a45431", "s"),
    ("Holdout H", "#315f8e", "o"),
    ("Exact H ∪ R", "#287460", "D"),
)
REVERSAL_KEYS = ("discovery", "discovery_and_H", "discovery_and_H_union_R")


def _checked_json(path, expected):
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError(f"Digest mismatch for {path}")
    return json.loads(blob)


def load_plot_inputs():
    """Verify the locked job and independent gate audit before reading results."""
    state = read(STATE)
    gate = state["gates"].get("G1") or {}
    if gate.get("verdict") != "PASS":
        raise PermissionError("Figure generation requires a recorded G1 PASS")

    running = state.get("running") or {}
    if (os.environ.get("WITNESS_STAGE") != "figures"
            or running.get("stage") != "figures"
            or running.get("supervisor_pid") != os.getppid()):
        raise PermissionError("Run figures as the child of the locked figures job")
    job = RUN / "jobs" / f"figures.a{running['attempt']}" / "job.json"
    job_sha = sha(job)
    if sha(PORTFOLIO / "GPU_ACTIVE.json") != job_sha:
        raise PermissionError("The active supervisor receipt does not match the figures job")

    audit_path = RUN / "audit" / "G1.json"
    gate_path = ANALYSIS / "G1_provisional.json"
    if gate["audit"] != relative(audit_path) or gate["path"] != relative(gate_path):
        raise ValueError("G1 does not reference the expected evidence and audit")
    ledger = LEDGER.read_text()
    if gate["sha256"] not in ledger or gate["audit_sha256"] not in ledger:
        raise ValueError("G1 evidence and its independent audit must both be registered")
    audit = _checked_json(audit_path, gate["audit_sha256"])
    if (audit.get("agree") is not True or audit.get("verdict") != "PASS"
            or audit.get("evidence_sha256") != gate["sha256"]):
        raise PermissionError("The independent audit must agree with these exact G1 bytes")

    g1 = _checked_json(gate_path, gate["sha256"])
    if g1.get("gate") != "G1" or g1.get("computed_verdict") != "PASS":
        raise ValueError("Recorded G1 is not a successful gate receipt")
    sources = {relative(gate_path): gate["sha256"], relative(audit_path): gate["audit_sha256"]}
    results = {}
    for name in ("development", "holdout", "census"):
        path = ANALYSIS / f"{name}.json"
        key = relative(path)
        sources[key] = g1["inputs"][key]
        results[name] = _checked_json(path, sources[key])
    return g1, results, sources, {"path": relative(job), "sha256": job_sha}


def _reversals(diagnostics, denominator):
    if diagnostics["denominator_pair_panels"] != denominator:
        raise ValueError("Reversal denominators disagree with the frozen pair-panel design")
    discovery, confirmed = {}, 0
    for witness in diagnostics["records"]:
        key = witness["pair_index"], witness["discovery_panel"]
        if key in discovery:
            raise ValueError("Duplicate pair-panel witness")
        original, target = witness["discovery"], witness["confirmation"]
        fields = ("w_reversed", "reflected_reversed")
        if any(type(snapshot[field]) is not bool for snapshot in (original, target) for field in fields):
            raise ValueError("Reversal flags must be boolean")
        discovery[key] = (witness["left"], witness["right"], original)
        confirmed += any(original[field] and target[field] for field in fields)
    expected_keys = {(pair, panel) for pair in range(denominator // 2) for panel in ("a", "b")}
    if discovery.keys() != expected_keys:
        raise ValueError("Reversal records do not cover the frozen pair-panel axis")
    count = sum(original["w_reversed"] or original["reflected_reversed"]
                for _, _, original in discovery.values())
    if count != diagnostics["discovery"]["any"] or confirmed != diagnostics["paired_same_endpoint"]["any"]:
        raise ValueError("Reported reversal counts disagree with the witness records")
    return discovery, count, confirmed


def plot_points(g1, results):
    """Reconcile the plotted points and same-endpoint counts with their source JSON."""
    development, holdout, census = (results[name] for name in ("development", "holdout", "census"))
    pairs = len(development["left"])
    if pairs != g1["pairs"] or len(development["right"]) != pairs or not pairs:
        raise ValueError("Invalid frozen pair design")
    denominator = 2 * pairs
    points = {}
    for suite in SUITES:
        dev = development["suites"][suite]
        h = holdout["suites"][suite]
        pop = census["suites"][suite]
        gate = g1["suites"][suite]
        band = [h["primary"]["transfer_lower"], h["primary"]["transfer_upper"]]
        apparent, transfer, exact = dev["apparent"], h["primary"]["G_out"], pop["remaining_census_gain"]
        if (apparent != h["primary"]["G_in"] or apparent != gate["apparent"]
                or transfer != gate["transfer"] or band != gate["transfer_ci"] or exact != gate["census_gain"]):
            raise ValueError(f"Plot points disagree with G1 for {suite}")
        if not all(value is not None and math.isfinite(value) for value in [apparent, transfer, exact, *band]):
            raise ValueError(f"Nonfinite point or missing registered interval for {suite}")
        if not band[0] <= transfer <= band[1]:
            raise ValueError(f"Invalid holdout interval for {suite}")

        discovery_h, count_h, corroborated_h = _reversals(h["controls"]["reversals"], denominator)
        discovery_pop, count_pop, corroborated_pop = _reversals(
            pop["full_population_diagnostic"]["reversals"], denominator
        )
        if discovery_h != discovery_pop or count_h != count_pop:
            raise ValueError(f"Discovery witnesses differ between evaluation panels for {suite}")
        counts = [count_h, corroborated_h, corroborated_pop]
        points[suite] = {
            "gain_percentage_points": {
                "discovery": 100 * apparent,
                "holdout": 100 * transfer,
                "holdout_registered_band": [100 * value for value in band],
                "exact_remaining_census": 100 * exact,
            },
            "reversal_denominator_pair_panels": denominator,
            "reversal_counts": dict(zip(REVERSAL_KEYS, counts, strict=True)),
            "reversal_percent": {key: 100 * count / denominator
                                 for key, count in zip(REVERSAL_KEYS, counts, strict=True)},
        }
    return points


def render(points):
    """Render one two-panel figure to PNG and vector PDF bytes in memory."""
    import matplotlib

    matplotlib.use("Agg", force=True)
    from matplotlib import pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import MaxNLocator

    style = {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.labelsize": 9,
        "axes.titlesize": 11,
        "axes.titleweight": "semibold",
        "axes.unicode_minus": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#a1a8b1",
        "text.color": "#202a36",
        "axes.labelcolor": "#202a36",
        "xtick.color": "#465361",
        "ytick.color": "#202a36",
        "pdf.fonttype": 42,
    }
    with matplotlib.rc_context(style):
        fig, axes = plt.subplots(1, 2, figsize=(8.7, 3.65), sharey=True)
        try:
            fig.subplots_adjust(left=0.12, right=0.974, bottom=0.37, top=0.82, wspace=0.28)
            gains, reversals = axes
            gains.set_title("a   Transfer of the selected advantage", loc="left", pad=13)
            reversals.set_title("b   Same-endpoint rank reversals", loc="left", pad=13)
            gains.set_xlabel("Gain over uniform task weights (percentage points)", labelpad=7)
            reversals.set_xlabel("Share of all pair-panel witnesses (%)", labelpad=7)

            for axis in axes:
                axis.set_ylim(-0.46, 1.46)
                axis.set_axisbelow(True)
                axis.grid(axis="x", color="#e4e8ed", linewidth=0.7)
                axis.axhline(0.5, color="#e4e8ed", linewidth=0.7)
                axis.tick_params(axis="y", length=0, pad=8)
                axis.xaxis.set_major_locator(MaxNLocator(nbins=5))
            gains.set_yticks([1, 0], list(SUITES.values()), fontweight="semibold")
            gains.axvline(0, color="#929ca7", linewidth=0.85, zorder=1)

            extrema = [0.0]
            max_share = max(max(point["reversal_percent"].values()) for point in points.values())
            xmax = min(100.0, max(5.0, 1.27 * max_share))
            reversals.set_xlim(0.0, xmax)
            for row, suite in enumerate(SUITES):
                point = points[suite]
                gain = point["gain_percentage_points"]
                positions = [1 - row + offset for offset in (0.23, 0.0, -0.23)]
                x_values = [gain["discovery"], gain["holdout"], gain["exact_remaining_census"]]
                rates = [point["reversal_percent"][key] for key in REVERSAL_KEYS]
                counts = [point["reversal_counts"][key] for key in REVERSAL_KEYS]
                lo, hi = gain["holdout_registered_band"]
                extrema.extend([*x_values, lo, hi])
                gains.errorbar(x_values[1], positions[1], xerr=[[x_values[1] - lo], [hi - x_values[1]]],
                               color=PHASES[1][1], capsize=3, elinewidth=1.15, fmt="none", zorder=2)
                for y, x, percent, count, (_, color, marker) in zip(
                    positions, x_values, rates, counts, PHASES, strict=True
                ):
                    gains.plot(x, y, marker=marker, color=color, markersize=6, linestyle="none", zorder=3)
                    reversals.hlines(y, 0.0, percent, color=color, linewidth=2, alpha=0.69)
                    reversals.plot(percent, y, marker=marker, color=color, markersize=5.5, clip_on=False, zorder=3)
                    close_to_edge = percent > 0.85 * xmax
                    reversals.annotate(f"{count}/{point['reversal_denominator_pair_panels']}", (percent, y),
                                       xytext=(-7 if close_to_edge else 7, 0), textcoords="offset points",
                                       ha="right" if close_to_edge else "left", va="center", fontsize=8,
                                       bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})

            span = max(0.25, max(extrema) - min(extrema))
            gains.set_xlim(min(extrema) - 0.08 * span, max(extrema) + 0.08 * span)
            handles = [Line2D([], [], color=color, marker=marker, linestyle="none", markersize=6, label=label)
                       for label, color, marker in PHASES]
            fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.53, 0.164),
                       ncol=3, frameon=False, handletextpad=0.45, columnspacing=1.7)
            fig.text(0.12, 0.116, "Whiskers show the registered simultaneous Welch bands across both suites.",
                     fontsize=8, color="#465361")
            fig.text(0.12, 0.064, "Reversal checks require the same discovery endpoint. H is included in H ∪ R, so the checks are dependent.",
                     fontsize=8, color="#465361")

            outputs = {}
            for fmt in ("png", "pdf"):
                stream = io.BytesIO()
                fig.savefig(stream, format=fmt, dpi=DPI,
                            metadata={"Title": "Transfer of benchmark witnesses", "Creator": "Benchmark witness transfer"})
                outputs[fmt] = stream.getvalue()
            return outputs
        finally:
            plt.close(fig)


def main():
    g1, results, sources, job = load_plot_inputs()
    points = plot_points(g1, results)
    start_wall, start_cpu = time.monotonic(), time.process_time()
    outputs = render(points)
    cost = {"render_wall_seconds": time.monotonic() - start_wall,
            "render_cpu_seconds": time.process_time() - start_cpu, "png_dpi": DPI, "job": job}
    destination = RUN / "figures"
    with tempfile.TemporaryDirectory(prefix=".figures-", dir=RUN) as temporary:
        staged = Path(temporary) / "figures"
        staged.mkdir()
        files = []
        for fmt, blob in outputs.items():
            filename = f"witness_transfer.{fmt}"
            (staged / filename).write_bytes(blob)
            files.append({"path": relative(destination / filename), "format": fmt, "bytes": len(blob),
                          "sha256": hashlib.sha256(blob).hexdigest()})
        write(staged / "manifest.json", {
            "gate": "G1", "verdict": g1["computed_verdict"], "sources": sources,
            "script": {"path": relative(Path(__file__).resolve()), "sha256": sha(Path(__file__))},
            "files": files, "data_points": points, "plotting_cost": cost,
            "reversal_definition": "Each rate uses all pair-panel witnesses; corroboration requires the same endpoint as discovery.",
            "reversal_dependence": "H is included in H union R, so its corroboration and census corroboration are dependent.",
        }, immutable=True)
        os.rename(staged, destination)
    print(relative(destination / "manifest.json"))


if __name__ == "__main__":
    main()
