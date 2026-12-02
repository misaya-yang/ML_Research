"""Independent tiny-state exact solution in the backward composition used by the benchmark."""

from collections import Counter
from fractions import Fraction as F
import json

from cftp_cost import certified_cost
from general_classes import certified_general


def reference(weights,k):
    d=len(weights); p=[F(w,sum(weights)) for w in weights]
    dist=Counter()
    def walk(counts,length,mass):
        for winner,pw in enumerate(p):
            seq=counts[:]
            seq[winner]+=1
            if seq[winner]!=k:
                walk(seq,length+1,mass*pw)
            else:
                mp=tuple(i if i<d and i!=winner and seq[i] else winner for i in range(d+1))
                dist[mp,length+1]+=mass*pw
    walk([0]*d,0,F(1))
    assert sum(dist.values())==1
    mu=sum(n*mass for (_,n),mass in dist.items())
    initial=tuple(range(d+1))
    states=[initial]; index={initial:0}; transitions=[]
    for outer in states:
        row=Counter()
        for (inner,length),mass in dist.items():
            after=tuple(outer[i] for i in inner)
            if len(set(after))>1:
                if after not in index:
                    index[after]=len(states)
                    states.append(after)
                row[index[after]]+=mass
        transitions.append(row)
    m=len(states)
    a=[[F(int(i==j))-row.get(j,0) for j in range(m)]+[mu]
       for i,row in enumerate(transitions)]
    for i in range(m):
        pivot=a[i][i]
        assert pivot>0
        a[i]=[x/pivot for x in a[i]]
        for j in range(m):
            if j!=i and a[j][i]:
                coeff=a[j][i]
                a[j]=[x-coeff*y for x,y in zip(a[j],a[i])]
    return mu,a[0][-1],m,len(dist)


def main():
    rows=[]
    for w,k in [([1,1],8),([1,1,1],3),([1,1,3],3),([1,2,3],2),
                ([1,2,3],3),([1,2,3,5],2)]:
        mu,cost,states,nmaps=reference(w,k)
        mu_g,_,interval,_=certified_general(w,k)
        assert mu==mu_g and interval[0]<=cost<=interval[1]
        if len(set(w))<=2:
            mu_e,_,integ,_=certified_cost(w,k)
            assert mu==mu_e and integ[0]<=cost<=integ[1]
        rows.append({"counts":w,"k":k,"full_map_states":states,"maps_with_lengths":nmaps,
                     "exact_E_block_length":str(mu),"exact_E_calls":str(cost),
                     "exact_E_calls_decimal":float(cost),"certified":True})
    for w in ([1]*64,[1]*54+[2]*5):
        mu,b,rigorous,_=certified_cost(w)
        mu2,b2,generic,_=certified_general(w)
        assert mu==mu2 and generic[0]<=rigorous[0]<=rigorous[1]<=generic[1]
    print(json.dumps({"backward_reference_comparisons":rows,
                      "both_censored_pool_laws_crosschecked_with_two_solvers":True},indent=2))


if __name__=="__main__":
    main()
