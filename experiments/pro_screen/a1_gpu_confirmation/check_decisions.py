"""Check four-event accounting and deadline exactness with rational finite oracles."""

from fractions import Fraction as F
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments/pro_screen/product_batch"))
from asymmetric import three_by_two_costs
from check_exact import enumerate_block
from deadlines import ROUTED, chance
from pilot_table import EVENTS, SHAPES, event_masses, table_costs

OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"


def check(p, q, learned):
    n = len(p)
    def moment(a, b):
        return sum(x**a * y**b for x,y in zip(p,q))
    z = moment(1,1)
    target = [x*y/z for x,y in zip(p,q)]
    vals = [moment(a,b) for a,b in ((1,1),(2,0),(0,2),(2,1),(1,2),(2,2))]
    row = dict(three_by_two_costs(*vals), Z=z, p2=vals[1], q2=vals[2])
    row["mass"] = event_masses(row)
    assert row["mass"] == event_masses(row, both=vals[1]*vals[2] - vals[5])
    trials = {"pair": (z, target)}
    for name in ("3p2q", "2p3q"):
        enum = enumerate_block(p,q,*SHAPES[name])["methods"]["joint"]
        trials[name] = F(enum["one_block_success"]), list(map(F,enum["conditional_law"]))
    for method, table in (("routed", ROUTED), ("calibrated", learned)):
        branch_mass = {key: F(0) for key in EVENTS}
        first = [F(0)] * n
        second = [F(0)] * n
        charges = [F(0), F(0)]
        for x,y,v,w in itertools.product(range(n), repeat=4):
            mass = p[x]*q[y]*p[v]*q[w]
            if not mass:
                continue
            pilot = 1 if x == y else 2
            for j in range(2):
                charges[j] += mass * pilot
            if x == y or v == w:
                (first if x == y else second)[x if x == y else v] += mass
                continue
            event = EVENTS[2*int(x == v)+int(y == w)]
            branch_mass[event] += mass
            action = table[event]
            for j in range(2):
                charges[j] += mass * SHAPES[action][j] / trials[action][0]
        assert branch_mass == row["mass"] and tuple(charges) == table_costs(row, row["mass"], table)
        for budget in range(32):
            law = [(a if budget >= 2 else 0)+(b if budget >= 4 else 0) for a,b in zip(first,second)]
            if budget >= 4:
                for event, mass in branch_mass.items():
                    action = table[event]
                    success, conditional = trials[action]
                    attempts = (budget-4) // sum(SHAPES[action])
                    for i, pi in enumerate(conditional):
                        law[i] += mass * (1-(1-success)**attempts) * pi
            probability = sum(law)
            assert law == [probability * pi for pi in target]
            assert abs(float(probability)-chance(row,method,budget,learned)) < 1e-12


if __name__=="__main__":
    policy = json.loads((OUT/"dev_policy_lock.json").read_text())["policy"]
    cases = [([F(1)], [F(1)]), ([F(1,2),F(1,2),F(0)], [F(0),F(1,2),F(1,2)]),
             ([F(1,4),F(1,2),F(1,4)], [F(1,5),F(1,5),F(3,5)]),
             ([F(1,3)]*3, [F(1,3)]*3)]
    for a,b in cases:
        check(a,b,policy)
    result = {"finite_input_pairs":len(cases),"policies":["routed","calibrated"],"integer_budgets_checked":[0,31],
              "verified":"Exact per-side expected queries and the joint law P(T<=B,label=i)=P(T<=B)*target_i; floating deadline formula matched within 1e-12."}
    (OUT/"finite_checks.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
