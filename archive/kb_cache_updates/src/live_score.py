"""Join actual serial serving traces to the separate, same-date references."""
import argparse
from collections import Counter
import os
from build_cases import jl
from score_cases import correct
from study import DEV,finished,protocol,read,relative,sha,write


def main(tag):
    if os.environ.get('WITNESS_STAGE')!='live_score_'+tag:raise PermissionError('Isolated CPU scoring stage')
    protocol();finished('calendar_gold')
    gold={v['item_id']:v for v in jl(DEV/'calendar/calendar_gold.jsonl')}
    root=DEV/'live_signed';metrics={};rows={};traces={};schedule=None
    for arm in ('always_fresh','fingerprint','direct','signed'):
        stage='live_signed_'+tag+'_'+arm;job=read(finished(stage))
        folder=root/(stage+'.a'+str(job['attempt']));result=read(folder/'SEALED.json')
        if not result['no_outcomes_or_gold_input']:raise ValueError('Unclean runtime inputs')
        if schedule is None:schedule=result['schedule_sha256']
        if schedule!=result['schedule_sha256']:raise ValueError('Serving schedule differs')
        records=read(folder/'arm.json');counts=Counter();out=[];trace=sha(folder/'arm.json')
        if trace not in result['artifacts_sha256'].values():raise ValueError('No matching runtime trace digest')
        for r in records['rows']:
            ref=gold[r['item_id']]['new'];servable=r.get('served') or {};answer=servable.get('answer','UNKNOWN')
            ok=correct(answer,ref) if ref['status']=='unique' else None
            counts['requests']+=1
            if ok is not None:counts['graded']+=1;counts['correct']+=ok
            else:counts['unknown_reference']+=1
            out.append(dict(item_id=r['item_id'],qid=r['qid'],date=r['asof'],correct=ok,answer=answer,action=r['action'],
                        source=servable.get('citation'),admitted=r['admitted'],wall_ns=r['wall_ns']))
        wall=result['process_wall_before_final_seal_ns']/1e9
        metrics[arm]=dict(**counts,service_process_s=wall,supervised_job_s=job['wall_seconds'],
            workload_wall_s=records['measured']['wall_ns']/1e9,hot_p50_s=records['latency']['request']['p50_ns']/1e9,
            hot_p95_s=records['latency']['request']['p95_ns']/1e9,request_with_update_p95_s=records['latency']['request_with_update']['p95_ns']/1e9,
            operations=records['counts'],cost_and_clocks=records['measured'],peak_supervised_rss_bytes=job['peak_rss_bytes'])
        rows[arm]=out;traces[arm]=dict(seal=relative(folder/'SEALED.json'),sha256=sha(folder/'SEALED.json'),rows_sha256=trace)
    for arm,v in metrics.items():
        for comp in ('always_fresh','fingerprint','direct'):
            v['service_time_saved_vs_'+comp]=1.-v['service_process_s']/metrics[comp]['service_process_s']
    path=root/('scored_'+tag)
    write(path/'paired_rows.json',rows,immutable=True)
    write(path/'metrics.json',dict(arms=metrics,source_receipts=traces,scope="One controlled serial warm/cold campaign, no claim to a production SLA or test gate. Common schedule and identical strict admission rules; extra NLI, indexing, model initialization, failure paths and applicant wall time are measured.",
          schedule_sha256=schedule,rows_sha256=sha(path/'paired_rows.json')),immutable=True)
    print({k:[v['correct'],v['graded'],round(v['service_process_s'],3),round(v['hot_p95_s'],3)] for k,v in metrics.items()})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--tag',default='pilot_v1')
    main(ap.parse_args().tag)
