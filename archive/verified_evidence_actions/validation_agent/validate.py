"""Matched, solver-only check on all seven Petersen OR-Library MKP instances."""
import time
IMPORT_MARK = time.perf_counter()
import argparse
from dataclasses import dataclass
from fractions import Fraction
from functools import reduce
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import warnings

for thread_variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[thread_variable] = '1'
import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, OptimizeWarning, linprog, milp
from scipy.optimize._highspy._core import _Highs
IMPORT_TIME = time.perf_counter() - IMPORT_MARK

HERE = Path(__file__).resolve().parent
DATA_SHA = '0940117c8cb7afb18f65ea02a52a284a32868b267f0ffbe283619a0ec91f9cf0'
PLAN_SHA = 'e0088ef1f407583e53dc445d875e0c94289acde730355a07ab7c1dda22e8fbe2'
METHODS = ('objective_cutoff', 'classical_fixing', 'projected_certificate')
SCALE = 10_000
SECONDS = 1.0
NODES = 64
COMMON_SOLVER = {'threads': 1, 'random_seed': 0}
warnings.filterwarnings('ignore', message='Unrecognized options detected.*',
                        category=OptimizeWarning)
warnings.filterwarnings('ignore', message='Unrecognized options detected.*',
                        category=RuntimeWarning)


@dataclass
class Problem:
    name: str
    p: np.ndarray
    A: np.ndarray
    b: np.ndarray
    unit: Fraction


def read_cases(path):
    tokens = iter(path.read_text().split())
    cases, oracle = [], {}
    for i in range(int(next(tokens))):
        n, m, optimum = int(next(tokens)), int(next(tokens)), Fraction(next(tokens))
        profit = [Fraction(next(tokens)) for _ in range(n)]
        denominator = math.lcm(*(x.denominator for x in profit))
        lattice = reduce(math.gcd, (int(x * denominator) for x in profit))
        unit = Fraction(lattice, denominator)
        p = np.array([int(x / unit) for x in profit], dtype=np.int64)
        A = np.array([[int(next(tokens)) for _ in range(n)] for _ in range(m)])
        b = np.array([int(next(tokens)) for _ in range(m)])
        name = f'mknap1-{i + 1}'
        assert optimum % unit == 0
        cases.append(Problem(name, p, A, b, unit))
        oracle[name] = int(optimum / unit)
    assert next(tokens, None) is None
    return cases, oracle


def exact_score(problem, bits):
    # Independent of solver matrices, fixed columns, and floating objectives.
    if len(bits) != len(problem.p) or any(v not in (0, 1) for v in bits):
        return None
    for row, capacity in zip(problem.A.tolist(), problem.b.tolist()):
        if sum(w * v for w, v in zip(row, bits)) > capacity:
            return None
    return sum(int(w) * v for w, v in zip(problem.p, bits))


def share_first_pass(problem):
    p, A, b = problem.p, problem.A, problem.b
    usage = [sum(Fraction(int(w), int(cap)) for w, cap in zip(row, b))
             for row in A.T]
    order = sorted(range(len(p)), key=lambda j: (-(Fraction(int(p[j])) / usage[j]), j))
    x = np.zeros(len(p), dtype=np.int64)
    remaining = b.copy()
    for j in order:
        if np.all(A[:, j] <= remaining):
            remaining -= A[:, j]
            x[j] = 1
    incumbent = exact_score(problem, x.tolist())
    assert incumbent is not None
    lp = linprog(-p, A_ub=A, b_ub=b, bounds=(0, 1), method='highs',
                 options=COMMON_SOLVER | {'time_limit': SECONDS})
    assert lp.success, lp.message
    dual = np.maximum(np.rint(-lp.ineqlin.marginals * SCALE), 0).astype(np.int64)
    reduced = SCALE * p - dual @ A
    upper = int(dual @ b + np.maximum(reduced, 0).sum())
    gap = upper - SCALE * (incumbent + 1)
    # Exact coefficient checks prove identity for every assignment, including
    # infeasible ones. Nonnegativity of dual*slack requires feasibility.
    yy, rr = dual.tolist(), reduced.tolist()
    assert all(y >= 0 for y in yy)
    assert upper == sum(y * int(v) for y, v in zip(yy, b)) + sum(max(r, 0) for r in rr)
    for j, r in enumerate(rr):
        assert SCALE * int(p[j]) == sum(y * int(A[i, j]) for i, y in enumerate(yy)) + r
    assert upper >= SCALE * incumbent
    return x, incumbent, dual, reduced, upper, gap


