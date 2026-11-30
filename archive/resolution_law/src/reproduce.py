"""Independently rerun registered analysis entry points without rewriting canonical evidence."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import run_state


def normalized(obj):
    if isinstance(obj,dict):
        return {k:normalized(v) for k,v in obj.items() if k not in {"computed_utc","created_utc"}}
    if isinstance(obj,list):return [normalized(x) for x in obj]
    return obj


def reproduce_primary(compare):
    from unittest.mock import patch
    import atlas,baseline_controls,profiles
    from bank_common import resolved_run
    guard=run_state.guard
    folder=guard.RUNS/"analysis/atlas"
    before=folder/"pre_extension"
    state=json.loads((guard.WS/"STATE.json").read_text())
    primary=[]
    for logical in state["planned_dev_banks"]:
        if logical in state.get("waived_dev_banks",{}):continue
        run=resolved_run(logical);m,groups,src=profiles.load_bank(run,"dev")
        def profile_sink(path,value):
            if path.name.endswith("_moments.json"):
                compare(before/path.name if before.is_dir() else path,value)
            else:
                compare(folder/"by_run"/run/path.name,value)
                if before.is_dir():compare(before/path.name,value)
                primary.append(dict(value,causal_gate_eligible=value["G"] is not None,
                                    blind_test_eligible=value["A_ci"] is not None))
        def baseline_sink(path,value):
            compare(path.parent/"by_run"/run/path.name,value)
        with patch.object(profiles,"save",profile_sink),patch.object(baseline_controls,"save",baseline_sink):
            for event in (m["events"] if m["cell"].startswith("D") else [None]):
                profiles.write_profile(profiles.cell_stats(m,groups,event),src,m)
            baseline_controls.calculate(run,"dev",(m,groups,src))
    if before.is_dir():
        outer=json.loads((folder/"atlas.json").read_text())
        outer["cells"]=sorted(primary,key=lambda p:p["cell"]+"_dev.json")+atlas.archive_curves()
        compare(before/"atlas.json",outer)
        original=json.loads((guard.RUNS/"analysis/gates/G1_pending_extension.json").read_text())
        assert original["atlas_sha256"]==guard.sha256_file(before/"atlas.json")
        eligible=[r for r in primary if r["causal_gate_eligible"]]
        counts=dict(min_cells_measured=len(eligible),min_cells_classified=sum(r["classified"] for r in eligible),
                    both_off_diagonal_sides={"above","below"}<={r["regime"] for r in eligible})
        assert counts=={c["name"]:c["value"] for c in original["checks"]}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--through",choices=["theory","G0","G1","freeze","G2","G3"],default="G3")
    a=p.parse_args();ws=run_state.guard.WS;root=run_state.guard.RUNS
    count=[]
    def compare(path,value):
        target=Path(path)
        if not target.is_file():raise FileNotFoundError(target)
        expected=json.loads(target.read_text())
        if normalized(expected)!=normalized(value):
            raise ValueError(f"Recomputed content differs: {target}")
        count.append(str(target.relative_to(run_state.guard.REPO)))
    # Each entry takes its inputs through rl_guard. Redirect only emitted result
    # documents into the comparator, leaving raw rows, manifests, figures and
    # freeze bytes intact. Import analysis modules after binding the output sink.
    run_state.save=compare
    import archive_analysis,atlas,allocator,freeze,gates,theory_analysis
    atlas.plot=lambda data:None  # Numeric curve and CI data are checked separately.
    theory_analysis.main();archive_analysis.thought();archive_analysis.prefix()
    stages=["theory","G0","G1","freeze","G2","G3"]
    end=stages.index(a.through)
    if end>=1:
        gates.g0()
        info=json.loads((ws/"STATE.json").read_text())["gates"]["G0"]
        if info["verdict"]=="AMENDED-PASS":
            gates.g0_amendment_candidate()
            candidate=root/"analysis/gates/G0_candidate_amended.json"
            if candidate.read_bytes()!=(root/"analysis/gates/G0.json").read_bytes():
                raise ValueError("Published G0 differs from independently signed candidate")
    if end>=2:
        reproduce_primary(compare)
        gates.g1()
        from extension_accounting import calculate as check_extension
        check_extension()
        from countdown_format_audit import calculate as check_format
        for p in sorted((root/"analysis/diagnostics").glob("L3b_bank_dev*_format.json")):
            check_format(json.loads(p.read_text())["inputs"][0]["run_id"])
        if (root/"analysis/diagnostics/D1_lambda_choice.json").is_file():
            import lambda_analysis
            lambda_analysis.calculate()
        if (root/"analysis/reporting/protocol.json").is_file():
            import evidence_summary
            evidence_summary.calculate()
    if end>=3:
        design=json.loads(run_state.guard.FREEZE.read_text())["forecast_design"]
        compare(run_state.guard.FREEZE,freeze.build_payload(design))
        compare(allocator.CHOICES,allocator.build_choices())
    if end>=4:gates.g2()
    if end>=5:gates.g3()
    subprocess.run([sys.executable,"-B",str(ws/"tools/verify_claims.py")],check=True)
    print(json.dumps(dict(recomputed_artifacts=len(set(count)),artifact_comparisons=len(count),through=a.through)))


if __name__=="__main__":main()
