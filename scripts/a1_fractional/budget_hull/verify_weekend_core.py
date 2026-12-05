#!/usr/bin/env python3
"""Read compact receipts; print the predeclared contrasts. No third-party packages or GPU.

This checks that the compared populations, accounting, and receipt anchors agree.
It cannot independently reproduce the native prompt-level confidence intervals from
these compact summaries; the intervals below are the registered values.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NATIVE = HERE / 'colab_pipeline'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native(name, expected):
    path = NATIVE / name
    assert digest(path) == expected, path.name
    r = read(path)
    assert r['mock'] is False and r['stage'] == 'holdout', path.name
    return r


def main():
    exact = native('ORAL_ALPHA275_I_HOLDOUT_RECEIPT.json',
                   '282e1cc62e2b975a745b90036117b62dc96fffbf836bd955aa51022e8453c756')
    hybrid = native('ORAL_ALPHA275_HYBRID_HOLDOUT_RECEIPT.json',
                    '8682f34bc820c2f8545a4be25dbce60763a7f44f03183c070d31be588d12383e')
    service = native('ORAL_NATIVE_SERVICE_HOLDOUT_RECEIPT.json',
                     'c5c3534f20b00e6a666dc29043ed91d7e04527433403ad8bef5cf790f5180e7f')
    med = 'scalar_exact_275'
    for scope in ('all', 'in-new'):
        s = exact['scope_reports'][scope]
        a, b = [s['per_arm'][key] for key in ('three_checkpoint_exact_275', med)]
        n = s['contexts'] * 12
        assert a['requests'] == b['requests'] == a['completed_exact'] == b['completed_exact'] == n
        print(f"alpha 2.75 {scope}: {s['contexts']} contexts x 12, "
              f"mean paid {a['full_mean_paid']:.2f} vs {b['full_mean_paid']:.2f}, "
              f"warm wall {a['full_mean_wall_ms']:.3f} vs {b['full_mean_wall_ms']:.3f} ms")
        for deadline in (192, 256):
            x, y = a[f'by_{deadline}_paid'], b[f'by_{deadline}_paid']
            diff = s['candidate_vs_each_control'][med][f'delivery_{deadline}_difference']
            assert abs((x-y)/n - diff['value']) < 1e-12
            lo, hi = diff['paired_prompt_percentile_95']
            print(f"  {deadline} paid: {x}/{n} vs {y}/{n}, "
                  f"+{100*(x-y)/n:.2f}pp [{100*lo:.2f},{100*hi:.2f}]")
    arms = hybrid['per_arm']
    h, f, e = [arms[k] for k in ('hybrid_first_final','pure_approx256','three_checkpoint_exact_only')]
    assert h['requests'] == e['requests'] == f['requests'] == hybrid['paired_requests_checked']
    assert hybrid['matched_final_mark_and_physical_path'] and h['any_terminal_paid_total'] == e['any_terminal_paid_total']
    assert h['provisional_firsts'] + h['already_final_at_first'] == h['requests']
    print(f"hybrid: {h['requests']} matched finals; {h['completed_with_label_revision']}/"
          f"{h['provisional_firsts']} provisional paths changed labels; "
          f"first mean {h['first']['full_mean_ms']:.3f} vs {f['first']['full_mean_ms']:.3f}ms; "
          f"first p95 {h['first']['p95_ms']:.3f} vs fixed {f['first']['p95_ms']:.3f}ms")
    print("alpha 1.5, concurrency goodput:", service['on_time_goodput_comparisons'])
    inputs = HERE/'adaptive_approx_275'
    a, j = [read(inputs/k) for k in ('verified.json','joint90_verified.json')]
    assert a['sha256'] == digest(inputs/'policy.json')
    assert j['sha256'] == digest(inputs/'joint90.json')
    assert j['native_wall_not_measured'] and a['region'] == j['input_domain']
    print(f"CPU {a['region']}: adaptive TV<={a['error_uniform_upper']:.8f}; "
          f"Joint90 first TV<={j['uniform_whole_word_tv_upper']:.8f}, "
          f"already-final>={j['uniform_first_already_exact_lower']:.8f}; "
          f"{j['equal_final_path_checks']} fixture paths")
    rev = read(HERE/'ORAL_CAUSAL_REVISION_DEV48_RECEIPT.json')
    assert rev['source'] == digest(HERE/'DEV48_SOURCE_COUNTS.json')
    assert len(read(HERE/'DEV48_SOURCE_COUNTS.json')['contexts']) == rev['fixed_equal_weight_dev_contexts'] == 48
    print("48-source modelled revision reduction; simultaneous enclosure:",
          rev['simultaneous_source_95pct_enclosure']['change_reduction'])
    trial = read(HERE/'hthompson/HILLSTROM_CPU_RECEIPT.json')
    for exponent, control in [('2.75','fixed_shape256'),('1.5','fixed_skew320')]:
        metrics = trial['panels'][exponent]['methods'][control]['all18_mean']
        print(f"Hillstrom fixed 18 strata alpha {exponent}: "
              f"{100*metrics['abs_quarter_shortfall_risk_error']:.4f}pp mean abs risk error")


if __name__ == '__main__':
    main()
