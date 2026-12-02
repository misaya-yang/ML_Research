"""Independent ordered-tape check for the small-budget calculations."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import prod
import json
from pathlib import Path
import sys

from budget_delivery import prefix_cdf, score
from deadline import raw_replay
from power_prefix import test_ordered

p=(F(1,2),F(1,3),F(1,6))
g=(1,0,0)
cdf=prefix_cdf([3,2,1],2,6)
reference=test_ordered(2,5,p)
assert cdf[5]==sum(F(v) for v in reference["return_masses"])
vote=ret=correct=early=F(0)
for seq in product(range(3),repeat=6):
    pr=prod(p[x] for x in seq)
    h=Counter(seq)
    winners=[x for x in h if h[x]==max(h.values())]
    vote+=pr*sum(g[x] for x in winners)/len(winners)
    label=raw_replay(seq,2)
    if label is not None:
        ret+=pr
        correct+=pr*g[label]
    for i in (0,2,4):
        if seq[i]==seq[i+1]:
            early+=pr*g[seq[i]]
            break
v=score([3,2,1],g,6,2,(6,))[6]
assert (ret,correct)==v["ordinary_cftp"]
assert vote==v["plurality"][1]
assert early==v["early"][1]
assert v["filtered_cftp"][0]==F(217,324)
result={"raw_tapes":3**6,"prefix5":str(cdf[5]),"plurality6_correct":str(vote),
        "ordinary6":[str(ret),str(correct)],"early6_correct":str(early),
        "filtered6_return":str(v["filtered_cftp"][0])}
with Path(sys.argv[1]).open("x") as stream:
    json.dump(result,stream,indent=2)
    stream.write("\n")
print(result)