def project(problem, reduced, gap, method):
    n = len(reduced)
    chosen = np.zeros(n, dtype=np.int64)
    active = np.arange(n)
    lb, ub = np.zeros(n, dtype=np.int64), np.ones(n, dtype=np.int64)
    cover, cover_rhs = None, None
    if method == 'classical_fixing':
        forced = np.abs(reduced) > gap
        lb[forced] = (reduced[forced] > 0).astype(np.int64)
        ub[forced] = lb[forced]
        cover = -reduced
        cover_rhs = int(gap - np.maximum(reduced, 0).sum())
    elif method == 'projected_certificate':
        # Enumerate the two defect values at each coordinate.
        defect_zero, defect_one = np.maximum(reduced, 0), np.maximum(-reduced, 0)
        zero_blocked, one_blocked = defect_zero > gap, defect_one > gap
        assert not np.any(zero_blocked & one_blocked)
        chosen[zero_blocked] = 1
        active = np.flatnonzero(~zero_blocked & ~one_blocked)
        lb, ub = np.zeros(len(active)), np.ones(len(active))
        cover = (defect_one - defect_zero)[active]
        cover_rhs = int(gap - defect_zero[active].sum())
        # Independently substitute chosen columns in the classical inequality.
        assert np.array_equal(cover, -reduced[active])
        assert cover_rhs == int(gap - sum(max(int(r), 0) for r in reduced)
                                + sum(int(r) * int(z) for r, z in zip(reduced, chosen)))
    elif method != 'objective_cutoff':
        raise ValueError(method)
    return active, chosen, lb, ub, cover, cover_rhs


