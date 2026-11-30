"""The completion checker must distinguish a documented amendment from a clean pass."""
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import check_done


def checks(state):
    result={}
    class Record:
        def check(self,name,ok,*detail):
            if name.startswith("G0 "):result[name]=bool(ok)
            return ok
    check_done.gate_checks(Record(),state,check_done.OK_FULL)
    return result


def test_g0_amendment_checks():
    state=json.loads((check_done.WS/"STATE.json").read_text())
    assert state["gates"]["G0"]["verdict"]=="AMENDED-PASS"
    assert all(checks(state).values())
    for change in [dict(verdict="PASS"),dict(verdict="PASS",amendments=[]),dict(verdict="AMENDED-UNREGISTERED"),
                   dict(amendments=["D999999"]),dict(original_sha256="different"),
                   dict(auditor=None)]:
        trial=copy.deepcopy(state)
        trial["gates"]["G0"].update(change)
        assert not all(checks(trial).values()),change


if __name__=="__main__":test_g0_amendment_checks()
