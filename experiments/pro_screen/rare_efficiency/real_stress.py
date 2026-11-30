"""Frozen post-hoc seven-document stress test. Read only listed cached law arrays."""

import os
# run.Budget also applies the low-priority nice increment at import.
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[key] = "1"

from bisect import bisect_right
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import sys
import shutil
import tempfile
import time

from run import Budget, peak_mib, write_csv, sample_from_counts, OUT
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EARLIER = ROOT / "results/pro_screen/a1_gpu_confirmation"
CROSS = ROOT / "results/pro_screen/a1_cross"
CACHE = ROOT / "results/local_runs/pro-a1-gpu-confirmation"
PROTO = json.loads((HERE/"real_protocol.json").read_text())
sys.path.insert(0,str(ROOT/"experiments/pro_screen/a1_real"))
from oracle import IIDLabels


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def load_union(budget):
    old = json.loads((CROSS/"frozen_inputs.json").read_text())
    path = CROSS/"vocabulary.tsv.gz"
    assert digest(path) == old["vocabulary_tsv_gz_sha256"]
    maps = [np.full(old["per_source"][s]["output_head_rows"],-1,dtype=np.int32) for s in ("p","q")]
    with gzip.open(path,"rt") as f:
        for idx,row in enumerate(csv.DictReader(f,delimiter="\t")):
            assert idx == int(row["union_id"])
            for mapping,column in zip(maps,("gpt2_ids","qwen_ids")):
                for token in filter(None,row[column].split(",")):
                    k = int(token)
                    assert mapping[k] == -1
                    mapping[k] = idx
            if idx % 512==0:
                budget.tick()
    assert idx+1==old["union_size"] and all(np.all(m>=0) for m in maps)
    return maps,old["union_size"],old["vocabulary_tsv_gz_sha256"]


