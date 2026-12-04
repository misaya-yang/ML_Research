# Reproducing the finite checks

Run each Python script in this directory with Python 3. The scripts write their receipts to standard output. The programs use the standard library plus NumPy, SciPy, or mpmath where imported. All random experiments use the fixed seeds in the code. The 120,000-output run counts IID source calls. The exact arithmetic checks below have no sampling error.

| Script | Saved output | Quantity |
|---|---|---|
| integer_verify.py | integer_receipt.json | Integer batch certificates and product checks |
| verify_phase.py | verification_receipt.txt | Fractional discrete construction and endpoint checks |
| check_gate.py | check_gate.out | Stopped counts, lower-bound certificates and fixed-order examples |
| check_window.py | check_window.out | Independent batch construction |
| check_regular.py | regular_receipt.txt | Regular spectral families |
| cftp_verify.py | cftp_receipt.json | Finite collision maps and the uniform rate |
| fair_batch_verify.py | fair_batch_receipt.json | Fair-binary costs of the specified doubling batch |
| uniform_gamma.py | uniform_gamma.json | Two-clock law and query cost, 120,000 outputs |
| cftp_all_law_check.py | cftp_all_law_receipt.json | Variance, image transfer and extremal exponent |
| fixed_ratio_check.py | fixed_ratio_receipt.json | Rational interval proof of the fixed-11/4 upper constant |
| verify_p5_spectrum.py | p5_spectrum_receipt.txt | Weighted batch probabilities on finite histograms |
| verify_p5_phase.py | p5_phase_receipt.txt | Two signs of spectral distortion and 600 grouped spectra |
| hard_budget_verify.py | hard_budget_receipt.txt | 62 partition polytopes and exact conflicting optima |
| finite_lp_verify.py | finite_lp_receipt.txt | 24 primal/dual brackets; floating-point candidate solutions are certified with rational arithmetic |
| prefix_repair_verify.py | prefix_repair_receipt.txt | 20 prefix tables, forced insertion and residual restoration |
| histogram_lp_verify.py | histogram_lp_receipt.txt | One-position deletion, ties and cumulative table reconstruction |
| verify_gray_tail.py | gray_tail_receipt.txt | Dominant head with a flat tail and 16,288 residual histograms |
| analytic_boundary_verify.py | analytic_boundary_receipt.txt | 210 lower-integer boundary comparisons and five exact-form acceptance evaluations |
| score_and_lift.py | score_and_lift_receipt.txt | Conditional scores and exact bucket correction |

Example: from this directory, run `python -B fixed_ratio_check.py` and compare its standard output with fixed_ratio_receipt.json. The fixed-ratio certificate checks its root enclosures by integer comparisons. The LP's finite checking levels do not supply a convergence rate for its infinite limit. The proofs of countable-support statements are in the Markdown files one directory above.
