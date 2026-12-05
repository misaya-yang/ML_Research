# scripts

共享实验代码与复跑入口；精简回执随代码放在各自的 `evidence/`、`receipts/` 下。

- [a1_fractional/](a1_fractional/)：主线代码、证明稿和精简回执；双卡流水线在 `budget_hull/colab_pipeline/`，周末核心复算 `budget_hull/verify_weekend_core.py`
- [a1_colab/](a1_colab/README.md)：答案池流水线与 GPU 抢卡说明（[GPU_CLAIM.md](a1_colab/GPU_CLAIM.md)）及已入库的 `claim_gpu*.rs`
- [a1_a100_pivot/](a1_a100_pivot/)：A100 转向期的编排与 worker
- [calm_native_275/](calm_native_275/README.md)：CALM-L α=2.75 冻结实机复现（SHA 表签定，不改源码）
