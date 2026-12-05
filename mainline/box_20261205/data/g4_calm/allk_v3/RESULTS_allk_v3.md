# CALM all-k v3 (calm-allk-priority-20261205-v3) — COMPLETED (finished.json 09:29 EST; status phase=finished, pid 403038)
Predecessor outcome completed, research_success true. Canary 192 cells + main 18432 cells (96 prefixes x 6 k x 2 models x 4 arms x 4 reps), no crash.
Main ledger sha 9a4f770c...; summary sha 7b1bf506.... Archive: calm_allk_v3.tgz sha256 8ec7a606... (extracted in ex/; canary cells and supervisor log excluded). Scope per summary: historical panel transfer, finite caps, empirical F_k reference only.
Delivery rate (complete/384) and mean paid draws, leave-out (LO) vs CFTP vs balanced-rec (BR) vs direct reject (DR):
model k | LO deliv/paid | CFTP deliv/paid | BR deliv/paid | DR deliv
L  k2: 1.00/9397  | 1.00/6859  | 1.00/10325 | 0.43
L  k3: 0.99/31115 | 1.00/26784 | 0.23/223456| 0.05
L  k4: 0.98/53760 | 0.94/66485 | 0.73/113077| 0.01
L  k5: 0.91/68864 | 0.76/111627| 0.11/245237| 0.00
L  k6: 0.88/88128 | 0.61/143584| 0.09/246944| 0
L  k8: 0.83/110880| 0.40/190315| 0.44/177205| 0
XL k2: 1.00/11648 | 1.00/8267  | 1.00/14037 | 0.39
XL k3: 0.97/39072 | 0.995/34464| 0.24/219947| 0.04
XL k4: 0.97/67349 | 0.91/81515 | 0.64/134016| 0.03
XL k5: 0.87/82795 | 0.71/128789| 0.14/237024| 0.01
XL k6: 0.83/100469| 0.53/161152| 0.10/244971| 0.005
XL k8: 0.79/127744| 0.37/198624| 0.42/177077| 0
Paired LO-CFTP paid (95% CI): k2 +2539 [1685,3509] (CFTP cheaper); k3 +4331 [821,8299] CFTP cheaper; k4 -12725 [-19392,-6581]; k5 -42763 [-52075,-34005]; k6 -55456 [-64864,-46795]; k8 -79435 [-93387,-66251] (LO cheaper) [model L]. XL same signs: k2 +3381, k3 +4608, k4 -14165, k5 -45995, k6 -60683, k8 -70880 (all CIs exclude 0).
Paired LO-BR paid: k2 -928 [-2571,352] (tie); k3..k8 LO cheaper by 49k-192k (all CIs exclude 0).
Caveat: paid is capped (262144 physical cap, many 'raw' = censored outcomes), so means for CFTP/BR at k>=5 are censoring-limited lower bounds; delivery rate is the cleaner metric. Crossover vs CFTP in paid: between k=3 and k=4.
