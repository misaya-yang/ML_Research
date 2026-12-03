# Exp 4: exactness

exact cells: 66, rejected after Holm (0.05, 132 tests): 1. Controls rejected: 23/24.

| law | alpha | method | control | n | draws/output | gof_p | indep_p | TV(emp,target) | holm_reject |
|---|---|---|---|---|---|---|---|---|---|
| geometric0.6 | 11/4 | calibrated | False | 3000 | 58.2 | 0.715 | 0.283 | 0.011 | False |
| geometric0.6 | 11/4 | empirical_power_16 | True | 3000 | 16.0 | 2.56e-193 | 0.582 | 0.149 | control: should be rejected |
| geometric0.6 | 11/4 | rejection | False | 3000 | 22.2 | 0.959 | 0.365 | 0.00397 | False |
| geometric0.6 | 11/4 | two_stage | False | 3000 | 22.8 | 0.839 | 0.348 | 0.00354 | False |
| geometric0.6 | 11/4 | wald | False | 3000 | 19.4 | 0.625 | 0.356 | 0.00448 | False |
| geometric0.6 | 2 | batch | False | 3000 | 10.1 | 0.720 | 0.517 | 0.013 | False |
| geometric0.6 | 2 | cftp | False | 3000 | 8.525 | 0.981 | 0.856 | 0.00642 | False |
| geometric0.6 | 2 | empirical_power_16 | True | 3000 | 16.0 | 4.09e-55 | 0.402 | 0.074 | control: should be rejected |
| geometric0.6 | 2 | first_collision | True | 3000 | 3.382 | 5.63e-26 | 0.385 | 0.081 | control: should be rejected |
| geometric0.6 | 2 | rejection | False | 3000 | 7.824 | 0.206 | 0.838 | 0.017 | False |
| geometric0.6 | 3 | batch | False | 3000 | 25.0 | 0.048 | 0.282 | 0.020 | False |
| geometric0.6 | 3 | cftp | False | 3000 | 26.5 | 0.046 | 0.638 | 0.00742 | False |
| geometric0.6 | 3 | empirical_power_16 | True | 3000 | 16.0 | 3.99e-210 | 0.742 | 0.143 | control: should be rejected |
| geometric0.6 | 3 | first_collision | True | 3000 | 5.917 | 2.57e-110 | 0.817 | 0.137 | control: should be rejected |
| geometric0.6 | 3 | rejection | False | 3000 | 27.8 | 0.040 | 0.157 | 0.011 | False |
| geometric0.6 | 3/2 | calibrated | False | 3000 | 7.965 | 0.563 | 0.636 | 0.014 | False |
| geometric0.6 | 3/2 | empirical_power_16 | True | 3000 | 16.0 | 7.6e-45 | 0.680 | 0.062 | control: should be rejected |
| geometric0.6 | 3/2 | rejection | False | 3000 | 7.902 | 0.592 | 0.426 | 0.010 | False |
| geometric0.6 | 3/2 | two_stage | False | 3000 | 8.159 | 0.880 | 0.669 | 0.012 | False |
| geometric0.6 | 3/2 | wald | False | 3000 | 7.936 | 0.740 | 0.403 | 0.014 | False |
| geometric0.6 | 5/2 | calibrated | False | 3000 | 58.0 | 0.570 | 0.563 | 0.0039 | False |
| geometric0.6 | 5/2 | empirical_power_16 | True | 3000 | 16.0 | 1.74e-123 | 0.145 | 0.117 | control: should be rejected |
| geometric0.6 | 5/2 | rejection | False | 3000 | 17.4 | 0.468 | 0.245 | 0.00851 | False |
| geometric0.6 | 5/2 | two_stage | False | 3000 | 18.6 | 0.513 | 0.456 | 0.00642 | False |
| geometric0.6 | 5/2 | wald | False | 3000 | 18.5 | 0.191 | 0.473 | 0.00747 | False |
| geometric0.6 | 7/2 | calibrated | False | 3000 | 123.8 | 0.180 | 0.701 | 0.00804 | False |
| geometric0.6 | 7/2 | empirical_power_16 | True | 3000 | 16.0 | 7.93e-303 | 0.947 | 0.169 | control: should be rejected |
| geometric0.6 | 7/2 | rejection | False | 3000 | 48.8 | 0.659 | 0.748 | 0.00824 | False |
| geometric0.6 | 7/2 | two_stage | False | 3000 | 45.6 | 0.872 | 0.364 | 0.00431 | False |
| geometric0.6 | 7/2 | wald | False | 3000 | 39.5 | 0.877 | 0.226 | 0.00165 | False |
| third_sixth | 11/4 | calibrated | False | 3000 | 41.0 | 0.916 | 0.598 | 0.0024 | False |
| third_sixth | 11/4 | empirical_power_16 | True | 3000 | 16.0 | 2.79e-36 | 0.915 | 0.071 | control: should be rejected |
| third_sixth | 11/4 | rejection | False | 3000 | 12.2 | 0.246 | 0.118 | 0.014 | False |
| third_sixth | 11/4 | two_stage | False | 3000 | 14.1 | 0.980 | 0.206 | 0.0016 | False |
| third_sixth | 11/4 | wald | False | 3000 | 14.1 | 0.450 | 0.323 | 0.00981 | False |
| third_sixth | 2 | batch | False | 3000 | 6.969 | 0.498 | 0.523 | 0.00952 | False |
| third_sixth | 2 | cftp | False | 3000 | 6.105 | 0.304 | 0.995 | 0.00724 | False |
| third_sixth | 2 | empirical_power_16 | True | 3000 | 16.0 | 7.7e-08 | 0.940 | 0.032 | control: should be rejected |
| third_sixth | 2 | first_collision | True | 3000 | 2.778 | 1.27e-12 | 0.848 | 0.059 | control: should be rejected |
| third_sixth | 2 | rejection | False | 3000 | 5.230 | 0.306 | 0.460 | 0.00862 | False |
| third_sixth | 3 | batch | False | 3000 | 18.4 | 0.310 | 0.489 | 0.00633 | False |
| third_sixth | 3 | cftp | False | 3000 | 19.3 | 0.277 | 0.838 | 0.013 | False |
| third_sixth | 3 | empirical_power_16 | True | 3000 | 16.0 | 2.17e-29 | 0.499 | 0.078 | control: should be rejected |
| third_sixth | 3 | first_collision | True | 3000 | 4.687 | 3.03e-73 | 0.884 | 0.113 | control: should be rejected |
| third_sixth | 3 | rejection | False | 3000 | 14.2 | 0.315 | 0.583 | 0.012 | False |
| third_sixth | 3/2 | calibrated | False | 3000 | 4.406 | 0.597 | 0.898 | 0.00581 | False |
| third_sixth | 3/2 | empirical_power_16 | True | 3000 | 16.0 | 0.156 | 0.368 | 0.011 | CONTROL PASSED (no power) |
| third_sixth | 3/2 | rejection | False | 3000 | 4.338 | 0.482 | 0.255 | 0.011 | False |
| third_sixth | 3/2 | two_stage | False | 3000 | 4.395 | 0.430 | 0.703 | 0.012 | False |
| third_sixth | 3/2 | wald | False | 3000 | 4.329 | 0.883 | 0.494 | 0.00281 | False |
| third_sixth | 5/2 | calibrated | False | 3000 | 43.0 | 0.866 | 0.294 | 0.00258 | False |
| third_sixth | 5/2 | empirical_power_16 | True | 3000 | 16.0 | 7.58e-23 | 0.579 | 0.075 | control: should be rejected |
| third_sixth | 5/2 | rejection | False | 3000 | 10.5 | 0.887 | 0.712 | 0.00409 | False |
| third_sixth | 5/2 | two_stage | False | 3000 | 12.0 | 0.743 | 0.266 | 0.00642 | False |
| third_sixth | 5/2 | wald | False | 3000 | 12.9 | 0.271 | 0.351 | 0.011 | False |
| third_sixth | 7/2 | calibrated | False | 3000 | 96.4 | 0.756 | 0.652 | 0.0035 | False |
| third_sixth | 7/2 | empirical_power_16 | True | 3000 | 16.0 | 2.15e-64 | 0.339 | 0.100 | control: should be rejected |
| third_sixth | 7/2 | rejection | False | 3000 | 24.0 | 0.600 | 0.927 | 0.00743 | False |
| third_sixth | 7/2 | two_stage | False | 3000 | 30.6 | 0.870 | 0.053 | 0.00391 | False |
| third_sixth | 7/2 | wald | False | 3000 | 30.7 | 0.270 | 0.056 | 0.00524 | False |
| zipf8 | 11/4 | calibrated | False | 3000 | 65.6 | 0.208 | 0.322 | 0.019 | False |
| zipf8 | 11/4 | empirical_power_16 | True | 3000 | 16.0 | 1.57e-225 | 0.661 | 0.179 | control: should be rejected |
| zipf8 | 11/4 | rejection | False | 3000 | 29.0 | 0.792 | 0.339 | 0.011 | False |
| zipf8 | 11/4 | two_stage | False | 3000 | 28.6 | 0.976 | 0.907 | 0.00253 | False |
| zipf8 | 11/4 | wald | False | 3000 | 23.9 | 0.997 | 0.479 | 0.00493 | False |
| zipf8 | 2 | batch | False | 3000 | 11.8 | 0.179 | 0.243 | 0.018 | False |
| zipf8 | 2 | cftp | False | 3000 | 9.310 | 0.905 | 0.524 | 0.00606 | False |
| zipf8 | 2 | empirical_power_16 | True | 3000 | 16.0 | 2.59e-53 | 0.886 | 0.108 | control: should be rejected |
| zipf8 | 2 | first_collision | True | 3000 | 3.694 | 1.18e-35 | 0.566 | 0.106 | control: should be rejected |
| zipf8 | 2 | rejection | False | 3000 | 9.707 | 0.252 | 0.593 | 0.015 | False |
| zipf8 | 3 | batch | False | 3000 | 28.7 | 0.087 | 0.310 | 0.016 | False |
| zipf8 | 3 | cftp | False | 3000 | 27.8 | 2.52e-05 | 0.786 | 0.016 | True |
| zipf8 | 3 | empirical_power_16 | True | 3000 | 16.0 | 3.56e-307 | 0.468 | 0.197 | control: should be rejected |
| zipf8 | 3 | first_collision | True | 3000 | 6.649 | 1.21e-151 | 0.116 | 0.158 | control: should be rejected |
| zipf8 | 3 | rejection | False | 3000 | 37.2 | 0.085 | 0.074 | 0.00665 | False |
| zipf8 | 3/2 | calibrated | False | 3000 | 8.379 | 0.800 | 0.777 | 0.010 | False |
| zipf8 | 3/2 | empirical_power_16 | True | 3000 | 16.0 | 1.71e-09 | 0.539 | 0.053 | control: should be rejected |
| zipf8 | 3/2 | rejection | False | 3000 | 8.151 | 0.527 | 0.712 | 0.019 | False |
| zipf8 | 3/2 | two_stage | False | 3000 | 8.580 | 0.149 | 0.451 | 0.016 | False |
| zipf8 | 3/2 | wald | False | 3000 | 8.500 | 0.703 | 0.809 | 0.014 | False |
| zipf8 | 5/2 | calibrated | False | 3000 | 67.1 | 0.884 | 0.946 | 0.00651 | False |
| zipf8 | 5/2 | empirical_power_16 | True | 3000 | 16.0 | 1.75e-140 | 0.754 | 0.151 | control: should be rejected |
| zipf8 | 5/2 | rejection | False | 3000 | 22.8 | 0.315 | 0.394 | 0.014 | False |
| zipf8 | 5/2 | two_stage | False | 3000 | 22.3 | 0.424 | 0.469 | 0.015 | False |
| zipf8 | 5/2 | wald | False | 3000 | 21.0 | 0.686 | 0.844 | 0.014 | False |
| zipf8 | 7/2 | calibrated | False | 3000 | 137.2 | 0.858 | 0.417 | 0.00422 | False |
| zipf8 | 7/2 | empirical_power_16 | True | 3000 | 16.0 | 0.000 | 0.494 | 0.195 | control: should be rejected |
| zipf8 | 7/2 | rejection | False | 3000 | 66.5 | 0.779 | 0.986 | 0.00637 | False |
| zipf8 | 7/2 | two_stage | False | 3000 | 53.1 | 0.467 | 0.152 | 0.00398 | False |
| zipf8 | 7/2 | wald | False | 3000 | 41.5 | 0.091 | 0.156 | 0.00756 | False |
