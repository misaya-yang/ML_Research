"""Independent two-label calculation and output/cost smoke of the marked sampler."""

from fractions import Fraction as F
import json
from pathlib import Path
import random
from statistics import mean, stdev

from baselines import marked_cftp


def check(name, p, q, seed, repetitions):
    r = (p + q) / 2
    s = r * r + (1-r) ** 2
    z = p*q + (1-p)*(1-q)
    accept = z / (2*s)
    # A square block on a two-label support is constant with probability s.
    # Otherwise it uses three draws and is the identity on the support.
    square_mean = (3-s) / s
    expect = square_mean / accept
    p_rng, q_rng, bits_rng = (random.Random(seed+i) for i in range(3))
    def draw(pr, rng):
        return int(rng.randrange(pr.denominator) < pr.numerator)
    calls, hits = [], 0
    for _ in range(repetitions):
        run = marked_cftp(lambda: draw(p, p_rng), lambda: draw(q, q_rng), bits_rng)
        calls.append(run.p_calls+run.q_calls)
        hits += int(run.label == 1)
    return dict(name=name, p_one=str(p), q_one=str(q), repetitions=repetitions,
                rng_initial_seed=seed, pi_one=str(p*q/z), labeled_ones=hits,
                exact_marked_attempt_acceptance=str(accept),
                exact_unmarked_square_mean=str(square_mean), exact_total_mean=str(expect),
                observed_total_mean=mean(calls), mc_se=stdev(calls)/repetitions**0.5,
                total_calls=sum(calls))


if __name__ == "__main__":
    data = [
        check("opposite_3to1", F(3,4), F(1,4), 98111, 24_000),
        check("unequal", F(4,5), F(1,2), 32145, 24_000),
    ]
    out = Path(__file__).resolve().parents[3] / "results/pro_screen/a1/two_label.json"
    out.write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(data, indent=2))
