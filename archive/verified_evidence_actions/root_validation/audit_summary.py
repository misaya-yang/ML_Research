"""Recheck reported counts from the delivered, immutable per-item records."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
g = ROOT / 'validation_agent' / 'guardian' / 'outputs'
rows = [json.loads(x) for x in (g / 'item_scores.jsonl').read_text().splitlines()]
assert len(rows) == len({r['id'] for r in rows}) == 1000
for row in rows:
    for method, answer in row['answers'].items():
        recomputed = bool(answer and answer == row['gold'] and len(answer) == row['enumerated_length'])
        assert recomputed == row['correct'][method], (row['id'], method)
counts = {m: sum(r['correct'][m] for r in rows) for m in rows[0]['correct']}
saved = json.loads((g / 'score.json').read_text())
assert counts == saved['hits']
for baseline in ['same_trace', 'literal_and_clue', 'ordinary_wordplay', 'archive_3sc']:
    signs = Counter(int(r['correct']['pooled_parts']) - int(r['correct'][baseline]) for r in rows)
    expected = saved['primary_vs'][baseline]
    assert (signs[1], signs[-1], signs[0]) == (expected['wins'], expected['losses'], expected['ties'])
support = json.loads((g / 'supports.json').read_text())
assert support['primary_correct_and_available']['literal_and_clue'] == counts['pooled_parts'] == 290
assert support['exclusives']['requires_cross_trace_delivered'] == []

p = ROOT / 'independent_agent' / 'receipts'
planning = json.loads((p / 'exact50.json').read_text())['rows']
assert len(planning) == 141
solved = lambda r, arm: sum(x['status'] == 'solved' for x in r['results'][arm]) >= 2
plan_counts = {a: sum(solved(r, a) for r in planning) for a in planning[0]['results']}
assert plan_counts['colour_prefix'] == plan_counts['bridge_tail'] == 89
paired = Counter(int(solved(r, 'bridge_tail')) - int(solved(r, 'colour_prefix')) for r in planning)
assert paired[1] == paired[-1] == 0
raw = json.loads((p / 'regression_census.json').read_text())
strong = [r for r in raw if r['real']['max_push_lower_bound'] >= 4]
assert len(strong) == 16 and len({r['board'] for r in strong}) == 10

print(json.dumps({
    'guardian_holdout': counts,
    'guardian_cross_trace_vs_same_trace': saved['primary_vs']['same_trace'],
    'guardian_cross_trace_exclusive_delivered': 0,
    'planning_majority_of_three': plan_counts,
    'planning_bridge_vs_prefix': {'wins': paired[1], 'losses': paired[-1], 'ties': paired[0]},
    'scope': 'Recalculation from saved per-item outputs; not new model inference.'
}, indent=2))
