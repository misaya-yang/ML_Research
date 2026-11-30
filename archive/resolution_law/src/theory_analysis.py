"""Collect guarded exact checks and construct the finite counterexamples from their laws."""
from fractions import Fraction as F
import json
from math import sqrt
from bank_common import guard
from run_state import save


def witness_values():
    p=F(1,2);c=F(1,2);g=F(1,2)
    pair=(1-p)*(1-p*(1-g))
    p4=F(1,10);g4=F(2,5);a=p4*(1-g4);b=p4+g4*(1-p4)
    def phi(law,m):
        return sum(w*(1-v)**m for w,v in law)
    left=[((1-p4)/(1-a),a),((p4-a)/(1-a),F(1))]
    right=[(1-p4/b,F(0)),(p4/b,b)]
    p5=F(1,4)
    ps=[F(1,4),F(3,4)]
    iid=sum(1-(1-v)**4 for v in ps)/len(ps)
    def gamma(gs):
        return sum(1-((1-v)*(1-v*(1-u)))**3 for v,u in zip(ps,gs))/(len(ps)*iid)
    return dict(pair_diagonal=dict(p=str(p),c=str(c),g=str(g),branch_failure=str(pair),
                                    square_branch=str(pair**2),square_iid=str((1-p)**3)),
        triple_same_moments=dict(p=str(p4),g=str(g4),c="1/2",iid_failure=str((1-p4)**2),
                                 failure_A=str(phi(left,3)),failure_B=str(phi(right,3))),
        countermonotone=dict(marginal_p=str(p5),best_gain=str(p5**2),variance=str(p5*(1-p5))),
        pooled_profile=dict(p=list(map(str,ps)),same_G="1/2",iid_success=str(iid),
                            gamma_A=str(gamma([1,0])),gamma_B=str(gamma([0,1]))))


def main():
    base_id,extra_id="CPU_exact_trees_v1","CPU_extended_theory_v1"
    raw=guard.load_sealed_rows(base_id)
    core={k:max(float(F(r["errors"][k])) for r in raw) for k in raw[0]["errors"]}
    base=dict(run_id=base_id,rows_sha256=guard.require_sealed(base_id)[0]["rows_sha256"],instances=len(raw),
              max_abs_error=max(core.values()),by_target_max_abs_error=core,
              coupling_violations=sum(r["bound_violation"] for r in raw),
              estimator_z=sum(r["u_error"] for r in raw)/sqrt(sum(r["u_variance"] for r in raw)))
    extra=guard.load_sealed_rows(extra_id)
    maxima={k:max(float(F(r["errors"][k])) for r in extra) for k in extra[0]["errors"]}
    coverage_failures=sum(not r["simultaneous_covered"] for r in extra)
    assert not any(r["charge_shortfall"] and r["simultaneous_covered"] for r in extra)
    x=dict(run_id=extra_id,rows_sha256=guard.require_sealed(extra_id)[0]["rows_sha256"],instances=len(extra),
           by_target_max_abs_error=maxima,max_abs_error=max(maxima.values()),
           pilot_simulations=dict(selected=sum(r["pilot_selected"] for r in extra),
                                  coverage_failures=coverage_failures,unsafe_rank=sum(r["unsafe_choice"] for r in extra),
                                  charged_below_bound=sum(r["charge_shortfall"] for r in extra)))
    out=dict(core=base,extended=x,witnesses=witness_values())
    save(guard.RUNS/"analysis/theory/exact.json",out)
    print(json.dumps(dict(core=base["max_abs_error"],extended=x["max_abs_error"],instances=[len(raw),len(extra)])))


if __name__=="__main__":
    main()
