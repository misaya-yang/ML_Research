"""Real CALM from frozen source/weights; no fallback from CUDA to mock."""
from pathlib import Path
import hashlib,json,os,sys,time,subprocess,urllib.request
from protocol import sha,canonical,store,load,MICRO,seed

MODEL_NAMES={'L':'cccczshao/CALM-L','XL':'cccczshao/CALM-XL'}
AE='cccczshao/CALM-Autoencoder'
REVS={'L':'95a52d74ee413e353bb2431a0bcdd07330a60726','XL':'c02d00a9b6fd20cff9dd544de85b186581c8201b','AE':'615a8d00f37f3aebb34e43271d7b61f171bd0c56'}
CODE_REV='0249935517df77466a0ef76e33e5a8f18e3fd90a'
SOURCES={
'configuration_autoencoder.py':'16296d8f92f348a9e4a24003ac48a53241e06899a5e6b8ca40d97787a0cb49e2',
'configuration_calm.py':'07d4c59e2e8a88242e5696106c4cb880199fd30743619b04bb8dd58037df898d',
'modeling_autoencoder.py':'20938af83b0ed9f1de1d73f40f3cb43b96d91d81d6bb74beac8483f4c4ef5832',
'modeling_calm.py':'7aad4354215c8e664110b40ab896f6a0e2ad557362dbb2ce0a35723d3585e534',
'modeling_energy.py':'90c19e9f695612a9b5cf55e085a57c797e4aa4739369638c4fb9aa9859487624'}
def prepare(out,model):
    from huggingface_hub import HfApi,snapshot_download
    out=Path(out); fname=out/'weights-lock.json'
    if fname.exists():
        w=load(fname)
        if w['model']!=model:raise ValueError('model lock mismatch')
    else:
        # Only the XL revision is discovered; lock it durably BEFORE any timed cell.
        rev=REVS[model] if model in REVS else HfApi().model_info(MODEL_NAMES[model]).sha
        if not rev or len(rev)!=40:raise ValueError('expected exact HF commit')
        w={'model':model,'weights':{MODEL_NAMES[model]:rev,AE:REVS['AE']}}
        store(fname,w)
    root=Path(os.environ.get('A2_CALM_SOURCE_CACHE','/content/a2-pinned-calm'))/CODE_REV
    sd=root/'models';sd.mkdir(exist_ok=True,parents=True);(sd/'__init__.py').touch()
    for f,h in SOURCES.items():
        p=sd/f
        if not p.exists() or sha(p.read_bytes())!=h:
            blob=urllib.request.urlopen(f'https://raw.githubusercontent.com/shaochenze/calm/{CODE_REV}/models/{f}',timeout=45).read()
            if sha(blob)!=h:raise RuntimeError(f'Upstream SHA changed: {f}')
            tmp=sd/(f+'.'+str(os.getpid())+'.temp'); tmp.write_bytes(blob);tmp.replace(p)
    paths={k:snapshot_download(k,revision=v,allow_patterns=['*.json','*.model','*.safetensors','*.bin','*.txt']) for k,v in w['weights'].items()}
    return w,root,paths

