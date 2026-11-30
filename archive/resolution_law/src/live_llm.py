"""Marginal-preserving lattice lanes and the causal entropy-triggered test control."""
import argparse
import json
from pathlib import Path
import random
import sys
import time

from bank_common import append_problem,digest,guard,load_manifest,recover,run_folder,seed_for
from llm_bank import Decoder,outcome,prompt_ids

sys.path.insert(0,str(guard.REPO/"experiments/prefix_sampling/e1p"))
from e1p_lattice import advance,fp32_floor


class Lattice:
    def __init__(self,decoder,manifest):
        import mlx.core as mx
        from mlx_lm.sample_utils import apply_top_p
        temp=manifest["sampler"]["temperature"];top=manifest["sampler"]["top_p"]
        @mx.compile
        def choose(lp,u):
            lp=(apply_top_p(lp,top)*(1/temp)).astype(mx.float32)
            order=mx.argsort(-lp,axis=-1)
            probs=mx.softmax(mx.take_along_axis(lp,order,axis=-1),axis=-1)
            cm=mx.cumsum(probs,axis=-1)
            # Cap at the last positive category, including the last float32 ulp.
            j=mx.minimum((cm<=u).sum(-1,keepdims=True),(probs>0).sum(-1,keepdims=True)-1)
            tok=mx.take_along_axis(order,j,axis=-1).reshape(-1)
            hi=mx.take_along_axis(cm,j,axis=-1).reshape(-1)
            lo=mx.where(j.reshape(-1)>0,mx.take_along_axis(cm,mx.maximum(j-1,0),axis=-1).reshape(-1),0.)
            mass=mx.take_along_axis(probs,j,axis=-1).reshape(-1)
            return tok,mx.stack([lo,hi,mass],axis=-1)
        self.choose,self.mx,self.decoder=choose,mx,decoder

    def lane(self,group_seed,seed,j,width,d):
        assert width in (2,4,8)
        bits=format(j,f"0{width.bit_length()-1}b")
        u=(random.Random(group_seed).random()+int(bits[::-1],2)/width)%1
        rng=random.Random(seed_for(seed,"finite-arithmetic-refresh"))
        independent=self.decoder.sampler(seed)
        spent=0.;pos=0
        def draw(lp):
            nonlocal u,spent,pos
            pos+=1
            if pos>d:
                return independent(lp)
            token,stats=self.choose(lp,self.mx.array(fp32_floor(u),self.mx.float32))
            lo,hi,mass=stats.tolist()[0]
            u,spent,_=advance(u,lo,hi,mass,spent,rng)
            return token
        return draw


def entropy_position(base,threshold):
    h=base["next_token_entropy_nats"]
    assert len(h)==base["gen_len"]
    return next((j for j,v in enumerate(h) if j>=8 and v>threshold),None)


