"""Coupled, importance-weighted and multistage FK reference populations under one DDIM kernel."""
import argparse
import json
from pathlib import Path
import time

from bank_common import append_problem,digest,guard,load_manifest,recover,run_folder,seed_for
from diffusion_bank import Chain


def one_population(chain,pids,config):
    torch=chain.torch;m=chain.m
    n=config["lanes"];arm=config["arm"];target=config["event"]
    spec=m["events"][target]
    # Calibrations use common transition and resampling streams across strengths.
    # In production, each arm/configuration has its own independent run-domain key.
    domain=("paired_dev_lambda",n,target) if m["purpose"]=="lambda_calibration" else (config["id"],)
    groupseeds=[seed_for(chain.run_id,p,*domain) for p in pids]
    seeds=[[seed_for(k,"noise",j) for j in range(n)] for k in groupseeds]
    gens=[[torch.Generator(device="cpu").manual_seed(k) for k in group] for group in seeds]
    resampling=[torch.Generator(device="cpu").manual_seed(seed_for(k,"resampling")) for k in groupseeds]
    def noise(paired):
        items=[]
        for group in gens:
            if paired:
                assert n==2
                z=torch.randn(3,chain.size,chain.size,generator=group[0],dtype=torch.float32)
                items.extend([z,-z])
            else:
                items.extend(torch.randn(3,chain.size,chain.size,generator=g,dtype=torch.float32) for g in group)
        return torch.stack(items).to("mps")
    def soft_reward(img):
        features=chain.features(img)
        raw=features[:,chain.names.index(spec["feature"])]
        return torch.sigmoid((raw-spec["threshold"])/spec["soft_scale"])
    tic=time.monotonic()
    d=config.get("depth",0);lam=config.get("lambda",0.)
    x=noise(arm=="antithetic" and d>0)
    parents=[{} for p in pids]
    for j,t in enumerate(chain.ts):
        eps=chain.model(x,t).sample
        if arm=="fk" and j in config["resample_steps"]:
            ab=float(chain.scheduler.alphas_cumprod[t])
            x0=((x-(1-ab)**.5*eps)/ab**.5).clamp(-1,1)
            log_w=(lam*soft_reward(x0)).reshape(len(pids),n).cpu().to(torch.float64)
            probs=torch.softmax(log_w,dim=1)
            assert torch.isfinite(probs).all().item()
            order=[]
            for i,g in enumerate(resampling):
                indices=torch.multinomial(probs[i],n,replacement=True,generator=g).tolist()
                order.extend(i*n+k for k in indices)
                parents[i][str(j)]=dict(indices=indices,probabilities=probs[i].tolist())
            selected=torch.tensor(order,device="mps",dtype=torch.long)
            # Parents already paid one UNet evaluation each for their potential.
            # Reuse the chosen parents' predictions to advance the frozen transition.
            x=x.index_select(0,selected)
            eps=eps.index_select(0,selected)
        z=noise(arm=="antithetic" and j<d)
        x=chain.scheduler.step(eps,t,x,eta=1.,variance_noise=z,
                               use_clipped_model_output=m["sampler"]["use_clipped_model_output"]).prev_sample
    vals=chain.features(x)
    assert torch.isfinite(vals).all().item()
    features=vals.cpu().tolist()
    torch.mps.synchronize()
    elapsed=time.monotonic()-tic
    result={p:[] for p in pids}
    for i,p in enumerate(pids):
        for lane in range(n):
            feature=dict(zip(chain.names,features[i*n+lane],strict=True))
            events={k:int(feature[e["feature"]]>e["threshold"]) for k,e in m["events"].items()}
            result[p].append(dict(root_id=p,kind="live_lane",configuration=config["id"],arm=arm,lane=lane,
                width=n,seed=seeds[i][lane],group_seed=groupseeds[i],events=events,features=feature,nfe_spent=len(chain.ts),
                nfe_total=len(chain.ts),parents=parents[i] if lane==0 else None,
                target=target,wall_s_share=elapsed/(len(pids)*n),sampler_hash=m["sampler_hash"],grader_hash=m["event_hash"]))
    return result


def main():
    import torch
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",required=True,type=Path);parser.add_argument("--resume",action="store_true")
    a=parser.parse_args();m=load_manifest(a.manifest)
    assert m["cell"]=="D1" and m["purpose"] in {"lambda_calibration","live"}
    assert (m["purpose"]=="live" and m["split"]=="test") or (m["purpose"]!="live" and m["split"]=="dev")
    assert guard.sha256_file(guard.WS/"src/test2_features.py")==m["features_sha"]
    assert digest(m["events"])==m["event_hash"] and digest(m["sampler"])==m["sampler_hash"]
    for k,p in [("weights_sha",Path(m["model_path"])/"diffusion_pytorch_model.safetensors"),
                ("config_sha",Path(m["model_path"])/"config.json"),
                ("scheduler_sha",Path(m["scheduler_path"])/"scheduler_config.json")]:
        assert guard.sha256_file(p)==m["sampler"][k]
    if m["split"]=="test": assert guard.require_prediction_freeze()==m["freeze_sha256"]
    ids=m["problem_ids"];sha=guard.sha256_file(a.manifest);out=run_folder()/"rows.jsonl"
    assert m["rows_per_problem"]==sum(c["lanes"] for c in m["configurations"])
    assert len(ids)*m["rows_per_problem"]==m["expect_rows"]
    start=recover(out,ids,m["rows_per_problem"],sha,a.resume)
    with torch.inference_mode(),out.open("a") as f:
        chain=Chain(m)
        for i in range(start,len(ids),m["block_size"]):
            pids=ids[i:i+m["block_size"]];combined={p:[] for p in pids}
            for config in m["configurations"]:
                assert len(pids)*config["lanes"]<=m["max_batch"]
                block=one_population(chain,pids,config)
                for p in pids: combined[p].extend(block[p])
            for p in pids: append_problem(f,combined[p],m,sha,p)
            print(json.dumps(dict(completed=i+len(pids),total=len(ids))),flush=True)


if __name__=="__main__":
    main()
