"""Real A100 benchmark; --out MUST be durable. No synthetic fallback."""
from pathlib import Path
import argparse, collections, hashlib, json, os, random, sys, time, urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from protocol import *
from fractional_power import sample_old, sample_reject, sample_new
from calibrated_power import sample_calibrated
ARUN={'cftp_mendo':sample_old,'direct':sample_reject,'joint':sample_new,'calibrated':sample_calibrated}
CODE_REV='0249935517df77466a0ef76e33e5a8f18e3fd90a'
FILES=['configuration_autoencoder.py','modeling_autoencoder.py','configuration_calm.py','modeling_calm.py','modeling_energy.py']
MODEL='cccczshao/CALM-L'
AE='cccczshao/CALM-Autoencoder'
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def model_setup(out):
    import torch, transformers
    from huggingface_hub import HfApi,snapshot_download
    if not torch.cuda.is_available() or 'A100' not in torch.cuda.get_device_name(0):raise RuntimeError('Dedicated A100 required')
    if transformers.__version__!='4.43.0':raise RuntimeError('Use transformers==4.43.0')
    manifest=out/'manifest.json'
    old=json.loads(manifest.read_text()) if manifest.exists() else None
    src=Path('/content/a1-frac-calm-v1')/CODE_REV
    sd=src/'models';sd.mkdir(exist_ok=True,parents=True);(sd/'__init__.py').touch()
    for f in FILES:
        if not (sd/f).exists():
            raw=urllib.request.urlopen(f'https://raw.githubusercontent.com/shaochenze/calm/{CODE_REV}/models/{f}',timeout=25).read()
            (sd/f).write_bytes(raw)
    sys.path.insert(0,str(src))
    from models.configuration_calm import CALMConfig
    from models.modeling_energy import EnergyTransformer
    from transformers import AutoTokenizer
    revs={k:old['weights'][k] if old else HfApi().model_info(k).sha for k in (MODEL,AE)}
    # Pin the autoencoder path too: CALM's __init__ internally calls from_pretrained.
    paths={k:snapshot_download(k,revision=v,allow_patterns=['*.json','*.model','*.safetensors','*.bin','*.txt']) for k,v in revs.items()}
    tk=AutoTokenizer.from_pretrained(paths[MODEL],local_files_only=True)
    if tk.pad_token is None: tk.add_special_tokens({'pad_token':'<|pad|>'})
    cfg=CALMConfig.from_pretrained(paths[MODEL]);cfg.ae_path=paths[AE];cfg.vocab_size=len(tk);cfg._attn_implementation='sdpa'
    model=EnergyTransformer.from_pretrained(paths[MODEL],config=cfg,torch_dtype=torch.bfloat16).to('cuda').eval()
    model.ae_model.to(device='cuda',dtype=torch.bfloat16)
    sign=dict(version=1,weights=revs,source_revision=CODE_REV,source_files={f:digest(sd/f) for f in FILES},torch=torch.__version__,
       transformers=transformers.__version__,cuda=torch.version.cuda,gpu=torch.cuda.get_device_name(0),
       local_code={f:digest(HERE/f) for f in ['protocol.py','runner.py','contexts.json']},
       algorithms={f:digest(Path(__file__).resolve().parent.parent/f) for f in ['fractional_power.py','calibrated_power.py']},
       alpha=ALPHA,micro=MICRO,prefetch=list(PREFETCH),tau_s=TAU)
    if old and sign!=old: raise RuntimeError('Resume refused: hardware, code or weights differ')
    if not old: atomic(manifest,sign)
    torch.cuda.synchronize();print('CALM_READY '+json.dumps({'gpu':sign['gpu'],'weights':revs,'code':CODE_REV}),flush=True)
    return model,tk,sign

