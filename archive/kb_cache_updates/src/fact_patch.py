"""Read a published change once and keep its evidence, direction and scope.

All three controls use the same local generator, dates, sources and output format.
The query-conditioned arm can spend a full check on each individual question.
Only the neutral arms may coalesce distinct questions with identical evidence checks.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
import re
import time

from build_cases import jl
from reader import model_dir
from retrieval import SnapshotIndex, add_first
from slot_probe import grammar
from study import DESIGN, DEV, WS, finished, protocol, read, relative, sha, write


SYSTEM = (
    "Maintain a factual answer cache from a dated source. Extract the supported change or current fact for the requested lookup. "
    "Return one JSON object with op, old, new, source, quote. op is replace, add, end, state, or unknown. "
    "Use replace only when the source establishes that the old value ended in the SAME role or scope. "
    "Joining one group need not end another membership. An announced event in the future is not a current change. "
    "A state lists a positive fact. News reports need not list all possible values. "
    "Use short names for old and new, and an empty string for an unestablished value. "
    "source must be one listed ID, quote must be an exact short contiguous quotation from that source supporting your conclusion. "
    "Use unknown if the evidence is unrelated, historical or inconclusive."
)
EXAMPLES = [
    ("As of 2022-08-13. Lookup: Which day is the public appointment?\n[S1 2022-08-01] Effective today the appointment moves from Thursday to Friday.",
     {"op":"replace","old":"Thursday","new":"Friday","source":"S1","quote":"the appointment moves from Thursday to Friday"}),
    ("As of 2022-07-05. Lookup: Which committees does Avery serve on?\n[S2 2022-07-04] Avery also joined the grants committee. Their teaching duties continue.",
     {"op":"add","old":"","new":"grants committee","source":"S2","quote":"Avery also joined the grants committee"}),
]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def lookup(question, qid, mode, plans):
    if mode == "schema":
        plan = grammar(question)
    else:
        plan = plans.get(qid,{}).get("plan", {})
        if not plan:
            return dict(mode="fallback", lookup=question, tested="", subject="")
    return plan


def source(lane, grade):
    if lane == "events":
        root = DEV / grade
        docs = jl(DESIGN / "clark/dev_documents.jsonl")
    else:
        root = DEV / ("calendar_"+grade)
        finished("dense_index_calendar")
        permitted = set(read(DEV / "dense_calendar/index.json")["document_ids"])
        docs = [d for d in jl(DEV / "calendar/calendar_documents.jsonl") if d["event_id"] in permitted]
    return root, docs


def prepare(lane, grade, mode):
    root, docs = source(lane, grade)
    cases = read(root / "cases.json")
    plans = {}
    if mode != "schema":
        finished("queryplan_all_"+mode)
        plans = read(DEV / "all" / ("plans_"+mode+".json"))["plans"]
    start = time.perf_counter()
    index = SnapshotIndex(docs)
    construction = time.perf_counter() - start
    req = {}
    rows = []
    searches = {}

    def search(q, t, after=None):
        key = (q,t,after)
        if key not in searches:
            tic = time.perf_counter()
            matches = index.rank(q,t,after=after)
            searches[key] = (matches,time.perf_counter()-tic)
        return searches[key][0]

    def make(q, t, hits):
        passages = index.passages(hits)
        body = dict(question=q,asof=t[:10],passages=passages)
        key = digest(body)
        req[key] = dict(id=key,**body)
        return key

    for c in cases:
        q = c["question"]
        plan = lookup(q, c["qid"], mode, plans)
        neutral = plan.get("lookup") or q
        t = c.get("new_at",c.get("t1"))
        old_t = c.get("old_at",c.get("t0"))
        current = search(neutral,t)
        interim = search(neutral,t,old_t) if old_t else current
        personal = search(q,t)
        pinterim = search(q,t,old_t) if old_t else personal
        # Each comparison has at most four same-width chunks. The source order is
        # explicit. Full published dates are available and relevance comes only from text.
        menus = {"current":make(neutral,t,current), "update":make(neutral,t,add_first(interim,current)),
                 "individual":make(q,t,add_first(pinterim,personal))}
        raw = [dict(event=index.items[i]["event"], date=index.items[i]["date"],
                    score=float(score), id="D"+str(i)) for i,score in interim]
        rows.append(dict(item_id=c["item_id"], qid=c["qid"], question=q, plan=plan, date=t,
            previous_date=old_t, checks=menus, new_articles=raw,
            fresh_call=c["fresh_call"], delta_call=c["delta_call"], old_call=c.get("old_call"),
            cluster=c.get("component")))
    dest = root / ("change_"+mode)
    dest.mkdir(parents=True, exist_ok=True)
    with (dest/"requests.jsonl").open("x") as f:
        for k in sorted(req):
            f.write(json.dumps(req[k], ensure_ascii=False)+"\n")
    write(dest/"cases.json", rows, immutable=True)
    write(dest/"inputs.json", dict(cases=len(rows),unique_checks=len(req),requests_sha256=sha(dest/"requests.jsonl"),
        cases_sha256=sha(dest/"cases.json"),source_cases=sha(root/"cases.json"),planner=mode,
        public_documents=len(docs),index_build_s=construction,distinct_searches=len(searches),
        retrieval_total_s=sum(v[1] for v in searches.values()),script_sha256=sha(WS/"src/fact_patch.py"),
        demand="Observed callbacks are fixed developer episodes or scheduled FAQs depending on lane. Coalescence is exact question/date/passage equality."),
        immutable=True)
    print(len(rows), len(req), flush=True)


def normal(s):
    return " ".join(s.casefold().replace("’","'").split())


def parse(raw, source_row):
    bad = {"op":"unknown","old":"","new":"","source":"","quote":"","grounded":False,"parsed":False}
    for match in re.finditer(r"\{",raw):
        try:
            obj, _ = json.JSONDecoder().raw_decode(raw[match.start():])
        except ValueError:
            continue
        if not isinstance(obj,dict) or not all(isinstance(obj.get(k),str) for k in ("op","old","new","source","quote")):
            continue
        op = obj["op"].strip().lower()
        if op not in {"replace","add","end","state","unknown"}:
            continue
        quote = obj["quote"].strip().strip('"')
        pid = obj["source"].strip().strip("[]")
        passage = next((p for p in source_row["passages"] if p["id"]==pid), None)
        grounded = bool(passage and len(normal(quote).split())>=4 and normal(quote) in normal(passage["text"]))
        return dict(op=op,old=obj["old"].strip(),new=obj["new"].strip(),source=pid,quote=quote,
                    grounded=grounded,parsed=True,source_date=passage["date"] if passage else None)
    return bad


def run(lane, grade, mode, size):
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx

    finished(f"patch_build_{lane}_{grade}_{mode}")
    base = DEV / (grade if lane=="events" else "calendar_"+grade) / ("change_"+mode)
    meta=read(base/"inputs.json")
    if sha(base/"requests.jsonl")!=meta["requests_sha256"]:
        raise ValueError("Patch request manifest changed")
    records = jl(base/"requests.jsonl")
    target = base / ("reader_"+size)
    target.mkdir(exist_ok=True)
    messages = [dict(role="system",content=SYSTEM)]
    for q,a in EXAMPLES:
        messages.extend([dict(role="user",content=q),dict(role="assistant",content=json.dumps(a))])
    location = model_dir(size)
    load_start = time.perf_counter()
    model, tok = load(str(location))
    load_time = time.perf_counter()-load_start
    cap = 120
    batch = 6 if size=="small" else 4
    contract = dict(prompts=meta["requests_sha256"],weights=sha(location/"model.safetensors"),
                    generation=digest([SYSTEM, EXAMPLES, cap, batch]),script_sha256=sha(WS/"src/fact_patch.py"),size=size)
    write(target/"contract.json",contract,immutable=True)
    journal = target/"rows.jsonl"
    done = jl(journal) if journal.exists() else []
    if [x["id"] for x in done] != [v["id"] for v in records[:len(done)]]:
        raise ValueError("Patch generation journal identity mismatch")
    with journal.open("a",buffering=1) as f:
        for start in range(len(done),len(records),batch):
            group = records[start:start+batch]
            tick=time.perf_counter()
            inputs=[]
            for rec in group:
                evidence="\n".join(f"[{p['id']} {p['date']}] {p['text']}" for p in rec["passages"])
                user=f"As of {rec['asof']}. Lookup: {rec['question']}\n{evidence}\nExtract the supported fact or change."
                inputs.append(tok.apply_chat_template([*messages,dict(role="user",content=user)],
                    tokenize=True,add_generation_prompt=True,enable_thinking=False))
            enc_s=time.perf_counter()-tick
            tick=time.perf_counter()
            result=batch_generate(model,tok,inputs,max_tokens=cap,sampler=make_sampler(temp=0),
                     return_token_ids=True,verbose=False,prefill_batch_size=batch,completion_batch_size=batch,prefill_step_size=1024)
            mx.synchronize()
            wall=time.perf_counter()-tick
            for rec, ids, answer, emitted in zip(group,inputs,result.texts,result.token_ids,strict=True):
                row=dict(id=rec["id"],fact=parse(answer,rec),raw=answer,model_s=wall/len(group),batch_s=wall,
                    batch_start=start,batch_n=len(group),encode_s=enc_s/len(group),input_tokens=len(ids),output_tokens=len(emitted))
                f.write(json.dumps(row,ensure_ascii=False)+"\n")
            f.flush()
            os.fsync(f.fileno())
    rows=jl(journal)
    write(target/"SEALED.json",dict(rows=len(rows),rows_sha256=sha(journal),contract_sha256=sha(target/"contract.json"),
        grounded=sum(x["fact"]["grounded"] for x in rows),model_s=sum(x["model_s"] for x in rows),
        load_s=load_time, operations=dict(Counter(x["fact"]["op"] for x in rows))),immutable=True)
    print(len(rows), flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("action",choices=("build","read"))
    ap.add_argument("--lane",choices=("events","calendar"),default="events")
    ap.add_argument("--grade",choices=("pilot","all"),default="pilot")
    ap.add_argument("--mode",choices=("schema","small","large"),default="schema")
    ap.add_argument("--size",choices=("small","large"),default="small")
    a=ap.parse_args()
    expected=f"patch_{a.action}_{a.lane}_{a.grade}_{a.mode}"+("_"+a.size if a.action=="read" else "")
    if os.environ.get("WITNESS_STAGE")!=expected or os.environ.get("KB_JOB_KIND")!=("gpu" if a.action=="read" else "cpu"):
        raise PermissionError("Use the corresponding supervised study job")
    protocol()
    if a.action=="build":
        prepare(a.lane,a.grade,a.mode)
    else:
        run(a.lane,a.grade,a.mode,a.size)
