# box 快照 2026-12-05 11:02 EST（只读）

> 2026-12-05 整理：本快照从 `mainline/box_20261205/` 移到 Grok 工作区。`data/` 下的理论类目录（theory_alpha12、theory_gemini_align、local_global_reference、integer_product_tv、jointtv_equal）在 [../../theory/box_20261205/](../../theory/box_20261205/)，其余实验类目录与本文件同级。下文和 MANIFEST 中的 `data/<名>` 按此对应。
>
> 原始数据：box `/workspace/icml_audit/` 原件与 Air `results/local_runs/`，不入 Git，待上传 Google Drive（暂存清单 `~/a1_runs/raw_for_drive_20261205/README.md`）。
>
> 勘误（12-05 整理后）：`theory/box_20261205/local_global_reference/ORAL_RAW_RATE_STRONG_CONVERSE.md` 里有 2 处相对链接已断（层级加深两级；该文件受 MANIFEST sha256 保护，不改）：`../../../../Claude_worksapce/theory_extension_20261204/CONDITIONAL_INFORMATION.md` 应为仓库根的 `Claude_worksapce/theory_extension_20261204/CONDITIONAL_INFORMATION.md`；`../../../../experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md` 应为 `theory/pro_screen_20261130/exact_powering_complete_theorem.md`。

来源：box `/workspace/icml_audit/` 的精选副本。原始日志、检查点和直方图不入 Git。

**正式文档是上级目录的 [THEORY](../../../../theory/THEORY.md)、[EXPERIMENTS](../../../../results/EXPERIMENTS.md)、[FINDINGS](../../../../results/FINDINGS.md)、[NEXT](../../../../plans/NEXT.md)（results/*.md）。** 打包时的同名冻结副本（T#/L# 旧编号，对应正式文档 §5 的 A#/B#）已在复审后删除。
- data/：源文件快照（路径与 /workspace/icml_audit/ 相同；均 <5 MB，无原始日志/检查点/直方图）
- MANIFEST.md：每个快照的源路径、大小、sha256、mtime；标注 UNFINISHED 的目录在打包时仍有进程在写

## 文档间不一致（打包时发现，未改源文件）
1. **"Image 不是定理所证的算法"（p4_verify/VERIFY_REPORT.md §4、判定段，10:20 EST）vs THEOREMS_ALIGNED.md "定理 E 覆盖 interleaved_image_wald，已证无条件"（P7 10:36 EST 关闭 H1）。** 以后者为准；VERIFY_REPORT 写于 P7 之前。VERIFY_REPORT 里"OpenReview 403，未能对照 §8 原文"也已被 ICLR_FULLTEXT_CHECK.md 取代（复刻判定为忠实）。
2. **THEOREMS_ALIGNED.md 状态表仍把 R3（CFTP 指数尾）列为"已证"贡献；** NOVELTY.md / ICLR_FULLTEXT_CHECK.md 已降级为引用 ICLR Lemma 10（对 p 一致的是块数几何尾，不是原始抽数指数尾）。其追加段还写"ICLR 正文未读"，已过时。
3. **"定理 A"重名**：theory_gemini_align（P3）的"定理 A/A'"是精确尾常数 κ；theory_alpha12/lower 的"定理 A"是"Lemma W = 单标签松弛最优"。本包原以 T7（κ）与 L3（定理 A）区分，正式文档中为 THEORY §5 的 A7 与 B3，正文须改名。
4. **X1 主表 α<2 的"C = ICLR §8 CFTP+Mendo"** 标签错误（ICLR 只定义 α≥2），应为 CALM/Mendo（k=1）；α=1.75 的 C/LW 1.897 在下界改成 max(LW,μ_2) 后为 1.869。x1_gap/RESULTS.md 未改。
5. **尾常数比数值核对**：6 格中 5 格与预测 (α−θ)/(1−θ) 吻合到 ≤0.3%，最后一格 2.227 vs 2.25（差 1.0%），lower/RESULTS.md 未解释。
6. **RC 批量 Zipf V=2000 α=1.5 M=1 = 1.11±0.11、V=20000 M=1/16 = 1.12/1.30 ×UB** 与旧文“RC 逐路径 ≤ UB”表面矛盾；逐路径比较的是基线随机抽数，只有取期望后才 ≤ UB；源文件已注明为重尾 MC 噪声，可靠数字以 X1 精确求积为准。
7. **K=3 LP**：网格 LP 弱于 LW（2.998<3.0），而对称化 LP 探针 K=4 α=1.75 给 4.185≫LW 2.75。两者方法不同，后者未过 H 收敛核查，不可混用。
8. **upper/PREREG.md 时间**：文中曾写 10:40/11:05/11:15，已于 10:52 按 mtime 更正为 ~10:28/10:33；RESULTS 头部"~10:48"与文件 mtime 10:51 一致。
9. **CALM floor 比值两种口径**：0.145/0.46（per-context 均值）vs 0.083/0.278（ratio of sums），g4_calm/RESULTS.md §28 已调和；引用时必须写明口径。
