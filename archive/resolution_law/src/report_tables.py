"""Bind the report's displayed evidence to exact fields in the analysis receipts."""
import json
import os
import re
from pathlib import Path

from bank_common import guard
from register_claims import field,register


ANALYSIS=guard.RUNS/"analysis"
CELL_NAMES={
    "L1":"QM15 · MATH", "L2":"Q3 · MATH, thinking", "L5":"Q3 · MATH, non-thinking",
    "L3":"Countdown · direct answer", "L3b":"Countdown · short reasoning", "L4":"Q3 · MBPP",
    "D1.E1":"CIFAR · luminance", "D1.E2":"CIFAR · red–green variability",
    "D2.E1":"Butterflies · luminance"}


def display(v):
    if v is None:return "unidentified"
    if isinstance(v,list):return "["+", ".join(display(x) for x in v)+"]"
    if isinstance(v,bool):return "yes" if v else "no"
    if isinstance(v,float):return format(v,".5g")
    return str(v)


class EvidenceText:
    def __init__(self,path):
        self.path=Path(path)
        self.lines=[]
        self.claims=[]
        self.sources={}

    def source(self,name):
        path=ANALYSIS/name
        if path not in self.sources:self.sources[path]=json.loads(path.read_text())
        return path,self.sources[path]

    def cite(self,name,label):
        return "["+label+"]("+os.path.relpath(ANALYSIS/name,self.path.parent)+")"

    def add(self,text):
        self.lines.append(text)

    def fact(self,name,keys,make_text):
        path,obj=self.source(name)
        sentence=make_text(*[field(obj,key) for key in keys])
        self.add(sentence)
        self.claims.extend((path,key,sentence) for key in keys)

    def publish(self):
        text="\n".join(self.lines).rstrip()+"\n"
        if self.path.exists() and self.path.read_text()!=text:
            raise FileExistsError("Preserve existing report wording: "+str(self.path))
        if not self.path.exists():
            with self.path.open("x") as f:f.write(text)
        for index,(path,key,sentence) in enumerate(self.claims):
            cid=re.sub("[^A-Za-z0-9_]+","_",self.path.stem+"_"+str(index)+"_"+key)
            register(cid,path,key,self.path,sentence)


def atlas_table(doc):
    name="atlas/atlas.json"
    _,data=doc.source(name)
    doc.add("| Cell and outcome | Dev problems or roots | Signed area | Paired 95% interval | Registered class |")
    doc.add("|---|---:|---:|---|---|")
    for i,row in enumerate(data["cells"]):
        if row["split"]!="dev":continue
        keys=[f"cells.{i}.{k}" for k in ("cell","n_problems","A","A_ci","regime")]
        def format_row(cell,n,area,interval,regime):
            return f"| {cell} · {CELL_NAMES[cell]} | {n} | {display(area)} | {display(interval)} | {regime} |"
        doc.fact(name,keys,format_row)
    doc.add("")
    doc.add("Each row uses the enrolled live cohort. Diffusion uncertainty resamples registered blocks of roots. "
            "The shaded bands in the figure show pointwise profile uncertainty. "
            +doc.cite(name,"Atlas estimates and sealed inputs"))


def paired_table(doc):
    name="atlas/paired_condition_contrasts.json"
    _,data=doc.source(name)
    doc.add("| Within-model change | Common problems or roots | Change in signed area | Paired 95% interval |")
    doc.add("|---|---:|---:|---|")
    for i in range(len(data["pairs"])):
        keys=[f"pairs.{i}.{k}" for k in ("contrast","n_common","area_difference","paired_ci95")]
        doc.fact(name,keys,lambda label,n,d,ci:f"| {label} | {n} | {display(d)} | {display(ci)} |")
    doc.add("")
    doc.add("The CIFAR contrast uses the same simulated paths. Event prevalence and the measured feature both "
            "change. The language contrasts pair common problems and model weights, while prompt, temperature "
            "and output cap can change together. "+doc.cite(name,"Paired contrasts and condition specifications"))


def smoke_table(doc):
    name="gates/G0.json"
    _,data=doc.source(name)
    doc.add("| Smoke cell | Sibling excess over fresh strings | Upper limit against a same-prefix continuation | Original tolerance |")
    doc.add("|---|---:|---:|---:|")
    for i,row in enumerate(data["original_failed_checks"]):
        j=next(n for n,r in enumerate(data["amended_checks"]) if r["cell"]==row["cell"])
        keys=[f"original_failed_checks.{i}.cell",f"original_failed_checks.{i}.value",
              f"amended_checks.{j}.value",f"original_failed_checks.{i}.threshold"]
        doc.fact(name,keys,lambda cell,excess,upper,threshold:
                 f"| {cell} | {display(excess)} | {display(upper)} | {display(threshold)} |")
    doc.add("")
    doc.add("Independent suffixes can return identical strings because they inherit the same prefix. The "
            "original control compared them against samples from fresh starts. The amended control compares "
            "siblings with a separately seeded continuation of that same prefix, using the upper confidence "
            "limit. The decision to promote this control followed the original misses. "
            +doc.cite(name,"Original and amended G0 comparisons"))


