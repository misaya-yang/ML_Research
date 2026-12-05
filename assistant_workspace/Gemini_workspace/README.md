# Gemini Workspace (`assistant_workspace/Gemini_workspace/`)

> **定位**：多 AI 协作中 Gemini 负责的独立工作区（与 [theory/THEORY.md](../../theory/THEORY.md)、[results/EXPERIMENTS.md](../../results/EXPERIMENTS.md)、[results/FINDINGS.md](../../results/FINDINGS.md) 互为参照，不覆盖其他协作方文件与已有封存回执）。
> **目录与数据原则**：
> - `theory/`：纯理论证明、逐行数学审计与反例分析；
> - `results/`：**放完整的 Markdown 实验报告（`.md` 不限制大小，完整涵盖核心实验结果）、实验摘要、正式判定与精简 JSON 汇总证书（仅 JSON 建议单文件 `< 200 KB`）**；**原始数据不跟 Git 走，统一上传 Google Drive**，在 [results/README.md](results/README.md) 中登记原件路径、字节数与 SHA-256；
> - `plan/`：论文蓝图、阶段排期与操作手册；
> - `script/`：纯可复现实验源码（`.cpp`/`.py`，不含 `.so` 二进制或大文件）。
> - **证据标注约定**：`[证明]` 解析证明 · `[数值证书]` 精确算术或 CPU 蒙特卡洛认证回执 · `[实测]` 真机 GPU 实测 · `[计划]` 排期与手册。

---

## 目录结构

```text
assistant_workspace/Gemini_workspace/
├── README.md                              # 本索引
├── results/                               # 实验结果摘要、结论、实验报告与精简证书（原始数据入 Google Drive）
│   ├── README.md                          # 实验结果整理原则 + 结论总表 + Google Drive 原件校验清单
│   ├── CPU_SPRINT_20261205_REPORT.md      # [证明][数值证书] 12-05 48 核 CPU 突击总报告（4 项定案）
│   └── receipts/                          # 8 份精简 JSON 汇总证书（均 <160 KB）
├── theory/                                # 理论推导、证明与逐行审计
│   ├── THEOREM_I_INSTANCE_OPTIMALITY.md   # [证明] Image-Wald(r=⌊α⌋) 一般输入普遍逐实例最优
│   ├── THEORY_AUDIT_AND_NEW_PROOFS.md     # [证明] T1/T2/T4/T5/D1–D7 审计 + Theorem Z / Theorem S
│   └── AGY_RESEARCH_REVIEW.md             # [证明][数值证书] 分数幂 vs k=2 批量交付审计（已修定理 1 与口径）
├── plan/                                  # 论文蓝图、当前排期与新卡操作手册
│   ├── CURRENT_PRIORITY_PLAN_20261205.md  # [计划] 12-05 午后最新优先级与算力闸门
│   ├── MASTER_PLAN_ICML2027.md            # [计划] ICML 2027 9 页主文蓝图与剪枝清单
│   └── TOMORROW_NEW_CARD_RUNBOOK.md       # [计划] 新 G4/A100 验收与 v3 iclr-m1 运行手册
└── script/                                # 纯可复现 C++17/Python 实验源码
    ├── adaptive_gate_sprint.cpp           # Theorem I / Adapt-Image-Wald 48 核 OpenMP 引擎
    ├── rc_batch_x1_safe.cpp               # 精确真标签 RC-batch 48 核 OpenMP 引擎（含 100k 安全上限）
    ├── local_global_bridge_exact.py       # 无下溢对数空间精确二项/三项 ROC + 零 MC 整批 TV
    ├── wald_zipf_tv.cpp                   # Zipf(θ) 与多输出联合 TV 精确采样 C++17 引擎
    ├── hidden_logit_joint_tv_audit.py     # Zipf(θ) 速率与 192 真实 LLM 前缀联合 TV 审计
    ├── literal_marked.cpp                 # 标记重数与批量交付基线 C++ 源码
    ├── concrete_baselines.cpp             # 具体基线 C++ 实现
    ├── verify_k2_vs_fractional.py         # 分数幂 vs k=2 证书复算脚本
    └── extended_cpu_suite.py              # 扩展 CPU 套件
```

---

## 核心成果速览

### 1. `results/` — 实验摘要、结论与实验报告（原始数据入 Google Drive）

