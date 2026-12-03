# CodeMonkeys 的 73 道“可重选错题”不能用来安排实验

**撤回此前用 73/500 给 40 题实验估算命中率的依据。** CodeMonkeys 论文两版都把 80.8% 写作终选五个来源的覆盖率。作者发布的表 2 程序却合并了 CodeMonkeys 的全部原生终态和七个外部来源。实际终选只拿到原系统已经选定的一份补丁，加 Blackbox、CodeStory、Learn-by-interact、devlo 四份外部提交，还要过滤空或单行补丁、按全文去重。[论文 §2.3.1 与表 2](https://arxiv.org/html/2501.14723v2#S2.SS3.SSS1) · [表 2 的来源清单与并集](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/figures/tables.py#L199-L240) · [原生全池覆盖函数](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/figures/plots.py#L133-L137) · [实际运行的四个外部来源](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/README.md#L155-L175) · [终选构造](https://github.com/ScalingIntelligence/codemonkeys/blob/7c35e1a79f4ebe40f94e5d0052f4daa7681412a5/codemonkeys/stages/selection_state_machine_with_ensembled_solutions.py#L55-L89)

**一个已见任务确实受这个差异影响。** 在 Astropy 14369 上，CodeMonkeys 的 10 个不同原生终态均错，实际终选的 5 个也全错。宽口径额外纳入的 OpenHands 有一份成功应用且通过官方评测的补丁。对照归档全文，这份补丁没有出现在五个候选中。只查先前已见的六个全错任务，逐题取七来源中额外三个系统的单题报告，18 份中只有这一份通过。给终选相同五个候选，即使它知道所有评分也无法救回这道题。[原五个候选](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-14369/09_solution_ensemble.json) · [OpenHands 官方单题报告](https://swe-bench-submissions.s3.amazonaws.com/verified/20241029_OpenHands-CodeAct-2.1-sonnet-20241022/logs/astropy__astropy-14369/report.json) · [对应补丁](https://swe-bench-submissions.s3.amazonaws.com/verified/20241029_OpenHands-CodeAct-2.1-sonnet-20241022/logs/astropy__astropy-14369/patch.diff)

## 500 题的实际交付与可重选空间

论文表 2 的原提交为 287/500，跨系统终选为 331/500，最佳单一来源 Blackbox 为 314/500。相对原提交多对 44 题，相对最佳来源多对 17 题。13 个已见 Astropy 任务换成跨系统候选后，却从 5 题交对降到 4 题。以这 13 题决定“一律保留原提交”，会选错整批策略。三个成绩分别沿用作者记录的运行和评分。这组比较同时改变了候选组成与选择过程。[表 2](https://arxiv.org/html/2501.14723v2#S2.T2) · [可核对原提交与归档版本的 PR](https://github.com/SWE-bench/experiments/pull/171) · [13 题展开](EDIT_HISTORY.md)

下表的区间假定汇总与 13 题归档属于同一次运行，且宽口径程序在这个面板上确实得到论文的 404。论文与归档能对上原提交总分。表 2 还列出 Emergent E1，发布脚本的七个来源里没有它。论文当时如何生成 404 这一格仍待核实。若作者另对五源直接计数，五源也可能得到 404，而宽池至少为 405。[输入、版本与回执](published-comparison/receipt.json)

| 面板 | 原提交交对 | 跨系统终选交对 | 终选实际可见池中有解 | 有解但终选交错 |
|---|---:|---:|---:|---:|
| 已见 13 题，逐题核实 | 5 | 4 | 7 | 3 |
| 其余 487 题，由汇总约束 | 282 | 327 | 327–396 | **0–69** |
| 全部 500 题 | 287 | 331 | 334–403 | **3–72** |

下界由 331 次正确交付和已见的三次有解错选给出。上界来自实际池包含于宽池，以及至少一道宽池有解、实际池无解的任务。设余下 487 题中有 \(r\) 道原提交正确、跨系统终选错误，则两者都对、仅原提交对、仅终选对、两者都错四格依次为 \(282-r,r,45+r,160-r\)。由上界 \(r\le69\)。两种提交都在终选池中，故至少 \(45+2r\) 道同时存在对错候选。即使 \(r=0\)，仍至少有 45 个混合池，但它们可以全部已经选对。

两个匿名反例验证端点都能达到。余 487 题的四格可以是 \((282,0,45,160)\) 或 \((213,69,114,91)\)。第一种令全部有解池都交对，第二种令 69 道有解错选都能回退到原提交。两种构造同时匹配四个外部来源各自的论文表分、349 个原生有解任务、404 个宽池有解任务，以及 13 道已见任务的候选结果。即使再要求按每题去重候选均匀抽样，两种构造都得到期望 \(304.4/500=60.88\%\)，按论文精度报 60.9%。它们说明这些公开约束容许两端，余下 487 题的逐题结果并未被打开。[反例构造](published-comparison/witnesses.py) · [回执](published-comparison/receipt.json)

**实验决定。** 已见任务能证明错选真实存在，也能证明缺候选会被宽口径算作选择空间。从余下 487 题抽 40 题，公开证据容许一次历史有解错选都遇不到，甚至容许这样的任务总数为零。现代强 Agent 的余量要单独量。下一次若获准估计天花板，逐题用提供给各臂的最终候选清单计算有解与否，再与同池强基线的有效投票配对。本轮正式抽样和模型调用均为零。

从本目录执行以下命令即可复算公开汇总、18 份单题报告、补丁身份和两个数学反例。程序只对已锁定的旧任务访问单题端点。

~~~sh
python3 -B published-comparison/audit.py | diff -u published-comparison/receipt.json -
~~~
