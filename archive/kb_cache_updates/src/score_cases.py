"""Grade sealed responses on approved development dates; never return labels to live routing."""
import argparse
from collections import Counter,defaultdict
import json
import os
import re
import unicodedata
from pathlib import Path
from study import DESIGN,DEV,finished,protocol,read,relative,sha,write

def jl(p):
    with p.open() as f:return [json.loads(l) for l in f if l.strip()]


def norm(s):
    s=unicodedata.normalize("NFKC",s).casefold().replace("’","'")
    s=re.sub(r"^\s*(?:the answer is|answer\s*:)\s*","",s)
    return " ".join(w for w in re.findall(r"[^\W_]+",s) if w not in {"the","a","an"})


def correct(answer,reference):
    if reference["status"]!="unique":return None
    pred=norm(answer)
    aliases={norm(str(x)) for x in reference["accepted_answers"]}
    if not pred or pred in {"unknown","no answer","cannot determine"}:return False
    if aliases<={"yes","no"}:
        return pred.split()[0] in aliases
    return pred in aliases


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--panel",choices=("pilot","all"),required=True);ap.add_argument("--reader",choices=("small","large"),required=True);a=ap.parse_args()
    name="score_"+a.panel+"_"+a.reader
    if os.environ.get("WITNESS_STAGE")!=name:raise PermissionError("Development scoring stage only")
    protocol();finished("clark_dev_gold")
    root=DEV/a.panel;run=root/("reader_"+a.reader)
    receipt=read(run/"SEALED.json")
    if sha(run/"rows.jsonl")!=receipt["rows_sha256"]:raise ValueError("Unsealed reader rows")
    prompts=read(root/"inputs.json")
    if sha(root/"cases.json")!=prompts["cases_sha256"]:raise ValueError("Case index changed")
    truth={r["item_id"]:r for r in jl(DESIGN/"clark/dev_gold.jsonl")}
    manifest=read(DESIGN/"clark/dev.manifest.json");lineage={v["item_id"]:v["component_id"] for v in manifest["episodes"]}
    gen={r["id"]:r for r in jl(run/"rows.jsonl")};out=[];policies=defaultdict(list);classes=Counter();excluded=Counter()
    for case in read(root/"cases.json"):
        gt=truth[case["item_id"]]
        if gt["old"]["status"]!="unique" or gt["new"]["status"]!="unique":
            excluded[gt["old"]["status"]+"/"+gt["new"]["status"]]+=1
            continue
        old=gen[case["old_call"]];fresh=gen[case["fresh_call"]];new=gen[case["delta_call"]]
        before=correct(old["answer"],gt["old"]);keep=correct(old["answer"],gt["new"])
        f=correct(fresh["answer"],gt["new"]);v=correct(new["answer"],gt["new"])
        stale=before and not keep
        actions={"keep":old,"fresh":fresh,"event_evidence":new}
        good=dict(keep=keep,fresh=f,event_evidence=v)
        choices=dict(retain="keep",always_fresh="fresh",always_event_evidence="event_evidence",
                     cited_source_version="keep" if case["old_source_versions_still_current"] else "fresh",
                     ordered_topk_fingerprint="keep" if case["index_fingerprint_identical"] else "fresh")
        for t in (.25,.5,.75,1):
            risk=case["max_new_bm25"]/max(case["max_fresh_bm25"],1e-9)
            choices["lexical_event_"+str(t)]="fresh" if risk>=t else "keep"
        for policy,choice in choices.items():
            row=actions[choice]
            policies[policy].append(dict(correct=good[choice],generation=choice!="keep",stale_from_reuse=stale and choice=="keep",
                avoidable_stale_vs_fresh=stale and choice=="keep" and f,
                repair=not keep and good[choice],regression=keep and not good[choice],
                cited=row["explicit_source_valid"],unknown=norm(row["answer"]) in {"","unknown"},
                batch_allocated_model_s=(row["batch_model_s"]/row["batch_n"]) if choice!="keep" else 0.))
        lines=dict(item_id=case["item_id"],qid=case["qid"],cluster=lineage[case['item_id']],
             question=case["question"],old_at=case["old_at"],new_at=case["new_at"],gold_changed=gt["changed"],
             old_gold=gt["old"]["accepted_answers"],new_gold=gt["new"]["accepted_answers"],
             old_answer=old["answer"],old_citation=old['cited'],fresh_answer=fresh["answer"],event_evidence_answer=new["answer"],
             old_correct=before,retained_correct=keep,fresh_correct=f,event_evidence_correct=v,
             retained_stale=stale,old_source_unchanged=case["old_source_versions_still_current"],
             exact_current_context_same=case["index_fingerprint_identical"])
        out.append(lines)
        for n,k in dict(start_correct=before,gold_changed=gt["changed"],previously_correct_now_wrong=stale,
             unchanged_old_sources_stale=stale and case["old_source_versions_still_current"],
             stale_fixed_by_fresh=stale and f,stale_fixed_by_event=stale and v,
             fresh_fails_but_event_rescues=stale and not f and v,all_proposed_answers_wrong=not(keep or f or v),
             any_existing_action_correct=keep or f or v,old_correct_new_ordinary_regressed=keep and not f).items():
            classes[n]+=int(k)
    summary={}
    for p,rows in policies.items():
        summary[p]={k:sum(r[k] for r in rows) for k in rows[0]}
        summary[p]["accuracy"]=summary[p]["correct"]/len(rows)
    dst=root/("score_"+a.reader);dst.mkdir(exist_ok=True)
    write(dst/"paired_rows.json",out,immutable=True)
    write(dst/"metrics.json",dict(stage="development",reader=a.reader,sampled_cases=prompts["cases"],graded=len(out),excluded=dict(excluded),
          distinct_components=len({x['cluster'] for x in out}),classes=dict(classes),policies=summary,
          sources={relative(p):sha(p) for p in (run/"SEALED.json",root/"cases.json",DESIGN/"clark/dev_gold.jsonl",dst/"paired_rows.json")},
          scope="Case-enriched developer transitions. Token-normalized exact answer comparison; generated factual paraphrases can be marked incorrect. Batch-allocated model time excludes retrieval, admission and event processing and is not deployment total."),immutable=True)
    print(json.dumps(dict(graded=len(out),classes=classes,accuracy={k:round(v["accuracy"],4) for k,v in summary.items()})))


if __name__=="__main__":main()
