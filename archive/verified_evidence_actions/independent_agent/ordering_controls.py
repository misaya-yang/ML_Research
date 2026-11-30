"""Finite conditional randomization of the ordered, unexecuted words on fixed boards.
Raw token order, run lengths, and cyclic bigrams isolate distinct comparison nulls.
No assumption of independent puzzle-model rows is used for the reported 20-board mean.
"""
import itertools,json,random,statistics
from collections import defaultdict
from audit_regression import sampler
from repair_replay import BASE,read_inputs


def normalized(totals):
    return {k:round(statistics.mean(v),4) for k,v in totals.items()}


def summarize(items):
    # Include all originally failed rows in per-board means. No failures, if that ever
    # occurs in another corpus, require a separately defined all-board denominator.
    groups=defaultdict(list)
    for r,v in items:groups[r['puzzleName']].append(v)
    return {'mean_min_pushes_by_board':statistics.mean(statistics.mean(x) for x in groups.values()),'ge4_rows':sum(v>=4 for r,v in items),'ge4_boards':sum(any(v>=4 for v in x) for x in groups.values()),'ge2_rows':sum(v>=2 for r,v in items)}


def main():
    boards,items=read_inputs();rows=[(i,r,t[r['stepsExecuted']:][-32:]) for i,(r,t) in enumerate(items) if not r['solved']]
    funcs={k:sampler(b) for k,b in boards.items()};cache={};N=63
    def metric(r,w):
        k=(r['puzzleId'],w)
        if k not in cache:cache[k]=funcs[k[0]](w)['max_push_lower_bound']
        return cache[k]
    observed=summarize([(r,metric(r,w)) for _,r,w in rows]);out={'permutations':N,'natural':observed,'nulls':{}}
    for arm in ['shuffle','runs','cyclic']:
        sims=[]
        for trial in range(N):
            data=[]
            for i,r,w in rows:
                rng=random.Random(99991*(i+1)+trial+20261126)
                if arm=='cyclic':
                    point=rng.randrange(len(w)) if w else 0
                    seq=w[point:]+w[:point]
                else:
                    seq=list(w) if arm=='shuffle' else [''.join(group) for _,group in itertools.groupby(w)]
                    rng.shuffle(seq);seq=''.join(seq)
                data.append((r,metric(r,seq)))
            sims.append(summarize(data))
        stats={}
        for name,obs in observed.items():
            vals=[s[name] for s in sims];stats[name]={'mean':statistics.mean(vals),'min':min(vals),'max':max(vals),'ge_observed':sum(v>=obs for v in vals),'randomization_tail_fraction':(1+sum(v>=obs for v in vals))/(N+1)}
        out['nulls'][arm]=stats
    print(json.dumps(out,indent=2));(BASE/'receipts/ordering_controls.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':main()
