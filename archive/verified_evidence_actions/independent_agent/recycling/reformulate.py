"""Optimize disjoint cube partitions and compare all prime covers of the four-bit witness."""

import argparse
import json
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from exact import FULL, N, P, X, bad, mask, prime_cubes, prs_cdfs, value_prs


def covered(scope, value):
    return sum(1 << x for x in bad if (x & scope) == value)


TARGET = sum(1 << x for x in bad)
CORES = [
    (scope, value, covered(scope, value))
    for scope in range(1, FULL + 1)
    for value in mask(scope)
    if all(x in bad for x in X if (x & scope) == value)
]


@lru_cache(None)
def split(left):
    if not left:
        return Fraction(0), ()
    pivot = left & -left
    choices = []
    for scope, value, cover in CORES:
        if not cover & pivot or cover & ~left:
            continue
        rest, used = split(left ^ cover)
        length = scope.bit_count()
        benefit = Fraction(N - length, 2 ** length)
        choices.append((rest + benefit, ((scope, value), *used)))
    return max(choices)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='also save the JSON receipt at this path')
    args = parser.parse_args()
    benefit, partition = split(TARGET)
    mean, scopes = value_prs(partition)
    assert mean == (N - benefit) / P == Fraction(40, 3)
    cdf = prs_cdfs(scopes)
    assert cdf(6) == Fraction(21, 64)
    primes = prime_cubes()
    tested = 0
    best_mean = None
    best_cover = None
    for n in range(1, len(primes) + 1):
        for family in combinations(primes, n):
            if any(not any((x & s) == v for s, v in family) for x in bad):
                continue
            cost, _ = value_prs(family)
            tested += 1
            if best_mean is None or cost < best_mean:
                best_mean, best_cover = cost, family
    assert tested == 126 and best_mean == Fraction(85, 6)
    result = {
        'valid': sorted(set(X) - bad),
        'all_sound_cubes': len(CORES),
        'mean_optimal_disjoint_partition': partition,
        'mean_module_draws_disjoint_partition': str(mean),
        'success_by_six_disjoint_partition': str(cdf(6)),
        'prime_implicants': len(primes),
        'logically_complete_prime_only_covers': tested,
        'least_mean_GJL_across_prime_only_covers_and_all_event_traversals': str(best_mean),
        'attaining_prime_only_cover': best_cover,
    }
    payload = json.dumps(result, indent=2) + '\n'
    if args.output is not None:
        args.output.write_text(payload)
    print(payload, end='')


if __name__ == '__main__':
    main()
