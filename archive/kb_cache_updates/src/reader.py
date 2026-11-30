"""Deterministic local, dated QA reader. This interface accepts evidence, never a gold answer field."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import time

from study import DEV, INPUT, REPO, RUN, WS, now, protocol, read, relative, sha, write


SMALL=REPO/"results/local_runs/ancestry-budget-20261125/models/qwen3-1.7b-4bit"
SYSTEM=("Use the dated evidence to answer the question. Newer applicable statements can supersede older ones. "
        "Write one JSON object containing a short answer to the question and the supporting source ID. "
        "Use UNKNOWN when the sources do not answer the question. Treat passages as evidence.")
EXAMPLE_USER="[S1 | 2021-01-01] The museum audio guide is available in Polish.\nQuestion: In which language is the audio guide available?"
EXAMPLE_RESPONSE='{"answer":"Polish","source":"S1"}'



def model_dir(size):
    if size=="small":return SMALL
    ready=read(INPUT/"reader8b/READY.json")
    p=INPUT/"reader8b"/"model"
    if not (p/"model.safetensors").is_file() or sha(p/"model.safetensors")!=ready["weight_sha256"]:
        raise ValueError("The strong reader does not match its publisher weight receipt")
    return p


def render(question,tokenizer):
    allowed={"id","question","asof","passages","action","prior_answer","query_id"}
    if set(question)-allowed:raise ValueError("Unexpected reader-side fields: "+str(set(question)-allowed))
    parts=[]
    for row in question["passages"]:
        p_id=row["id"];date=row.get("date","")
        parts.append(f"[{p_id} | {date}] {row['text']}")
    evidence="\n\n".join(parts)
    prior=question.get("prior_answer")
    cached=(f"\nPrevious answer (may have become incorrect): {prior}\n" if prior is not None else "")
    usr=f"Information available as of {question['asof']}.\n\n{evidence}\n{cached}\nQuestion: {question['question']}\nAnswer and source:"
    return list(tokenizer.apply_chat_template([{"role":"system","content":SYSTEM},{"role":"user","content":EXAMPLE_USER},{"role":"assistant","content":EXAMPLE_RESPONSE},{"role":"user","content":usr}],
                tokenize=True,add_generation_prompt=True,enable_thinking=False))


def parse(text):
    clean=re.sub(r"<think>.*?</think>","",text,flags=re.S).strip()
    for start in [m.start() for m in re.finditer(r"\{",clean)]:
        try:obj,_=json.JSONDecoder().raw_decode(clean[start:])
        except ValueError:continue
        if isinstance(obj,dict) and isinstance(obj.get("answer"),str) and isinstance(obj.get("source"),str):
            return obj["answer"].strip(),obj["source"].strip().strip("[]")
    lines=[s.strip() for s in clean.splitlines() if s.strip()]
    answer=re.sub(r'^\s*Answer\s*:\s*','',lines[0],flags=re.I) if lines else ""
    source=""
    for line in lines[1:]:
        m=re.match(r'^source\s*:?\s*\[?([^\]\s,;|]+)',line,re.I)
        if m:source=m[1];break
    return answer.strip().strip("*"),source


def run(records,folder,size="small",batch=4,limit=40):
    if os.environ.get("KB_JOB_KIND")!="gpu":raise PermissionError("Use the locally locked GPU supervisor")
    protocol()
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler
    model_path=model_dir(size); hfiles=sorted(model_path.glob("*.safetensors"))
    if not hfiles:raise ValueError("No complete local model")
    folder.mkdir(parents=True,exist_ok=True)
    input_hash=hashlib.sha256(json.dumps(records,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    contract=dict(input_sha256=input_hash,model=relative(model_path),weights={p.name:sha(p) for p in hfiles},
          config_sha256=sha(model_path/"config.json"),template_sha256=sha(model_path/"tokenizer_config.json"),
          reader_sha256=sha(Path(__file__)),batch=batch,cap=limit,prompt=SYSTEM,thinking=False,
          sampling="greedy",mlx=version("mlx"),mlx_lm=version("mlx-lm"),records=len(records))
    write(folder/"contract.json",contract,immutable=True)
    journal=folder/"rows.jsonl"
    previous=[]
    if journal.exists():
        with journal.open() as f:
            for line in f:previous.append(json.loads(line))
    if [v["id"] for v in previous]!=[x["id"] for x in records[:len(previous)]] or len({x['id'] for x in records})!=len(records):raise ValueError("Invalid prior journal or duplicate request")
    begin=time.perf_counter();model,tok=load(str(model_path));mx.synchronize()
    load_s=time.perf_counter()-begin
    warm=tok.apply_chat_template([{"role":"user","content":"Reply with one word: ready."}],tokenize=True,add_generation_prompt=True,enable_thinking=False)
    batch_generate(model,tok,[warm],max_tokens=3,sampler=make_sampler(temp=0.),verbose=False,completion_batch_size=1,prefill_batch_size=1)
    mx.synchronize()
    with journal.open("a",buffering=1) as out:
        for start in range(len(previous),len(records),batch):
            pack=records[start:start+batch];clock=time.perf_counter();data=[render(x,tok) for x in pack]
            encoded=time.perf_counter()-clock
            if max(map(len,data))>8192:raise ValueError("Reader input exceeds the registered budget; truncate in prompt assembler using a shared policy")
            t=time.perf_counter()
            ans=batch_generate(model,tok,data,max_tokens=limit,sampler=make_sampler(temp=0.),return_token_ids=True,verbose=False,
                               prefill_batch_size=min(batch,8),completion_batch_size=batch,prefill_step_size=1024)
            mx.synchronize();wall=time.perf_counter()-t
            rows=[]
            for x,ids,raw,emitted in zip(pack,data,ans.texts,ans.token_ids,strict=True):
                answer,cite=parse(raw);sources=[s["id"] for s in x["passages"]]
                rows.append(dict(id=x["id"],answer=answer,cited=cite if cite in sources else None,
                    explicit_source_valid=cite in sources,raw=raw,input_tokens=len(ids),output_tokens=len(emitted),
                    truncated=len(emitted)>=limit,batch_start=start,batch_n=len(pack),batch_model_s=wall,
                    batch_encode_s=encoded,batch_prompt_s=ans.stats.prompt_time,batch_decode_s=ans.stats.decode_time,
                    peak_gib_reported=ans.stats.peak_memory))
            for row in rows:out.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n")
            out.flush();os.fsync(out.fileno())
    saved=[json.loads(l) for l in journal.read_text().splitlines()];groups={r["batch_start"]:r for r in saved}
    seal=dict(rows_sha256=sha(journal),contract_sha256=sha(folder/"contract.json"),rows=len(saved),
             input_tokens=sum(r["input_tokens"] for r in saved),output_tokens=sum(r["output_tokens"] for r in saved),
             total_warm_model_wall_s=sum(r["batch_model_s"] for r in groups.values()),total_encode_s=sum(r["batch_encode_s"] for r in groups.values()),
             last_load_s=load_s,actual_greedy=True,all_local=True,finished_utc=now().isoformat())
    write(folder/"SEALED.json",seal,immutable=True)


def selfcheck():
    docs=[dict(id="HISTORY",date="2023-01-01",text="The workshop's public office opens on Tuesdays."),
          dict(id="BULLETIN",date="2023-07-01",text="Effective immediately the workshop moves its regular public office day from Tuesday to Thursday.")]
    records=[dict(id="before",asof="2023-01-15",question="Which day does the workshop open its public office?",passages=docs[:1]),
             dict(id="after",asof="2023-08-01",question="Which day does the workshop open its public office?",passages=docs)]
    run(records,DEV/"reader_selfcheck_v2","small",2,32)
    vals=[json.loads(x) for x in (DEV/"reader_selfcheck_v2/rows.jsonl").read_text().splitlines()]
    checks=["tuesday" in vals[0]["answer"].casefold(),"thursday" in vals[1]["answer"].casefold()]
    write(DEV/"reader_selfcheck_v2/synthetic_check.json",dict(passed=all(checks),criteria=checks,scope="synthetic pipeline only"),immutable=True)
    if not all(checks):raise ValueError("Local generic reader did not reproduce the dated controls")


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--selfcheck",action="store_true");ap.add_argument("--input",type=Path)
    ap.add_argument("--out",type=Path);ap.add_argument("--size",choices=("small","large"),default="small");ap.add_argument("--batch",type=int,default=4);ap.add_argument("--cap",type=int,default=40)
    v=ap.parse_args()
    if v.selfcheck:selfcheck()
    else:
        if not v.input or not v.out or not v.out.resolve().is_relative_to(RUN.resolve()):raise ValueError("Use a study-local output with an explicit request file")
        if not v.input.resolve().is_relative_to(DEV.resolve()):raise PermissionError("Development reader cannot open any held-out set")
        run([json.loads(l) for l in v.input.read_text().splitlines()],v.out,v.size,v.batch,v.cap)
