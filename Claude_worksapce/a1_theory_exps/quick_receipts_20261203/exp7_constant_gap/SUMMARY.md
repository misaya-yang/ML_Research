# Exp 7: worst-case constant gap of the Wald gate, by R bin

gate_ratio = (kR + (k/mu_k)^beta (Z_k/Z_alpha) mu_k) / ((1-beta)R): closed form, the gap that remains even with an optimal inner integer sampler (ICLR'27 Thm 2). total_ratio uses the Monte Carlo E[T_k] of the CFTP stage actually used. Both are maxima over the searched candidates, i.e. lower bounds on the true worst case. The R < 10 bin is dominated by near-point masses, where (1-beta)R ~ 1 is a weak lower bound; the constant that matters asymptotically is the one in the large-R bins.

| alpha | beta | R bin | max gate_ratio | max total_ratio (MC) | its se | its E[T_k]/mu_k | max wald/R (MC) | argmax |
|---|---|---|---|---|---|---|---|---|
| 9/4 | 0.250 | [1, 10) | 5.333 | 5.333 |  | 1.000 | 4.000 | dirichlet+refined: masses[:3]=[5.13e-09, 7.92e-11, 8.14e-11] counts[:3]=[1, 1, 1] |
| 9/4 | 0.250 | [10, 100) | 5.138 | 7.594 | 0.224 | 2.566 | 5.696 | head_tail+refined: masses[:3]=[0.108, 8.92e-10] counts[:3]=[1, 1000000000] |
| 9/4 | 0.250 | [100, 1000) | 3.931 | 6.179 | 0.193 | 2.858 | 4.634 | head_tail+refined: masses[:3]=[0.0202, 5.51e-09] counts[:3]=[1, 177827941] |
| 9/4 | 0.250 | [1000, 10000) | 3.144 | 3.945 | 0.069 | 2.677 | 2.959 | two_heads_tail+refined: masses[:3]=[0.0037, 0.00395, 9.92e-10] counts[:3]=[1, 1, 1000000000] |
| 9/4 | 0.250 | [10000, 100000) | 2.814 | 3.047 | 0.016 | 2.579 | 2.285 | two_heads_tail+refined: masses[:3]=[0.00129, 0.00125, 9.97e-10] counts[:3]=[1, 1, 1000000000] |
| 9/4 | 0.250 | [100000, 1e+06) | 2.708 | 2.778 | 0.00576 | 2.672 | 2.084 | two_heads_tail+refined: masses[:3]=[0.000448, 0.000434, 9.99e-10] counts[:3]=[1, 1, 1000000000] |
| 9/4 | 0.250 | [1e+06, 1e+07) | 2.679 | 2.698 | 0.00158 | 2.599 | 2.023 | two_heads_tail+refined: masses[:3]=[0.000198, 9.91e-05, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 9/4 | 0.250 | [1e+07, inf) | 2.670 | 2.677 | 0.000446 | 2.984 | 2.007 | two_heads_tail+refined: masses[:3]=[6.03e-05, 5.17e-05, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 5/2 | 0.500 | [1, 10) | 8.000 | 8.000 |  | 1.000 | 4.000 | dirichlet+refined: masses[:3]=[1.0, 7.68e-09, 7.52e-09] counts[:3]=[1, 1, 1] |
| 5/2 | 0.500 | [10, 100) | 7.997 | 12.5 | 0.392 | 2.547 | 6.245 | head_tail: masses[:3]=[0.1, 9e-10] counts[:3]=[1, 1000000000] |
| 5/2 | 0.500 | [100, 1000) | 7.884 | 11.8 | 0.260 | 2.000 | 5.884 | two_heads_tail+refined: masses[:3]=[0.0103, 6.63e-06, 9.9e-10] counts[:3]=[1, 1, 1000000000] |
| 5/2 | 0.500 | [1000, 10000) | 6.558 | 8.917 | 0.167 | 1.922 | 4.459 | two_heads_tail+refined: masses[:3]=[0.00146, 9.44e-07, 9.99e-10] counts[:3]=[1, 1, 1000000000] |
| 5/2 | 0.500 | [10000, 100000) | 4.879 | 6.180 | 0.095 | 2.480 | 3.090 | two_heads_tail+refined: masses[:3]=[0.000409, 0.000213, 9.99e-10] counts[:3]=[1, 1, 1000000000] |
| 5/2 | 0.500 | [100000, 1e+06) | 4.242 | 4.679 | 0.034 | 2.808 | 2.339 | two_heads_tail+refined: masses[:3]=[0.000117, 0.00012, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 5/2 | 0.500 | [1e+06, 1e+07) | 4.100 | 4.263 | 0.00771 | 2.621 | 2.131 | two_heads_tail+refined: masses[:3]=[2.58e-08, 7.61e-09, 1e-06] counts[:3]=[1, 1, 1000000] |
| 5/2 | 0.500 | [1e+07, inf) | 4.028 | 4.080 | 0.00278 | 2.911 | 2.040 | two_heads_tail+refined: masses[:3]=[1.87e-05, 1.92e-05, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [1, 10) | 16.0 | 16.0 |  | 1.000 | 4.000 | dirichlet+refined: masses[:3]=[1.0, 8.16e-08, 2.87e-08] counts[:3]=[1, 1, 1] |
| 11/4 | 0.750 | [10, 100) | 16.0 | 26.2 | 0.770 | 2.483 | 6.547 | head_tail: masses[:3]=[0.1, 9e-10] counts[:3]=[1, 1000000000] |
| 11/4 | 0.750 | [100, 1000) | 16.0 | 24.2 | 0.549 | 2.034 | 6.060 | two_heads_tail+refined: masses[:3]=[0.00982, 0.000231, 9.9e-10] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [1000, 10000) | 15.8 | 23.5 | 0.534 | 1.995 | 5.866 | two_heads_tail+refined: masses[:3]=[0.00101, 2.98e-05, 9.99e-10] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [10000, 100000) | 12.9 | 20.8 | 0.564 | 2.629 | 5.210 | two_heads_tail+refined: masses[:3]=[0.000143, 0.000141, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [100000, 1e+06) | 9.377 | 11.8 | 0.118 | 2.740 | 2.943 | two_heads_tail+refined: masses[:3]=[0.000273, 0.000258, 9.99e-07] counts[:3]=[1, 1, 1000000] |
| 11/4 | 0.750 | [1e+06, 1e+07) | 8.798 | 10.2 | 0.089 | 2.707 | 2.540 | two_heads_tail+refined: masses[:3]=[1.82e-05, 1.79e-05, 1e-09] counts[:3]=[1, 1, 1000000000] |
| 11/4 | 0.750 | [1e+07, inf) | 8.582 | 9.611 | 0.046 | 2.768 | 2.403 | two_heads_tail+refined: masses[:3]=[7.85e-06, 7.43e-06, 1e-09] counts[:3]=[1, 1, 1000000000] |