def baseline_table(doc,split):
    if split=="test":guard.require_prediction_freeze()
    doc.add("| Cell | Independent success and 95% interval | Work per fresh sample and 95% interval | Cap-hit fraction and 95% interval |")
    doc.add("|---|---|---|---|")
    for path in sorted((ANALYSIS/"baselines").glob("*_"+split+".json")):
        name=str(path.relative_to(ANALYSIS));_,row=doc.source(name)
        keys=["cell","pass1","pass1_ci95","mean_cost","mean_cost_ci95","cost_unit"]
        if "truncation_fraction" in row:keys.extend(["truncation_fraction","truncation_ci95"])
        def render(cell,p,pci,c,cci,unit,*truncation):
            cap=" ".join(map(display,truncation)) if truncation else "fixed horizon"
            return f"| {doc.cite(name,cell)} | {display(p)} {display(pci)} | {display(c)} {display(cci)} {unit} | {cap} |"
        doc.fact(name,keys,render)
    doc.add("")
    doc.add("A fresh sample uses the same sampler, grader and cap as its intervention. Each linked control "
            "receipt also gives a subset estimate of independent pass-at-k, matched-budget independent success, "
            "and the separate prompt-prefill measurement where applicable.")


def theory_evidence(doc):
    source="theory/exact.json"
    doc.add("Let V be the probability of eventual success given the current state and remaining horizon, "
            "and let p be the fresh success probability. Within a problem, the normalized variance of V "
            "measures how much the trajectory has already disclosed. Nested continuations estimate that "
            "variance and the higher failure moments without fitting a reward model.")
    doc.add("")
    doc.add("A freshly sampled continuation of a checked failure succeeds with probability p(1−g). "
            "Its efficiency depends on the expected cost of the new continuation under failure selection. "
            "A pair of sibling continuations has joint failure probability (1−p)² + Var(V). At finite p, "
            "the exact sharing threshold lies below the compute diagonal. The diagonal is its rare-event limit.")
    doc.add("")
    doc.fact(source,["witnesses.triple_same_moments."+k for k in ("p","g","c","failure_A","failure_B","iid_failure")],
             lambda p,g,c,a,b,ref:f"Two exact prefix laws share p = {p}, g = {g} and c = {c}. "
             f"Their triple-branch failure probabilities are {a} and {b}. The equal-cost independent sampler "
             f"fails with probability {ref}, between those values. Choosing a sibling count therefore requires higher moments.")
    doc.add("")
    doc.fact(source,["witnesses.pooled_profile."+k for k in ("same_G","gamma_A","gamma_B")],
             lambda g,a,b:f"Two constructed problem mixtures have the same pooled resolution G = {g} at the "
             f"intermediate cut. Their pair-branch gains are {a} and {b}, on opposite sides of independent "
             "sampling. The forecasts retain problem-level cost and success before averaging.")
    doc.add("")
    doc.add("For two coupled lanes whose suffixes use the original conditional kernels independently, "
            "the coverage gain equals the negative covariance of their frontier values. The variance is an upper bound "
            "and the attainable maximum depends on the value distribution. A selection rule also needs the upper "
            "tail of that distribution and its permitted actions. Multistage FK resampling has its own envelope.")
    doc.add("")
    doc.fact(source,["core.instances","core.max_abs_error","extended.instances","extended.max_abs_error"],
             lambda n,err,m,other:f"Exact checks used {n} core instances and {m} extended instances. "
             f"The maximum absolute discrepancies were {display(err)} and {display(other)}, respectively. "
             +doc.cite(source,"Exact checks and counterexamples"))


def extension_table(doc):
    name="gates/G1_extension_accounting.json"
    if not (ANALYSIS/name).is_file():return
    _,data=doc.source(name)
    doc.add("| Cell | Original units | Added, planned / sealed | Extra allowance | Booked with retry reserve | Settled / unsettled debit | Unused allowance |")
    doc.add("|---|---:|---:|---:|---:|---:|---:|")
    for i in range(len(data["cells"])):
        keys=[f"cells.{i}.{key}" for key in ("cell","work_unit","parent_n","planned_new","sealed_new","allowed_extra_work",
              "booked_worst_including_retry_reserve","settled_debit","unsettled_debit","unused_allowance")]
        doc.fact(name,keys,lambda cell,unit,initial,nplan,done,limit,booked,paid,uncertain,unused:
                 f"| {cell} · {unit} | {initial} | {nplan} / {done} | {limit} | {booked} | {paid} / {uncertain} | {unused} |")
    doc.add("")
    low=min(range(len(data["cells"])),key=lambda i:data["cells"][i]["charged_fraction"])
    high=max(range(len(data["cells"])),key=lambda i:data["cells"][i]["charged_fraction"])
    keys=[f"cells.{i}.{k}" for i in (low,high) for k in ("cell","charged_fraction")]
    doc.fact(name,keys,lambda a,lo,b,hi:f"Charged extra work ranged from {lo:.1%} of the original bank on {a} "
             f"to {hi:.1%} on {b}. Eligibility followed primary precision. Membership and worst-case costs "
             "were fixed before generation, and every original observation remains in the combined estimate. "
             "The verdict applies to the attained cohorts. "+doc.cite(name,"Per-bank extension accounting"))
