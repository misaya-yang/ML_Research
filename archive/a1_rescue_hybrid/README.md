# A1：混合访问与单源控制存档

这一支是另一个实验合同，不是 A1 淘汰评估的复跑。其[混合访问裁决](DECISION.md)只涉及特定结构族，不恢复 ICML 主线；独立淘汰评估以[60 题终稿](../a1_rescue_evaluation/DECISION.md)为准。

[锁定条件](STUDY.md)、[理论](ACCESS_THEORY.md)、[复现入口](REPRODUCE.md)和[各运行回执](receipts/)都保留。原文由旧工作树指向 `results/local_runs/<run>/...`，现用本目录的 `receipts/<run>/...` 找同一字节的存档。封存 ZIP 如复现需用，可在外部 archive 的原工作树中取回，不入 Git。

SHA256SUMS 保留原路径，不重写：`experiments/a1_rescue/` 对应本目录，`results/local_runs/` 对应 `receipts/`。依赖原布局或绝对路径的运行从本机归档的原工作树复现。
