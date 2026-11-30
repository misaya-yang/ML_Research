"""Build the complete model and item cohort using identifiers and item content only."""
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil, isfinite
from pathlib import Path
import re

import pyarrow.parquet as pq

from source import digest, normalized
from study import DESIGN, OLD, REPO, bind, library, protocol, read, relative, sha, stage, write


def old_texts():
    m=read(OLD/"design/manifest.json")["sources"]
    a=m["mmlu_metadata"]
    fp=REPO/a["local_path"]
    if sha(fp)!=a["sha256"]:raise ValueError("Previous official MMLU-Pro source changed")
    rows=pq.read_table(fp,columns=["question"])["question"].to_pylist()
    b=next(q for n,q in m["anchors"]["bbh"].items() if n.startswith("meta-llama"))
    fp=REPO/b["local_path"]
    if sha(fp)!=b["sha256"]:raise ValueError("Previous original BBH source changed")
    spec=library("ingest")
    raw=spec.read_member(fp,fp.with_suffix(".pkl").name,spec.DetailReader)
    bbh=[doc["input"] for task in raw.values() for doc in task["doc"]]
    return {normalized(x) for x in rows+bbh if isinstance(x,str) and x},dict(mmlu_pro=len(rows),bbh=len(bbh),sources=[a,b])


def long_matches(needles,haystacks):
    # Look up exact string prefixes before testing full containment.
    index=defaultdict(list)
    for key,text in needles.items():
        if len(text)>=64:index[text[:40]].append((key,text))
    hits=set()
    for h,txt in haystacks.items():
        for pos in range(max(0,len(txt)-63)):
            for q,full in index.get(txt[pos:pos+40],()):
                if txt.startswith(full,pos):hits.add((q,h))
    return hits


def near_duplicates(texts):
    grams={};sources=defaultdict(list)
    for i,txt in texts.items():
        tokens=txt.split()
        if len(tokens)<20:continue
        sets={tuple(tokens[j:j+8]) for j in range(len(tokens)-7)}
        grams[i]=sets
        for g in sets:sources[g].append(i)
    ceiling=max(5,ceil(.01*len(texts)));sizes=Counter();intersections=Counter()
    for ids in sources.values():
        if len(ids)>ceiling:continue
        sizes.update(ids)
        if len(ids)>1:intersections.update(combinations(sorted(ids),2))
    return [(i,j) for (i,j),common in intersections.items() if common>=10 and 5*common>=4*min(sizes[i],sizes[j])]


def source_keys(q):
    fields=q.get("source_identity") or {}
    def flatten(obj):
        if isinstance(obj,dict):
            for key,value in obj.items():
                if isinstance(value,dict):
                    yield from flatten(value)
                elif isinstance(value,(str,int)) and str(value):
                    yield str(key).split(".")[-1].casefold(),str(value).strip().casefold()
    meta=dict(flatten(fields))
    platform=meta.get("platform") or meta.get("problem_platform")
    native=meta.get("original_question_id") or meta.get("problem_id") or meta.get("question_id")
    if platform and native:
        # The publisher's original platform/problem locator crosses tasks.
        return [("problem",platform,meta.get("contest_id",""),native)]
    url=meta.get("problem_url") or meta.get("question_url")
    return [("url",url.rstrip("/"))] if url and len(url.rsplit("/",1)[-1])>2 else []


def source_axes(fp):
    cols=["category","task","question_id","model","turn","tstamp"]
    data=pq.read_table(fp,columns=cols).to_pylist()
    index={};collisions=set();counts=Counter();inventory=set()
    for row_index,row in enumerate(data):
        if row["turn"]!=1 or not isinstance(row["tstamp"],(int,float)) or not isfinite(row["tstamp"]):continue
        key=(str(row["category"]),str(row["task"]),str(row["question_id"]),str(row["model"]))
        inventory.add(key[3]);counts[key]+=1
        ts=row["tstamp"]
        if key not in index or ts>index[key][0]:
            index[key]=(ts,row_index);collisions.discard(key)
        elif ts==index[key][0]:
            collisions.add(key)
    for key in collisions:index.pop(key)
    return index,dict(original_rows=len(data),source_models=len(inventory),original_keys=len(counts),
                      repeated_keys=sum(v>1 for v in counts.values()),tied_latest=len(collisions))


