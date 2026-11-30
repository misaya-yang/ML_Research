"""TEST2 extraction from results/local_runs/kl-mis-doob-20261127/newrewards.py; SHA-256 9af471ca19d5ebfd973ecb93072ef25f6495e869a603671548bcc5dfd2af45a5."""
import torch

FEATS=['yellow_frac','cyan_frac','v_edge','h_edge','contrast','diag_quad','mean_lum','rg_std']

def feats(img):
    im=(img.float().clamp(-1,1)+1)*.5; r,g,b=im[:,0],im[:,1],im[:,2]; y=.299*r+.587*g+.114*b
    q=lambda a,b_,c,d_: y[:,a:b_,c:d_].mean((1,2))
    return torch.stack([((r>b+.15)&(g>b+.15)).float().mean((1,2)),((g>r+.1)&(b>r+.1)).float().mean((1,2)),
        (y[:,:,1:]-y[:,:,:-1]).abs().mean((1,2)),(y[:,1:]-y[:,:-1]).abs().mean((1,2)),y.flatten(1).std(1),
        q(0,16,0,16)+q(16,32,16,32)-q(0,16,16,32)-q(16,32,0,16),y.mean((1,2)),(r-g).flatten(1).std(1)],1)
