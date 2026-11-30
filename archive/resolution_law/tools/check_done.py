#!/usr/bin/env python3
"""Authoritative 'Done when' check for the resolution-law weekend goal (stdlib only).

    python3 experiments/resolution_law/tools/check_done.py            # full completion audit
    python3 experiments/resolution_law/tools/check_done.py --terminal-kill   # audit of a terminal KILL outcome
    python3 experiments/resolution_law/tools/check_done.py --status   # quick state print, always exit 0

Exit 0 only when every item passes. The goal may be marked complete only after this exits 0
AND the final auditor subagent's sign-off file exists (checked here too).
"""
import argparse, hashlib, json, os, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WS = REPO / "experiments" / "resolution_law"
RUNS = REPO / "results" / "local_runs" / "resolution_law_20261128"
PREREG_SHA256 = "a94ff91a7063d284d88acc9660e470a01117500de2ed4c6fb0e7b83e0f2f20f6"
GATES = ["G0", "G1", "G2", "G3"]
OK_FULL = {"G0": {"PASS", "PIVOT_C", "DEGRADE_ARCHIVE"}, "G1": {"PASS", "PARTIAL", "FAIL"},
           "G2": {"PASS", "PARTIAL", "FAIL"}, "G3": {"PASS", "PARTIAL", "FAIL", "SKIPPED"}}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (ProcessLookupError, ValueError, TypeError):
        return False
    except PermissionError:
        return True


class Audit:
    def __init__(self):
        self.items = []

    def check(self, name, ok, detail=""):
        self.items.append((bool(ok), name, detail))
        return bool(ok)

    def report(self):
        for ok, name, detail in self.items:
            print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail and not ok else ""))
        bad = sum(1 for ok, _, _ in self.items if not ok)
        print(f"\n{len(self.items) - bad}/{len(self.items)} checks pass")
        return bad == 0


