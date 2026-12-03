"""Phase 0 summary + gate. usage: phase0_summary.py <cost_jsonl> <out_prefix>"""
import sys, json, numpy as np
src, out = sys.argv[1:3]
rows = [json.loads(l) for l in open(src) if l.strip()]
pids = sorted({r['pid'] for r in rows})
N = len(pids)
top = {r['pid']: r['top_mass'] for r in rows}
BINS = [('<0.5', lambda t: t < 0.5), ('0.5-0.7', lambda t: 0.5 <= t < 0.7), ('>=0.7', lambda t: t >= 0.7)]
def med(xs): return float(np.median(xs)) if len(xs) else None
res = dict(N=N, share=dict(), by_k={})
for name, f in BINS: res['share'][name] = float(np.mean([f(top[p]) for p in pids])) if N else None
res['top_mass_median'] = med(list(top.values()))
for k in range(2, 9):
    rk = [r for r in rows if r['k'] == k]
    d = dict(overall_median=med([r['ratio'] for r in rk]), win=float(np.mean([r['ratio'] < 1 for r in rk])) if rk else None,
             capped=sum(r['ours_capped'] or r['cftp_capped'] for r in rk), bins={})
    for name, f in BINS:
        s = [r for r in rk if f(r['top_mass'])]
        d['bins'][name] = dict(n=len(s), median_r=med([r['ratio'] for r in s]), win=float(np.mean([r['ratio'] < 1 for r in s])) if s else None,
                               med_vs_cftp=med([r['ratio_vs_cftp'] for r in s]), med_vs_rej=med([r['ratio_vs_rej'] for r in s]))
    res['by_k'][k] = d
disp = res['by_k']
share_ok = res['share']['<0.5'] is not None and res['share']['<0.5'] >= 0.40
def mr(k, b): return disp[k]['bins'][b]['median_r']
pass_cost = any(mr(k, '<0.5') is not None and mr(k, '<0.5') <= 0.667 for k in (4, 5))
verdict = 'INCONCLUSIVE'
if share_ok and pass_cost: verdict = 'PASS'
else:
    ov = all(disp[k]['overall_median'] is not None and disp[k]['overall_median'] >= 0.9 for k in (4, 5))
    dis_lose = all((mr(k, '<0.5') is None) or mr(k, '<0.5') >= 1.0 for k in (4, 5))
    if ov and dis_lose: verdict = 'KILL'
res['gate'] = dict(share_lt05=res['share']['<0.5'], share_ok=share_ok, dispersed_median_r_k4=mr(4,'<0.5'), dispersed_median_r_k5=mr(5,'<0.5'), verdict=verdict)
json.dump(res, open(out + '.json', 'w'), indent=1)
L = [f"N(完成题数)={N}  top_mass 中位数={res['top_mass_median']:.4f}  占比: " + ", ".join(f"{n}={res['share'][n]:.3f}" for n, _ in BINS), '',
     '| k | 全体中位 r | 赢的比例 | <0.5 档 n / 中位 r (赢比) | 0.5-0.7 档 n / 中位 r | >=0.7 档 n / 中位 r | capped |', '|---|---|---|---|---|---|---|']
for k in range(2, 9):
    d = disp[k]; b = d['bins']
    f = lambda x: 'NA' if x is None else f'{x:.3f}'
    L.append(f"| {k} | {f(d['overall_median'])} | {f(d['win'])} | {b['<0.5']['n']} / {f(b['<0.5']['median_r'])} ({f(b['<0.5']['win'])}) | {b['0.5-0.7']['n']} / {f(b['0.5-0.7']['median_r'])} | {b['>=0.7']['n']} / {f(b['>=0.7']['median_r'])} | {d['capped']} |")
L.append(''); L.append('gate: ' + json.dumps(res['gate']))
open(out + '.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
