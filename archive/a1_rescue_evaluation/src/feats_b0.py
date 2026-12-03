import sys, json, numpy as np
from multiprocessing import Pool
sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/icml_audit/a1_b0')
import predict
from common import law_array
B0='/workspace/icml_audit/a1_b0/'
MODELS=['Gemma-2B','Gemma-7B','Llama-3-70B-Instruct','Llama-3-8B-Instruct','Llama-3-8B']
def work(args):
    model,pid,p,ks=args
    out=[]
    for k in ks:
        po,tau=predict.pred_ours(p,k); out.append(dict(model=model,pid=pid,k=k,pred_ours=po,pred_tau_cost=k*tau,pred_rej=predict.rejection_cost(p,k),mu_k=predict.mu_k(p,k)))
    return out
if __name__=='__main__':
    jobs=[]
    for m in MODELS:
        laws=json.load(open(B0+f'data/laws_{m}.json'))
        for pr in laws:
            _,p=law_array(pr); jobs.append((m,pr['pid'],p,[2,3,4,5,6,7,8]))
    with Pool(6) as pool:
        res=pool.map(work,jobs,chunksize=4)
    rows=[r for x in res for r in x]
    json.dump(rows,open('/workspace/a1_rescue/b0_feats.json','w'))
    print(len(rows))
