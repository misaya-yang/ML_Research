import argparse,hashlib,json,math,os,random,subprocess,time,traceback
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from statistics import mean

P=Path
ROOT=P('/content/xl80-paper-20261205')
RULE='xl80-tail-frontier-20261205-v1'
CAPS=(65536,131072)
ALL_APPROX=('factorial','jackknife','factorial_split4','paid_switch')
MAIN=('image_fallback','prechecked_fallback')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    f=p.with_name(p.name+f'.{os.getpid()}.tmp')
    with f.open('w') as out:
        json.dump(x,out,sort_keys=True,allow_nan=False);out.flush();os.fsync(out.fileno())
    f.replace(p)
def freeze(source=P('/content/p4_general')):
    used=read(source/'used_contexts.json'); prior=ROOT/'inputs'
    prompts={q.rstrip() for q in used['prompts'] if isinstance(q,str)}; ids=set(used['ids'])
    def add(x):
        if isinstance(x,dict):
            if isinstance(x.get('prompt'),str):prompts.add(x['prompt'].rstrip())
            if isinstance(x.get('id'),str):ids.add(x['id'])
            for v in x.values():
                if isinstance(v,(list,dict)):add(v)
        elif isinstance(x,list):
            for v in x:add(v)
    add(read(source/'panel.json'))
    for name in ('tilt_panel.json','iclr_headtohead.panel.json','dev.json'):
        add(read(prior/name))
    rows=[]
    for i,line in enumerate((source/'lambada_test.jsonl').read_text().splitlines()):
        raw=json.loads(line)['text'].rstrip(); parts=raw.rsplit(None,1)
        k=f'lambada-{i:05d}'
        if len(parts)!=2 or len(parts[0])<100 or k in ids or raw in prompts or parts[0] in prompts:continue
        rank=hashlib.sha256(f'{RULE}/{k}'.encode()).hexdigest()
        rows.append((rank,k,parts[0]))
    rows.sort()
    assert len(set(x[2] for x in rows[:129]))==129
    return {'rule':RULE,'source_sha':digest(source/'lambada_test.jsonl'),'exclusions':len(ids),
            'smoke':rows[:1],'dev':rows[1:17],'confirm':rows[17:81],'scale':rows[81:129]}
def binom_tail(m,p,k):
    return math.fsum(math.comb(m,j)*p**j*(1-p)**(m-j) for j in range(k,m+1))
def scores(obs, t):
    n=len(obs); c=Counter(obs); assert n>=2
    q=(0,1-t,t)
    return sum(v*(v-1) for v in c.values())/(n*(n-1))-2*sum(c[j]*q[j] for j in range(3))/n+sum(z*z for z in q)
def telemetry():
    try:
        txt=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True,timeout=5).strip()
        pids=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True,timeout=5).split()
        return {'gpu':txt,'foreign':[int(x) for x in pids if x.isdigit() and int(x)!=os.getpid()]}
    except (OSError,subprocess.SubprocessError) as e:return {'error':type(e).__name__}
def evaluate(rows,arm,cap,m,t,k):
    z=[v for v in rows if v['arm']==arm and v['cap']==cap and v['m']==m]
    return scores([min(2,1+int(v['counts'][-1]>=k)) if v['delivered'] else 0 for v in z],t)
