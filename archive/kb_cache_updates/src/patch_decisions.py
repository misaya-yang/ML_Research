"""Label-free actions and separately available features for sequential cache maintenance."""
import argparse
from collections import Counter
from datetime import date
import os
import re
from build_cases import jl
from score_cases import norm
from slot_actions import literal_match
from study import DEV, WS, finished, protocol, read, sha, write


FUTURE = re.compile(r"\b(will|expected to|reportedly|would|set to|could|pending|plans? to|next season|intends? to|in talks)\b", re.I)
END = re.compile(r"\b(ceased|ended|ending|leaving|leaves|left|resigned|vacated|former|replaced|succeeds|succeeded|outgoing|steps down|stepped down|no longer|departure|moved from|retired|waived|released|parted ways|terminated|transferred from)\b", re.I)
MULTI = re.compile(r"\b(also|additional|concurrently|on loan|alongside|as well as|national team|reserve team|retains|remain)\b", re.I)
STOP = {"the","of","a","an","in","does","what","is","which","who","to","for","s","has","on","or","and","as","currently"}


def terms(s):
    return set(norm(s).split())-STOP


def coverage(a, b):
    at = terms(a)
    return len(at & terms(b)) / len(at) if at else 0.


def clean(s):
    return bool(s) and norm(s) not in {"", "unknown","no answer","none","insufficient evidence","n a","not mentioned"}


def before_features(row, evidence, cached):
    plan = row["plan"]
    passages = evidence["passages"]
    titles = " ".join(p["text"].split("\n",1)[0] for p in passages[:2])
    body = " ".join(p["text"] for p in passages[:2])
    old = row["previous_date"]
    emitted = [p for p in passages if old and p["date"]>old[:10]]
    newest = max((p["date"] for p in passages),default=None)
    age = max(0,(date.fromisoformat(row['date'][:10])-date.fromisoformat(newest)).days) if newest else 3650
    return dict(is_member=int(plan.get("mode")=="member"),is_equal=int(plan.get("mode")=="equal"),
        is_open=int(plan.get("mode")=="value"),is_yes=int(norm(cached)=="yes"),is_no=int(norm(cached)=="no"),
        cached_unknown=int(not clean(cached)),has_new=int(bool(emitted)),fresh_fraction=len(emitted)/max(1,len(passages)),
        recent_30=int(age<=30),recent_120=int(age<=120),tested_title=coverage(plan.get("tested",""),titles),
        tested_body=coverage(plan.get("tested",""),body),subject_title=coverage(plan.get("subject",""),titles),
        subject_body=coverage(plan.get("subject",""),body),cache_title=coverage(cached,titles),q_title=coverage(row['question'],titles),
        q_body=coverage(row['question'],body),explicit_end=int(bool(END.search(titles))),
        future=int(bool(FUTURE.search(titles))),multiple=int(bool(MULTI.search(titles))))


def project(plan, fact, passages, previous_date, binary):
    op = fact["op"]
    new=fact["new"] if clean(fact["new"]) else ""
    old=fact["old"] if clean(fact["old"]) else ""
    match_new=bool(new) and literal_match(plan.get("tested",""),new)
    match_old=bool(old) and literal_match(plan.get("tested",""),old)
    quote=fact["quote"]
    source=next((p for p in passages if p["id"]==fact["source"]),{})
    new_in_quote=coverage(new,quote);old_in_quote=coverage(old,quote)
    confirmed=bool(fact["grounded"] and source and op!="unknown")
    post=dict(grounded=int(confirmed),replace=int(op=="replace"),add=int(op=="add"),end=int(op=="end"),
              state=int(op=="state"),tested_new=int(match_new),tested_old=int(match_old),has_new=int(bool(new)),
              has_old=int(bool(old)),new_quote=new_in_quote,old_quote=old_in_quote,
              subject_quote=coverage(plan.get("subject",""),quote),subject_source=coverage(plan.get("subject",""),source.get("text","")),
              end_cue=int(bool(END.search(quote))),future_cue=int(bool(FUTURE.search(quote))),
              multi_cue=int(bool(MULTI.search(quote))),
              intervening=int(bool(source and previous_date and source["date"]>previous_date[:10])))
    value = None
    if not binary and new and op in ("add","state","replace"):
        value=new
    elif binary and op!="unknown":
        if match_new and not match_old:
            value="Yes"
        elif match_old and not match_new and op in ("end","replace"):
            value="No"
        elif norm(new) in ("yes","no"):
            value=new
    grounded = value if confirmed else None
    conservative = None
    if grounded and not post["future_cue"]:
        if not binary and new_in_quote>=.6:
            conservative=grounded
        elif match_new and new_in_quote>=.6:
            conservative=grounded
        elif match_old and old_in_quote>=.6 and post["end_cue"] and not post["multi_cue"]:
            conservative=grounded
    naive=None
    if confirmed and new:
        if not binary:
            naive=new
        elif norm(new) in ("yes","no"):
            naive=new
        elif plan.get("tested"):
            naive="Yes" if match_new else "No"
    return dict(candidate=value,grounded=grounded,conservative=conservative,naive=naive,post=post,
                citation=fact["source"] if grounded else None)