class CompactExactCDF:
    """Same binary64 weights and 64-bit cuts as CDFTable, with sparse exact checkpoints."""

    stride=256

    def __init__(self, raw_weights, budget):
        pos = np.flatnonzero(raw_weights)
        self.labels = pos.astype(np.int32)
        self.weights = raw_weights[pos]
        # Every stored weight is an integer multiple of 2^-shift.
        _, exponent = math.frexp(float(self.weights.min()))
        self.shift=max(0,min(1074,53-exponent))
        self.total=0
        for j,x in enumerate(self.weights):
            self.total+=self._ticket(x)
            if j%512==0: budget.tick()
        self.array=np.empty(len(pos)-1,dtype=np.uint64)
        self.cuts=self.array
        self.checkpoints=[]
        total=0
        for j,x in enumerate(self.weights):
            if j%self.stride==0: self.checkpoints.append(total)
            total+=self._ticket(x)
            if j<len(self.array): self.array[j]=(total<<64)//self.total
            if j%512==0: budget.tick()
        assert total==self.total

    def _ticket(self,value):
        n,d=float(value).as_integer_ratio()
        return n<<(self.shift-(d.bit_length()-1))

    def _index(self, target):
        b=bisect_right(self.checkpoints,target)-1
        running=self.checkpoints[b]
        start=b*self.stride
        for i in range(start,min(len(self.labels),start+self.stride)):
            running+=self._ticket(self.weights[i])
            if running>target:
                return i
        raise ArithmeticError("exact cumulative lookup outside checkpoint")

    def refine(self,word,bitgen):
        n,d=int(word),1<<64
        while True:
            low=self._index(n*self.total//d)
            if low==self._index(((n+1)*self.total-1)//d):
                return low
            n=(n<<64)|int(bitgen.random_raw())
            d<<=64


def verify_refinement(budget):
    from oracle import CDFTable
    weights=np.array([0.,.2,2**-70,0.,.3,.5])
    ref=CDFTable(weights)
    alt=CompactExactCDF(weights,budget)
    assert list(ref.labels)==list(alt.labels) and list(ref.cuts)==list(alt.cuts)
    for boundary in ref.cuts:
        assert ref.refine(boundary,np.random.PCG64(91))==alt.refine(boundary,np.random.PCG64(91))
    rr=IIDLabels(ref,np.random.default_rng(882))
    aa=IIDLabels(alt,np.random.default_rng(882))
    assert rr(333)==aa(333)


def seed(doc,rep,stream):
    s=f"{PROTO['real_master_seed']}|{doc}|{rep}|{stream}".encode("ascii")
    return int.from_bytes(hashlib.sha256(s).digest()[:16],"big")


def law_table(doc,side,mapping,union_size,budget):
    path=CACHE/side/f"{doc:04d}.npy"
    raw=np.load(path,allow_pickle=False)
    assert raw.dtype==np.float64 and raw.shape==mapping.shape
    assert np.all(np.isfinite(raw)&(raw>=0))
    weights=np.bincount(mapping,weights=raw,minlength=union_size)
    h=digest(path)
    return CompactExactCDF(weights,budget),weights,h


def main():
    # Executable replacement releases each document's allocator/Accelerate state.
    # Only one experiment process exists. The stronger guard reserves 8 MiB.
    budget=Budget(guard_mib=72)
    with (EARLIER/"expected_costs.csv").open() as f:
        chosen=[r for r in csv.DictReader(f) if r["panel"] in ("unseen_validation","unseen_train256")
                and r["resolution"]=="native" and float(r["Z"])<=1e-4]
    assert [int(r["doc"]) for r in chosen]==PROTO["locked_ids"]
    if len(sys.argv)==1:
        verify_refinement(budget)
        work=Path(tempfile.mkdtemp(prefix="a1_rare_doc_oracles_"))
        print("Sequential document checkpoint",work,flush=True)
        index=0
        maps,n_union,union_hash=load_union(budget)
        for j,arr in enumerate(maps):
            np.save(work/f"map{j}.npy",arr,allow_pickle=False)
        memo={"union_size":n_union,"union_hash":union_hash,"wall_start":budget.start_wall}
        (work/"memo.json").write_text(json.dumps(memo))
    else:
        index=int(sys.argv[1])
        work=Path(sys.argv[2])
        memo=json.loads((work/"memo.json").read_text())
        n_union,union_hash=memo["union_size"],memo["union_hash"]
        if index<len(chosen):
            maps=[np.load(work/f"map{j}.npy",allow_pickle=False,mmap_mode="r") for j in range(2)]
    if index<len(chosen):
        meta=chosen[index]
        i=int(meta["doc"])
        pt,p,hp=law_table(i,"p",maps[0],n_union,budget)
        qt,q,hq=law_table(i,"q",maps[1],n_union,budget)
        fingerprint={"p_npy_sha256":hp,"q_npy_sha256":hq}
        norm_p,norm_q=math.fsum(p),math.fsum(q)
        z=float(np.dot(p,q))/(norm_p*norm_q)
        a,b=float(np.max(p))/norm_p,float(np.max(q))/norm_q
        for value,field in ((z,"Z"),(a,"p_peak"),(b,"q_peak")):
            assert math.isclose(value,float(meta[field]),rel_tol=2e-14)
        docrows=[]
        for j in range(PROTO["repetitions_each"]):
            op=IIDLabels(pt,np.random.default_rng(seed(i,j,"p")))
            oq=IIDLabels(qt,np.random.default_rng(seed(i,j,"q")))
            aux=random.Random(seed(i,j,"aux"))
            def count_p(n): return Counter(op(n))
            def count_q(n): return Counter(oq(n))
            t=sample_from_counts(count_p,count_q,aux,resource_tick=budget.tick)
            assert t.p_pilot+t.p_batch==op.queries and t.q_pilot+t.q_batch==oq.queries
            assert p[t.label]*q[t.label]>0
            docrows.append(dict(panel=meta["panel"],doc=i,replicate=j,label=int(t.label),
                                p_pilot=t.p_pilot,q_pilot=t.q_pilot,p_batch=t.p_batch,q_batch=t.q_batch,
                                p_calls=op.queries,q_calls=oq.queries,total_calls=op.queries+oq.queries,
                                rounds=t.rounds))
        n=len(docrows)
        s={k:meta[k] for k in ("panel","doc","title","Z","p_peak","q_peak","paired","routed",
                                "routed_p","routed_q","fixed_3p2q","fixed_2p3q","balanced_floor","any_floor")}
        s.update(outputs=n,censored=0,p_floor=b/z,q_floor=a/z)
        for side,floor in (("p",b/z),("q",a/z),("total",(a+b)/z)):
            x=[r[side+"_calls"] for r in docrows]
            mean=statistics.mean(x)
            se=statistics.stdev(x)/math.sqrt(n)
            s.update({f"mean_{side}":mean,f"se_{side}":se,f"ci_low_{side}":mean-2.039513*se,
                      f"ci_high_{side}":mean+2.039513*se,f"ratio_{side}":mean/floor,
                      f"ratio_se_{side}":se/floor})
        for key in ("p_pilot","q_pilot","p_batch","q_batch","rounds"):
            s["mean_"+key]=statistics.mean(r[key] for r in docrows)
        print(i,"new_total",round(s["mean_total"]),"balanced_floor",round(float(s["balanced_floor"])),
              "RSS",round(peak_mib(),1),flush=True)
        budget.tick(force=True)
        stats={"cpu_seconds":time.process_time()-budget.start_cpu,
               "wall_seconds":time.monotonic()-budget.start_wall,"rss_mib":peak_mib()}
        (work/f"doc_{i}.json").write_text(json.dumps({"raw":docrows,"summary":s,"hashes":fingerprint,
                                                      "resource":stats}))
        os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve()),str(index+1),str(work)])
    parts=[json.loads((work/f"doc_{r['doc']}.json").read_text()) for r in chosen]
    raw=[row for part in parts for row in part["raw"]]
    summary=[part["summary"] for part in parts]
    hashes={row["doc"]:part["hashes"] for row,part in zip(summary,parts)}
    write_csv("real_trials.csv",raw)
    write_csv("real_per_document.csv",summary)
    count=len(summary)
    m={key:statistics.mean(float(row[key]) for row in summary) for key in (
        "paired","routed","routed_p","routed_q","fixed_3p2q","fixed_2p3q","balanced_floor","any_floor",
        "p_floor","q_floor","mean_p","mean_q","mean_total","mean_p_pilot","mean_q_pilot",
        "mean_p_batch","mean_q_batch","mean_rounds")}
    contrasts={}
    for side in ("p","q","total"):
        mean=m["mean_"+side]
        se=math.sqrt(sum(float(r["se_"+side])**2 for r in summary))/count
        floor=m[{"p":"p_floor","q":"q_floor","total":"any_floor"}[side]]
        m["se_"+side]=se
        m["ci95_"+side]=[mean-2.039513*se,mean+2.039513*se]
        m["ratio_of_macro_means_"+side]=mean/floor
        m["ratio_ci95_"+side]=[(mean-2.039513*se)/floor,(mean+2.039513*se)/floor]
    for key in ("paired","routed","fixed_3p2q","fixed_2p3q","balanced_floor","any_floor"):
        gap=m["mean_total"]-m[key]
        se=m["se_total"]
        lo,hi=gap-2.039513*se,gap+2.039513*se
        contrasts[key]={"new_minus_reference":gap,"ci95":[lo,hi],"new_over_reference":m["mean_total"]/m[key],
                        "ratio_ci95":[v/m[key] for v in m["ci95_total"]],
                        "direction":"below" if hi<0 else "above" if lo>0 else "unresolved"}
    data={"fixed_documents":count,"outputs":len(raw),"censored":0,"aggregate_method":"arithmetic doc means",
          "panel_conditioned_intervals":"95 percent, t(31)*independent within-document SE, no article resampling",
          "macro":m,"contrasts":contrasts,"hashes":hashes,
          "protocol_sha256":digest(HERE/"real_protocol.json"),"algorithm_sha256":digest(HERE/"adaptive.py"),
          "old_table_sha256":digest(EARLIER/"expected_costs.csv"),"union_vocabulary_sha256":union_hash,
          "queried_docs":[int(r["doc"]) for r in summary],"total_iid_label_queries":sum(r["total_calls"] for r in raw),
          "raw_trial_query_sums":{key:sum(r[key] for r in raw) for key in ("p_calls","q_calls","p_pilot","q_pilot","p_batch","q_batch")}}
    budget.tick(force=True)
    cpu=sum(part["resource"]["cpu_seconds"] for part in parts)+time.process_time()-budget.start_cpu
    wall=time.monotonic()-memo["wall_start"]
    data["resource"]={"cpu_seconds":cpu,"wall_seconds":wall,"cpu_percent_one_core":100*cpu/wall,
                      "peak_rss_mib":max([peak_mib()]+[part["resource"]["rss_mib"] for part in parts]),
                      "per_document":[part["resource"] for part in parts],
                      "nice":os.getpriority(os.PRIO_PROCESS,0)}
    (OUT/"real_summary.json").write_text(json.dumps(data,indent=2)+"\n")
    shutil.rmtree(work)
    print(json.dumps({"new":m["mean_total"],"balanced":m["balanced_floor"],
                     "primary":contrasts["balanced_floor"],"resource":data["resource"]}),flush=True)


if __name__=="__main__":
    main()
