"""Verify published answer pools then replay the frozen Air gate."""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean
from random import Random

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Claude_worksapce/a1_theory_exps'))
from zone_screen import question, summarize, gate_of, wilson


def run(job):
    m,d,pid,blocks,depth,reps = job
    record=question(m,d,pid,{k:b for k,b in blocks.items() if k in sorted(blocks)[:depth//128]},True,reps)
    if depth == 1024:
        discovery=gate_of([r[2] for r in blocks[0]['slim']])
        holdout=gate_of([r[2] for k in range(1,8) for r in blocks[k]['slim']])
        record['discovery_holdout']=[bool(v and v['gate']) for v in (discovery,holdout)]
    return depth,record


def pct(b):
    return 100 * mean(b)


def paired(a,b,field):
    keys=sorted(a.keys()&b.keys())
    def get(row):
        return bool(row['full'] and row['full']['gate']) if field=='gate' else row['stable']
    pairs=[(get(a[k]),get(b[k])) for k in keys]
    dif=[int(x)-int(y) for x,y in pairs]
    rng=Random(31517)
    sims=sorted(pct(rng.choices(dif,k=len(dif))) for _ in range(5000))
    return dict(n=len(pairs),a_only=dif.count(1),b_only=dif.count(-1),difference_pp=pct(dif),
                boot95_pp=[sims[124],sims[4874]])


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pools',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--manifests',type=Path,required=True)
    ap.add_argument('--reps',type=int,default=128)
    args=ap.parse_args()
    groups={}; manifests={}; jobs=[]
    for file in sorted(args.manifests.glob('*/*.done')):
        rel=file.relative_to(args.manifests); m=rel.parent.name; d=file.stem
        meta=json.loads(file.read_text())
        blob=(args.pools/rel.with_suffix('.jsonl')).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==meta['sha256'],str(rel)
        lines=blob.splitlines()
        assert len(lines)==meta['rows'],str(rel)
        by_pid=defaultdict(dict)
        for line in lines:
            r=json.loads(line); idx=r['idx']; pid=r['pid']
            assert idx not in by_pid[pid],(rel,pid,idx)
            by_pid[pid][idx]=r
        del blob,lines
        assert len(by_pid)==meta['questions'],str(rel)
        bs=meta['blocks']
        assert len(bs)*128==meta['rows_per_question'] and bs==list(range(bs[0],bs[0]+len(bs))),str(rel)
        for pid,rows in by_pid.items():
            n=meta['rows_per_question']
            assert set(rows)==set(range(bs[0]*128,bs[0]*128+n)),(rel,pid)
            assert len({r['seed'] for r in rows.values()})==n,(rel,pid)
            gold=rows[bs[0]*128].get('gold')
            assert {r['gold'] for r in rows.values() if r.get('gold') is not None} == {gold},(rel,pid)
            blocks={b:dict(slim=[(j,rows[j]['seed'],rows[j]['label'],rows[j]['finish_reason'])
                                for j in range(128*b,128*(b+1))],gold=gold) for b in meta['blocks']}
            for depth in [128,256,512,1024]:
                if depth<=n:jobs.append((m,d,pid,blocks,depth,args.reps))
        manifests[str(rel)]=meta
    summary=defaultdict(list)
    with ProcessPoolExecutor(max_workers=2) as ex:
        for depth,row in ex.map(run,jobs,chunksize=8):
            summary[depth].append(row)
    by=lambda depth,m,ds:{(r['dataset'],r['pid']):r for r in summary[depth] if r['model']==m and (r['dataset']=='math500')==ds}
    comparisons={}
    for depth,a,b,math in [(128,'qwen1.5b','qwen7b',False),(1024,'qwen1.5b','qwen7b',False),
                           (128,'qwen7b-t0.7','qwen7b',False),(128,'qwen1.5b','qwen7b',True),
                           (128,'granite8b','qwen7b',True)]:
        x,y=by(depth,a,math),by(depth,b,math)
        assert x.keys()==y.keys()
        comparisons[f'{depth}/{a}/{b}/{"math500" if math else "hard"}']={f:paired(x,y,f) for f in ['gate','stable']}
    depth={}
    for m in ('qwen7b','qwen1.5b'):
        d1,d8=by(128,m,False),by(1024,m,False)
        depth[m]=paired(d8,d1,'gate')
        depth[m]['disjoint_128_vs_896']={str((a,b)):sum(r['discovery_holdout']==[a,b] for r in d8.values()) for a in (False,True) for b in (False,True)}
    args.out.write_text(json.dumps(dict(manifests=manifests,comparisons=comparisons,depth=depth,
         summary={d:summarize(rows) for d,rows in summary.items()},questions=summary),indent=1)+'\n')

if __name__=='__main__':main()
