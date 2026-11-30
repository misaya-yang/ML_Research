"""Regression controls for authorized early stops with unopened downstream gates."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import check_done


def controls():
    expected={"G0":"KILL_THEORY","G1":"KILL_ATLAS","G2":"KILL_LAW"}
    headings=["What was tested","Evidence","Why killed","What survives","Next step","Fallback"]
    results={}
    parent=check_done.RUNS/"analysis/bootstrap"
    with TemporaryDirectory(dir=parent) as base:
        tmp=Path(base)
        (tmp/"KILL_REPORT.md").write_text("\n".join(headings))
        def passes(state,agreement=True):
            a=check_done.Audit()
            with patch.object(check_done,"WS",tmp),patch.object(check_done,"load_json",return_value={"agree":agreement}):
                check_done.terminal_kill(a,state)
            return all(ok for ok,_,_ in a.items)
        def fixture(gate=None,verdict=None):
            return dict(gates={g:dict(verdict=verdict if g==gate else None,auditor="review.json") for g in check_done.GATES})
        for gate,verdict in expected.items():
            s=fixture(gate,verdict)
            results[verdict+"_with_null_downstream"]=passes(s)
            results[verdict+"_requires_agreement"]=not passes(s,False)
        results["nulls_alone_rejected"]=not passes(fixture())
        s=fixture("G1","KILL_ATLAS")
        s["gates"]["G1"]["auditor"]=None
        results["missing_auditor_rejected"]=not passes(s)
        (tmp/"KILL_REPORT.md").write_text("Evidence\n")
        results["incomplete_report_rejected"]=not passes(fixture("G1","KILL_ATLAS"))
    assert all(results.values()),results
    return results


if __name__=="__main__":print(json.dumps(controls(),sort_keys=True))
