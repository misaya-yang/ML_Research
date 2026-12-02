# results/

题号对应 [../RESEARCH_INDEX.md](../RESEARCH_INDEX.md)。

## 进 git 的证据

| 路径 | 题 | 说明 |
|---|---|---|
| `disclosure/`、`ewt/`、`finite_state/`、`diagnostics/`、`pro/` | 1 冷启动 IMH | **冻结，永不覆盖** |
| `first_passage/` | 2 精确首达 | 含 MBPP56 祖先证书回执，[README](first_passage/README.md) |
| `evidence/` | 2、4 | P-GCD 与续写的只读快照，单次生成证据 |
| `prefix_sampling/` | 4 前缀分叉 | [证据表](prefix_sampling/README.md) |
| `diffusion_audit/` | 6 扩散 | `SHA256SUMS` 可从仓库根目录用 `shasum -a 256 -c` 复核 |
| `pro_screen/` | 9 A1 | [结论](pro_screen/README.md) |

| [a1_colab/](a1_colab/README.md) | 9 A1 | A100 开发面板、哈希、成本证书与截止理论 |
| [shared_assumption/](shared_assumption/README.md) | 15 Agent | 选对率、上游评分与条件定理回执 |

## 本机运行 `local_runs/`

不进 git，只在这台 Mac 上。规则：不改、不删别人创建的目录，新运行另建目录。下表按题归类；标“未核实”的只按名称和日期归类，没有读报告。

| 题 | 目录 |
|---|---|
| 1 冷启动 IMH（11-22） | `X0-*`、`X1-*`、`X1e-*`、`X2-*`、`X3-*`、`X4-*`、`X6syn-*`、`X8-*`、`X9a-*`、`X9b-*`、`X10*-*`、`X11*-*`、`TEST-*`、`TESTEXT-*`、`theory_checks-20261122`、`QW15-*` |
| 2 精确首达（11-23~25） | `POWERMH-*`、`powermh-*`、`first-passage-*`、`native-firstpass-*`、`native-lazy-rank-*`、`native-minif2f-verdicts-*`、`native-consformer-coloring-*`、`tabucol-consformer-*`、`native-weighted-math`、`speculative-mh-*`、`56-observed-frontier-*`、`pgcd-finite-policy-20261124`、`math-cap-continuation-20261124` |
| 3 First-answer（11-23） | `first-answer-*` |
| 4 前缀分叉（11-24~25） | `restart-headroom-20261124`、`restart-live-20261125`、`claude-cutoff-restart-20261125`、`claude-gate1-20261125`、`claude-e1p-plan-20261125`、`e1p-20261125`、`ancestry-budget-20261125`、`ministral-frozen-live-20261125`、`native-smc-continuation-20261125` |
| 6 扩散（11-26~27） | `particle-mdg-20261126`、`particle-mdg-20261127-followup`、`kl-mis-doob-20261127`、`v2-bf-hard-20261126`、`v2fix-bf-20261126`、`test2_shared_prefix_mis_20261127`、`fp-diag-20261127` |
| 7 视觉谱方向（11-26） | `dense-spectra-20261126` |
| 8 外部分析包 | `b1_a1_20261127`、`mf_sds_killgate_20261127`、`mf_sds_killgate2_20261127`、`repulsive_passk_kg_20261127` |
| 9 A1 | `pro-a1-real`、`pro-a1-cross`、`pro-a1-answers`、`pro-a1-asymmetric`、`pro-a1-gpu-confirmation` |
| 10 Resolution law | `resolution_law_20261128` |
| 11 评测配比迁移 | `independent_directions_20261128` |
| 12 反超预报 | `prospective_rank_reversal_20261129`、`rank_reversal_decisions_20261129` |
| 13 KB 缓存 | `kb_cache_updates_20261129` |
| 14 Goedel / Lean | `first-proof-study-20261123`、`semantic-decoding-feasibility-*`（未核实） |
| 未核实 | `acc-reconcile-20261125`、`cstar-pilot-20261125`、`icml-anchor-audit-20261125`、`research-mechanism-audit-20261124`、`verification-e2e-20261124` |

### 占空间最多的目录

如需腾空间，请由用户决定：

| 目录 | 大小 | 注意 |
|---|---:|---|
| `first-proof-study-20261123` | 20G | 11-23 的 Goedel 进程仍挂着，其中一个处于暂停状态 |
| `dense-spectra-20261126` | 8.3G | 第 7 题，已停 |
| `kb_cache_updates_20261129` | 7.8G | 第 13 题，已停 |
| `ancestry-budget-20261125` | 4.8G | 内含 `mlx_env/`，多个旧包用它当运行环境 |
| `pgcd-finite-policy-20261124` | 2.9G | 第 2 题，已停 |