def load_json(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return None


def common(a, state):
    a.check("RL_RUNS_ROOT not set (self-test override disabled for real audits)", not os.environ.get("RL_RUNS_ROOT"))
    a.check("PREREG_GATES.json unchanged", (WS / "PREREG_GATES.json").exists() and sha(WS / "PREREG_GATES.json") == PREREG_SHA256,
            "hash mismatch: thresholds were edited; restore from plan or report AMENDED")
    a.check("STATE.json parses", state is not None)
    if state is None:
        return
    running = state.get("running", [])
    still = [r for r in running if alive(r.get("pid"))]
    a.check("no own process still running", not still, f"alive: {still}")
    a.check("GPU lock released", not (RUNS / ".gpu.lock").exists())
    ledger = (WS / "LEDGER.md").read_text() if (WS / "LEDGER.md").exists() else ""
    runs_dir = RUNS / "runs"
    finished = []
    if runs_dir.exists():
        for d in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
            if (d / "SEALED").exists() or (d / "FAILED").exists():
                finished.append(d.name)
    missing = [r for r in finished if r not in ledger]
    a.check("every sealed/failed run has a LEDGER.md entry", not missing, f"missing: {missing[:8]}")
    claims = WS / "claims.json"
    verifier = WS / "tools" / "verify_claims.py"
    if claims.exists():
        r = subprocess.run([sys.executable, str(verifier)], capture_output=True, text=True)
        a.check("claims.json verified against source JSON", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    else:
        a.check("claims.json exists", False)


def gate_checks(a, state, allowed):
    for g in GATES:
        info = (state.get("gates") or {}).get(g) or {}
        v = info.get("verdict")
        ev = info.get("evidence")
        evidence = load_json(REPO / ev) if ev else None
        aud = load_json(REPO / info["auditor"]) if info.get("auditor") else None
        amended = isinstance(v, str) and v.startswith("AMENDED-")
        base = v[len("AMENDED-"):] if amended else v
        amendment_marked = any(obj.get("amendments") or str(obj.get("verdict", "")).startswith("AMENDED-")
                               for obj in (info, evidence or {}, aud or {}))
        a.check(f"{g} verdict recorded and allowed", base in allowed[g] and not (amended and base == "SKIPPED")
                and (amended or not amendment_marked), f"verdict={v!r}, allowed={sorted(allowed[g])}")
        a.check(f"{g} evidence file exists", bool(ev) and (REPO / ev).exists(), f"evidence={ev!r}")
        if v == "SKIPPED":
            a.check(f"{g} skip reason given", bool(info.get("reason")))
            continue
        a.check(f"{g} independent auditor agrees", bool(aud) and aud.get("gate") == g and aud.get("agree") is True,
                f"auditor={info.get('auditor')!r}")
        if amended:
            ids = info.get("amendments")
            log = (WS / "DEVIATIONS.md").read_text() if (WS / "DEVIATIONS.md").exists() else ""
            documented = isinstance(ids, list) and bool(ids) and all(
                isinstance(i, str) and re.fullmatch(r"D\d+", i) and re.search(r"^## " + re.escape(i) + r"\s", log, re.M)
                for i in ids)
            a.check(f"{g} amendment is documented and signed for these evidence bytes",
                    bool(documented and evidence and aud and evidence.get("verdict") == v and aud.get("verdict") == v
                         and evidence.get("amendments") == ids == aud.get("amendments")
                         and aud.get("main_evidence_sha256") == sha(REPO / ev)))
            orig = info.get("original_evidence")
            a.check(f"{g} original gate evidence retained",
                    bool(orig and evidence and (REPO / orig).is_file() and evidence.get("original_evidence") == orig
                         and sha(REPO / orig) == evidence.get("original_sha256") == info.get("original_sha256")))


def full(a, state):
    gate_checks(a, state, OK_FULL)
    theory = REPO / "theory" / "proofs" / "resolution_law.md"
    text = theory.read_text() if theory.exists() else ""
    tags = text.count("[PROVED+CHECKED]")
    a.check("theory: >= 6 theorems marked [PROVED+CHECKED]", tags >= 6, f"found {tags}")
    scripts = re.findall(r"check:\s*`?([\w./-]+\.py)`?", text)
    absent = [s for s in scripts if not (REPO / s).exists()]
    a.check("theory: every cited check script exists", scripts and not absent, f"absent={absent[:5]} cited={len(scripts)}")
    red = list((RUNS / "reviews" / "redteam").glob("*.md")) if (RUNS / "reviews" / "redteam").exists() else []
    a.check("theory: red-team review present", bool(red))
    atlas = load_json(RUNS / "analysis" / "atlas" / "atlas.json")
    cells = (atlas or {}).get("cells", [])
    a.check("atlas.json has >= 4 cells (G1 judges whether 8 were reached)", len(cells) >= 4, f"cells={len(cells)}")
    freeze = RUNS / "analysis" / "predictions" / "predictions_frozen.json"
    val = RUNS / "analysis" / "validation" / "validation.json"
    ledger = (WS / "LEDGER.md").read_text() if (WS / "LEDGER.md").exists() else ""
    if a.check("predictions frozen", freeze.exists()):
        digest = sha(freeze)
        a.check("freeze hash recorded in LEDGER.md", digest in ledger)
        vj = load_json(val)
        a.check("validation.json cites the freeze hash", bool(vj) and vj.get("prediction_sha256") == digest)
        a.check("validation written after freeze", val.exists() and val.stat().st_mtime > freeze.stat().st_mtime)
    for name in ["FINAL_REPORT.md", "PAPER_SKELETON.md", "RESEARCH_QUESTION_PROPOSAL.md"]:
        a.check(f"{name} exists and is non-trivial", (WS / name).exists() and (WS / name).stat().st_size > 1500)
    figs = list((RUNS / "analysis" / "figures").glob("*.png")) if (RUNS / "analysis" / "figures").exists() else []
    a.check(">= 3 figures (atlas, predicted-vs-realized, allocator)", len(figs) >= 3, f"found {len(figs)}")
    final = load_json(RUNS / "reviews" / "auditor" / "FINAL_SIGNOFF.json")
    a.check("final auditor sign-off", bool(final) and final.get("agree") is True)


def terminal_kill(a, state):
    gates = state.get("gates") or {}
    kills = [g for g in GATES if ((gates.get(g) or {}).get("verdict") or "").startswith("KILL")]
    a.check("a gate holds a KILL verdict", bool(kills), "no KILL verdict in STATE.json")
    for g in kills:
        info = state["gates"][g]
        aud = load_json(REPO / info["auditor"]) if info.get("auditor") else None
        a.check(f"{g} KILL confirmed by auditor", bool(aud) and aud.get("agree") is True)
    rep = WS / "KILL_REPORT.md"
    text = rep.read_text() if rep.exists() else ""
    for sec in ["What was tested", "Evidence", "Why killed", "What survives", "Next step"]:
        a.check(f"KILL_REPORT.md section: {sec}", sec in text)
    a.check("fallback branch executed or explicitly declined", "Fallback" in text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--terminal-kill", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    state = load_json(WS / "STATE.json")
    if args.status:
        print(json.dumps({k: (state or {}).get(k) for k in ["phase", "gates", "running", "blocked", "descoped", "next_action", "last_updated_utc"]}, indent=1))
        return 0
    a = Audit()
    common(a, state)
    if state is not None:
        (terminal_kill if args.terminal_kill else full)(a, state)
    return 0 if a.report() else 1


if __name__ == "__main__":
    sys.exit(main())
