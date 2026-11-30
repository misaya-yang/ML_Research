"""Read-only independent audit of saved MKP answers using the Python stdlib."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
receipt = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'results.json').read_text())
for field, filename in [('protocol_sha256', 'PROTOCOL.md'), ('data_sha256', 'mknap1.txt'),
                        ('script_sha256', 'validate.py')]:
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == receipt[field]
tokens = iter((ROOT / 'mknap1.txt').read_text().split())
assert len(receipt['cases']) == int(next(tokens)) == 7
names = set()
for i, row in enumerate(receipt['cases']):
    n, m, optimum = int(next(tokens)), int(next(tokens)), Fraction(next(tokens))
    profits = [Fraction(next(tokens)) for _ in range(n)]
    weights = [[int(next(tokens)) for _ in range(n)] for _ in range(m)]
    capacities = [int(next(tokens)) for _ in range(m)]
    unit = Fraction(row['profit_unit'])
    assert row['id'] == f'mknap1-{i + 1}' and row['items'] == n and row['resources'] == m
    assert row['published_optimum_lattice'] * unit == optimum
    def objective(bits):
        assert len(bits) == n and all(type(x) is int and x in [0, 1] for x in bits)
        assert all(sum(v * x for v, x in zip(weight, bits)) <= b
                   for weight, b in zip(weights, capacities))
        return sum(p * x for p, x in zip(profits, bits))
    score = objective(row['incumbent_vector'])
    assert score == row['incumbent_lattice'] * unit
    assert len(row['arms']) == 3
    assert {a['method'] for a in row['arms']} == {
        'objective_cutoff', 'classical_fixing', 'projected_certificate'}
    for arm in row['arms']:
        assert objective(arm['delivered']) == unit * arm['objective_lattice']
        assert score <= objective(arm['delivered']) <= optimum
        assert arm['attained_published_optimum'] == (objective(arm['delivered']) == optimum)
        assert arm['model_prefill_tokens'] == arm['model_generated_tokens'] == arm['model_retries'] == 0
        if not arm['fallback']:
            assert arm['delivered'] == arm['mip_vector'] and arm['wall_seconds_charged'] < 1
    q = receipt['dual_scale']
    r, y, u = row['reduced_cost_numerators'], row['lp_multiplier_numerators'], row['upper_numerator']
    assert len(r) == n and len(y) == m and min(y) >= 0
    assert u == sum(v * c for v,c in zip(y, capacities)) + sum(max(v,0) for v in r)
    for j in range(n):
        assert q * profits[j] / unit == sum(y[k] * weights[k][j] for k in range(m)) + r[j]
    assert row['strict_gap_numerator'] == u - q * (row['incumbent_lattice'] + 1)
    print(row['id'], 'initial=', str(float(score)).removesuffix('.0'), 'optimum=', str(float(optimum)).removesuffix('.0'),
          'delivered=', ' / '.join(str(float(objective(a['delivered']))).removesuffix('.0') for a in row['arms']))
assert next(tokens, None) is None
print('Independently verified 7 incumbents, 7 full certificate identities and 21 delivered vectors.')