def run_arm(problem, common, shared_wall, shared_cpu, method):
    arm_start, cpu_start = time.perf_counter(), time.process_time()
    incumbent, L, dual, reduced, upper, gap = common
    vector = incumbent.tolist()
    record = {'method': method, 'status': None, 'nodes': None, 'solver_returned': False,
              'numeric_rejections': 0, 'late_rejections': 0, 'fallback': True,
              'model_prefill_tokens': 0, 'model_generated_tokens': 0, 'model_retries': 0,
              'solver_calls': 0, 'solver_wall_seconds': 0.0, 'verification_seconds': 0.0,
              'common_lp_calls': 1, 'mip_vector': None, 'submitted_for_verification': 0}
    candidate = None
    if gap < 0 and method != 'objective_cutoff':
        record['status'] = 'certified_no_strict_gain'
    else:
        active, chosen, lb, ub, cover, rhs = project(problem, reduced, gap, method)
        record['solver_columns'] = len(active)
        record['fixed_columns'] = int(np.sum(lb == ub) + len(incumbent) - len(active))
        p = problem.p[active]
        A = problem.A[:, active]
        b = problem.b - problem.A @ chosen
        cutoff = L + 1 - int(problem.p @ chosen)
        if len(active) == 0:
            candidate = chosen.astype(float)
            record['status'] = 'complete_projection'
        else:
            rows, bounds = [A, -p[None, :]], [b, np.array([-cutoff])]
            if cover is not None:
                rows.append(cover[None, :])
                bounds.append(np.array([rhs]))
            cons = LinearConstraint(np.vstack(rows), -np.inf, np.concatenate(bounds))
            cost = -p.astype(float)
            options = COMMON_SOLVER | {'mip_rel_gap': 0.0, 'node_limit': NODES}
            residual = SECONDS - shared_wall - (time.perf_counter() - arm_start)
            if residual <= 0:
                record['status'] = 'pre_solve_deadline'
            else:
                options['time_limit'] = residual
                call = time.perf_counter()
                result = milp(cost, integrality=np.ones(len(active)),
                              bounds=Bounds(lb, ub), constraints=cons, options=options)
                record['solver_wall_seconds'] = time.perf_counter() - call
                record['solver_calls'] = 1
                record['status'] = f'{result.status}: {result.message}'
                record['nodes'] = getattr(result, 'mip_node_count', None)
                if result.x is not None:
                    record['solver_returned'] = True
                    candidate = chosen.astype(float)
                    candidate[active] = result.x
    if candidate is not None:
        check = time.perf_counter()
        record['submitted_for_verification'] = 1
        integral = bool(np.all(np.isfinite(candidate))
                        and np.all(np.abs(candidate - np.rint(candidate)) <= 1e-6))
        proposal = np.rint(candidate).astype(int).tolist() if integral else []
        score = exact_score(problem, proposal)
        record['mip_vector'] = proposal
        record['verification_seconds'] = time.perf_counter() - check
        if score is None or score <= L:
            record['numeric_rejections'] = 1
        elif shared_wall + (time.perf_counter() - arm_start) > SECONDS:
            record['late_rejections'] = 1
        else:
            vector = proposal
            record['fallback'] = False
    record['wall_seconds_charged'] = shared_wall + (time.perf_counter() - arm_start)
    record['cpu_seconds_charged'] = shared_cpu + (time.process_time() - cpu_start)
    record['delivered'] = vector
    record['objective_lattice'] = exact_score(problem, vector)
    assert record['objective_lattice'] is not None
    return record


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=HERE / 'results.json')
    args = parser.parse_args()
    source, protocol = HERE / 'mknap1.txt', HERE / 'PROTOCOL.md'
    assert digest(source) == DATA_SHA and digest(protocol) == PLAN_SHA
    problems, oracle = read_cases(source)
    output = {'protocol_sha256': PLAN_SHA, 'data_sha256': DATA_SHA,
              'script_sha256': digest(Path(__file__)), 'scipy': scipy.__version__,
              'highs': _Highs().version(), 'python': platform.python_version(), 'numpy': np.__version__,
              'imports_wall_seconds': IMPORT_TIME, 'process_elapsed_at_main_seconds': None,
              'wall_budget_seconds': SECONDS, 'node_limit': NODES,
              'threads': 1, 'dual_scale': SCALE, 'cases': []}
    # Linux /proc startup accounting includes interpreter startup before import time.
    stat_path = Path('/proc/self/stat')
    if stat_path.exists():
        start_ticks = int(stat_path.read_text().rsplit(')', 1)[1].split()[19])
        output['process_elapsed_at_main_seconds'] = (
            time.clock_gettime(time.CLOCK_BOOTTIME) - start_ticks / os.sysconf('SC_CLK_TCK'))
    for i, problem in enumerate(problems):
        start, cpu = time.perf_counter(), time.process_time()
        common = share_first_pass(problem)
        shared_wall, shared_cpu = time.perf_counter() - start, time.process_time() - cpu
        assert shared_wall < SECONDS
        x, score, dual, reduced, upper, gap = common
        order = METHODS[i % 3:] + METHODS[:i % 3]
        arms = [run_arm(problem, common, shared_wall, shared_cpu, name) for name in order]
        row = {'id': problem.name, 'items': len(x), 'resources': len(dual),
               'profit_unit': str(problem.unit), 'incumbent_vector': x.tolist(),
               'incumbent_lattice': score, 'lp_multiplier_numerators': dual.tolist(),
               'reduced_cost_numerators': reduced.tolist(), 'upper_numerator': upper,
               'strict_gap_numerator': gap, 'common_wall_seconds': shared_wall,
               'common_cpu_seconds': shared_cpu, 'arms': arms}
        output['cases'].append(row)
    for row in output['cases']:
        optimum = oracle[row['id']]
        row['published_optimum_lattice'] = optimum
        for arm in row['arms']:
            assert arm['objective_lattice'] <= optimum
            arm['attained_published_optimum'] = optimum == arm['objective_lattice']
    args.output.write_text(json.dumps(output, indent=2) + '\n')
    for row in output['cases']:
        arms = sorted(row['arms'], key=lambda arm: METHODS.index(arm['method']))
        print(row['id'], row['incumbent_lattice'], row['published_optimum_lattice'],
              [(a['objective_lattice'], a.get('fixed_columns'), a['nodes'],
                round(a['wall_seconds_charged'], 4)) for a in arms])


if __name__ == '__main__':
    main()
