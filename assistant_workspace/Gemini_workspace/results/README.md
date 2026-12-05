# Gemini 实验结果目录（`results/`）与整理原则

## 一、实验结果整理原则（强制遵守）

1. **入 Git 完整报告与精简证书，绝不入原始数据**：
   - `results/` **存放**：
     - **完整的 Markdown 实验报告（`.md` 不限制大小）**：必须完整涵盖核心实验结果、主表与消融数据、置信区间/统计检验、正式判定（`PASS` / `KILL` / `FRAGILE` / `NOT-PASS` / `DESCRIPTIVE`）、适用范围及负结果，不因字数限制而省略核心结论与数据；
     - **实验摘要与汇总索引**（如本文件）；
     - **精简 JSON 汇总证书**（`results/receipts/`，仅 JSON 汇总建议单文件 `< 200 KB`）。
   - **原始数据不跟 Git 走，统一归档到 Google Drive**：包括原始词表/概率池（`.npy`/`.npz`）、模型权重、逐次分片压缩包（`.tgz`/`.zip`）、完整原始日志（`.log`）、二进制编译产物（`.so`）以及超过 200 KB 的原始 JSON/CSV/JSONL 明细账本。
2. **原始件可追溯校验**：
   - 每份上传至 Google Drive 的原始数据包，在本目录报告或下表中必须登记：**本地/Drive 归档名、原件字节数、原件 SHA-256、以及对应的复现脚本路径（`../script/`）**。
3. **结论口径严格分层**：
   - 每项结论必须显式标注类型：`[证明]`（解析证明）、`[数值证书]`（精确算术或 CPU 蒙特卡洛认证回执）、`[实测]`（真机 GPU 计时/交付）；
   - 必须写清**样本单位、适用范围、对比基线、置信口径与负结果/边界条件**，不把筛选子集或离线回放冒充全体/真机胜出。
4. **不覆盖已有封存回执**：
   - 新增实验追加新文件名或新版本号，修订统计口径时保留旧 SHA-256 记录并写明差异。

---

## 二、已封存实验报告与核心结论摘要

### 详细报告
- [CPU_SPRINT_20261205_REPORT.md](CPU_SPRINT_20261205_REPORT.md) — 2026-12-05 旧 G4 48 核零 GPU 突击 4 项定案总报告。
- 关联理论与审计分析见 `../theory/`（[THEOREM_I_INSTANCE_OPTIMALITY.md](../theory/THEOREM_I_INSTANCE_OPTIMALITY.md)、[THEORY_AUDIT_AND_NEW_PROOFS.md](../theory/THEORY_AUDIT_AND_NEW_PROOFS.md)、[AGY_RESEARCH_REVIEW.md](../theory/AGY_RESEARCH_REVIEW.md)）。

### 核心结果总表