| 文件 | 标签 | 核心内容 |
|---|---|---|
| [results/README.md](results/README.md) | `[规范]` `[总表]` | **实验结果整理原则**（存完整的 Markdown 实验报告——`.md` 不限制大小、完整涵盖核心实验结果——以及摘要/判定/精简 JSON 证书；原始池、日志、权重与超大明细账本不入 Git，统一传 Google Drive 并登记 SHA-256）+ R1–R6 结论总表 + Google Drive 原件清单。 |
| [results/CPU_SPRINT_20261205_REPORT.md](results/CPU_SPRINT_20261205_REPORT.md) | `[证明]` `[数值证书]` | 12-05 旧 G4 48 核零 GPU 突击 4 项定案：(1) `hybrid_bound` (E7) 抢救结案 **H2 `KILL`**（6/6 格）；(2) Theorem I 36 $\chi^2$ 全过 + 36 对抗族（快 ICLR §8 至 **59.6×**）+ 832 全词表真实 LLM 谱验证；(3) 局部 Fisher vs 全局 KL 有限预算桥 **Gate 1 `PASS`**（精度达 $10^{-936}$）；(4) `RC-batch` X1 768 语境（主判据 `α=1.50` `0.849` 未过 `≤0.5`，`F=0` 消融在 `α=2.25` 胜 ICLR §8 与 Image-Wald **19–25%**）。 |
| `results/receipts/*.json` | `[数值证书]` | 8 份精简 JSON 汇总证书（均 `<160 KB`；1.55 MB 完整回执已精简为 `joint_tv_zipf_audit_summary.json` 并登记原件 SHA-256）。 |

### 2. `theory/` — 理论证明与数学审计

| 文件 | 标签 | 核心内容 |
|---|---|---|
| [THEOREM_I_INSTANCE_OPTIMALITY.md](theory/THEOREM_I_INSTANCE_OPTIMALITY.md) | `[证明]` | **解决 `mainline/NEXT.md` §4 公开问题 #3**：证明真机部署算法 `interleaved_image_wald(α, r = ⌊α⌋)` 对**任意可数分布 $p$** 与任意非整数 $\alpha > 1$ 普遍逐实例最优（$\mathbb{E}_p[T_{\mathrm{img}}(k)] \le \frac{M_\alpha}{1-\beta}\mathrm{OPT}_\alpha(p)$）；证出固定 $r < k$ 在 $\beta > r/k$ 时超线性退化（如 $\alpha=3.75, r=2 \implies N^{25/24}$）；附 `Adapt-Image-Wald(k, B)` 推论。 |
| [THEORY_AUDIT_AND_NEW_PROOFS.md](theory/THEORY_AUDIT_AND_NEW_PROOFS.md) | `[证明]` | 逐行审计既有主线 T1 / T2 / T4 / T5 与 `DEPTH_THEORY` D1–D7（定位并修复 D7 的 $o(M)\to\Theta(M)$ 错误及 D3/D5/T2/T5 缺口）；给出 **Theorem Z**（Zipf($\theta$) 硬预算极小极大 $\Theta(n^{-(\alpha-\theta)})$，含 $\rho=1$ 无 $\log$）与 **Theorem S**（单次拟合估计器 de Finetti 墙 $\Omega(\min\{1, M/n\})$）完整证明。 |
| [AGY_RESEARCH_REVIEW.md](theory/AGY_RESEARCH_REVIEW.md) | `[证明]` `[数值证书]` | 采纳 `DOTS_AGY_REVIEW_20261205.md` 审计意见修复后的分数幂 vs $k=2$ 批量交付分析（移位分位耦合定理 1 + 无条件二元 KL Chernoff 联合 99% 下界，严格限定在归档筛选谱范围）。 |

### 3. `plan/` — 实验计划与操作手册

| 文件 | 标签 | 用途 |
|---|---|---|
| [CURRENT_PRIORITY_PLAN_20261205.md](plan/CURRENT_PRIORITY_PLAN_20261205.md) | `[计划]` | **最新执行排期**（已合入 11:31 封存的 CALM-L M=32 4.98× 确认集、Theorem I、E7 KILL、Gate 1 PASS 与新 G4 排障分工）。 |
| [MASTER_PLAN_ICML2027.md](plan/MASTER_PLAN_ICML2027.md) | `[计划]` | ICML 2027 9 页主文结构、Paper 2 拆分边界与 4 周里程碑。 |
| [TOMORROW_NEW_CARD_RUNBOOK.md](plan/TOMORROW_NEW_CARD_RUNBOOK.md) | `[计划]` | 对齐 Codex v3 `iclr-m1` 的新卡预检、5 项线上踩坑清单与一键复现步骤。 |

### 4. `script/` — 纯代码复现入口

- **零依赖独立复算局部 vs 全局有限预算桥**（无需大模型光谱，CPU ~8 秒）：
  ```bash
  python3 assistant_workspace/Gemini_workspace/script/local_global_bridge_exact.py /tmp/lg_repro.json
  ```
- **编译 Theorem I / `RC-batch` 48 核 OpenMP 动态库**：
  ```bash
  g++ -O3 -std=c++17 -fopenmp -shared -fPIC assistant_workspace/Gemini_workspace/script/adaptive_gate_sprint.cpp -o /tmp/adaptive_gate_sprint.so
  g++ -O3 -std=c++17 -fopenmp -shared -fPIC assistant_workspace/Gemini_workspace/script/rc_batch_x1_safe.cpp -o /tmp/rc_batch_x1_safe.so
  ```

