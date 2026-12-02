# 跨分词器无损推测解码（duet 分支）

问题：草稿模型和目标模型分词器不同时，无损验证的最优接受率是多少，怎样达到，代价多大。

- `THEORY.md`：理论笔记。§0 是已证、草图、猜想的一览表。
- `check_thm1.py`：定理 1 和贪心的数值核对（`python3 check_thm1.py`，需要 numpy、scipy，CPU 几十秒）。
- `lp_block.py`、`check_block_homogeneous.py`、`check_block_heterogeneous.py`：定理 3 的 LP 与数值对比（§10）。

当前结论：每次验证产出一个目标 token 时，最优接受率有精确的反链（最小割）公式，自底向上贪心达到它，Timor 等（ICML 2025）的 SLRS、TLI、union 都严格次优且差距可写成显式量。多 token 块验证的最优值是下一步。
