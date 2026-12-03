#!/usr/bin/env python3
"""First-stage fixed-budget paired replay with immutable outcomes. Not E2E wall timing."""
from fractions import Fraction
from functools import lru_cache
from collections import Counter
import argparse,gzip,hashlib,json,random,re,sys
from pathlib import Path
from cap_screen import batch_draw,choices
from packing import compile_packing
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/"experiments"/"a1_a100_pivot"))
from samplers import BatchOracle,BudgetExceeded,sample_cftp_collision,sample_calm_naive_exact,sample_recursive_power

@lru_cache(None)
def packed_weights(n,k):
    return compile_packing(n,k)[1]


def packed(x,k,rng):
    c=Counter(x);weights=[]
    for y,m in choices(c,k).items():
        r=tuple(sorted((v-k*(i==y) for i,v in c.items() if v-k*(i==y)),reverse=True))
        weights.append((y,m*packed_weights(len(x),k)[r]))
    from math import lcm
    den=lcm(*(w.denominator for _,w in weights))
    q=rng.randrange(den)
    for y,w in weights:
        q-=int(w*den)
        if q<0:return y
    return None


def evaluate(seq,k,arm,rng,split):
    n=len(seq)
    if arm=="envelope":return batch_draw(seq,k,rng),n
    if arm=="packing":
        if n>24:raise ValueError("packing precompute cap<=24")
        return packed(seq,k,rng),n
    if arm=="block_envelope":
        if not split or min(split)<k or sum(split)>n:raise ValueError("valid frozen split required")
        i=0
        for b in split:
            y=batch_draw(seq[i:i+b],k,rng);i+=b
            if y is not None:return y,i
        return None,i
    stream=iter(seq)
    o=BatchOracle(lambda m:[next(stream) for _ in range(m)],max_calls=n)
    try:
        source={"early":sample_calm_naive_exact,"recursive":sample_recursive_power,"cftp_diagnostic":sample_cftp_collision}[arm]
        y=source(o,k,rng)
    except BudgetExceeded:y=None
    return y,o.logical_draws


def main(a):
    if a.n<a.k:raise ValueError("n>=k required")
    arms=["early","recursive","envelope","cftp_diagnostic","block_envelope"]
    if a.n<=24:arms.append("packing")
    if a.split:
        blocks=tuple(map(int,a.split.split(",")))
    else:
        t=(a.n//2//a.k)*a.k
        blocks=(t,a.n-t) if t>=a.k and a.n-t>=a.k else (a.n,)
    summary=Counter();total=Counter()
    base=sys.modules["samplers"].__file__
    fh=a.out.open("x")
    manifest={"kind":"paired_replay_manifest","n":a.n,"k":a.k,"block_split":blocks,
              "split_source":"supplied_frozen" if a.split else "untuned_smoke_only",
              "seed":a.seed,"baseline_sha256":hashlib.sha256(Path(base).read_bytes()).hexdigest(),
              "replay_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "q_label":"chunk","actual_end_to_end_gpu":False,"known_law":a.known,"arms":arms}
    fh.write(json.dumps(manifest)+"\n")
    grouped={}
    if a.known:
        r=random.Random(a.seed)
        grouped["known-256"]=[r.choices(range(256),weights=[17]+[1]*255,k=a.n) for _ in range(a.reps)]
    else:
        for p in sorted(a.raw.glob("*.tape.*.json.gz")):
            marker=p.with_name(p.name.removesuffix(".json.gz")+".sha256")
            blob=p.read_bytes()
            if hashlib.sha256(blob).hexdigest()!=marker.read_text().strip():raise RuntimeError("raw SHA mismatch")
            x=json.loads(gzip.decompress(blob))
            g=grouped.setdefault(x["context_id"],[])
            if len(g)!=x["start"]:raise RuntimeError("missing or unordered block")
            if [z[0] for z in x["rows"]] != list(range(x["start"],x["start"]+len(x["rows"]))):raise RuntimeError("invalid draw order")
            g.extend(tuple(z[1]) for z in x["rows"])
        grouped={k:[v[i:i+a.n] for i in range(0,len(v)-a.n+1,a.n)] for k,v in grouped.items()}
    for context,seqs in sorted(grouped.items()):
        for i,seq in enumerate(seqs):
            for arm in arms:
                seed=int(hashlib.sha256(f"{a.seed}/{context}/{i}/{arm}".encode()).hexdigest()[:16],16)
                y,n=evaluate(seq,a.k,arm,random.Random(seed),blocks)
                fh.write(json.dumps(dict(context=context,rep=i,arm=arm,cap=a.n,returned=y,
                    delivered=y is not None,logical_used=n,stream_generated_for_replay=len(seq)))+"\n")
                summary[arm]+=int(y is not None);total[arm]+=1
    fh.close()
    if not total:raise RuntimeError("no complete slots")
    print(json.dumps({k:{"deliveries":v,"assigned":total[k]} for k,v in sorted(summary.items())}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    x=p.add_mutually_exclusive_group(required=True);x.add_argument("--raw",type=Path);x.add_argument("--known",action="store_true")
    p.add_argument("--n",type=int,default=16);p.add_argument("--k",type=int,default=2)
    p.add_argument("--seed",type=int,default=12083);p.add_argument("--reps",type=int,default=512)
    p.add_argument("--split");p.add_argument("--out",type=Path,required=True)
    main(p.parse_args())
