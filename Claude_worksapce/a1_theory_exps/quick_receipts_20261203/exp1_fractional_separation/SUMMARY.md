# Exp 1: fractional separation

cells: 224; identity |z| (direct MC vs closed form, uncensored): median 0.82, max 4.00 (|z| > 4 in many cells would mean the identity or the code is wrong)

## Verdict (pre-registered: slope gap >= beta/2 on two_heads_tail)

| case | slope_gap | needed | separation | wald_linear |
|---|---|---|---|---|
| two_heads_tail alpha=9/4 | 0.276 | 0.125 | CONFIRMED | OK |
| two_heads_tail alpha=5/2 | 0.484 | 0.250 | CONFIRMED | OK |
| two_heads_tail alpha=11/4 | 0.690 | 0.375 | CONFIRMED | OK |
| two_heads_tail alpha=7/2 | 0.473 | 0.250 | CONFIRMED | OK |

## Fitted slopes of cost vs size (upper half of the size grid)

| family | alpha | method | fitted_slope | se | predicted | largest_size | cost@largest | censored@largest |
|---|---|---|---|---|---|---|---|---|
| two_heads_tail | 9/4 | wald | 0.993 | 0.055 | 1.000 | 64 | 216.8 | 0 |
| two_heads_tail | 9/4 | two_stage | 1.270 | 0.072 | 1.250 | 64 | 357.4 | 0 |
| two_heads_tail | 9/4 | calibrated | 1.041 | 0.076 | 1.000 | 64 | 1094.6 | 0 |
| two_heads_tail | 9/4 | rejection | 2.218 | 0.110 | 2.250 | 64 | 4157.1 | 0 |
| two_heads_tail | 9/4 | min(two_stage,rejection) | 1.270 | 0.072 | 1.250 | 64 | 357.4 |  |
| two_heads_tail | 5/2 | wald | 0.975 | 0.053 | 1.000 | 64 | 221.3 | 0 |
| two_heads_tail | 5/2 | two_stage | 1.459 | 0.031 | 1.500 | 64 | 804.8 | 0 |
| two_heads_tail | 5/2 | calibrated | 1.163 | 0.035 | 1.000 | 64 | 1070.5 | 0 |
| two_heads_tail | 5/2 | rejection | 2.617 | 0.097 | 2.500 | 64 | 1.45e+04 | 0 |
| two_heads_tail | 5/2 | min(two_stage,rejection) | 1.459 | 0.031 | 1.500 | 64 | 804.8 |  |
| two_heads_tail | 11/4 | wald | 0.965 | 0.045 | 1.000 | 64 | 250.1 | 0 |
| two_heads_tail | 11/4 | two_stage | 1.655 | 0.100 | 1.750 | 64 | 1567.2 | 0 |
| two_heads_tail | 11/4 | calibrated | 1.057 | 0.065 | 1.000 | 64 | 824.4 | 0 |
| two_heads_tail | 11/4 | rejection | 2.615 | 0.055 | 2.750 | 64 | 1.98e+04 | 0 |
| two_heads_tail | 11/4 | min(two_stage,rejection) | 1.655 | 0.100 | 1.750 | 64 | 1567.2 |  |
| two_heads_tail | 7/2 | wald | 0.958 | 0.077 | 1.000 | 64 | 417.5 | 0 |
| two_heads_tail | 7/2 | two_stage | 1.431 | 0.069 | 1.500 | 64 | 1630.4 | 0 |
| two_heads_tail | 7/2 | calibrated | 1.077 | 0.020 | 1.000 | 64 | 1684.1 | 0 |
| two_heads_tail | 7/2 | rejection | 3.471 | 0.062 | 3.500 | 64 | 3.07e+05 | 0 |
| two_heads_tail | 7/2 | min(two_stage,rejection) | 1.431 | 0.069 | 1.500 | 64 | 1630.4 |  |
| uniform | 9/4 | wald | 0.944 | 0.032 | 1.000 | 256 | 729.7 | 0 |
| uniform | 9/4 | two_stage | 0.863 | 0.057 | 1.000 | 256 | 580.7 | 0 |
| uniform | 9/4 | calibrated | 0.618 | 0.027 | 1.000 | 256 | 945.7 | 0 |
| uniform | 9/4 | rejection | 1.204 | 0.035 | 1.250 | 256 | 2318.2 | 0 |
| uniform | 9/4 | min(two_stage,rejection) | 0.863 | 0.057 | 1.000 | 256 | 580.7 |  |
| uniform | 5/2 | wald | 0.882 | 0.037 | 1.000 | 256 | 934.7 | 0 |
| uniform | 5/2 | two_stage | 0.998 | 0.033 | 1.000 | 256 | 1224.7 | 0 |
| uniform | 5/2 | calibrated | 0.726 | 0.044 | 1.000 | 256 | 1529.8 | 0 |
| uniform | 5/2 | rejection | 1.573 | 0.047 | 1.500 | 256 | 9039.2 | 0 |
| uniform | 5/2 | min(two_stage,rejection) | 0.998 | 0.033 | 1.000 | 256 | 1224.7 |  |
| uniform | 11/4 | wald | 0.957 | 0.027 | 1.000 | 256 | 1155.2 | 0 |
| uniform | 11/4 | two_stage | 1.088 | 0.044 | 1.250 | 256 | 3216.1 | 0 |
| uniform | 11/4 | calibrated | 0.867 | 0.045 | 1.000 | 256 | 2669.7 | 0 |
| uniform | 11/4 | rejection | 1.773 | 0.035 | 1.750 | 256 | 3.55e+04 | 0 |
| uniform | 11/4 | min(two_stage,rejection) | 1.088 | 0.044 | 1.250 | 256 | 3216.1 |  |
| uniform | 7/2 | wald | 0.873 | 0.00979 | 1.000 | 256 | 2114.1 | 0 |
| uniform | 7/2 | two_stage | 0.987 | 0.057 | 1.167 | 256 | 4514.5 | 0 |
| uniform | 7/2 | calibrated | 0.779 | 0.043 | 1.000 | 256 | 5490.4 | 0 |
| uniform | 7/2 | rejection | 2.435 | 0.020 | 2.500 | 256 | 1.85e+06 | 0 |
| uniform | 7/2 | min(two_stage,rejection) | 0.987 | 0.057 | 1.167 | 256 | 4514.5 |  |
| zipf | 9/4 | wald | 0.188 | 0.089 |  | 256 | 51.9 | 0 |
| zipf | 9/4 | two_stage | 0.298 | 0.046 |  | 256 | 51.9 | 0 |
| zipf | 9/4 | calibrated | 0.191 | 0.044 |  | 256 | 160.2 | 0 |
| zipf | 9/4 | rejection | 0.521 | 0.087 |  | 256 | 90.6 | 0 |
| zipf | 9/4 | min(two_stage,rejection) | 0.299 | 0.045 |  | 256 | 51.9 |  |
| zipf | 5/2 | wald | 0.292 | 0.019 |  | 256 | 64.7 | 0 |
| zipf | 5/2 | two_stage | 0.299 | 0.089 |  | 256 | 85.4 | 0 |
| zipf | 5/2 | calibrated | 0.291 | 0.114 |  | 256 | 163.0 | 0 |
| zipf | 5/2 | rejection | 0.511 | 0.046 |  | 256 | 163.8 | 0 |
| zipf | 5/2 | min(two_stage,rejection) | 0.299 | 0.089 |  | 256 | 85.4 |  |
| zipf | 11/4 | wald | 0.207 | 0.063 |  | 256 | 66.5 | 0 |
| zipf | 11/4 | two_stage | 0.387 | 0.050 |  | 256 | 134.6 | 0 |
| zipf | 11/4 | calibrated | 0.336 | 0.038 |  | 256 | 194.5 | 0 |
| zipf | 11/4 | rejection | 0.484 | 0.072 |  | 256 | 204.9 | 0 |
| zipf | 11/4 | min(two_stage,rejection) | 0.387 | 0.050 |  | 256 | 134.6 |  |
| zipf | 7/2 | wald | 0.226 | 0.021 |  | 256 | 108.5 | 0 |
| zipf | 7/2 | two_stage | 0.217 | 0.049 |  | 256 | 144.0 | 0 |
| zipf | 7/2 | calibrated | 0.221 | 0.040 |  | 256 | 312.7 | 0 |
| zipf | 7/2 | rejection | 0.701 | 0.054 |  | 256 | 993.1 | 0 |
| zipf | 7/2 | min(two_stage,rejection) | 0.217 | 0.049 |  | 256 | 144.0 |  |
