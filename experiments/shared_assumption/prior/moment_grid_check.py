"""Exact finite-grid checks for the binary reflection experiment, using stdlib only."""

from fractions import Fraction as F
from itertools import combinations, product


def feasible_vertices(points, a, b):
    """Enumerate basic laws with given mean a and second moment b by barycentric coordinates."""
    for indices in combinations(range(len(points)), 3):
        (x1, y1), (x2, y2), (x3, y3) = (points[index] for index in indices)
        d = (x1 - x3) * (y2 - y3) - (x2 - x3) * (y1 - y3)
        if d == 0:
            continue
        w1 = ((a - x3) * (y2 - y3) - (x2 - x3) * (b - y3)) / d
        w2 = ((x1 - x3) * (b - y3) - (a - x3) * (y1 - y3)) / d
        weights = (w1, w2, 1 - w1 - w2)
        if min(weights) >= 0:
            yield tuple((index, weight) for index, weight in zip(indices, weights) if weight)


def evaluate(cases):
    radii = tuple(F(j, 4) for j in range(1, 5))
    # A symmetric pair at radius r has moments (0,r²) and TV cost 0.
    # Its excess mass on either sign has moments (±r,r²) and TV cost 1.
    components = [(F(0), F(0), 0)]
    for r in radii:
        components.extend([(0, r*r, 0), (r, r*r, 1), (-r, r*r, 1)])
    grid = (-radii[3], -radii[2], -radii[1], -radii[0], F(0), *radii)
    print('Exact rational grid  T = j/4, j = -4,...,4')
    print('a\tb\tmin_TV\tbest_deterministic_advantage\tcontinuum_advantage')
    for a, b in cases:
        decompositions = feasible_vertices([(x, y) for x, y, _ in components], a, b)
        min_tv = min(sum(p * components[i][2] for i, p in law) for law in decompositions)
        laws = list(feasible_vertices([(t, t*t) for t in grid], a, b))
        # A deterministic decision at ±r induces an odd response in {-1,0,1}.
        best_deterministic = F(-1)
        for scores in product((-1, 0, 1), repeat=len(radii)):
            response = (*(-g for g in reversed(scores)), 0, *scores)
            worst = min(sum(p * response[i] for i, p in law) for law in laws)
            best_deterministic = max(best_deterministic, worst)
        formula = max(a, a*a/b)
        assert min_tv == formula
        print(a, b, min_tv, best_deterministic, formula, sep='\t')


if __name__ == '__main__':
    evaluate([(F(1, 4), F(1, 8)), (F(3, 8), F(9, 32)), (F(1, 2), F(1, 4)),
              (F(1, 4), F(1, 4)), (F(3, 8), F(1, 2)), (F(1, 4), F(1)),
              (F(1), F(1))])