---

## SHA-256 校验清单（2026-12-05）

| 相对路径 | 字节 | SHA-256 |
|---|---:|---|
| `plan/CURRENT_PRIORITY_PLAN_20261205.md` | 4,844 | `ab6c2881eee91e612794a31de7d2ece1acc70720aa5d115fa711b9ed448da216` |
| `plan/MASTER_PLAN_ICML2027.md` | 23,228 | `6189248e2330dcd1d2ca869cc1265b7a6962bdf7dfa7e1f749c8c3108e587f8c` |
| `plan/TOMORROW_NEW_CARD_RUNBOOK.md` | 13,809 | `a8b48484fad5e25ba831a374b43264dc66f72d9c60001d88dda1aaa4c0aff22a` |
| `results/CPU_SPRINT_20261205_REPORT.md` | 10,707 | `5b776b04613ff9be4b22cecef7d2f63b00101242b89394c0c820b18b51485257` |
| `results/README.md` | 7,512 | `7dcc2cbd6d550664121b5d15e675cef2cdf0d6590ac8a12408f7e92ee3521b8e` |
| `results/receipts/adaptive_gate_receipt.json` | 152,663 | `45cc30a077d3b7ff0752611e8257afa6bbad56a945abc733788541ef4833f023` |
| `results/receipts/cert_audit_receipt.json` | 14,448 | `372fa7d776b9302bcb344801290a5d3256f15a93fbe010a6acbf7620275c4264` |
| `results/receipts/cross_model_transfer_receipt.json` | 22,293 | `3cfbb7491ad39afd468f717c200e60351ab9941946ea7acf281aa5bc995a494b` |
| `results/receipts/extended_cpu_audit_receipt.json` | 138,699 | `8c8ed8192527aa12e03de754571886b33ae93779a2f875375212986019ec0e92` |
| `results/receipts/hybrid_bound_salvage_receipt.json` | 15,320 | `a0c6a2b86fa3fbb352e31414796bb335e873077e16c7c2e42159bb9f6de4f909` |
| `results/receipts/joint_tv_zipf_audit_summary.json` | 47,123 | `1990b7d5f45dd50e659d601134b277358c5ec0354e52f33accc273d8b0941ae6` |
| `results/receipts/local_global_bridge_receipt.json` | 53,295 | `50f5eb1bb6817dcd1813a87cab25044cf2c6e32aeabb8bdca1f9664fae260589` |
| `results/receipts/rc_batch_x1_receipt.json` | 68,020 | `67d9ac3359db939a7223fc404d79b2129edc02c47a654c541d61a6140b8667c1` |
| `script/adaptive_gate_sprint.cpp` | 12,171 | `eac6c6d47082becac9919513fb1dc2c29a228778da02bbd3134176e1d1e4e964` |
| `script/concrete_baselines.cpp` | 9,772 | `a7c732db74f134719742bd215254818462c406b752e82366c41df9f2f4ca8ce7` |
| `script/extended_cpu_suite.py` | 41,628 | `1d45c860b00ebe7bd2d3b5d4075bf1ec5d62c9a4e4bc3ac573e2484bf54b52d8` |
| `script/hidden_logit_joint_tv_audit.py` | 26,400 | `afb13e352983e445dfe511f5f8fcb648c804bc47207d36ebc48bc7c096e610ba` |
| `script/literal_marked.cpp` | 11,362 | `af43efe1f79c2c21f6191fc64e5e6cfb5caf37e1252ed8e9ef3743a245d1938a` |
| `script/local_global_bridge_exact.py` | 11,705 | `6f30f0de12dfe3baee9b101fcf9d8df704de69e08209cb5ba1131e13f158571f` |
| `script/rc_batch_x1_safe.cpp` | 8,718 | `b611388ba80e93f458d1755172f9867ea59bd0e77646b033867d4e8561389c5d` |
| `script/verify_k2_vs_fractional.py` | 45,170 | `a81ae6fa230ab7a1137dbd4bd56aa03305912fe4fb1c95074d97f288ca55bef7` |
| `script/wald_zipf_tv.cpp` | 16,977 | `29132de73db85c383a523c4cc944d53467e6450b4fd3592e315e06eaa1d3f59e` |
| `theory/AGY_RESEARCH_REVIEW.md` | 62,910 | `03ec0cbb426d4b37c2f173408a1fd4b37b2d0fcaefec0f6a3c84e6ad6ee8a65b` |
| `theory/THEOREM_I_INSTANCE_OPTIMALITY.md` | 10,987 | `49f9f2cf7d9c088f3c9e9fbb30fec1bc1590b6537ea148b26e1b54173cc406be` |
| `theory/THEORY_AUDIT_AND_NEW_PROOFS.md` | 37,294 | `7dbc90bb3fa2115123fe60a548abfe4ceecc440036c32379079549277dabf858` |