| 编号 | 实验项目 | 类型 | 正式判定 | 关键结论与适用范围 | 精简回执 | 复现脚本 |
|---|---|---|---|---|---|---|
| **R1** | **`hybrid_bound` (E7, H2/H3 抢救定案)** | `[数值证书]` | **H2 `KILL`（6/6 格）** | 3 家族×64 前缀、$M\in\{32,128\}$、$\varepsilon\in\{0.5\%,1\%\}$：H2 主设计认证预算 `3.36–>4.0×E[T]` 全劣于纯 Wald（`2.98–4.45×`）；H3 调优仅省 0–10%。**纯 Wald + 截止回退胜出。** | [hybrid_bound_salvage_receipt.json](receipts/hybrid_bound_salvage_receipt.json) | 汇总自旧 G4 384 `.npz`（见 Drive 归档清单） |
| **R2** | **Theorem I + 自适应停时门（36 对抗族 + 832 真实 LLM 谱）** | `[证明]` `[数值证书]` | **PASS** | 36/36 $\chi^2$ 精确性全过（min $p=0.01085$）。`Image-Wald(r=⌊α⌋)` 在 36 组非均匀对抗族上恒稳有界（`α=3.75` 快 ICLR §8 达 **59.6×** 均匀 / **42.8×** 非均匀 spike+flat，并证出固定 `r=2` 在 `3.75` 退化）；832 全词表真实 LLM 谱 `α=2.75/3.5/3.75` 全面胜出（`3.75` 省 **33–45%**），`α=2.25` 上 `lazy_r1` / `Adapt(M=32)` 反胜 `r=2` 5–9%。 | [adaptive_gate_receipt.json](receipts/adaptive_gate_receipt.json) | [adaptive_gate_sprint.cpp](../script/adaptive_gate_sprint.cpp) |
| **R3** | **局部 Fisher vs 全局 KL 有限预算桥（CPU Gate 1）** | `[数值证书]` | **PASS** | 无下溢对数空间精确 ROC（至 $10^{-936}$）+ 零 MC 整批 TV：`p=0.8, α=2.75`（Fisher=1.00, KL=4.385）在 `n/M=2..4` 内，所有通用精确法按时交付塌缩至 $10^{-5}\text{–}10^{-936}$，全部 i.i.d. 近似卡死在 `5.4–9.8%`（Theorem S(b) 墙），**非 i.i.d. `BinomTr` 降至 `0.30–0.51%`**；三分类同步验证。 | [local_global_bridge_receipt.json](receipts/local_global_bridge_receipt.json) | [local_global_bridge_exact.py](../script/local_global_bridge_exact.py) |
| **R4** | **`RC-batch` X1 全 768 全词表语境** | `[数值证书]` | **主判据 `NOT-PASS` / `F=0` 消融互补** | 18 组联合/配对 $\chi^2$ 全过（min $p=0.00468$）。主判据 `α=1.50, M=1024, F=4` 控制变量估计 **`0.8493 [0.8434, 0.8554]`**（未过 `≤0.50`；揭穿裸 MC `0.4220` 重尾低估）。post-dev `F=0` 消融在 `α=2.25` 胜 ICLR §8 与 Image-Wald **19–25%**、在 `α=1.75` Qwen1.5B 省 **36.3%**。 | [rc_batch_x1_receipt.json](receipts/rc_batch_x1_receipt.json) | [rc_batch_x1_safe.cpp](../script/rc_batch_x1_safe.cpp) |
| **R5** | **Zipf($\theta$) 速率 & 192 无筛选真实 LLM 谱联合 TV（Theorem Z/S）** | `[数值证书]` | **PASS（附紧预算边界）** | 4 C++ 采样器 $\chi^2$ 全过；Zipf($\theta$) 验证 $\rho\ge 1$ 远快于 plug-in $-1.0$ 斜率；3 家族×64 无筛选前缀 `M=32/128` 验证 `plugin/factorial/jk` 联合 TV 同向塌缩至 $M/n$ 墙，同时诚实标出 `n ≲ E[T_M]` 时纯弃权精确法劣于近似。 | [joint_tv_zipf_audit_summary.json](receipts/joint_tv_zipf_audit_summary.json) | [wald_zipf_tv.cpp](../script/wald_zipf_tv.cpp) · [hidden_logit_joint_tv_audit.py](../script/hidden_logit_joint_tv_audit.py) |
| **R6** | **分数幂 vs $k=2$ 批量交付审计（已修定理 1 与统计口径）** | `[证明]` `[数值证书]` | **PASS（仅限筛中谱）** | 仅对 3 家族 768 前缀中评估门筛出的 25 个归档谱、异温目标比较成立（无条件二元 KL Chernoff 联合 99% 下界胜幅 +0.85 至 +13.18 pp @ `M=4096`，+12.62 至 +21.62 pp @ `M=32768`）；1.5B 完整留出无全体赢，**不作真机加速主张**。 | [cert_audit_receipt.json](receipts/cert_audit_receipt.json) · [cross_model_transfer_receipt.json](receipts/cross_model_transfer_receipt.json) · [extended_cpu_audit_receipt.json](receipts/extended_cpu_audit_receipt.json) | [verify_k2_vs_fractional.py](../script/verify_k2_vs_fractional.py) · [extended_cpu_suite.py](../script/extended_cpu_suite.py) |

---

## 三、原始数据与大文件 Google Drive 归档清单（不入 Git）

> 下表记录被排除在 Git 之外的原始/大件数据及其原件校验值；上传 Google Drive 后可在此补充对应 Drive 路径或链接。

| 原始资产 | 本地/远端源路径（未入 Git） | 大小 | 原件 SHA-256 | Google Drive 归档状态 |
|---|---|---:|---|---|
| Zipf & 192 前缀完整联合 TV 原始回执 | `results/local_runs/g4-oral-wave2-20261205/icml2027_master/joint_tv_zipf_audit_receipt.json` | 1,554,714 B | `f3f1552fe3c246974c9a7621b0ffa3b5c2bbb50553b5ef970452c8ece5c612ab` | 待上传 Drive（精简版已入 `receipts/joint_tv_zipf_audit_summary.json`） |
| 12-05 CPU 突击原始运行日志包 | `results/local_runs/g4-oral-wave2-20261205/cpu_sprint_20261205/*.log` | ~239 KB | 见本机目录 | 待上传 Drive（汇总结论已入 `CPU_SPRINT_20261205_REPORT.md`） |
| `hybrid_bound` 384 个原始 `.npz` | `a1-calm-g4:/content/jointtv_equal/hybrid_bound/out/*.npz` | ~30 MB | 汇总回执 `a0c6a2b86fa3...` | 精简汇总已抢救入 `receipts/hybrid_bound_salvage_receipt.json` |
| X1 真实 LLM 全词表光谱池（`.npy`） | `a1-calm-g4:/content/a1-oral-g4-pipeline/out/S3_llm_spectra/` | 数百 MB | 见既有主线光谱清单 | 原始大光谱池，仅存 Drive/远端，不入 Git |