class Real:
    def __init__(self,out,model):
        import torch,transformers
        if transformers.__version__!='4.43.0':raise RuntimeError('Need transformers==4.43.0 in a dedicated environment')
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():raise RuntimeError('CUDA/BF16 absent (no mock fallback)')
        prop=torch.cuda.get_device_properties(0)
        if not ('A100' in prop.name or 'RTX PRO 6000' in prop.name.upper() or 'G4' in prop.name.upper()):
            raise RuntimeError(f'Unsupported accelerator: {prop.name}. This bundle is for dedicated A100/G4.')
        w,src,paths=prepare(out,model)
        self.t=torch;sys.path.insert(0,str(src))
        from models.configuration_calm import CALMConfig
        from models.modeling_energy import EnergyTransformer
        from transformers import AutoTokenizer
        name=MODEL_NAMES[model];base=paths[name]
        tk=AutoTokenizer.from_pretrained(base,local_files_only=True)
        if tk.pad_token is None: tk.add_special_tokens({'pad_token':'<|pad|>'})
        cfg=CALMConfig.from_pretrained(base);cfg.ae_path=paths[AE];cfg.vocab_size=len(tk);cfg._attn_implementation='sdpa'
        m=EnergyTransformer.from_pretrained(base,config=cfg,torch_dtype=torch.bfloat16).to('cuda').eval()
        m.ae_model.to(device='cuda',dtype=torch.bfloat16);self.m=m;self.tk=tk
        driver,uuid=subprocess.check_output(['nvidia-smi','--query-gpu=driver_version,uuid','--format=csv,noheader','-i','0'],text=True).strip().split(', ')
        self.hardware={'gpu':prop.name,'memory_bytes':prop.total_memory,'capability':list(torch.cuda.get_device_capability()),'driver':driver,'torch':str(torch.__version__),'cuda':torch.version.cuda,'transformers':transformers.__version__,'weights':w['weights'],'source_rev':CODE_REV,'source_sha':SOURCES,'dtype':'bfloat16','sdpa':True}
        self.runtime_id=sha((Path('/proc/sys/kernel/random/boot_id').read_text().strip()+'|'+uuid).encode())
        self.clock=time.perf_counter
        self.sync();print('CALM_READY',name,prop.name,json.dumps(w['weights']),flush=True)
    def sync(self):self.t.cuda.synchronize()
    def reset(self,g):self.t.manual_seed(g);self.sync()
    def context(self,p):
        t=self.t;m=self.m
        with t.inference_mode():
            ids=self.tk(p,return_tensors='pt').input_ids.to('cuda');raw=ids.tolist()[0];ps=m.patch_size
            if ids.shape[1]%ps:
                ids=t.cat([ids,t.full((1,ps-ids.shape[1]%ps),m.padding_idx,dtype=ids.dtype,device=ids.device)],dim=1)
            em=m.embed_proj(m.transformer.embed_tokens(ids).reshape(1,ids.shape[1]//ps,-1))
            self.h=m.transformer(inputs_embeds=em,use_cache=True)[0][:,-1,:].unsqueeze(1).contiguous()
        self.sync()
        return {'token_sha':sha(canonical(raw)),'tokens':len(raw),'pad':(-len(raw))%m.patch_size}
    def batch(self,n):
        if n<=0 or n%MICRO:raise ValueError('physical microbatch mismatch')
        t=self.t;m=self.m
        with t.inference_mode():
            blocks=[]
            for _ in range(n//MICRO):
                latent=m.generative_head.sample(self.h.expand(1,MICRO,-1))
                blocks.append(m.ae_model.decoder(latent).argmax(dim=-1).reshape(MICRO,m.patch_size))
            # D2H synchronizes all kernels; tuples are the chunk labels for all arms.
            return [tuple(x) for x in t.cat(blocks).cpu().tolist()]

    def words(self, patches):
        from dataset import visible_word
        # Decode the whole patch, not individual token strings: byte-BPE may
        # split a UTF-8 character across tokens. EOS is a terminal boundary.
        e=self.tk.eos_token_id;pad=self.m.padding_idx;special=set(self.tk.all_special_ids)
        ids=[]; flags=[]
        for patch in patches:
            head=[]; ended=False; invalid=False
            for x in patch:
                if x==e:
                    ended=True;break
                if x==pad or x in special:
                    invalid=True;break
                head.append(x)
            ids.append(head);flags.append((ended,invalid))
        texts=self.tk.batch_decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        return [None if bad else visible_word(text,closed_by_eos=eos)
                for text,(eos,bad) in zip(texts,flags)]

class Mock:
    """Deterministic virtual clock with many suffixes for one equally meaningful word."""
    def __init__(self,model):
        import random
        self.hardware={'gpu':'MOCK_NO_GPU','weights':{},'mock_clock':'virtual-action-v1'}
        self.runtime_id='offline-mock';self.rng=random.Random(1);self.now=0.;self.gold=1
    def sync(self):pass
    def clock(self):return self.now
    def reset(self,g):self.rng.seed(g)
    def context(self,p):
        self.gold=int(p.rsplit(' ',1)[-1])
        self.now+=0.012
        return {'token_sha':sha(p.encode()),'tokens':44,'pad':0}
    def batch(self,n):
        if n<=0 or n%MICRO:raise ValueError('mock microbatch mismatch')
        self.now+=0.026*n/MICRO+0.006
        rows=[]
        for _ in range(n):
            u=self.rng.random()
            g=self.gold
            if u < .07: x=(0,0,0,0)
            elif u < .45: x=(g,self.rng.randrange(50),2,3)
            elif u < .67: x=(1+g%5,100,2,3)
            else: x=(2+g%5,self.rng.randrange(100),2,3)
            rows.append(x)
        return rows
    def words(self, patches):
        from dataset import MOCK_WORDS
        return [MOCK_WORDS[x[0]-1] if 1<=x[0]<=len(MOCK_WORDS) else None for x in patches]
