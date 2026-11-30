"""Reproduce the six-bit separation and its stronger controls using exact arithmetic."""

import argparse
import json
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, permutations
from math import comb
from pathlib import Path


N = 6
FULL = (1 << N) - 1
BUDGET = 9
STATES = tuple(range(1 << N))


def fails(x):
    return bool(x & 1) and (x >> 1) not in (0, 31)


GOOD = {x for x in STATES if not fails(x)}
P = Fraction(len(GOOD), len(STATES))


def atoms():
    smallest = []
    for scope in range(FULL + 1):
        for value in STATES:
            if value & ~scope:
                continue
            if any((x & scope) == value for x in GOOD):
                continue
            assert scope.bit_count() >= 3
            if scope.bit_count() == 3:
                smallest.append((scope, value))
    return smallest


def compatible(a, b):
    return not ((a[1] ^ b[1]) & a[0] & b[0])


def disjoint(family):
    return not any(compatible(a, b) for a, b in combinations(family, 2))


@lru_cache(None)
def lazy(remaining, scope=0, value=0):
    """Best success under fresh independent trials and sound partial rejection."""
    if not any((x & scope) == value for x in GOOD):
        return lazy(remaining, 0, 0)
    if scope == FULL:
        return Fraction(1)
    if remaining == 0:
        return Fraction(0)
    choices = []
    for i in range(N):
        bit = 1 << i
        if scope & bit:
            continue
        zero = lazy(remaining - 1, scope | bit, value)
        one = lazy(remaining - 1, scope | bit, value | bit)
        choices.append((zero + one) / 2)
    return max(choices)


def first_active_core_reroll(cores):
    success = P
    for x in STATES:
        if x in GOOD:
            continue
        scope, _ = next((s, v) for s, v in cores if (x & s) == v)
        fresh = [(x & ~scope) | y for y in STATES if not y & ~scope]
        success += Fraction(sum(y in GOOD for y in fresh), len(STATES) * len(fresh))
    return success


def stratified_control():
    """Balance strata to make every good outcome equally likely by the deadline."""
    target_mass = (Fraction(16, 17), Fraction(1, 17))
    # Stratum zero accepts the first zero z. Five native b outputs cost five draws.
    # Stratum one additionally needs four native matches to an unrestricted b1.
    s_zero = 1 - Fraction(1, 2) ** (BUDGET - 5)
    s_one = Fraction(sum(comb(BUDGET - 1, k) for k in range(5, BUDGET)), 2 ** (BUDGET - 1))
    branch_success = (s_zero, s_one)
    success = 1 / sum(pi / s for pi, s in zip(target_mass, branch_success))
    q = tuple(success * pi / s for pi, s in zip(target_mass, branch_success))
    assert sum(q) == 1
    for x in GOOD:
        z = x & 1
        stratum_size = sum((y & 1) == z for y in GOOD)
        assert q[z] * branch_success[z] / stratum_size == success / len(GOOD)
    return success, q, branch_success



def shared_failure_stratifier():
    """Both policies first draw the exact same native six-tuple and see its failure."""
    target_masses = (Fraction(15, 17), Fraction(1, 17), Fraction(1, 17))
    branch_success = (Fraction(7, 8), Fraction(5, 8), Fraction(1, 4))
    conditional = 1 / sum(pi / s for pi, s in zip(target_masses, branch_success))
    q = tuple(conditional * pi / s for pi, s in zip(target_masses, branch_success))
    distribution = {x: Fraction(1, 64) for x in GOOD}
    for x in STATES:
        if x in GOOD:
            continue
        target_bits = 31 if (x >> 1).bit_count() >= 3 else 0
        for branch, prob in enumerate(q):
            # Branch zero keeps the five bits, branch one keeps z, and the final
            # branch requests both the majority on all five bits and z = 0.
            pending = [0] if branch == 0 else [i for i in range(1, 6) if ((x >> i) ^ target_bits) & 1]
            if branch == 2:
                pending.append(0)
            bits = x >> 1 if branch == 0 else target_bits
            z = int(branch == 1)
            y = (bits << 1) | z
            assert y in GOOD
            # Every pending correction requires one matching fair native draw.
            s = Fraction(sum(comb(3, k) for k in range(len(pending), 4)), 8)
            distribution[y] += prob * s / 64
    success = sum(distribution.values())
    assert success == P + (1 - P) * conditional
    assert set(distribution.values()) == {success / len(GOOD)}
    return success, conditional, q, branch_success

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='also save the JSON receipt at this path')
    args = parser.parse_args()
    cores = atoms()
    directed_pairs = {
        (1 | (1 << i) | (1 << j), 1 | (1 << j)) for i, j in permutations(range(1, 6), 2)
    }
    assert set(cores) == directed_pairs
    active_max = max(sum((x & s) == v for s, v in cores) for x in STATES)
    assert active_max == 6
    assert not any(disjoint(family) for family in combinations(cores, 4))
    triple = next(family for family in combinations(cores, 3) if disjoint(family))
    mass = Fraction(1, 8)
    constrained_prs = P * (1 + mass * len(triple))
    fractional = P * (1 + Fraction(len(cores), active_max) * mass)
    stratified, branch_probs, branch_successes = stratified_control()
    shared, on_failure, shared_q, shared_s = shared_failure_stratifier()
    assert (shared, on_failure) == (Fraction(22457, 25472), Fraction(595, 796))
    lexicographic = first_active_core_reroll(cores)
    reroll_z = P + (1 - P) * (1 - Fraction(1, 2) ** (BUDGET - N))
    assert (fractional, constrained_prs, lazy(BUDGET)) == (
        Fraction(289, 384), Fraction(187, 256), Fraction(85, 128)
    )
    assert (stratified, lexicographic, reroll_z) == (
        Fraction(2635, 3072), Fraction(201, 256), Fraction(241, 256)
    )
    result = {
        'budget': BUDGET,
        'initial_module_draws': N,
        'good_mass': str(P),
        'minimum_failure_scope': 3,
        'minimum_scope_atoms': len(cores),
        'max_active': active_max,
        'fractional_weights': '1/6 on each of the 20 minimum-scope cubes',
        'maximum_disjoint_minimum_atoms': len(triple),
        'disjoint_attaining_triple': triple,
        'recycling_success': str(fractional),
        'ordinary_GJL_best_all_same_variable_event_representations': str(constrained_prs),
        'fresh_sound_lazy_best': str(lazy(BUDGET)),
        'greedy_lexicographic_violated_core_reroll_once': str(lexicographic),
        'greedy_resample_z_until_pass_or_deadline': str(reroll_z),
        'exact_mass_balanced_native_stratified_control': str(stratified),
        'stratified_branch_selection_probabilities_z0_z1': [str(x) for x in branch_probs],
        'stratified_conditional_delivery_probabilities_z0_z1': [str(x) for x in branch_successes],
        'stratified_unconditional_mass_per_good_output': str(stratified / len(GOOD)),
        'exact_stratified_shared_paid_first_six_native_draws': str(shared),
        'shared_stratifier_delivery_probability_given_first_failure': str(on_failure),
        'shared_stratifier_fallback_branch_weights': [str(x) for x in shared_q],
        'shared_stratifier_fallback_branch_successes': [str(x) for x in shared_s],
        'shared_stratifier_unconditional_mass_per_good_output': str(shared / len(GOOD)),
    }
    payload = json.dumps(result, indent=2) + '\n'
    if args.output is not None:
        args.output.write_text(payload)
    print(payload, end='')


if __name__ == '__main__':
    main()