def summarize(stage,folder,roster,arms,caps,ms):
    cells=[read(folder/(x[1]+'.json')) for x in roster]
    out={}; val=[]
    for cap in caps:
        for m in ms:
            for arm in arms:
                rr=[v for a in cells for v in a['rows'] if v['arm']==arm and v['cap']==cap and v['m']==m]
                a_loss=[]
                for a in cells:
                    th=a['thresholds'][str(m)]
                    a_loss.append([evaluate(a['rows'],arm,cap,m,binom_tail(m,p,th),th) for p in a['tail_refs']])
                vals=[mean(s) for s in zip(*a_loss)]
                bucket=f'{cap}:{m}:{arm}'
                val.append((mean(vals),arm))
                out[bucket]=dict(total=len(rr),delivered=sum(x['delivered'] for x in rr),natural_exact_completed=sum(x['exact_before_fallback'] for x in rr),
                     mean_paid=mean(x['paid'] for x in rr),rmst=mean(min(8,x['wall']) if x['delivered'] else 8 for x in rr),
                     projected_squared_error_h2_h3=vals)
    approx={a:mean([x for x,b in val if b==a]) for a in arms if a not in MAIN}
    ranked=sorted(approx,key=lambda a:(approx[a],a))
    times=[x['prefix_sec'] for x in cells]
    return {'stage':stage,'count':len(cells),'ranked_approx_dev_only':ranked if stage=='dev' else None,
            'status_cell_wall_median_s':sorted(times)[len(times)//2], 'metrics':out,
            'receipt_shas':{x[1]+'.json':digest(folder/(x[1]+'.json')) for x in roster}}
def main(selected):
    import kernel as q
    from patch_wall import bindings,seed
    from p4_native_runtime import provider
    q.RULE=RULE
    root=ROOT; os.chdir(root)
    panel=root/'panel.json'
    assert panel.is_file()
    pp=read(panel); out=root/'receipts'; out.mkdir(exist_ok=True)
    bindings(root/'repo')
    from early_stopped_wald import interleaved_image_wald,prechecked_wald,early_wald
    solvers=dict(image_fallback=interleaved_image_wald,prechecked_fallback=prechecked_wald,serial_early_fallback=early_wald)
    b,deps,uuid,boot=provider(SimpleNamespace(root=root/'repo',out=out,model='XL'))
    print('NATIVE_READY',uuid,boot,flush=True)
    for stage in selected:
        roster=pp[stage]; folder=out/stage; folder.mkdir(exist_ok=True); seal=folder/'complete.json'
        if seal.exists():
            prior=read(seal); assert prior['code_sha']==digest(root/'run_xl80.py') and len(prior['receipt_shas'])==len(roster)
            assert all(digest(folder/n)==s for n,s in prior['receipt_shas'].items())
            continue
        if stage in ('confirm','scale'):
            dev=read(out/'dev/complete.json')
            arms=MAIN+tuple(dev['ranked_approx_dev_only'][:2])+(('serial_early_fallback',) if stage=='scale' else ())
        else: arms=MAIN+ALL_APPROX
        caps=(65536,) if stage in ('scale','smoke') else CAPS
        ms=(16,128,512) if stage=='scale' else (128,)
        reps={'smoke':2,'dev':4,'confirm':8,'scale':4}[stage]
        proto=dict(rule=RULE,stage=stage,model='XL',alpha=2.75,panel=digest(panel),stage_count=len(roster),
                   arms=arms,caps=caps,ms=ms,reps=reps,sla=8,block=1024,
                   code_sha=digest(root/'run_xl80.py'),kernel_sha=digest(root/'kernel.py'),
                   dependencies=[(p.name,digest(p)) for p in deps],uuid=uuid,boot=boot,
                   projection='count of labels outside independently selected top32; 3 categories including failure',
                   exact_scope='serial exact outputs over a single FIFO of unused iid raw labels; not a shared-history complexity result')
        protocol=folder/'protocol.json'
        if protocol.exists():assert read(protocol)==json.loads(json.dumps(proto))
        else:write(protocol,proto)
        stamp=digest(protocol)
        for ix,(_,key,prompt) in enumerate(roster):
            file=folder/(key+'.json')
            if file.exists():
                cached=read(file); assert cached['protocol']==stamp and len(cached['rows'])==len(arms)*len(caps)*len(ms)*reps
                continue
            t0=time.monotonic(); tel0=telemetry()
            h1=q.histogram(b,prompt,8192 if stage=='smoke' else 131072,(stage,key,'sel'))
            h2=q.histogram(b,prompt,8192 if stage=='smoke' else 262144,(stage,key,'ref2'))
            h3=q.histogram(b,prompt,8192 if stage=='smoke' else 262144,(stage,key,'ref3'))
            heads={a:i for i,a in enumerate(sorted(h1,key=lambda w:(-h1[w],w))[:32])}
            def tail(h):
                w=sum(c**2.75 for c in h.values()); assert w>0
                return sum(c**2.75 for a,c in h.items() if a not in heads)/w
            # Freeze the event through selection data only, before timed calls or reference readout.
            th={str(m):max(1,min(m,math.ceil(m*tail(h1)))) for m in ms}
            ans=[]
            for rep in range(reps):
                cases=[(arm,cap,m) for arm in arms for cap in caps for m in ms]
                random.Random(seed(RULE,stage,key,rep,'order')).shuffle(cases)
                for arm,cap,m in cases:
                    q.M=m
                    row=q.run_one(b,prompt,(stage,key,rep,cap,m),arm,cap,heads,solvers)
                    ans.append(dict(row,m=m))
            write(file,dict(protocol=stamp,key=key,tail_refs=[tail(h2),tail(h3)],thresholds=th,rows=ans,
                       pilot_top1=max(h1.values())/sum(h1.values()),pilot_tail_target=tail(h1),
                       prefix_sec=time.monotonic()-t0,telemetry_start=tel0,telemetry_end=telemetry()))
            print('CELL',stage,ix+1,len(roster),'seconds',round(time.monotonic()-t0,1),flush=True)
        write(seal,dict(summarize(stage,folder,roster,arms,caps,ms),protocol=stamp,code_sha=proto['code_sha']))
        print('SEAL',stage,digest(seal),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('stages',nargs='*');p.add_argument('--selftest',action='store_true');a=p.parse_args()
    if a.selftest:
        assert abs(binom_tail(10,.1,1)-(1-.9**10))<1e-12
        assert scores([0,0],1)==2 and scores([2,2],1)==0
        print('CPU_SELFTEST_OK')
    else:main(a.stages)
