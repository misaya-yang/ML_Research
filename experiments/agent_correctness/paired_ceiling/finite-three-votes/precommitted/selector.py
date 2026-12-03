"""Three exchangeable conditionally iid votes and one pre-existing direction.

The six inputs are population moments or exact test inputs. They can be integers
or strings such as '3/8'. All arithmetic and example checks use fractions.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from collections import defaultdict
import argparse
import json


def group_bounds(p, y, z):
    """Range of the unnormalised third moment on a group of mass p."""
    if not (0 <= z <= p and y*y <= p*z):
        raise ValueError("incompatible group mass, first moment, or second moment")
    low = -p if y == -p else -z + (y + z)**2 / (p + y)
    high = p if y == p else z - (y - z)**2 / (p - y)
    return low, high


def moments(a, b, c, h, g, ell):
    p_u = (1 + 3*b)/4
    if not (0 <= a <= 1 and a*a <= b <= 1 and 0 <= c <= 1
            and 0 <= h <= 1-p_u and 0 <= c-h <= p_u):
        raise ValueError("invalid self or source calibration")
    d = c - 4*h/3
    groups = [((1+v*c)/2, (a+v*g)/2, (b+v*d)/2) for v in (1, -1)]
    (lp, up), (lm, um) = [group_bounds(*group) for group in groups]
    interval = max(2*lp-ell, 2*lm+ell), min(2*up-ell, 2*um+ell)
    if interval[0] > interval[1]:
        raise ValueError("the observed fourth product is incompatible with calibration")
    return groups, (lp+lm, up+um), interval


def band_self(a, m):
    return (3*a+m)/4, 3*(a-m)/4


def score(rule, a, c, h, m):
    u, s = band_self(a, m)
    bands = ({"W": c-h, "M": u, "-M": -u}, {"W": h, "M": s, "-M": -s})
    return sum(band[action] for band, action in zip(bands, rule))


def best_policy(a, c, h, interval):
    """Exact two-column game. Each rule gives the actions on unanimity and split."""
    low, high = interval
    rules = list(product(("W", "M", "-M"), repeat=2))
    ends = {r: (score(r, a, c, h, low), score(r, a, c, h, high)) for r in rules}
    value, mix = max(((min(v), [(r, Q(1))]) for r, v in ends.items()), key=lambda x:x[0])
    for i, j in combinations(rules, 2):
        left, right = ends[i], ends[j]
        di, dj = left[0]-left[1], right[0]-right[1]
        if di*dj < 0:
            w = dj/(dj-di)
            candidate = w*left[0] + (1-w)*right[0]
            if candidate > value:
                value, mix = candidate, [(i, w), (j, 1-w)]
    # Independent dual calculation. Breakpoints occur at |u|=c-h or |s|=h.
    cuts = {low, high}
    for sign in (-1, 1):
        cuts.update((4*sign*(c-h)-3*a, a-4*sign*h/3))
    def bayes(m):
        u, s = band_self(a, m)
        return max(abs(u), c-h) + max(abs(s), h)
    assert value == min(bayes(m) for m in cuts if low <= m <= high)
    return value, mix


def select(votes, source, rule):
    """Apply one rule from best_policy. Sample any prescribed mixture privately."""
    if len(votes) != 3 or any(x not in (-1, 1) for x in (*votes, source)):
        raise ValueError("expected three signed votes and a signed source direction")
    total = sum(votes)
    majority = 1 if total > 0 else -1
    action = rule[0 if abs(total) == 3 else 1]
    return {"W": source, "M": majority, "-M": -majority}[action]


def analyse(a, b, c, h, g, ell):
    groups, pairwise, full = moments(a, b, c, h, g, ell)
    pair_value, pair_rules = best_policy(a, c, h, pairwise)
    value, rules = best_policy(a, c, h, full)
    upper_parity_only = ell + 2*groups[1][2]
    def margin(upper):
        u, s = band_self(a, upper)
        return min(c-h-u, s-h)/2
    return {"pairwise_m":pairwise, "full_m":full,
            "pairwise_minimax_accuracy":(1+pair_value)/2,
            "pairwise_rules_and_probabilities":pair_rules,
            "parity_alone_upper_m":upper_parity_only,
            "parity_alone_reverse_accuracy_margin":margin(upper_parity_only),
            "full_reverse_accuracy_margin":margin(full[1]),
            "minimax_accuracy":(1+value)/2, "rules_and_probabilities":rules}


def endpoint_atoms(p, y, z, high):
    """Obtain an attaining law for a single group."""
    if p == 0:
        return []
    endpoint = Q(1 if high else -1)
    if y == endpoint*p:
        return [(endpoint, p)]
    other = (y-endpoint*z)/(p-endpoint*y)
    mass = (y-p*other)/(endpoint-other)
    return [(endpoint, mass), (other, p-mass)]


def realise(groups, m, ell):
    atoms = []
    for v, group in zip((1, -1), groups):
        low, high = group_bounds(*group)
        target = (m+v*ell)/2
        assert low <= target <= high
        w = (target-low)/(high-low) if high != low else Q(0)
        for is_high, weight in ((False, 1-w), (True, w)):
            atoms.extend((v, t, mass*weight) for t, mass in endpoint_atoms(*group, is_high)
                         if mass*weight)
    return atoms


def enumerate_transcripts(atoms):
    """Independently enumerate all truth labels, four directional signs, and actions."""
    stats = [Q(0)]*6
    observed, labelled = defaultdict(Q), defaultdict(lambda: defaultdict(Q))
    correct = Q(0)
    for v, t, mass in atoms:
        for truth in (-1, 1):
            source = truth*v
            for votes in product((-1, 1), repeat=3):
                prob = mass/2
                for x in votes:
                    prob *= (1+x*truth*t)/2
                obs = (*votes, source)
                observed[obs] += prob
                labelled[obs][truth] += prob
                x, y, z = votes
                features = (truth*x, x*y, v, v*int(abs(sum(votes))==1),
                            x*source, source*x*y*z)
                stats = [acc+prob*f for acc, f in zip(stats, features)]
                correct += prob*(select(votes, source, ("W","M")) == truth)
    assert sum(observed.values()) == 1
    return stats, observed, sum(max(v.values()) for v in labelled.values()), correct


def exchangeable_counterworld(a, b, c, h, g, ell, m):
    """Only finite exchangeability. Construct the full binary joint table per band."""
    u, s = band_self(a, m)
    p = (1+3*b)/4
    table = {}
    for band, mass, source_adv, agree, self_adv in (
            ("unanimous", p, c-h, (3*g+ell)/4, u),
            ("split", 1-p, h, 3*(g-ell)/4, s)):
        # v=HW, j=MW, hence the self correctness sign HM is v*j.
        cells = {(v,j):(mass+v*source_adv+j*agree+v*j*self_adv)/4
                 for v, j in product((-1, 1), repeat=2)}
        assert all(prob >= 0 for prob in cells.values())
        assert sum(cells.values()) == mass
        assert source_adv >= abs(self_adv)
        table[band] = {f"V={v},MW={j}":prob for (v,j),prob in cells.items()}
    return table


def demo():
    # In both task types the source is fallible and better than guessing.
    types = [(Q(-1), Q(1,4), Q(7,8)), (Q(1,2), Q(3,4), Q(1,8))]
    atoms = [(v, t, mass*(1+v*adv)/2) for t, mass, adv in types for v in (-1,1)]
    obs_stats, obs_law, known_bayes, chosen = enumerate_transcripts(atoms)
    assert obs_stats == list(map(Q, ("1/8","7/16","5/16","27/512","-11/64","-53/256")))
    assert known_bayes == chosen == Q(753,1024)
    result = analyse(*obs_stats)
    assert result["parity_alone_reverse_accuracy_margin"] == Q(51,2048)
    assert result["pairwise_minimax_accuracy"] == Q(21,32)
    assert result["full_reverse_accuracy_margin"] == Q(891,25600)
    assert result["minimax_accuracy"] == Q(17691,25600)
    assert result["full_m"] == (Q(-5,32), Q(-61,1600))
    groups, pairwise, full = moments(*obs_stats)
    assert pairwise[1] == Q(5339,23200)
    for m in full:
        law = realise(groups, m, obs_stats[-1])
        stats, visible, bayes, actual = enumerate_transcripts(law)
        assert stats == obs_stats and visible == obs_law and bayes == actual
        assert sum(p*t**3 for v,t,p in law) == m
        if m == full[1]:
            assert actual == result["minimax_accuracy"]
    relaxed = exchangeable_counterworld(*obs_stats, Q(45,256))
    for name, cells in relaxed.items():
        for agree in (-1, 1):
            cell_mass = sum(cells[f"V={v},MW={agree}"] for v in (-1, 1))
            visible_mass = sum(prob for obs, prob in obs_law.items()
                               if (abs(sum(obs[:3])) == 3) == (name == "unanimous")
                               and obs[3]*(1 if sum(obs[:3]) > 0 else -1) == agree)
            assert cell_mass == visible_mass
    interior_types = [(Q(-7,8), Q(1,4), Q(7,8)), types[1]]
    interior_atoms = [(v,t,mass*(1+v*adv)/2) for t,mass,adv in interior_types for v in (-1,1)]
    interior_stats, _, _, _ = enumerate_transcripts(interior_atoms)
    interior = analyse(*interior_stats)
    assert interior["minimax_accuracy"] - interior["pairwise_minimax_accuracy"] == Q(177,32768)
    return {"moments_a_b_c_h_g_ell":obs_stats, **result,
            "true_world_bayes_accuracy":known_bayes, "external_accuracy":Q(21,32),
            "generic_iid_moment_game_accuracy":result["minimax_accuracy"],
            "finite_exchangeable_counterworld":relaxed,
            "finite_exchangeable_counterworld_bayes_accuracy":Q(21,32),
            "both_self_vote_types_stochastic":{"moments":interior_stats,
                "full_accuracy":interior["minimax_accuracy"],
                "pairwise_accuracy":interior["pairwise_minimax_accuracy"]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("moments", nargs="*", help="a b c h g ell as rational numbers")
    args = parser.parse_args()
    if args.moments and len(args.moments) != 6:
        parser.error("pass all six moments or none for the reproducible example")
    output = analyse(*map(Q, args.moments)) if args.moments else demo()
    print(json.dumps(output, default=str, indent=2))
