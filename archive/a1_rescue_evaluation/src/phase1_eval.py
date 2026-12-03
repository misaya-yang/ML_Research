"""Phase 1 evaluation. usage: phase1_eval.py <out_prefix> [pool=cost_jsonl=feats_json ...]"""
import sys, json, numpy as np
from scipy.stats import spearmanr
out = sys.argv[1]
specs = [a.split('=') for a in sys.argv[2:]]
cal = json.load(open('/workspace/a1_rescue/b0_calibration.json'))['cal']
kc, ko, kt, th = ({int(k): v for k, v in cal[n].items()} for n in ('kappa_cftp', 'kappa_ours', 'kappa_tau', 'theta_topmass'))
cells = []
for pool, cost, feats in specs:
    F = {(r['pid'], r['k']): r for r in json.load(open(feats))}
    for l in open(cost):
        if not l.strip(): continue
        r = json.loads(l); f = F.get((r['pid'], r['k']))
        if f is None: continue
        k = r['k']
        base_pred = min(kc[k] * f['mu_k'], f['pred_rej'])
        cells.append(dict(pool=pool, pid=r['pid'], k=k, r=r['ratio'], top=r['top_mass'], capped=bool(r['ours_capped'] or r['cftp_capped']),
                          pr_v2=kt[k] * f['pred_tau_cost'] / base_pred, pr_v1=ko[k] * f['pred_ours_v1'] / base_pred, th=th[k]))
def stats(cs):
    r = np.array([c['r'] for c in cs]); win = r < 1
    d = dict(n=len(cs), win_rate=float(win.mean()), majority_acc=float(max(win.mean(), 1 - win.mean())))
    if len(cs) < 5: return d
    for nm in ('pr_v2', 'pr_v1'):
        pr = np.array([c[nm] for c in cs]); pw = pr < 1
        d[nm] = dict(spearman=float(spearmanr(pr, r)[0]), acc=float((pw == win).mean()), tp=int((pw & win).sum()), fp=int((pw & ~win).sum()), fn=int((~pw & win).sum()), tn=int((~pw & ~win).sum()))
        amb = (r >= 0.95) & (r <= 1.05)
        d[nm]['acc_excl_ambiguous'] = float((pw == win)[~amb].mean()) if (~amb).sum() else None
    top = np.array([c['top'] for c in cs]); t = cs[0]['th']; tw = top < t
    d['topmass_rule'] = dict(theta=t, acc=float((tw == win).mean()), spearman_top_vs_r=float(spearmanr(top, r)[0]),
                             acc_excl_ambiguous=float((tw == win)[~((r >= 0.95) & (r <= 1.05))].mean()))
    d['n_ambiguous_0.95_1.05'] = int(((r >= 0.95) & (r <= 1.05)).sum()); d['capped_cells'] = int(sum(c['capped'] for c in cs))
    return d
res = dict(pools={p: sum(1 for c in cells if c['pool'] == p and c['k'] == 4) for p, _, _ in specs}, by_k={}, by_k_pool={})
for k in range(2, 9):
    cs = [c for c in cells if c['k'] == k]; res['by_k'][k] = stats(cs)
    for p, _, _ in specs:
        res['by_k_pool'][f'{k}|{p}'] = stats([c for c in cs if c['pool'] == p])
g = {}
ok = True; kill = False
for k in (4, 5):
    s = res['by_k'][k]['pr_v2']; g[k] = dict(spearman=s['spearman'], acc=s['acc'])
    if not (s['spearman'] >= 0.6 and s['acc'] >= 0.8): ok = False
    if s['spearman'] < 0.4 or s['acc'] < 0.7: kill = True
res['gate'] = dict(per_k=g, verdict='PASS' if ok else ('KILL' if kill else 'INCONCLUSIVE'))
json.dump(res, open(out + '.json', 'w'), indent=1)
f3 = lambda x: 'NA' if x is None else f'{x:.3f}'
L = ['池内题数(k=4 格): ' + ', '.join(f'{p}={n}' for p, n in res['pools'].items()), '',
     '| k | n | 赢率 | 多数类 | V2 Spearman | V2 准确率 | V1 Spearman | V1 准确率 | top_mass 规则 θ/准确率 | top_mass 与 r 的 Spearman |', '|---|---|---|---|---|---|---|---|---|---|']
for k in range(2, 9):
    s = res['by_k'][k]
    L.append(f"| {k} | {s['n']} | {f3(s['win_rate'])} | {f3(s['majority_acc'])} | {f3(s['pr_v2']['spearman'])} | {f3(s['pr_v2']['acc'])} | {f3(s['pr_v1']['spearman'])} | {f3(s['pr_v1']['acc'])} | {s['topmass_rule']['theta']}/{f3(s['topmass_rule']['acc'])} | {f3(s['topmass_rule']['spearman_top_vs_r'])} |")
L += ['', 'V2 混淆矩阵 (TP/FP/FN/TN: 预测赢&实测赢 / 预测赢&实测输 / 预测输&实测赢 / 预测输&实测输)；去掉 0.95≤r≤1.05 后的准确率']
for k in range(2, 9):
    s = res['by_k'][k]['pr_v2']; L.append(f"- k={k}: {s['tp']}/{s['fp']}/{s['fn']}/{s['tn']}; 准确率(去模糊)={f3(s['acc_excl_ambiguous'])}; top_mass 规则(去模糊)={f3(res['by_k'][k]['topmass_rule']['acc_excl_ambiguous'])}")
L += ['', '分池（k=4,5）']
for k in (4, 5):
    for p, _, _ in specs:
        s = res['by_k_pool'][f'{k}|{p}']
        if 'pr_v2' in s: L.append(f"- k={k} {p}: n={s['n']} 赢率={f3(s['win_rate'])} V2 Spearman={f3(s['pr_v2']['spearman'])} 准确率={f3(s['pr_v2']['acc'])}; top_mass 规则准确率={f3(s['topmass_rule']['acc'])}")
L += ['', 'gate: ' + json.dumps(res['gate'])]
open(out + '.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
