import sys, json, numpy as np
sys.path.insert(0,'.')
import lib, predict
# sanity: fair coin k=2,3,4: mu_k, rejection 4/10/22 ; uniform N=1e4 k=2 mu ~126
for k,e in [(2,None),(3,None),(4,None)]:
    p=np.array([.5,.5]); print('coin',k,'mu',predict.mu_k(p,k),'rej',predict.rejection_cost(p,k),'ours',predict.pred_ours(p,k)[0])
p=np.ones(10000)/10000; print('unif', predict.mu_k(p,2), predict.pred_ours(p,2)[0])
cdf=np.cumsum(p);cdf[-1]=1;lib._seed(1);print('mc mu', lib.jk_mean(cdf,2,4000), 'mc ours', lib.batch_costs_single(cdf,2,2000).mean(), 'cftp', lib.cftp_costs(cdf,2,2000).mean())
p=np.array([.5,.5]);cdf=np.cumsum(p)
for k in (2,3,4,5): lib._seed(1);print('coin mc ours',k,lib.batch_costs_single(cdf,k,20000).mean(),'pred',predict.pred_ours(p,k)[0], 'cftp mc',lib.cftp_costs(cdf,k,20000).mean(),'k mu',predict.mu_k(p,k))
