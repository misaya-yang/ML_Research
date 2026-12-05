# P4 iclr-m1 独立复核（2026-12-05 10:03–10:20 EST）
只读。Air 包 ~/projects/ICML_2027/results/local_runs/oral-joint-handoff/new-card-20261205/redo/ 整体拷入 redo/；G4 原始逐次回执经 colab exec（只读、stdout 回传、不写盘）取得于 raw/（dev 51 + confirm 585 个文件，sha256 全部与 complete.json 的封印一致，0 不符；G4 上 complete.json 与 Air 副本逐字节相同）。handoff tgz sha=ca059e2a… 与 dispatch 断言一致；protocol.src 18 个源文件 hash 全部与 handoff 内文件一致。
路径：回执 redo/p4-clean-receipts/{dev,confirm}/；run_redo.sh 在 redo/staged/run_redo.sh（=handoff tgz 内 run_redo.sh），G4 上为 /content/p4-clean-handoff/。

## (1) 数字复算 — PASS
- 用回执代码自己的 compare/seal_tally 按真实运行顺序重放：dev 79/79、confirm 79/79 字段逐位一致（含 bootstrap 上界；bootstrap 依赖前缀顺序，按 sha 排序重放上界为 0.3170，换 3 个新种子 20000 次为 0.3160–0.3164，即蒙特卡洛噪声 ±0.0015）。
- 独立实现：Image 512/512、0.013781 s、506 行；ICLR 509/512、0.050787 s、2517 行；pair 426/512、0.221645 s、11916.5 行；prechecked 512/512、0.014514 s、546 行；比值 0.271345；primary_readout 由代码规则（两外部对手 passes_prefix_ci）得到 wall_and_rows。round halves 0.2805/0.2635 复现。
## (2) 精确性
- 原生回执不记录输出标签（cell() 只存 paid/elapsed 等），CALM 上逐语境 χ² 无法做。代码自带 self-test 仅 3 原子玩具、600 次、容差 .045，很弱。
- 我在 box CPU 上用原封代码（interleaved_image_wald / sample_old / prechecked_wald）对精确 q_2.75 做 χ²：15 个分布（Qwen7B/Mistral 全词表 10 个语境 z2=0.07–0.88、toy3、zipf200、Zipf-50k z2=0.0006/0.004/0.02、heads+flat z2=0.002），Image 每个 6万–20万样本，全部未拒（最小 p=0.018 在 zipf200@6万，20万复测 p=0.859；CALM 类弥散分布最小 p=0.184）。结论：算法层面精确 PASS；原生 CALM 运行本身没有精确性证据。
## (3) 公平性
- 同上下文、同种子：每个 (prefix,rep) 四臂 reset 到同一 common-native 种子，first_micro 摘要 0 不符，即共同随机数配对。同卡同 boot（RTX PRO 6000，UUID/boot 锁）。
- 计时范围：elapsed 含 reset+上下文预填（约 4.4 ms，各臂相同）+ 逐 256 行生成 + 词投影 + Python 采样器；不含每前缀 4096 行 pilot（只用于分层）。wall≈4.5 ms+18.4 µs/行，四臂斜率相同（18.2–18.5），采样器 CPU 开销 0.15 ms（Image）对 0.55 ms（ICLR）。所以墙钟差几乎完全来自生成行数；去掉预填比值为 0.203（含预填对 Image 是保守的）。
- 预热/顺序：每前缀先跑 pilot；confirm 位置平衡（每臂每位置 128 次），位置效应小；温度 40–47°C、SM 2347–2422 MHz。
- 截止与失败：SLA 2 s、上限 32768 行；ICLR 3 次、pair 86 次失败全部是“rows”上限（耗时约 0.60 s），没有一次触到 2 s。0.271 用的是所有尝试的实际耗时（失败按其 0.60 s 计入）。只算双方都交付：0.2861；失败按满 SLA 罚：0.2337（delivery_wall_penalty_ratio）。
- 预取：dev 在 256/1024/4096 中逐臂选，全部选 256；confirm 只跑 256。
## (4) Image 是什么
interleaved_image_wald(r=2)：k=2 的 lazy CFTP 提议，β=0.75 的 Mendo 型 power_coin，但每次 flip 不是“再抽一个看是否等于 x”，而是 r=2 碰撞停时门（随机 rank∈{1,2}，x 的第 rank 次命中不晚于首个 2-碰撞），门与 CFTP 惰性交错推进。ICLR 臂 sample_old = 同一个 cftp + 单抽 flip 的 Mendo；两臂只差门。这正是 REVIEW_THEORY B2 指出的“lazy-CFTP image + r-碰撞门”，不是定理覆盖的 T1 倍增批 + k-碰撞停时币 + Mendo 门。ICLR 臂是本地复现，包内自注“不是作者的运行二进制”；OpenReview 页 403，未能对照 §8 原文。
## (5) 预注册与留出 — PASS
面板 822e914f… 由 freeze() 按哈希排序分 16 dev/64 confirm，与 P0–P3 面板及 wall dev/holdout 排重；hash 写死在 run_redo.sh；判据写在 ICLR_EVIDENCE_GATE.md v3 与代码中（源 hash 封入 protocol）。confirm 仅在 dev admit 后开启。G4 上此前两次 P4 尝试（p4-after-allk、p4-idle-context）都停在 PRECHECK_STOP，无任何计时数据；matched-1024 版从未运行。未见 confirm 面板被提前打开的证据。
## 稳健性
| 口径 | Image/ICLR |
|---|---|
| 均值比（头条） | 0.271，prefix bootstrap 95% 上界 0.316 |
| 双方都交付 | 0.286 |
| 失败计满 SLA | 0.234 |
| 中位数比 | 0.399 |
| 逐前缀比的几何均值 | 0.376 |
| 逐前缀比中位数 | 0.33（范围 0.11–1.00） |
| 去掉 ICLR 最慢 1/3/5 个前缀 | 0.283/0.311/0.334 |
| 集中层 26 前缀 | 0.549（上界 0.664） |
| 弥散层 38 前缀 | 0.226（上界 0.262） |
| 去掉预填 | 0.203 |
55% 的 Image 尝试在第一个 256 行微批内完成，比值受微批粒度影响。

## 判定：FRAGILE（数字 PASS，作为头条有条件）
0.271 可复现、预注册、配对公平、无泄漏，“墙钟快于本地 ICLR §8 复现 2.5–3.7×（单模型 CALM-L、α=2.75、M=1、单卡）”站得住。但它是重尾均值比，口径换成中位数/几何均值就变成 0.38–0.40，集中层只有 0.55；墙钟优势≈行数优势，与具体 256 微批相关；原生运行没有输出精确性证据；Image 不是定理所证的算法；ICLR 臂是本地复现。头条应写“均值 3.7×、中位数 2.5×”并同时给分层与失败口径，不能单独写 0.271。
