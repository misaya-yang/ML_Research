"""Independent-noise DDIM banks. Step zero precedes both initial noise and every NFE."""
import argparse
import json
from pathlib import Path
import time

from bank_common import (append_problem,digest,extend_from_seal,guard,load_manifest,recover,
                         reserve_extension_work,run_folder,seed_for,settle_extension_work)


class Chain:
    def __init__(self,m):
        import torch
        from diffusers import DDIMScheduler, DDPMScheduler, UNet2DModel
        from test2_features import FEATS,feats
        self.torch = torch
        self.features,self.names = feats,FEATS
        self.m = m
        assert torch.backends.mps.is_available()
        torch.set_num_threads(4)
        self.model = UNet2DModel.from_pretrained(m["model_path"],use_safetensors=True,local_files_only=True,
                                                 low_cpu_mem_usage=False).to("mps").eval()
        cfg = DDPMScheduler.from_pretrained(m["scheduler_path"],local_files_only=True).config
        self.scheduler = DDIMScheduler.from_config(cfg,timestep_spacing=m["sampler"]["timestep_spacing"])
        self.scheduler.set_timesteps(m["cap"])
        self.ts = list(map(int,self.scheduler.timesteps))
        assert len(self.ts)==m["cap"] and self.scheduler.config.prediction_type=="epsilon"
        self.size = int(self.model.config.sample_size)
        self.run_id = run_folder().name

    def rollout(self,pids,kind,step,lanes,bases=None,keep=()):
        torch = self.torch
        seeds = [seed_for(self.run_id,p,kind,step,j) for p,j in zip(pids,lanes,strict=True)]
        assert len(set(seeds)) == len(seeds)
        generators = [torch.Generator(device="cpu").manual_seed(s) for s in seeds]
        def noise():
            return torch.stack([torch.randn(3,self.size,self.size,generator=g,dtype=torch.float32)
                                for g in generators]).to("mps")
        tic = time.monotonic()
        if bases is None:
            assert step==0
            x = noise()
        else:
            assert step>0 and len(bases)==len(pids)
            x = torch.stack(bases)
        saved = {}
        for j in range(step,len(self.ts)):
            if j in keep and j>0:
                saved[j] = x.clone()
            t = self.ts[j]
            pred = self.model(x,t).sample
            x = self.scheduler.step(pred,t,x,eta=self.m["sampler"]["eta"],variance_noise=noise(),
                                    use_clipped_model_output=self.m["sampler"]["use_clipped_model_output"]).prev_sample
        f = self.features(x)
        assert torch.isfinite(f).all().item()
        features = f.cpu().tolist()
        torch.mps.synchronize()
        elapsed = time.monotonic()-tic
        rows = []
        for p,lane,vals,seed in zip(pids,lanes,features,seeds,strict=True):
            values = dict(zip(self.names,vals,strict=True))
            if self.m["cell"] == "D2":
                values = {"mean_lum":values["mean_lum"]}
            events = None if self.m["purpose"]=="calibration" else {
                key:int(values[e["feature"]]>e["threshold"]) for key,e in self.m["events"].items()}
            rows.append(dict(root_id=p,step=step,kind=kind,cont_id=lane,seed=seed,features=values,events=events,
                             nfe_spent=len(self.ts)-step,nfe_total=len(self.ts),wall_s_share=elapsed/len(pids),
                             sampler_hash=self.m["sampler_hash"],grader_hash=self.m["event_hash"]))
        return rows,saved

    def block(self,pids):
        m = self.m
        base,saved = self.rollout(pids,"base",0,[-1]*len(pids),keep=m["depths"])
        rows = {p:[r] for p,r in zip(pids,base,strict=True)}
        for step in m["depths"]:
            pairs = [(i,j) for i in range(len(pids)) for j in range(m["K"])]
            for lo in range(0,len(pairs),m["max_batch"]):
                batch = pairs[lo:lo+m["max_batch"]]
                selected = [pids[i] for i,j in batch]
                prefix = [saved[step][i] for i,j in batch] if step else None
                r,_ = self.rollout(selected,"cont" if step else "fresh",step,[j for i,j in batch],prefix)
                for p,v in zip(selected,r,strict=True):
                    rows[p].append(v)
        return rows


def main():
    import torch
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",required=True,type=Path)
    p.add_argument("--resume",action="store_true")
    a=p.parse_args()
    m=load_manifest(a.manifest)
    assert m["cell"] in ("D1","D2") and m["B"]==1 and m["sampler"]["eta"]==1
    assert guard.sha256_file(guard.WS/"src/test2_features.py")==m["features_sha"]
    assert digest(m["events"])==m["event_hash"] and digest(m["sampler"])==m["sampler_hash"]
    for key,path in [("weights_sha",Path(m["model_path"])/"diffusion_pytorch_model.safetensors"),
                     ("config_sha",Path(m["model_path"])/"config.json"),
                     ("scheduler_sha",Path(m["scheduler_path"])/"scheduler_config.json")]:
        assert guard.sha256_file(path)==m["sampler"][key]
    assert m["depths"]==sorted(set(m["depths"])) and all(0<=v<m["cap"] for v in m["depths"])
    assert m["rows_per_problem"]==1+m["K"]*len(m["depths"])
    ids=m["problem_ids"]
    assert m["expect_rows"]==len(ids)*m["rows_per_problem"]
    sha=guard.sha256_file(a.manifest)
    out=run_folder()/"rows.jsonl"
    start=recover(out,ids,m["rows_per_problem"],sha,a.resume)
    start=extend_from_seal(out,start,m,sha)
    with torch.inference_mode(),out.open("a") as f:
        chain=Chain(m)
        for i in range(start,len(ids),m["block_size"]):
            pids=ids[i:i+m["block_size"]]
            ticket=reserve_extension_work(m,pids)
            results=chain.block(pids)
            for pid in pids:
                append_problem(f,results[pid],m,sha,pid)
                settle_extension_work(ticket,f,results[pid],m)
            print(json.dumps(dict(completed=i+len(pids),total=len(ids))),flush=True)


if __name__=="__main__":
    main()
