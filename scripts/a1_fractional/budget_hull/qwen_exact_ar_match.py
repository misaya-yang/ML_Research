#!/usr/bin/env python3
"""Paired free-running exact Qwen policies, absorbing whole-request abstention."""
from argparse import ArgumentParser
from importlib import import_module
import json
from math import isfinite
from pathlib import Path
import os,random,sys,time
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'Claude_worksapce/A_STAR_Long/calm_quality'))
from qwen_ar_logit_collect import GPUFIFOOracle,Cutoff,put,digest,stable,MODEL,REVISION
from collision_power import sample_collision
from fractional_power import sample_old
B=32
ARMS={'wald':sample_collision,'cftp_mendo':sample_old}

class WallCutoff(Exception):
    pass

def draw_token(oracle, sampler, rng, alpha, check_wall):
    try:
        check_wall()
        x=int(sampler(oracle,rng,alpha))
        check_wall()
    except WallCutoff:
        return None,'wall_deadline'
    except Cutoff:
        return None,'raw_deadline'
    return x,'complete'
def available(total,spent,remaining,token_cap):
    return max(0,min(token_cap,(total-spent)//B*B-(remaining-1)*B))
def play(model,tokenizer,torch,row,arm,a):
    ids=tokenizer(row['prompt'],add_special_tokens=True,truncation=False)['input_ids']
    out=[]; details=[]; paid=0; logical=0; check_s=0.; tok_n=len(ids)
    start=time.monotonic();status='complete'; total_budget=a.raw
    def check_wall():
        if time.monotonic()-start-check_s>=a.seconds:
            raise WallCutoff
    for t in range(a.horizon):
        alloc=available(total_budget,paid,a.horizon-t,a.per_token)
        if time.monotonic()-start-check_s>=a.seconds:status='wall_deadline';break
        if alloc<B:status='raw_deadline';break
        tokens=torch.tensor([ids],dtype=torch.long,device='cuda')
        with torch.inference_mode():
            logits=model(**{'input_ids':tokens,'use_cache':False}).logits[0,-1,:].float()
            p=torch.softmax(logits,dim=-1)
        torch.cuda.synchronize()  # Prefill must finish before the next deadline check.
        g=torch.Generator(device='cuda');g.manual_seed(stable('exact-ar-match-v1',row['id'],t,'raw'))
        rng=random.Random(stable('exact-ar-match-v1',row['id'],t,arm,'internal'))
        oracle=GPUFIFOOracle(p,g,torch,cap=alloc,prefetch=B,check_batch=check_wall)
        x,status=draw_token(oracle,ARMS[arm],rng,a.alpha,check_wall)
        paid+=oracle.committed;logical+=oracle.used
        if x is None:
            details.append(dict(step=t,physical=oracle.committed,logical=oracle.used,delivered=False))
            break
        # Evaluation only, explicitly excluded from the reported policy clock.
        score0=time.monotonic()
        with torch.inference_mode():
            z=logits.double()
            q_log=float((float(a.alpha)*z[x]-torch.logsumexp(float(a.alpha)*z,dim=0)).item())
            p_log=float((z[x]-torch.logsumexp(z,dim=0)).item())
        check_s+=time.monotonic()-score0
        details.append(dict(step=t,physical=oracle.committed,logical=oracle.used,delivered=True,log_p=p_log,log_q=q_log))
        ids.append(x);out.append(x)
    elapsed=time.monotonic()-start
    assert paid<=a.raw and all(x['physical']%B==0 for x in details)
    return dict(id=row['id'],arm=arm,status=status,complete=len(out)==a.horizon,exact_prefix_tokens=len(out),input_tokens=tok_n,
                physical=paid,logical=logical,online_elapsed_s=max(0.,elapsed-check_s),eval_elapsed_s=check_s,
                observed_end_to_end_s=elapsed,steps=details,token_ids=out)
def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--panel',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--horizon',type=int,default=32);p.add_argument('--alpha',default='2.75')
    p.add_argument('--raw',type=int,default=16384);p.add_argument('--per-token',type=int,default=640)
    p.add_argument('--seconds',type=float,default=60.);a=p.parse_args()
    if not 0<a.horizon or a.raw<B*a.horizon or a.raw%B or a.per_token<B or a.per_token%B or not isfinite(a.seconds) or a.seconds<=0:
        p.error('invalid raw/token/clock budget')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    torch=import_module('torch');from transformers import AutoTokenizer,AutoModelForCausalLM
    if not torch.cuda.is_available() or 'A100' not in torch.cuda.get_device_name(0) or torch.cuda.mem_get_info()[0]<6144*2**20:
        raise RuntimeError('need existing A100 with sufficient headroom')
    raw=a.panel.read_bytes(); rows=[json.loads(l) for l in raw.splitlines() if l.strip()]
    if not rows or len({x['id'] for x in rows})!=len(rows) or len({digest(x['prompt'].encode()) for x in rows})!=len(rows) or any(not x['prompt'].strip() for x in rows):
        raise ValueError('panel IDs and prompts must be unique')
    a.out.mkdir(parents=True,exist_ok=True)
    spec=dict(panel_sha256=digest(raw),script_sha256=digest(Path(__file__).read_bytes()),model=MODEL,revision=REVISION,torch=torch.__version__,
              prefetch=B,alpha=a.alpha,horizon=a.horizon,raw=a.raw,per_token=a.per_token,seconds=a.seconds,arms=list(ARMS),fixed_horizon_ignore_eos=True)
    spec['oracle_sha256']=digest((HERE/'qwen_ar_logit_collect.py').read_bytes())
    put(a.out/'protocol.json',(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(dict(event='run_start',pid=os.getpid())),file=sys.stderr,flush=True)
    tok=AutoTokenizer.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
    net=AutoModelForCausalLM.from_pretrained(MODEL,revision=REVISION,local_files_only=True,torch_dtype=torch.bfloat16).cuda().eval()
    rows_out=[]
    for r in rows:
        order=list(ARMS);random.Random(stable('order',r['id'])).shuffle(order)
        for arm in order:
            f=a.out/f"{digest(str(r['id']).encode())[:16]}-{arm}.json"
            if not f.exists():put(f,(json.dumps(play(net,tok,torch,r,arm,a))+'\n').encode())
            rows_out.append(json.loads(f.read_text()))
        print(json.dumps(dict(context_id=r['id'],paired_rows=len(rows_out))),flush=True)
    result=dict(rows=len(rows_out),counts={arm:sum(x['complete'] for x in rows_out if x['arm']==arm) for arm in ARMS},gpu=torch.cuda.get_device_name(0))
    put(a.out/'summary.json',(json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result),flush=True)
if __name__=='__main__':main()