def generate_problem_block(dec,tok,m,pids,questions,prompts,lattice,source_bases):
    rows={p:[] for p in pids}
    req=[]
    run=run_folder().name
    for pid in pids:
        for group in range(m["repetitions"]):
            group_seed=seed_for(run,pid,group,"lattice-shift")
            if m["arm"]=="entropy":
                base=source_bases[pid][group]
                assert base["base_id"]==group and base["prompt_ids"]==prompts[pid]
                t=entropy_position(base,m["entropy_threshold"])
                rows[pid].append(dict(group=group,lane=0,kind="reused_base",correct=base["correct"],
                    gen_ids=base["gen_ids"],policy_tokens=base["gen_len"],new_tokens=0,gen_len=base["gen_len"],
                    prefill_tokens=base["prefill_tokens"],new_prefill_tokens=0,tau=t,seed=base["seed"],
                    source_base_id=group,source_run=m["source_run"],sampler_hash=m["sampler_hash"],
                    grader_hash=m["grader_sha"],prompt_hash=base["prompt_hash"]))
                lanes=range(1,m["lanes"])
            else:
                t=0
                lanes=range(m["lanes"])
            for lane in lanes:
                seed=seed_for(run,pid,group,lane,"live-increment")
                if t is None:
                    rows[pid].append(dict(group=group,lane=lane,kind="untriggered",correct=0,
                        gen_ids=[],policy_tokens=0,new_tokens=0,gen_len=0,prefill_tokens=0,new_prefill_tokens=0,tau=None,seed=None,
                        sampler_hash=m["sampler_hash"],grader_hash=m["grader_sha"],prompt_hash=digest(prompts[pid])))
                    continue
                prefix=base["gen_ids"][:t] if m["arm"]=="entropy" else []
                r=dict(kind="live",pid=pid,group=group,lane=lane,input=prompts[pid]+prefix,
                       remaining=m["cap"]-len(prefix),prefix=prefix,tau=t,seed=seed,group_seed=group_seed)
                if m["arm"]!="entropy":
                    r["sampler"]=lattice.lane(group_seed,seed,lane,m["lanes"],m["coupling_depth"])
                req.append(r)
    for lo in range(0,len(req),m["request_window"]):
        batch=req[lo:lo+m["request_window"]]
        gens,elapsed,_=dec.generate(batch)
        total=sum(len(tokens) for tokens,_,_ in gens)
        for r,(tokens,stop,_) in zip(batch,gens,strict=True):
            pid=r["pid"]
            assert r["input"]==prompts[pid]+r["prefix"] and 0<len(tokens)<=m["cap"]-r["tau"]
            text=tok.decode([t for t in r["prefix"]+tokens if t not in dec.eos])
            fmt,y,answer=outcome(m["cell"],text,questions[pid],stop=="length")
            rows[pid].append(dict(group=r["group"],lane=r["lane"],kind="generated",gen_ids=tokens,
                correct=int(y),format_ok=fmt,answer=answer,finished=stop=="stop",truncated=stop=="length",
                policy_tokens=len(tokens),gen_len=len(tokens),new_tokens=len(tokens),prefill_tokens=len(r["input"]),
                new_prefill_tokens=len(r["input"]),tau=r["tau"],max_tokens=r["remaining"],seed=r["seed"],
                group_seed=r["group_seed"],prefix_sha=digest(r["input"]),prompt_hash=digest(prompts[pid]),
                wall_s_share=elapsed*len(tokens)/total,sampler_hash=m["sampler_hash"],grader_hash=m["grader_sha"]))
    return rows


def main():
    from mlx_lm import load
    import mlx.core as mx
    from grading import grader_hash
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",required=True,type=Path);parser.add_argument("--resume",action="store_true")
    a=parser.parse_args();m=load_manifest(a.manifest)
    assert m["purpose"]=="live" and m["split"]=="test" and m["arm"] in {"lattice","full_lattice","entropy"}
    assert guard.sha256_file(guard.REPO/"experiments/prefix_sampling/e1p/e1p_lattice.py")==m["lattice_source_sha"]
    assert grader_hash()==m["grader_sha"] and guard.sha256_file(m["problems_file"])==m["problems_sha"]
    assert digest(dict(model_sha=m["model_sha"],sampler=m["sampler"],prompt=m["prompt"],cap=m["cap"]))==m["sampler_hash"]
    if m["split"]=="test": assert guard.require_prediction_freeze()==m["freeze_sha256"]
    ids=m["problem_ids"];sha=guard.sha256_file(a.manifest)
    out=run_folder()/"rows.jsonl"
    start=recover(out,ids,m["rows_per_problem"],sha,a.resume)
    source_bases={}
    if m["arm"]=="entropy":
        from profiles import load_bank
        sm,groups,source=load_bank(m["source_run"],m["split"])
        assert sm["sampler_hash"]==m["sampler_hash"] and sm["B"]==m["repetitions"]
        source_bases={pid:sorted((r for r in groups[pid] if r["kind"]=="base"),key=lambda r:r["base_id"]) for pid in ids}
        del groups
    questions=json.loads(Path(m["problems_file"]).read_text())
    model,tok=load(m["model_path"])
    assert mx.default_device()==mx.Device(mx.gpu)
    mx.set_cache_limit(512*1024**2)
    dec=Decoder(model,tok,m);lattice=Lattice(dec,m)
    prompts={p:prompt_ids(tok,m["prompt"],questions[p]) for p in ids}
    assert m["rows_per_problem"]==m["lanes"]*m["repetitions"] and m["expect_rows"]==m["rows_per_problem"]*len(ids)
    with out.open("a") as f:
        for i in range(start,len(ids),m["block_size"]):
            pids=ids[i:i+m["block_size"]]
            rows=generate_problem_block(dec,tok,m,pids,questions,prompts,lattice,source_bases)
            for p in pids:
                append_problem(f,sorted(rows[p],key=lambda r:(r["group"],r["lane"])),m,sha,p)
            print(json.dumps(dict(completed=i+len(pids),total=len(ids))),flush=True)


if __name__=="__main__":
    main()
