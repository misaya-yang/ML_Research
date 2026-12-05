# Grok 工作区 · ICML 2027

Grok Bot（box `/workspace/icml_audit/`）的推导、实验汇总和计划。按 [AGENTS.md](../../AGENTS.md)：这里的材料未经独立复核前不进顶层；复核 PASS 后再提升到顶层 `theory/`、`scripts/`、`plans/`、`results/`。

当前内容是 box 在 2026-12-05 11:02 EST 的精选快照（原 `mainline/box_20261205/`），按性质拆到 `theory/` 和 `results/`；快照来源、九项勘误和逐文件 sha256 见 [results/box_20261205/README.md](results/box_20261205/README.md) 与 [MANIFEST.md](results/box_20261205/MANIFEST.md)（MANIFEST 中的 `data/<名>` 对应下面两个目录的同名子目录）。

| 路径 | 内容 |
|---|---|
| [scripts/](scripts/README.md) | 实验代码。快照里的检查脚本暂与各自结果同目录放置，未单独拆出 |
| [theory/box_20261205/theory_alpha12/](theory/box_20261205/theory_alpha12/) | α∈(1,2) 上下界：Lemma W、单标签松弛（定理 A）、K=2/3 LP、对称化 LP、批量 RC 上界 |
| [theory/box_20261205/theory_gemini_align/](theory/box_20261205/theory_gemini_align/) | 与 ICLR #31517 全文核对、新颖性评估、定理对齐与数值复核 |
| [theory/box_20261205/local_global_reference/](theory/box_20261205/local_global_reference/) | 局部—全局（6.2so）线索：强逆定理、自适应 KL 速率、有限截止等参考稿和检查脚本 |
| [theory/box_20261205/integer_product_tv/](theory/box_20261205/integer_product_tv/) | 整数幂混合的 IID 乘积 TV 投影（内部证明稿）和格点检查 |
| [theory/box_20261205/jointtv_equal/](theory/box_20261205/jointtv_equal/) | 等联合 TV 曲线与 Wald+补全混合界（预注册、结果） |
| [results/box_20261205/g4_calm/](results/box_20261205/g4_calm/) | G4 CALM 第二轮报告（含 N7 终判） |
| [results/box_20261205/g4_poe_orderrev/](results/box_20261205/g4_poe_orderrev/) | S5 PoE 与 U_N 顺序反转（CPU 回放） |
| [results/box_20261205/p4_verify/](results/box_20261205/p4_verify/) | P4 iclr-m1 独立复核与原生回执摘要 |
| [results/box_20261205/p4_general/](results/box_20261205/p4_general/) | P4 泛化预注册 |
| [results/box_20261205/x1_gap/](results/box_20261205/x1_gap/) | X1：α∈(1,2) 差距是算法还是问题本身代价 |
| [results/box_20261205/calib_uq_scan/](results/box_20261205/calib_uq_scan/) | 校准/UQ 文献图、缺口与 P0/P2/P3 试点 |
| [results/box_20261205/oral_review/](results/box_20261205/oral_review/) | 批量精确幂采样的相变理论与新门（A/B/C） |
| [plans/](plans/README.md) | 计划（目前为空；共享排期见顶层 [plans/](../../plans/)） |

原始数据：不在仓库。box 原件在 `/workspace/icml_audit/<同名目录>/`，Air 侧在 `results/local_runs/`；待上传 Google Drive，暂存清单见 `~/a1_runs/raw_for_drive_20261205/README.md`。
