# Exp7: alpha 2.75

Full extreme archive: 291/291 checkpoints. SHA-256 of original SUMMARY.md: `9df9b0cd58c215ad0b559b9bdc2695035f28a87b588bf755009498b434303287`. Full source retained in the M4 experiment output.

| alpha | beta | R bin | max gate_ratio | max total_ratio (MC) | its se | its E[T_k]/mu_k | max wald/R (MC) | total winner censored | gate argmax | total argmax |
|---|---|---|---|---|---|---|---|---|---|---|
| 11/4 | 0.750 | [1, 10) | 16.0 | 16.4 | 0.055 | 1.045 | 4.090 | 0 | dirichlet+refined: masses[:3]=[7.07e-08, 1.0, 6.99e-08] counts[:3]=[1, 1, 1] | head_tail: masses[:3]=[0.98, 2e-11] counts[:3]=[1, 1000000000] |
| 11/4 | 0.750 | [10, 100) | 16.0 | 26.6 | 0.270 | 2.542 | 6.654 | 0 | head_tail: masses[:3]=[0.1, 9e-10] counts[:3]=[1, 1000000000] | two_heads_tail: masses[:3]=[0.113, 0.0565, 8.31e-10] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [100, 1000) | 16.0 | 24.2 | 0.178 | 2.023 | 6.038 | 0 | two_heads_tail+refined: masses[:3]=[0.00982, 0.000231, 9.9e-10] counts[:3]=[1, 1, 1000000000] | two_heads_tail+refined: masses[:3]=[0.00982, 0.000231, 9.9e-10] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [1000, 10000) | 15.8 | 23.5 | 0.171 | 1.998 | 5.872 | 0 | two_heads_tail+refined: masses[:3]=[0.00101, 2.98e-05, 9.99e-10] counts[:3]=[1, 1, 1000000000] | two_heads_tail+refined: masses[:3]=[0.00101, 2.98e-05, 9.99e-10] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [10000, 100000) | 12.9 | 21.5 | 0.200 | 2.772 | 5.385 | 0 | two_heads_tail+refined: masses[:3]=[0.000143, 0.000141, 1e-09] counts[:3]=[1, 1, 1000000000] | two_heads_tail+refined: masses[:3]=[0.000143, 0.000141, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [100000, 1e+06) | 9.377 | 11.7 | 0.037 | 2.708 | 2.933 | 0 | two_heads_tail+refined: masses[:3]=[0.000273, 0.000258, 9.99e-07] counts[:3]=[1, 1, 1000000] | two_heads_tail+refined: masses[:3]=[0.000273, 0.000258, 9.99e-07] counts[:3]=[1, 1, 1000000] |
| 11/4 | 0.750 | [1e+06, 1e+07) | 8.798 | 10.3 | 0.026 | 2.862 | 2.571 | 0 | two_heads_tail+refined: masses[:3]=[1.82e-05, 1.79e-05, 1e-09] counts[:3]=[1, 1, 1000000000] | two_heads_tail+refined: masses[:3]=[1.82e-05, 1.79e-05, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [1e+07, inf) | 8.582 | 9.593 | 0.015 | 2.737 | 2.398 | 0 | two_heads_tail+refined: masses[:3]=[7.85e-06, 7.43e-06, 1e-09] counts[:3]=[1, 1, 1000000000] | two_heads_tail+refined: masses[:3]=[7.85e-06, 7.43e-06, 1e-09] counts[:3]=[1, 1, 1000000000] |

The denominator is (1−β)R, a lower bound, not the optimum. The best observed overall ratio here is 26.6 with MC SE 0.270 (95% normal interval at the selected fixed witness ≈26.1–27.1, not a simultaneous interval for the grid maximum). The gate alone contributes at least k/(1−β)=8 relative to this denominator. An absolute 2×-to-this-lower-bound goal cannot be met with this gate; this is not a lower bound on the ratio to OPT. Search maxima are not certified upper bounds.

Recreate summary on saved checkpoints, no resampling: `python Claude_worksapce/a1_theory_exps/exp7_constant_gap.py --out "$HOME/a1_runs/extreme" --extreme --summarize_only`.