def main():
    stage("cohort");p=protocol();cfg=p["design"]
    lock=bind(DESIGN/"archive_lock.json");src=read(DESIGN/"external_sources.json")
    for f,h in lock["files"].items():
        if sha(REPO/f)!=h:raise ValueError("Source receipt changed")
    fp=REPO/src["judgment_parquet"]["file"]
    if sha(fp)!=p["source"]["judgment_sha256"]:raise ValueError("Judge file hash")
    axes,meta=source_axes(fp)
    bank=read(DESIGN/"questions.json")
    origins=defaultdict(set);availability=defaultdict(dict)
    for (cat,task,qid,model),hit in axes.items():
        origins[qid].add((cat,task));availability[qid][model]=hit
    reasons=defaultdict(set);texts={};metadata={};keys=defaultdict(list)
    for i,loc in sorted(origins.items()):
        q=bank.get(i)
        if not q or q.get("ambiguous") or loc!={(q["category"],q["task"])} or not q.get("turns"):
            reasons[i].add("missing_or_ambiguous_identity");continue
        if q["task"] in p["source"]["excluded_task_names"]:
            reasons[i].add("direct_BBH_task_derivative");continue
        raw=[normalized(t) for t in q["turns"]]
        if not all(raw):
            reasons[i].add("empty_prompt");continue
        text=" ".join(raw)
        texts[i]=text
        metadata[i]=dict(category=q["category"],task=q["task"],sha256=digest(text),release=q.get("release"))
        for key in source_keys(q):keys[key].append(i)
    for ids in keys.values():
        if len(set(ids))>1:
            for i in ids:reasons[i].add("shared_upstream_problem")
    by_text=defaultdict(list)
    for i,txt in texts.items():by_text[txt].append(i)
    for ids in by_text.values():
        if len(ids)>1:
            for i in ids:reasons[i].add("identical_new_prompt")
    for i,j in near_duplicates(texts):
        reasons[i].add("near_duplicate_new_prompt");reasons[j].add("near_duplicate_new_prompt")
    old,prior=old_texts()
    for i,txt in texts.items():
        variants=[normalized(t) for t in bank[i]["turns"]]
        if txt in old or any(t in old for t in variants):reasons[i].add("old_exact_stimulus")
    original={str(k):txt for k,txt in enumerate(sorted(old))}
    for _,i in long_matches(original,texts):reasons[i].add("embedded_old_stimulus")
    for i,_ in long_matches(texts,original):reasons[i].add("new_stimulus_in_old_text")
    by_task=defaultdict(list)
    for i,meta_q in metadata.items():
        if not reasons[i]:by_task[meta_q["category"]+"/"+meta_q["task"]].append(i)
    tasks=sorted(t for t,ids in by_task.items() if len(ids)>=cfg["minimum_task_questions"])
    for t,ids in by_task.items():
        if t not in tasks:
            for i in ids:reasons[i].add("task_below_minimum")
    eligible={i for t in tasks for i in by_task[t]}
    models=sorted(set.intersection(*(set(availability[i]) for i in eligible))) if eligible else []
    roles={r:{} for r in ("A","B","H")};cells={}
    for name in tasks:
        cat,t=name.split("/",1)
        def rank(i):
            return digest("|".join((cfg["salt"],cat,t,i,metadata[i]["sha256"]))),i
        ordered=sorted(by_task[name],key=rank)
        n=len(ordered)//4
        for role,group in zip(("A","B","H"),(ordered[:n],ordered[n:2*n],ordered[2*n:]),strict=True):
            roles[role][name]=group
        for i in ordered:
            hits=[availability[i][model] for model in models]
            cells[i]=dict(rows=[v[1] for v in hits],ticks=[v[0] for v in hits])
    ids={r:{i for group in roles[r].values() for i in group} for r in roles}
    n_categories=len({t.split("/",1)[0] for t in tasks})
    checks=dict(task_minimum=len(tasks)>=cfg["minimum_tasks"],category_minimum=n_categories>=cfg["minimum_categories"],
                model_minimum=len(models)>=cfg["minimum_models"],holdout_minimum=len(ids["H"])>=cfg["minimum_holdout_questions"],
                disjoint=all(not(ids[a]&ids[b]) for a,b in combinations(ids,2)),coverage=len(set.union(*ids.values()))==len(eligible))
    details=dict(source_axes=meta,previous_question_sources=prior,eligible_questions=len(eligible),total_source_questions=len(origins),
                categories=n_categories,models=len(models),unordered_pairs=len(models)*(len(models)-1)//2,task_count=len(tasks),
                roles={k:len(v) for k,v in ids.items()},exclusion_counts=dict(Counter(reason for items in reasons.values() for reason in items)),
                questions_excluded=len(origins)-len(eligible),task_sizes={t:len(by_task[t]) for t in tasks})
    write(DESIGN/"cohort.json",dict(tasks=tasks,models=models,roles=roles,cells=cells,
            identities={i:metadata[i] for i in sorted(eligible)},excluded={i:sorted(v) for i,v in reasons.items() if v},
            structure=details,checks=checks,source_sha256=sha(fp),protocol_sha256=sha(REPO/"experiments/prospective_rank_reversal/PREREG_GATES.json")),immutable=True)
    print(dict(metadata_only=True,eligible=len(eligible),models=len(models),tasks=len(tasks),checks=checks),flush=True)


if __name__=="__main__":main()
