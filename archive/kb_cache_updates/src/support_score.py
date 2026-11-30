"""Developer comparison of cheap evidence checks against full generation and typed controls."""
import argparse
from collections import Counter,defaultdict
import os
from build_cases import jl
from score_cases import correct,norm
from study import DESIGN,DEV,finished,protocol,read,sha,write


def run(panel,size):
    if os.environ.get("WITNESS_STAGE")!=f"support_score_{panel}_{size}":
        raise PermissionError("Use the scoring stage")
    protocol();finished(f"support_actions_{panel}_{size}");finished("clark_dev_gold")
    base=DEV/panel
    src=base/f"support_{size}"
    raw=read(src/"actions.json")["rows"]
    truth={x['item_id']:x for x in jl(DESIGN/'clark/dev_gold.jsonl')}
    reader=base/("reader_"+size)
    if read(reader/"SEALED.json")['rows_sha256']!=sha(reader/"rows.jsonl"):raise ValueError("Reader seal")
    fresh={x["id"]:x for x in jl(reader/"rows.jsonl")}
    qa={x['item_id']:x['branches']['schema'] for x in jl(base/'extractive/rows.jsonl')}
    pairs={x['pair_id']:x for x in jl(base/'extractive/candidates.jsonl')}
    def cost(branch):
        return sum(pairs[x['pair_id']]['batch_forward_share_s']+pairs[x['pair_id']]['batch_tokenization_share_s']
                   for x in branch['evidence_pairs'])
    counts=defaultdict(Counter)
    outcomes=[]
    for r in raw:
        ref=truth[r['item_id']]
        can_score=all(ref[t]['status']=='unique' for t in ('old','new'))
        ft=fresh[r["fresh_call"]]
        baseline=correct(ft["answer"],ref["new"]) if can_score else None
        qa_current=qa[r['item_id']]['current']
        cand_cost=0. if r["binary"] else cost(qa_current)
        arms={name:(v['answer'],v['metered_cpu_s']+cand_cost) for name,v in r["actions"].items()}
        for branch in ('after','current'):
            item=qa[r['item_id']][branch]
            for mode in ('conservative','naive_always_project'):
                ans=item[mode]['answer']
                arms['extractive_'+branch+'_'+mode]=(ans if norm(ans) not in ('','unknown') else None,cost(item))
        arms["no_evidence_invert_binary"]=(("No" if norm(r["cached"])=="yes" else "Yes") if r["binary"] and norm(r["cached"]) in ('yes','no') else None,0.)
        arms["direct_baseline"]=(None,0.)
        saved={}
        for k,(proposed,seconds) in arms.items():
            for fallback in ('keep','fresh'):
                n=k+'_'+fallback;c=counts[n]
                usefresh=proposed is None and fallback=='fresh'
                answer=proposed if proposed is not None else ft['answer'] if usefresh else r['cached']
                ok=correct(answer,ref["new"]) if can_score else None
                c['requests']+=1;c['compute_cpu_s']+=seconds;c['fresh_calls']+=usefresh
                if usefresh:c['metered_generation_s']+=(ft['batch_model_s']+ft['batch_encode_s'])/ft['batch_n']
                c['definite_proposed']+=proposed is not None
                if can_score:
                    c['graded']+=1;c['correct']+=ok;c['fresh_correct']+=baseline
                    c['rescued']+=ok and not baseline;c['broke']+=baseline and not ok
                    c['generated_cache_regression']+=bool(correct(r['cached'],ref['new']) and not ok)
                    saved[n]=dict(correct=bool(ok),answer=answer)
        if can_score:outcomes.append(dict(item_id=r['item_id'],outcomes=saved))
    write(src/'scored.json',outcomes,immutable=True)
    write(src/'metrics.json',dict(arms=counts,scored_sha256=sha(src/'scored.json'),requests_sha256=sha(src/'actions.json'),
        size=size,panel=panel,scope="Developer case-enriched. CPU and model seconds are measured components; neither is a complete cost or service clock."),immutable=True)
    print({k:(v['correct'],v['rescued'],v['broke']) for k,v in counts.items() if k in [
      "direct_baseline_fresh","no_evidence_invert_binary_fresh","extractive_current_conservative_fresh","extractive_current_naive_always_project_fresh",
      "current_max_0.8_fresh","obligation_cross_time_0.8_fresh","inserted_latest_0.8_fresh"]})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--panel',choices=('pilot','all'),default='pilot');ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();run(a.panel,a.size)
