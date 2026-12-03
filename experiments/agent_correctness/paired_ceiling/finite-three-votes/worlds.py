"""Two precommitted imperfect-source experiments. Enumerate using exact fractions."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json


T = (F(1,2), F(-1,2), F(1), F(-1))
MASS = (F(3,16), F(1,16), F(13,32), F(11,32))
MEANS = {"A": (F(3,16),)*4, "B": (F(7,16), F(15,16), F(15,208), F(9,176))}


def joint(source, n=None, masses=MASS, means=None):
    if means is None:
        means = MEANS[source]
    table = defaultdict(lambda: {1: F(0), -1: F(0)})
    for truth in (-1,1):
        for t, mass, wmean in zip(T, masses, means):
            for v in (-1,1):
                base = mass*(1+v*wmean)/4
                w = truth*v
                if n is None:
                    table[(truth*t, w)][truth] += base
                    continue
                for votes in product((-1,1), repeat=n):
                    prob = base
                    for signal in votes:
                        prob *= (1+signal*truth*t)/2
                    table[votes+(w,)][truth] += prob
    assert sum(sum(p.values()) for p in table.values()) == 1
    return table


def bayes_accuracy(table):
    return sum(max(row.values()) for row in table.values())


def band_moments(table, infinite):
    out = defaultdict(lambda: [F(0),F(0),F(0)])
    for obs, row in table.items():
        w = obs[-1]
        if infinite:
            m = 1 if obs[0] > 0 else -1
            band = str(abs(obs[0]))
        else:
            votes = obs[:-1]
            m = 1 if sum(votes)>0 else -1
            band = "unanimous" if abs(sum(votes))==len(votes) else "split"
        for truth,prob in row.items():
            v = out[band]
            v[0] += prob
            v[1] += prob*truth*m
            v[2] += prob*truth*w
    return {k: {"mass": p, "majority_advantage": m/p, "source_advantage": w/p}
            for k,(p,m,w) in out.items()}


def check():
    assert all(0 < v < 1 for vals in MEANS.values() for v in vals)
    assert [sum(p*t**k for p,t in zip(MASS,T)) for k in (1,2,3)] == [F(1,8),F(13,16),F(5,64)]
    results = {}
    for n in (1,2,3,5,7,None):
        a, b = joint("A", n), joint("B", n)
        assert {k:sum(r.values()) for k,r in a.items()} == {k:sum(r.values()) for k,r in b.items()}
        mixture = {k:{h:(a[k][h]+5*b[k][h])/6 for h in (-1,1)} for k in a}
        acc = bayes_accuracy(mixture)
        assert acc == F(19,32)
        item = {"A_known":bayes_accuracy(a),"B_known":bayes_accuracy(b),"least_favourable_mixture":acc}
        if n in (3,None):
            item["bands"] = {name:band_moments(table,n is None) for name,table in (("A",a),("B",b))}
        results["infinite" if n is None else str(n)] = item
    assert results["infinite"]["A_known"]==F(81,128) and results["infinite"]["B_known"]==F(77,128)
    agreement = {name:(1+sum(p*v*v for p,v in zip(MASS,means)))/2 for name,means in MEANS.items()}
    assert agreement["A"] != agreement["B"]
    m_max, h_max = F(21,256), F(28,1024)
    a, b, c = F(1,8), F(13,16), F(3,16)
    gap_u = c - h_max - (3*a+m_max)/4
    gap_s = 3*(a-m_max)/4 - h_max
    signed_product = sum((1 if sum(obs[:-1])>0 else -1)*obs[-1]*p
                         for obs,row in joint("A",3).items() if abs(sum(obs[:-1]))==1
                         for p in row.values())
    split_disagreements = (3*(1-b)/4 - signed_product)/2
    true_gain = results["3"]["A_known"] - F(19,32)
    assert (gap_u,gap_s,true_gain)==(F(47,1024),F(5,1024),F(9,2048))
    edge_masses = tuple(F(v,384) for v in (70,26,157,131))
    edge_means = (F(7,36),F(7,36),F(5,27),F(5,27))
    assert [sum(v*t**k for v,t in zip(edge_masses,T)) for k in (0,1,2,3)] == [1,a,b,m_max]
    assert sum(v*s for v,s in zip(edge_masses,edge_means))==c
    edge = joint("boundary", 3, edge_masses, edge_means)
    bands = band_moments(edge, False)
    assert bands["split"]["mass"]*bands["split"]["source_advantage"] == h_max
    assert bayes_accuracy(edge) - F(19,32) == F(5,2048)
    return {"support":T,"probabilities":MASS,"external_conditional_advantages":MEANS,
            "observed_laws_identical_in_all_checks":True,"cases":results,
            "precommitted_reverse_gate_certificate":{"maximum_labeled_third_moment":m_max,
                "maximum_split_source_advantage_mass":h_max,"limiting_advantage_gaps":[gap_u,gap_s],
                "minimum_accuracy_gain_over_monotone_rules":min(gap_u,gap_s)/2,
                "attaining_precommitted_state_masses":edge_masses,
                "attaining_precommitted_source_means":edge_means,
                "world_A_actual_gain_over_best_monotone":true_gain,
                "world_A_paired_discordance_probability_vs_always_external":split_disagreements,
                "world_A_paired_variance":split_disagreements-true_gain**2},
            "two_conditionally_iid_distinct_source_responses_agree":agreement}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, default=str, indent=2))