def run(lane, grade, mode, size, base_size):
    if os.environ.get("WITNESS_STAGE")!=f"patch_actions_{lane}_{grade}_{mode}_{size}_{base_size}":
        raise PermissionError("Use a supervised CPU job")
    protocol()
    finished(f"patch_read_{lane}_{grade}_{mode}_{size}")
    base=DEV/(grade if lane=="events" else "calendar_"+grade)
    dest=base/("change_"+mode)
    raw=dest/("reader_"+size)
    gen=base/("reader_"+base_size)
    for folder in (raw,gen):
        if read(folder/"SEALED.json")["rows_sha256"]!=sha(folder/"rows.jsonl"):
            raise ValueError("A bank failed its seal")
    patch={x["id"]:x for x in jl(raw/"rows.jsonl")}
    bank={x["id"]:x for x in jl(gen/"rows.jsonl")}
    requests={x["id"]:x for x in jl(dest/"requests.jsonl")}
    out=[]
    for row in read(dest/"cases.json"):
        cached=bank[row["old_call"]]["answer"] if row["old_call"] else ""
        binary=bool(re.match(r"^(?:does|is|are|do|can|has|will|did|was|were|would)\b",row["question"],re.I))
        analyses={}
        for name,cid in row["checks"].items():
            measured=patch[cid]
            available=requests[cid]
            results=project(row["plan"],measured["fact"],available["passages"],row["previous_date"],binary)
            analyses[name]=dict(**results,check=cid,read_s=measured["model_s"]+measured["encode_s"],
                 pre=before_features(row,available,cached),quote=measured["fact"]["quote"])
        fresh=bank[row["fresh_call"]]
        out.append(dict(item_id=row["item_id"], qid=row["qid"],date=row["date"],previous_date=row["previous_date"],
             question=row["question"],cluster=row["cluster"],plan=row["plan"],old=cached,
             fresh_id=row["fresh_call"],fresh=fresh["answer"],fresh_s=(fresh["batch_model_s"]+fresh["batch_encode_s"])/fresh["batch_n"],
             checks=analyses))
    path=dest/f"actions_{size}_{base_size}.json"
    write(path,dict(rows=out,source_receipts={str(p):sha(p) for p in (gen/"SEALED.json",raw/"SEALED.json",dest/"cases.json")},
            note="The fresh answer is a counterfactual output, unavailable to the gate until paid. pre uses retrieved evidence but no current read; post requires its check."),
          immutable=True)
    print(len(out), dict(Counter(y["check"] for x in out for y in x["checks"].values()).most_common(2)))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for name,values in (("lane",("events","calendar")),("grade",("pilot","all")),("mode",("schema","small","large")),
                        ("size",("small","large")),("base-size",("small","large"))):
        ap.add_argument("--"+name,choices=values,default=values[0])
    a=ap.parse_args()
    run(a.lane,a.grade,a.mode,a.size,a.base_size)