def context_gen(m,tk,p):
    import torch
    with torch.inference_mode():
        ids=tk(p,return_tensors='pt').input_ids.to('cuda');raw=ids.tolist()[0]; ps=m.patch_size
        if ids.shape[1]%ps:
            ids=torch.cat([ids,torch.full((1,ps-ids.shape[1]%ps),m.padding_idx,dtype=ids.dtype,device=ids.device)],dim=1)
        embeds=m.embed_proj(m.transformer.embed_tokens(ids).reshape(1,ids.shape[1]//ps,-1))
        h=m.transformer(inputs_embeds=embeds,use_cache=True)[0][:,-1,:].unsqueeze(1).contiguous()
    @torch.inference_mode()
    def batch(n):
        assert n%MICRO==0
        chunks=[]
        for _ in range(n//MICRO):
            latent=m.generative_head.sample(h.expand(1,MICRO,-1))
            chunks.append(m.ae_model.decoder(latent).argmax(dim=-1).reshape(MICRO,ps))
        return [tuple(a) for a in torch.cat(chunks).cpu().tolist()]
    return batch,hashlib.sha256(json.dumps(raw).encode()).hexdigest()
def metrics(xs):
    n=len(xs);p=sorted((x/n for x in collections.Counter(xs).values()),reverse=True)
    z=lambda s:sum(x**s for x in p)
    vals=dict(n=n,unique=len(p),raw1=p[0],raw2=sum(p[:2]),powered2=sum(x**2.75 for x in p[:2])/z(2.75),Gamma=math.sqrt(z(2))/z(1.75))
    vals['screen']=vals['raw1']<=.3 and vals['raw2']<=.4 and vals['powered2']>=.8
    return vals
def run_trial(c,gen,ctx_hash):
    import torch
    rs=seed('internal',c['stage'],c['idx'],c['rep'],c['arm']);gs=seed('torch',c['stage'],c['idx'],c['rep'])
    rng=random.Random(rs);torch.manual_seed(gs);torch.cuda.synchronize()
    t=time.perf_counter(); o=Oracle(gen,c['b'])
    # Set exactly one common time origin (excludes model setup, per-context and one warmup batch).
    o.deadline=t+TAU;done=False;label=None
    try:
        label=ARUN[c['arm']](o,rng,ALPHA)
        torch.cuda.synchronize();done=time.perf_counter()<o.deadline
    except Deadline: torch.cuda.synchronize()
    end=time.perf_counter()-t
    return dict(c,id=cell_id(c),status='complete' if done else 'right_censored',done=done,elapsed_s=end,
      rmst_observation_s=min(end,TAU) if done else TAU,deadline_s=TAU,
      logical=o.logical,physical=o.physical,unused=o.physical-o.logical,forwards=o.forwards,bursts=o.bursts,
      output=list(label) if done else None,source_seed=gs,algorithm_seed=rs,prompt_token_sha=ctx_hash)
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--through',choices=['canary','dev','holdout'],default='holdout');a=p.parse_args()
    if not str(a.out.resolve()).startswith('/content/drive/MyDrive/'): raise ValueError('A mounted durable Drive output is mandatory')
    if not Path('/content/drive/MyDrive').is_dir() or not os.path.ismount('/content/drive'): raise RuntimeError('Google Drive mount absent; refusing volatile run')
    a.out.mkdir(exist_ok=True,parents=True);m,tk,sign=model_setup(a.out)
    import torch
    choices=None
    for stage in ['canary','dev','holdout']:
        trialrows=[]; cur_idx=-1
        for c in plan(stage,choices):
            dest=a.out/'cells'/(cell_id(c)+'.json')
            if dest.exists():
                row=json.loads(dest.read_text());assert row['id']==cell_id(c)
            else:
                if cur_idx!=c['idx']:
                    cur_idx=c['idx'];gen,ch=context_gen(m,tk,CTX[stage][cur_idx]);gen(MICRO);torch.cuda.synchronize()
                    if stage=='holdout':
                        fp=a.out/'populations'/f'{cur_idx:02d}.json'
                        if not fp.exists():
                            torch.manual_seed(seed('population',cur_idx))
                            t=time.perf_counter()
                            raw=[x for _ in range(32) for x in gen(MICRO)]
                            atomic(fp,dict(context=cur_idx,hash=ch,descriptive_only=True,all=metrics(raw),
                                 halves=[metrics(raw[:2048]),metrics(raw[2048:])],sec=time.perf_counter()-t,
                                 counts={','.join(map(str,k)):v for k,v in collections.Counter(raw).items()}))
                row=run_trial(c,gen,ch);atomic(dest,row)
                receipt={k:v for k,v in row.items() if k!='output'}
                print('A2_CELL '+json.dumps(receipt,separators=(',',':')),flush=True)
            trialrows.append(row)
        assert len(trialrows)==len(plan(stage,choices))
        print('A2_STAGE_DONE',stage,'delivered',sum(row['done'] for row in trialrows),'of',len(trialrows),flush=True)
        if stage=='canary' and not any(r['done'] for r in trialrows):
            print('A2_STOP all eight canaries censored; heldout unopened',flush=True);break
        if stage=='dev':
            choices=options(trialrows);atomic(a.out/'tuning.json',choices)
        if stage==a.through:break
if __name__=='__main__':main()
