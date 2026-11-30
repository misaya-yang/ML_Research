"""Update the schedule's measured rates using only completed and verified dev jobs."""
from run_state import guard,refresh,save


def main():
    state=refresh();summary={}
    for key,ids,unit,clock in [
        ("qmath_tok_per_s",["G0_L1_dev_v1","G0_L3_dev_v1"],"gen_len","decode_only_s_share"),
        ("qwen3_think_tok_per_s",["B_cal_L2_Q3_dev_v1"],"gen_len","decode_only_s_share"),
        ("cifar_nfe_per_s",["G0_D1_dev_v1"],"nfe_spent","wall_s_share"),
        ("bfly_nfe_per_s",["B_cal_D2_events_dev_v1"],"nfe_spent","wall_s_share"),
    ]:
        if not all((guard.run_dir(r)/"SEALED").exists() for r in ids):continue
        amount=0;seconds=0.;sources=[]
        for run in ids:
            rows=guard.load_sealed_rows(run);guard.assert_split(rows,"dev")
            amount+=sum(r[unit] for r in rows);seconds+=sum(r[clock] for r in rows)
            sources.append(dict(run_id=run,rows_sha256=guard.require_sealed(run)[0]["rows_sha256"]))
        summary[key]=dict(rate=amount/seconds,work=amount,seconds=seconds,unit=unit,clock=clock,inputs=sources)
        state["measured"][key]=summary[key]["rate"]
    save(guard.RUNS/"analysis/bootstrap/throughput.json",summary)
    save(guard.WS/"STATE.json",state)


if __name__=="__main__":main()
