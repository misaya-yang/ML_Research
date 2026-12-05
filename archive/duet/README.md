# archive/duet — 历史 Duet 材料（已归档，非当前主线）

## Duet 是什么
2026-12-01 到 12-03，Claude 在独立的 `duet` 分支（`origin/duet`）上做的一轮"备选方向"探索，
和 A1 幂采样主线并行：跨分词器无损推测解码、top-k/只给样本的目标、API 审计（身份检验）、
黑盒在线蒸馏等。结论：这些方向都没有成为主线，已转为"死方向/备份"。
2026-12-03 Misaya 把跨分词器部分和"读行"证书搬到 main，2026-12-04 的整理提交（`1e26a1a`）把它们放进
`archive/dead_directions/`，本次再归拢到 `archive/duet/`。

## 时间线（美东时间 EST）
| 时间 | 提交 | 内容 |
|---|---|---|
| 12-01 22:22–22:45 | e0d10e8d … 8481ab1f（`origin/duet`） | 三个备选方向的评估、跨分词器理论笔记、多 token 块验证 LP、非同时性结果、shortlist 修正 |
| 12-01 22:59 | f754cc3d | top-k/只给样本目标笔记、M4 跨分词器 gap 脚本 |
| 12-02 01:38 | cd5883e8 | API 审计身份检验（判定弱/卡住）、Hellinger 链核对 |
| 12-02 01:47 | e9ff2791 | 第二轮候选：黑盒 on-policy 蒸馏（独立方向已死） |
| 12-02 01:58 | d6eea80e | 跨分词器块最优：价格对偶、2/γ gap 族、局部性证书 |
| 12-02 02:12–02:13 | 871ae283, 93c37570 | 猜想 C 被证伪（2/(l-1) 典型族）、路径结构引理、分支长度脚本 |
| 12-03 09:15–09:18 | e66c2cef, da628e36（main） | 在 Air 上准备跨分词器实验；剪枝界审计、改用 prompt-cluster 推断 |
| 12-04 21:51 | 1e26a1ab（main） | 整理主线，Duet 文件移入 `archive/dead_directions/` |

## 索引（共 38 个 Duet 文件，全部低于 1MB，均留在 git；没有原始大文件需要放 Drive）
| 路径 | 内容 | 类别 |
|---|---|---|
| [EVALUATION_2026-12-02.md](EVALUATION_2026-12-02.md) | 三个备选方向的评估结论与 shortlist，Duet 的总入口 | 历史 |
| [cross_tokenizer/](cross_tokenizer/) | 跨分词器无损推测解码。`THEORY.md`（§0 为已证/草图/猜想一览）、`README.md` | 历史 |
| cross_tokenizer/`check_thm1.py`、`lp_block.py`、`check_block_homogeneous.py`、`check_block_heterogeneous.py` | 定理 1 与定理 3（多 token 块验证 LP）的数值核对 | 历史 |
| cross_tokenizer/[block_opt/](cross_tokenizer/block_opt/) | 块最优：价格对偶、2/γ gap 族、局部性反例与搜索、典型目标搜索 | 历史 |
| cross_tokenizer/[conj_c/](cross_tokenizer/conj_c/) | 猜想 C 被证伪（2/(l-1) 典型族）、路径结构检查、分支搜索及 5 个运行日志 | 历史 |
| cross_tokenizer/[m4_gap/](cross_tokenizer/m4_gap/) | 在真实异分词器模型对上测最优接受率与 SLRS/TLI 差距的脚本，含 `RUN_TONIGHT.md`、`test_pruning_bounds.py`（main 上 12-03 的版本，比 duet 分支新） | 历史 |
| [api_audit/](api_audit/) | API 审计身份检验（判定弱/卡住）、Hellinger 链核对 | 历史（已死） |
| [blackbox_distill/](blackbox_distill/) | 黑盒 on-policy 蒸馏（独立方向已死） | 历史（已死） |
| [topk_sampling/](topk_sampling/) | top-k/只给样本目标的笔记与固定样本方案检查 | 历史 |
| [partial_rows/certificates/indistinguishable_all.json](partial_rows/certificates/indistinguishable_all.json) | "读行"不可区分证书：qwen、top_k=20、margin 1/200，含 root panel sha256；191,976 字节，原始证书，低于 1MB 暂留 git | 历史 |

## 仍有价值的部分去了哪里
没有需要升级到顶层 `theory/`、`scripts/` 的 Duet 内容：主线（幂采样 A1）不依赖它们。
若以后重启跨分词器方向，从 `cross_tokenizer/THEORY.md` 读起。

## 导入说明
`origin/duet` 分支的 35 个文件已全部进入本目录（未合并分支，分支本身未改动）：26 个新导入，
6 个与 main 上已有版本完全相同，3 个（`m4_gap/README.md`、`gapcore.py`、`measure_gap.py`）保留 main 上更新的版本
（12-03 的剪枝界审计与 prompt-cluster 推断改动，加上本次路径文字修正）。

## 路径变更
- `archive/dead_directions/duet_cross_tokenizer/` → `archive/duet/cross_tokenizer/`
- `archive/dead_directions/duet_partial_rows/` → `archive/duet/partial_rows/`
- 空目录 `duet/` 已删除
