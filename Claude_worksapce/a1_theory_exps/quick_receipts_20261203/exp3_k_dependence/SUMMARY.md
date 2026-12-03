# Exp 3: k-dependence, F_k vs C_k

Two-label CFTP formula vs ICLR'27 App B.1 exact fair-coin costs:

| k | formula | paper |
|---|---|---|
| 2 | 5.000 | 5.000 |
| 3 | 16.5 | 16.5 |
| 4 | 46.5 | 46.5 |

## Verdict (pre-registered: batch cost/F_k inside [log2/12, 720] and log-slope in k < 0.3 on the larger half of the k grid)

| family | batch cost/F_k min | max | log-slope in k | verdict |
|---|---|---|---|---|
| fair_coin | 0.547 | 1.242 | -1.256 | FLAT (uniform-in-k holds) |
| uniform_64 | 3.579 | 5.485 | 0.00179 | FLAT (uniform-in-k holds) |
| zipf_256 | 2.149 | 4.865 | 0.014 | FLAT (uniform-in-k holds) |

## All cells

| family | k | method | cost | cost/F_k | cost/mu_k | rejection_exact/F_k | censored | source |
|---|---|---|---|---|---|---|---|---|
| fair_coin | 2 | batch | 5.280 | 0.547 | 2.112 | 0.414 | 0 | MC |
| fair_coin | 2 | cftp | 4.370 | 0.453 | 1.748 | 0.414 | 0 | MC |
| fair_coin | 3 | batch | 17.2 | 0.743 | 4.160 | 0.433 | 0 | MC |
| fair_coin | 3 | cftp | 14.7 | 0.638 | 3.568 | 0.433 | 0 | MC |
| fair_coin | 4 | batch | 24.6 | 0.770 | 4.239 | 0.688 | 0 | MC |
| fair_coin | 4 | cftp | 45.7 | 1.428 | 7.864 | 0.688 | 0 | MC |
| fair_coin | 5 | batch | 62.1 | 1.242 | 8.237 | 0.920 | 0 | MC |
| fair_coin | 5 | cftp | 137.9 | 2.759 | 18.3 | 0.920 | 0 | MC |
| fair_coin | 6 | batch | 70.1 | 0.715 | 7.541 | 0.959 | 0 | MC |
| fair_coin | 6 | cftp | 278.8 | 2.845 | 30.0 | 0.959 | 0 | MC |
| fair_coin | 7 | batch | 100.2 | 0.745 | 9.057 | 1.413 | 0 | MC |
| fair_coin | 7 | cftp | 784.2 | 5.831 | 70.9 | 1.413 | 0 | MC |
| fair_coin | 8 | batch | 114.7 | 0.649 | 8.922 | 2.161 | 0 | MC |
| fair_coin | 8 | cftp | 1456.9 | 8.241 | 113.3 | 2.161 | 0 | MC |
| uniform_64 | 2 | batch | 65.4 | 3.579 | 6.113 | 7.000 | 0 | MC |
| uniform_64 | 2 | cftp | 31.3 | 1.712 | 2.924 | 7.000 | 0 | MC |
| uniform_64 | 3 | batch | 269.5 | 4.211 | 9.138 | 129.0 | 0 | MC |
| uniform_64 | 3 | cftp | 166.9 | 2.608 | 5.660 | 129.0 | 0 | MC |
| uniform_64 | 4 | batch | 637.9 | 4.556 | 11.7 | 3774.3 | 0 | MC |
| uniform_64 | 4 | cftp | 648.9 | 4.635 | 11.9 | 3774.3 | 0 | MC |
| uniform_64 | 5 | batch | 1347.0 | 5.461 | 16.1 | 1.37e+05 | 0 | MC |
| uniform_64 | 5 | cftp | 1965.8 | 7.970 | 23.5 | 1.37e+05 | 0 | MC |
| uniform_64 | 6 | batch | 2040.7 | 5.314 | 17.6 | 5.64e+06 | 0 | MC |
| uniform_64 | 6 | cftp | 6278.8 | 16.4 | 54.1 | 5.64e+06 | 0 | MC |
| uniform_64 | 7 | batch | 2931.9 | 5.310 | 19.4 | 2.51e+08 | 0 | MC |
| uniform_64 | 7 | cftp | 1.63e+04 | 29.5 | 108.0 | 2.51e+08 | 0 | MC |
| uniform_64 | 8 | batch | 4118.7 | 5.485 | 22.0 | 1.18e+10 | 0 | MC |
| uniform_64 | 8 | cftp | 5.06e+04 | 67.3 | 269.6 | 1.18e+10 | 0 | MC |
| zipf_256 | 2 | batch | 24.3 | 2.149 | 3.711 | 2.787 | 0 | MC |
| zipf_256 | 2 | cftp | 15.6 | 1.380 | 2.383 | 2.787 | 0 | MC |
| zipf_256 | 3 | batch | 56.8 | 3.761 | 4.690 | 13.5 | 0 | MC |
| zipf_256 | 3 | cftp | 49.0 | 3.246 | 4.049 | 13.5 | 0 | MC |
| zipf_256 | 4 | batch | 95.8 | 4.732 | 5.492 | 53.1 | 0 | MC |
| zipf_256 | 4 | cftp | 111.4 | 5.499 | 6.381 | 53.1 | 0 | MC |
| zipf_256 | 5 | batch | 115.0 | 4.447 | 5.076 | 208.4 | 0 | MC |
| zipf_256 | 5 | cftp | 189.4 | 7.324 | 8.361 | 208.4 | 0 | MC |
| zipf_256 | 6 | batch | 154.3 | 4.865 | 5.557 | 834.2 | 0 | MC |
| zipf_256 | 6 | cftp | 308.2 | 9.715 | 11.1 | 834.2 | 0 | MC |
| zipf_256 | 7 | batch | 176.1 | 4.668 | 5.364 | 3416.5 | 0 | MC |
| zipf_256 | 7 | cftp | 546.0 | 14.5 | 16.6 | 3416.5 | 0 | MC |
| zipf_256 | 8 | batch | 197.8 | 4.511 | 5.225 | 1.43e+04 | 0 | MC |
| zipf_256 | 8 | cftp | 785.4 | 17.9 | 20.8 | 1.43e+04 | 0 | MC |
