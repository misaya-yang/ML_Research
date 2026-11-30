"""Evaluate source-only RAG answers using the precommitted typed, executed references."""
import argparse
from collections import Counter,defaultdict
import hashlib
import os
from build_cases import jl
from software_grade import grade
from study import DESIGN, DEV, RUN, WS, finished, protocol, read, sha, write


def run(size,variant):
    if os.environ.get("WITNESS_STAGE")!=f"pandas_score_{variant}_{size}":
        raise PermissionError("Use the separate development scorer")
    protocol();finished("pandas_dev_oracle");finished("pandas_docs_build")
    main=DEV/"pandas_docs"
    source=main/("reader_"+size)
    if read(DESIGN/"software_grade.frozen.json")["sha256"]!=sha(WS/"src/software_grade.py"):
        raise ValueError("Typed grader hash changed after freeze")
    def load_reader(folder):
        sign=read(folder/"SEALED.json")
        if sign["rows_sha256"]!=sha(folder/"rows.jsonl"):raise ValueError("Reader outcomes changed")
        return {v['id']:v for v in jl(folder/"rows.jsonl")}
    samples=load_reader(source)
    extra={}
    if variant=="repair":
        patch_dir=main/("repair_"+size)
        extra={x['qid']:x['controls'] for x in read(patch_dir/"cases.json")}
        samples.update(load_reader(patch_dir/"answers"))
    manifest=read(RUN/"reviews/code/software_probe_manifest.json")
    oracle={x["item_id"]:x for x in jl(DEV/"software_pandas_oracle/gold.jsonl")}
    linked={hashlib.sha256(("pandas-input-v1|"+r["question"]).encode()).hexdigest():oracle[r["id"]] for r in manifest["cases"]}
    original=read(main/"cases.json");totals=defaultdict(Counter);details=[]
    for c in original:
        i=c['qid'];gt=linked[i]
        ids={k:v['call'] for k,v in c['controls'].items()};ids.update(extra.get(i,{}))
        old=samples[ids["old_version_aware"]]
        initial=grade(old,gt["old"]["value"])
        keep=grade(old,gt["new"]["value"])
        ids['retain_old_version_aware']=ids["old_version_aware"]
        unaltered=not gt['changed']
        checks={}
        for name,call in ids.items():
            if name.startswith("old_"):continue
            rec=samples[call]
            ev=grade(rec,gt["new"]["value"])
            totals[name]["correct"]+=ev['correct'];totals[name]["rows"]+=1
            totals[name]["changed" if gt["changed"] else "stable"]+=1
            totals[name]["changed_correct" if gt["changed"] else "stable_correct"]+=ev['correct']
            totals[name]["old_correct_then_stale"]+=initial['correct'] and not keep['correct']
            totals[name]["repaired_previously_correct_stale"]+=initial['correct'] and not keep['correct'] and ev['correct']
            totals[name]["introduced_error"]+=keep['correct'] and not ev['correct']
            totals[name]["fixed_already_wrong"]+=not initial['correct'] and not keep['correct'] and ev['correct']
            totals[name]["typed_parse_failure"]+=not ev['parsed']
            totals[name]["source_id_valid"]+=rec.get('explicit_source_valid',False)
            checks[name]=dict(**ev,citation=rec.get('cited'),generation_id=call)
        details.append(dict(qid=i,item_id=gt['item_id'],subject=gt["mechanism"],classification=gt['kind'],
                            old=initial,retained_current=keep,old_answer=old['answer'],outcomes=checks))
    target=main/f"score_{variant}_{size}"
    write(target/"rows.json",details,immutable=True)
    write(target/"metrics.json",dict(policies=totals,contrast="Single actual pandas release-family. Author-written questions grounded in public support issues, not a measured production demand distribution.",
            reader_sha256=sha(source/"SEALED.json"),oracle_sha256=sha(DEV/'software_pandas_oracle/SEALED.json'),
            grader_sha256=sha(DESIGN/'software_grade.frozen.json'),rows_sha256=sha(target/"rows.json")),immutable=True)
    print({p:(v["correct"],v["rows"],v["repaired_previously_correct_stale"],v["introduced_error"]) for p,v in totals.items()})


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--size",choices=("small","large"),default="large")
    ap.add_argument("--variant",choices=("baseline","repair"),default="baseline")
    x=ap.parse_args();run(x.size,x.variant)
