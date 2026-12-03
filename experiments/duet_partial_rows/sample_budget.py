"""Fixed-confidence sampled-token/log-probability budgets. Reads scalar root coefficients, no model."""
import argparse
from decimal import Decimal, localcontext, ROUND_CEILING
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PANEL=HERE.parent/"ICML_2027/results/local_runs/duet-partial-identification-goal-20261202/panel.json"
DOCS=64
GAP=F(1,200)
GAMMA=F(1,20)
SHA={ "panel.json":"bd035c75799120a74407a12a24e7256d4b1e50f9b18d84c5b65721ffe9a2dc28",
      "rows.jsonl.gz":"b2a5820e3e0c8f52c3d6371f95c5115d66077c62d92e14e9a0c81de05112cddf",
      "reverse_top32_candidates.jsonl.gz":"1b374d7584a703bf507361b3e588a880e1b3f0bc19c4b66c55ad37b5771b8c92"}


def checked(path):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA[path.name]:
        raise ValueError(f"Unexpected input checksum: {path.name}")
    return data


def read_candidates(path):
    data=gzip.decompress(checked(path))
    out={}
    for line in data.splitlines():
        r=json.loads(line)
        target=r["target"]
        b,A=F(r["b"]),F(r["A"])
        recipient=r["delta"]>0
        s=GAMMA*b+(A if recipient else 0)
        k=max(A,(1+GAMMA)*b) if recipient else GAMMA*b
        w=F(r["frozen_full_row_width"])
        if not 0<w or not 0<k<=s:
            raise ValueError("Invalid row width or token-score range")
        out.setdefault(target,[]).append((r["rank"],r["doc"],r["u"],w,s,k))
    for rows in out.values():
        assert list(range(1,len(rows)+1))==[r[0] for r in rows]
    return out


def sumcol(rows,i):
    return sum((r[i] for r in rows),F(0))


def decimal(x):
    return Decimal(x.numerator)/Decimal(x.denominator)


def ceil_n(q,scale):
    with localcontext() as ctx:
        ctx.prec=80
        # One upward ULP for ln; all published ceilings also exercise a second precision below.
        x=Decimal(scale).ln().next_plus()*decimal(q)
        result=int(x.to_integral_value(rounding=ROUND_CEILING))
        ctx.prec=45
        assert result==int((Decimal(scale).ln()*decimal(q)).to_integral_value(rounding=ROUND_CEILING))
        return result


def describe(H,W):
    w,s,k=sumcol(H,3),sumcol(H,4),sumcol(H,5)
    residual=W-w/DOCS
    eps=GAP-residual/2
    record={"rows":len(H),"raw_sum_w":float(w),"raw_sum_s":float(s),
            "panel_sample_range":float(s/DOCS),"tail_width":float(residual),
            "statistical_error_allowed":float(eps),"panel_log_rounding_multiplier":float(k/DOCS),
            "selected_frozen_ranks":sorted(i for i,_,_,_,_,_ in H)}
    if eps<=0:
        record.update(two_sided_95_draws=None,sign_only_95_draws=None)
        return record
    q=(s/DOCS)**2/(2*eps**2)
    record["two_sided_95_draws"]=ceil_n(q,40)
    record["sign_only_95_draws"]=ceil_n(q,20)
    # For logs rounded to 3 decimals we use 1-exp(-eta) <= eta, eta=1/2000.
    # Publication is for this same chosen H, without retuning.
    eta=F(1,2000)
    bias=(k/DOCS)*eta
    record["log_rounded_3_decimals_same_head_bias_upper"]=float(bias)
    record["two_sided_95_same_head_3_decimal_draws"]=(ceil_n((s/DOCS)**2/(2*(eps-bias)**2),40)
                                                     if eps>bias else None)
    return record


def best(W,order):
    C=DOCS*(W-2*GAP)
    weight=F(0);span=F(0);best_eff=None;best_len=None
    for i,(_,_,_,w,s,_) in enumerate(order,1):
        weight+=w;span+=s
        if weight>C:
            efficiency=(weight-C)/span
            if best_eff is None or efficiency>best_eff:
                best_eff,best_len=efficiency,i
    if best_len is None:return None
    return order[:best_len],best_eff


def evaluate(rows,W):
    order=sorted(rows,key=lambda r:(-r[3]/r[4],r[1],r[2]))
    H,rho=best(W,order)
    include={r[0] for r in H}
    assert all((r[3]>=rho*r[4]) if r[0] in include else (r[3]<=rho*r[4]) for r in rows)
    first,_=best(W,rows)
    out={"candidate_rows":len(rows),"initial_panel_width":float(W),"C_raw":float(DOCS*(W-2*GAP)),
         "optimal_ratio_threshold":float(rho),"all_candidates":describe(rows,W),
         "best_original_whole_row_width_prefix":describe(first,W),"optimal_range_bound_subset":describe(H,W)}
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--panel",type=Path,default=PANEL)
    p.add_argument("--data",type=Path,default=HERE)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    panel=json.loads(checked(args.panel))
    old=read_candidates(args.data/"rows.jsonl.gz")
    reverse=read_candidates(args.data/"reverse_top32_candidates.jsonl.gz")["gpt2"]
    assert old["gpt2"]==reverse[:192]
    result={"confidence_two_sided":.95,"gap":float(GAP),"num_contexts":DOCS,"source_sha256":SHA,
            "real_successor_draws":0,"panels":{}}
    for key,source,rows in (("GPT2_to_Qwen_192","gpt2",old["qwen"]),
                            ("Qwen_to_GPT2_192","qwen",old["gpt2"]),
                            ("Qwen_to_GPT2_2048","qwen",reverse)):
        docs=panel["panels"][source+"_native"]["rows"]
        assert len(docs)==DOCS
        W=sum((F(x["margin_hi"])-F(x["margin_lo"]) for x in docs),F(0))/DOCS
        result["panels"][key]=evaluate(rows,W)
    with args.out.open("x") as f:json.dump(result,f,indent=2);f.write("\n")
    for key,p in result["panels"].items():
        for label in ("all_candidates","best_original_whole_row_width_prefix","optimal_range_bound_subset"):
            r=p[label]
            print(key,label,r["rows"],r["panel_sample_range"],r["tail_width"],r["statistical_error_allowed"],
                  r["two_sided_95_draws"],r["sign_only_95_draws"],r["two_sided_95_same_head_3_decimal_draws"])

if __name__=="__main__":main()
