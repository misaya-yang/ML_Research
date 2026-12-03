import json, numpy as np
from scipy.stats import spearmanr
B0='/workspace/icml_audit/a1_b0/'
F={(r['model'],r['pid'],r['k']):r for r in json.load(open('/workspace/a1_rescue/b0_feats.json'))}
M={}
for m in ['Gemma-2B','Gemma-7B','Llama-3-70B-Instruct','Llama-3-8B-Instruct','Llama-3-8B']:
    for r in json.load(open(B0+f'results/cost_{m}.json')): M[(m,r['pid'],r['k'])]=r
cal={'kappa_cftp':{}, 'kappa_ours':{}, 'kappa_tau':{}, 'theta_topmass':{}}
rows=[]
for key,r in M.items():
    f=F[key]; rows.append((key[2],r,f))
print('rej check max rel err', max(abs(f['pred_rej']/r['rejection']-1) for k,r,f in rows))
out={}
for k in range(2,9):
    sub=[(r,f) for kk,r,f in rows if kk==k]
    kc=float(np.median([r['cftp']/f['mu_k'] for r,f in sub]))
    ko=float(np.median([r['ours']/f['pred_ours'] for r,f in sub]))
    kt=float(np.median([r['ours']/f['pred_tau_cost'] for r,f in sub]))
    cal['kappa_cftp'][k]=kc; cal['kappa_ours'][k]=ko; cal['kappa_tau'][k]=kt
    # theta rule
    top=np.array([r['top_mass'] for r,f in sub]); win=np.array([r['ratio']<1 for r,f in sub])
    best=(-1,None)
    for th in np.round(np.arange(0.0,1.0001,0.01),2):
        acc=np.mean((top<th)==win)
        if acc>best[0]+1e-12: best=(acc,th)
    cal['theta_topmass'][k]=float(best[1])
    # B0 performance of calibrated predictor (in-sample, diagnostic only)
    pr=np.array([ko*f['pred_ours']/min(kc*f['mu_k'],f['pred_rej']) for r,f in sub]); me=np.array([r['ratio'] for r,f in sub])
    pr2=np.array([kt*f['pred_tau_cost']/min(kc*f['mu_k'],f['pred_rej']) for r,f in sub]); rho2=spearmanr(pr2,me)[0]; rho_top=spearmanr(top,me)[0]
    rho=spearmanr(pr,me)[0]; acc_p=np.mean((pr<1)==win)
    out[k]=dict(n=len(sub),kappa_cftp=kc,kappa_ours=ko,theta=best[1],topmass_acc=float(best[0]),pred_acc=float(acc_p),spearman=float(rho),spearman_tau=float(rho2),spearman_topmass_raw=float(rho_top),acc_tau=float(np.mean((pr2<1)==win)),kappa_tau=kt,win_rate=float(win.mean()))
    print(k,out[k])
json.dump(dict(cal=cal,diag=out),open('/workspace/a1_rescue/b0_calibration.json','w'),indent=1)
