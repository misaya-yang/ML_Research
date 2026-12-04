"""Verify one-position deletion and reconstruction directly from ordered words."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from prefix_repair_verify import cumulative

def main():
    for nlabels in (1,2,3):
        labels=range(nlabels)
        previous={tuple(0 for _ in labels):[Q(0)]*nlabels}
        rows=words=0
        for t in range(1,8):
            count=Counter()
            stop_totals=defaultdict(lambda:[Q() for _ in labels])
            surviving_before=Counter()
            for seq in product(labels,repeat=t):
                c=tuple(seq.count(i) for i in labels)
                count[c]+=1
                words+=1
                for i,m in cumulative(seq).items():
                    stop_totals[c][i]+=m
                surviving_before[c]+=1-sum(cumulative(seq[:-1]).values())
            current={}
            for c,v in count.items():
                g=[a/v for a in stop_totals[c]]
                dg=[Q() for _ in labels]
                for j,cj in enumerate(c):
                    if cj:
                        parent=list(c)
                        parent[j]-=1
                        for i,z in enumerate(previous[tuple(parent)]):
                            dg[i]+=Q(cj,t)*z
                assert all(gi>=di for gi,di in zip(g,dg))
                assert all(g[i]==g[j] for i in labels for j in labels if c[i]==c[j])
                capacity=1-sum(dg)
                assert capacity==Q(surviving_before[c],v)
                if capacity:
                    action=[(gi-di)/capacity for gi,di in zip(g,dg)]
                    assert sum(action)<=1
                    assert [di+capacity*a for di,a in zip(dg,action)]==g
                else:
                    assert g==dg
                current[c]=g
                rows+=1
            previous=current
        print(f"support={nlabels}, depths 1..7: {rows} histograms, {words} ordered words.")
    print("Every rational deletion identity, row capacity, tie symmetry and reconstruction passed.")
if __name__=="__main__":
    main()
