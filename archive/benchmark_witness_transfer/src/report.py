"""Render the gate evidence and manuscript from the archived measurements."""
import argparse
from datetime import datetime
import os
from pathlib import Path

from claims_tools import ClaimBook, verify
from study import ANALYSIS, DESIGN, PORTFOLIO, REPO, RUN, STATE, WS, log, read, relative, sha, write


NAMES = {"mmlu_pro": "MMLU-Pro", "bbh": "BBH"}
PROTOCOL = WS / "PREREG_GATES.json"
G0 = ANALYSIS / "G0.json"
G1 = ANALYSIS / "G1_provisional.json"
DEV = ANALYSIS / "development.json"
H = ANALYSIS / "holdout.json"
CENSUS = ANALYSIS / "census.json"
SENS = ANALYSIS / "sensitivity.json"
MANIFEST = DESIGN / "manifest.json"
EXTRA = ANALYSIS / "report_statistics.json"
AUDIT = RUN / "audit/G1.json"
OPERATIONS = ANALYSIS / "operations.json"
RAW_SOURCES = RUN / "raw/SEALED.json"


def link(p):
    return os.path.relpath(p, WS)


class Document:
    def __init__(self, book):
        self.book = book
        self.ids = set()

    def value(self, source, *keys, fmt="raw", scale=1):
        ident = ".".join(map(str, (source.stem, *keys, fmt, scale)))
        self.ids.add(ident)
        return self.book.add(ident, source, list(keys), format_spec=fmt, multiplier=scale)

    def finish(self, path, body):
        payload = body.strip() + "\n"
        if path.exists() and path.read_text() != payload:
            raise ValueError(f"Preserving the previous report: {path}")
        if not path.exists():
            with path.open("x") as out:
                out.write(payload)
        self.book.bind(path, sorted(self.ids))


def g0_status(book):
    report=read(G0)
    d=Document(book)
    status=d.value(G0,"verdict")
    systems=d.value(G0,"systems")
    if status=="PASS":
        pairs=[d.value(G0,"source_comparison",s,"probe_cells") for s in NAMES]
        mismatches=[d.value(G0,"source_comparison",s,"mismatches") for s in NAMES]
        msg=(f"在做什么　检验公开逐题评分能否支撑配比迁移实验。\n"
             f"已过门槛　G0 {status}，两套基准均完成原始记录核对和正负对照。\n"
             f"关键数字　{systems} 个系统；MMLU-Pro 与 BBH 分别核对 {pairs[0]}、{pairs[1]} 个原始单元，差异数分别为 {mismatches[0]}、{mismatches[1]}。\n"
             f"下一步　在互斥发现集拟合并封存配比，再开放确认题。\n"
             f"预计耗时　拟合、确认和普查约需数十分钟，独立审计另计。")
    else:
        msg=(f"在做什么　核验公开逐题矩阵和对照。\n已到门槛　G0 {status}。\n"
             f"关键数字　预选 {systems} 个系统，未通过的判据见 G0_REPORT.md。\n"
             "下一步　封存终止报告并启动次选。\n预计耗时　次选按其独立预算执行。")
    d.finish(WS/"status/G0.md",msg)
    d=Document(book)
    v=d.value
    verdict=v(G0,"verdict")
    body=["# G0　原始评分与合成对照", "",f"**{verdict}**。选取 {v(G0,'systems')} 个系统，分属 {v(G0,'name_groups')} 个预先定义的名称组。"]
    if verdict=="PASS":
        body+=["",f"题目按规范化后的原始题干全局去重，保留 {v(G0,'unique_stimuli')} 个不同题干。锚点分别为 Llama-3.1-8B-Instruct 与 SmolLM2-1.7B-Instruct。下表把每道探针题在两个模型上的单元都纳入核对。","",
               "| 基准 | 合格任务 | 原始评分单元 | 不一致 | 原始逐题答对数 | 精简矩阵答对数 |","|---|---:|---:|---:|---:|---:|"]
        for suite,name in NAMES.items():
            a=[v(G0,"source_comparison",suite,k) for k in ("tasks","probe_cells","mismatches","raw_correct","compact_correct")]
            body.append("| "+" | ".join([name,*a])+" |")
        body+=["",f"闭式配比与通用线性规划做了 {v(G0,'synthetic','optimizer','checked')} 次对照，最优目标值最大绝对误差为 {v(G0,'synthetic','optimizer','maximum_errors','objective',fmt='.3g')}。已知正效应与零效应的有限总体实验中，两套基准区间同时覆盖的比例分别为 {v(G0,'synthetic','positive','simultaneous_coverage',fmt='.2f',scale=100)}% 和 {v(G0,'synthetic','null','simultaneous_coverage',fmt='.2f',scale=100)}%。G0 只使用探针分数和合成数据。"]
    else:
        body+=["","未通过的完整性或结构检查："+", ".join(k for k,x in report["checks"].items() if not x)+"。"]
    body+=["",f"[原始逐项核验与门槛]({link(G0)}) · [内容清单]({link(MANIFEST)}) · [不可变代码清单]({link(DESIGN/'CODE_LOCK.json')})。"]
    d.finish(WS/"G0_REPORT.md","\n".join(body))


def bind_proposal(book):
    d=Document(book)
    src=PORTFOLIO/"selection/decision.json"
    for i,row in enumerate(read(src)["candidates"]):
        for j in range(len(row["ratings"])):
            d.value(src,"candidates",i,"ratings",j,fmt="g")
        d.value(src,"candidates",i,"product",fmt=".0f" if row["product"]==int(row["product"]) else ".2f")
    book.bind(WS/"RESEARCH_QUESTION_PROPOSAL.md",sorted(d.ids))


def pct(d, src, *path, decimals=2):
    return d.value(src,*path,fmt=f".{decimals}f",scale=100)


def s1(d, s, key):
    return pct(d,G1,"suites",s,key)


def ci(d, s, key="transfer_ci"):
    points=[pct(d,G1,"suites",s,key,i) for i in range(2)]
    return "["+", ".join(points)+"]"


def reverse(d, s, src, *args):
    sub="controls" if src==H else "full_population_diagnostic"
    return d.value(src,"suites",s,sub,"reversals",*args)


def gate_one_status(book):
    d=Document(book)
    a=d.value(AUDIT,"verdict")
    m,b=(s1(d,s,"census_gain") for s in NAMES)
    fm,fb=(s1(d,s,"census_lost_fraction") for s in NAMES)
    body=(f"在做什么　测量任务配比从发现题迁移到未参与选权重的题目后，还能改变多少模型分差。\n"
          f"已过门槛　G1 {a}，独立审计已签字。\n"
          f"关键数字　MMLU-Pro、BBH 的余题普查增益为 {m}、{b} 个百分点，发现集优势分别缩水 {fm}%、{fb}%。\n"
          "下一步　将跨题迁移、实际翻转和交叉互评结果写入正文骨架，核验图件与逐数索引。\n"
          "预计耗时　门槛和独立审计已完成，图文终检预计数分钟。")
    d.finish(WS/"status/G1.md",body)


def final_report(book):
    d=Document(book)
    v=d.value
    a=lambda *p:v(G0,*p)
    ns=v(G1,"systems");ng=v(G1,"name_groups");npair=v(G1,"pairs")
    m,b=NAMES.keys()
    headline=(f"在 MMLU-Pro 上，发现题上的分差增益为 **{s1(d,m,'apparent')}** 个百分点，"
              f"剩余全部题目上兑现 **{s1(d,m,'census_gain')}** 个百分点。在 BBH 上，对应结果是 "
              f"**{s1(d,b,'apparent')}** 和 **{s1(d,b,'census_gain')}** 个百分点。"
              "任务专长确实随题目迁移，但只看选权重时用的题，会明显夸大模型对之间可移动的分差。")
    lines=["# 选出来的评测配比，换一批题还有效吗？","",headline,"",
           f"预注册 G0 与 G1 均为 **{v(AUDIT,'verdict')}**。独立审计结论为 `agree={v(AUDIT,'agree')}`。[独立复算]({link(AUDIT)}) · [逐条数字来源](claims.json) · [五行状态](status/G1.md)。","",
           "## 一批题用来选配比，另一批题用来验证","",
           f"从 RouterEval 固定版本中取同一批 {ns} 个系统，按模型标识中的名称分为 {ng} 组，共 {npair} 个跨组模型对。"
           "每对模型在每个任务上回答相同的题。以各任务等权的平均正确率之差为参照，只改变任务权重，归一化后单项权重介于等权的一半与一点五倍之间。"
           "每一对模型分别拟合最有利的权重，并在新题上沿用。表中“增益”指模型间分差相对等权移动了多少个百分点。","",
           "| 基准 | 源题数 | 身份筛选后题数 | 任务数 | 每个发现面板题数 | 确认题数 | 验证目标的全部余题 |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for s,name in NAMES.items():
        vals=[v(EXTRA,"suites",s,k) for k in ("source_items","eligible_items")]
        vals.append(a("source_comparison",s,"tasks"))
        vals.extend(v(EXTRA,"suites",s,k) for k in ("discovery_items_each","h_items","remaining_items"))
        lines.append("| "+" | ".join([name,*vals])+" |")
    nA=v(PROTOCOL,"split","A");nH=v(PROTOCOL,"split","H");probe=v(PROTOCOL,"split","probe")
    lines+=["",f"在每个任务中，先保留 {probe} 道原始评分探针，各取 {nA} 道题组成两个互斥发现面板。两套配比和开发期对照先封存，再开放每任务 {nH} 道确认题 H。"
                "确认估计与区间再次封存后才开放 R。最后普查 H∪R，得到固定配比在所有余题上的精确优势。H 是普查的一部分，两列回答的是同一目标。"
                "规范化后重复出现的题干全部剔除。分组取自模型标识中的名称，用于平衡比较权重；架构血缘并未核验。[原始数据发布](https://huggingface.co/datasets/linggm/RouterEval) · [作者论文](https://aclanthology.org/2025.findings-emnlp.208/) · "
                f"[内容和模型清单]({link(MANIFEST)})。","",
           "## 分差中有多少能够迁移？","",
           "| 基准 | 发现增益 | 确认增益 [同时区间] | 同题乐观偏差 [同时区间] | 精确余题增益 | 原增益缩水比例 |",
           "|---|---:|---:|---:|---:|---:|"]
    for s,name in NAMES.items():
        lines.append(f"| {name} | {s1(d,s,'apparent')} | {s1(d,s,'transfer')} {ci(d,s)} | {s1(d,s,'optimism')} {ci(d,s,'optimism_ci')} | {s1(d,s,'census_gain')} | {s1(d,s,'census_lost_fraction')}% |")
    threshold=lambda k:pct(d,G1,"criteria",k)
    lines+=["",f"分差及偏差均为百分点。固定发现题后，乐观偏差等于发现增益减去确认增益。预注册要求两套基准的迁移下界均至少为 {threshold('minimum_transfer_lower')} 个百分点，"
                f"偏差下界均至少为 {threshold('minimum_optimism_lower')} 个百分点，且偏差下界占发现增益至少 {threshold('minimum_fraction_of_apparent_lost_lower')}%。两套余题普查值都在对应区间内，并同时满足实质效应阈值。"
                "区间按题目计算同题下所有模型对的共同贡献，采用有限总体修正、Welch 近似及跨基准的 Bonferroni 校正。"
                "条件总体、估计量和同面板交叉估计恒等式见 [数学说明](THEORY.md)。","",
           "## 哪些配比真的翻转了顺序？","",
           "每个模型对在每个发现面板得到一个有利端点，同时检查其相对于等权的镜像端点。严格翻转要求同一面板上的等权、加权分差异号；平局不计。下表的重复翻转还要求同一端点再次翻转。","",
           "| 基准 | 模型对 × 发现面板 | 发现题翻转 | H 上翻转（全部） | 发现与 H 同端点 | 普查翻转（全部） | 发现与普查同端点 | 发现与普查同端点且同方向 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s,name in NAMES.items():
        vals=[reverse(d,s,H,"denominator_pair_panels"),reverse(d,s,H,"discovery","any"),reverse(d,s,H,"confirmation","any"),
              reverse(d,s,H,"paired_same_endpoint","any"),reverse(d,s,CENSUS,"confirmation","any"),
              reverse(d,s,CENSUS,"paired_same_endpoint","any"),reverse(d,s,CENSUS,"paired_same_endpoint_and_direction")]
        lines.append("| "+" | ".join([name,*vals])+" |")
    lines+=["",f"在发现题已翻转的见证中，余题普查重复翻转的比例为 MMLU-Pro **{pct(d,EXTRA,'suites',m,'census_repeat_given_discovery',decimals=1)}%**、"
                f"BBH **{pct(d,EXTRA,'suites',b,'census_repeat_given_discovery',decimals=1)}%**。各行共用同一组模型，多对模型也作答了同一道题，故这些计数只描述这份归档。"
                "即使一组配比稳定地移动了分差，它也必须克服原先的等权胜负边际才能改变顺序。","",
           "## 哪些发现期对照估得准？","",
           "表内为“估计 − 精确余题增益”，单位为百分点。原面板估计、交叉互评、Efron 校正、袋外评估和 H 均以原始发现配比的跨题收益为目标。等权、循环移位和合并拟合各有自己的配比，误差相对于各自普查计。","",
           "| 基准 | 原面板估计 | A↔B 互评 | Efron 校正 | 袋外 | 确认 H | 等权 | 循环移位 | 合并拟合 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s,name in NAMES.items():
        vals=[pct(d,CENSUS,"suites",s,"baseline_errors",k,"signed_error") for k in ("apparent","cross_exchange","bootstrap_efron","bootstrap_oob","confirmation","uniform","cyclic_derangement","pooled")]
        lines.append("| "+" | ".join([name,*vals])+" |")
    lines+=["",f"交叉互评在两个发现面板间交换已经选定的配比，每个方向使用另一组题。循环移位保留了各任务权重的取值和总预算。"
               f"其精确余题增益在 MMLU-Pro 为 {pct(d,CENSUS,'suites',m,'full_population_diagnostic','transfer','cyclic_derangement')} 个百分点，与所选配比仅相差 {pct(d,EXTRA,'suites',m,'census_minus_cyclic')} 个百分点；"
               f"在 BBH 为 {pct(d,CENSUS,'suites',b,'full_population_diagnostic','transfer','cyclic_derangement')} 个百分点。与同一组权重的这种固定移位相比，MMLU-Pro 上针对任务分配权重所增加的优势很小。"
               f"给合并拟合每个任务 {v(PROTOCOL,'method','pooled_panel_size')} 道发现题后，精确增益分别为 {pct(d,CENSUS,'suites',m,'full_population_diagnostic','transfer','pooled')} 和 {pct(d,CENSUS,'suites',b,'full_population_diagnostic','transfer','pooled')} 个百分点。","",
           "## 稳健性与适用范围","",
           "| 基准 | 重分割普查增益（最小 / 中位 / 最大） | 重分割乐观偏差（最小 / 中位 / 最大） | 逐一移除名称组后的普查增益范围 |",
           "|---|---:|---:|---:|"]
    for s,name in NAMES.items():
        seq=lambda k:" / ".join(pct(d,EXTRA,"suites",s,k,j) for j in ("minimum","median","maximum"))
        rg="–".join(pct(d,EXTRA,"suites",s,"leave_group_census_"+k) for k in ("min","max"))
        lines.append(f"| {name} | {seq('resplit_census')} | {seq('resplit_optimism')} | {rg} |")
    lines+=["",f"表内为百分点。{v(EXTRA,'suites',m,'resplits')} 次预设重分割反复使用同一归档，反映分题敏感性。原始归档的逐题加权正确率、去重后的逐题分数，以及等任务权重分数均逐模型单列。"
                f"[敏感性和全部逐模型分数]({link(SENS)}) · [源题数、剔除原因与模型名单]({link(MANIFEST)})。","",
           "结论适用于冻结的模型、任务、作答记录、可行权重幅度和余题池。共同模板、近重复、训练污染及发布者选择纳入的系统，都限制外推。MMLU-Pro 采用原始准确率，BBH 采用原作者记录的归一化选择正确性；模型输出和提示随发布版本固定。各模型对有各自的配比，不能把逐对结果拼成一个共同排行榜。","",
           "## 正文定位与可复核证据","",
           "分布假设敏感性、基于家族 DIF 重组题目，以及选优后统计校正已有直接先例。本研究能支撑的贡献是：在相同任务、模型和输出下，用互斥题目与余题普查量出有利配比的可迁移部分，并检验实际翻转是否兑现。"
           "把结论扩展到未来模型或新任务，需要另取独立采集的系统与基准。这些扩展不属于本轮的 G1。[Ailem 等](https://arxiv.org/abs/2404.16966) · [Zheng 与 Yang](https://arxiv.org/abs/2609.00482) · [SIREN](https://arxiv.org/abs/2605.05973) · [样本平均优化](https://doi.org/10.1016/S0167-6377(98)00054-6)。","",
           f"[主结果与判据]({link(G1)}) · [发现期与 bootstrap 明细]({link(DEV)}) · [确认结果与逐对翻转]({link(H)}) · [精确普查与各基线误差]({link(CENSUS)}) · [计算作业回执]({link(RUN/'jobs')}) · [冻结和运行台账](LEDGER.md) · [正文骨架](PAPER_SKELETON.md)。",
           "",f"[选题与落选理由](RESEARCH_QUESTION_PROPOSAL.md) · [每个候选一页的提案]({link(PORTFOLIO/'selection/proposal_pages/candidates.pdf')})。"]
    lines+=["",f"[论文图（PDF）]({link(RUN/'figures/witness_transfer.pdf')}) · [图点与各文件校验和]({link(RUN/'figures/manifest.json')})。","",
            "## 本机执行与复现","",
            f"本机识别为 Apple M4 Max，物理内存为 {v(OPERATIONS,'physical_gib',fmt='.0f')} GiB。"
            f"该研究的正式计算使用 CPU，GPU 模型计算为 {v(PROTOCOL,'budget','gpu_model_compute_hours')} 小时。"
            f"从预注册冻结至图件完成经过 {v(OPERATIONS,'from_freeze_through_figure_minutes',fmt='.1f')} 分钟，"
            f"受锁作业累计 {v(OPERATIONS,'cumulative_job_wall_seconds',fmt='.1f')} 秒。前者包含准备与独立审计的等待时间。"
            "两个测量口径分别保存。原始探针取自 RouterEval 制作者发布的详细评测记录，核查的是留存的逐题评分字段；"
            "未进行人工重新阅卷。下载的公开版本按字节校验，实验计算和复核均在本机完成。","",
            "从仓库根目录执行以下只读核验，检查原始输入、各阶段冻结先后、审计签名、图件、报告数值、预算及锁释放。","",
            "```sh","~/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/verify_package.py","```","",
            f"独立复核的首次尝试因提示文件的归档成员名而退出。修正读取器后，独立实现从原始发布记录重算，对照 {v(AUDIT,'checked_fields',fmt=',d')} 个字段并签字同意。"
            f"[读取器修复回执]({link(RUN/'audit/a2_repair.json')}) · [原始输入版本及探针来源]({link(RAW_SOURCES)}) · [运行账单]({link(OPERATIONS)}) · [协议变更登记](PROTOCOL_DEVIATIONS.md)。"]
    d.finish(WS/"FINAL_REPORT.md","\n".join(lines))


def manuscript(book):
    d=Document(book);v=d.value;m,b=NAMES
    a=lambda s,k:s1(d,s,k)
    sxy=lambda s,k:pct(d,EXTRA,"suites",s,k)
    def cite_reversals(s):
        return (reverse(d,s,H,"discovery","any"),
                reverse(d,s,H,"paired_same_endpoint","any"),
                reverse(d,s,CENSUS,"paired_same_endpoint","any"))
    dm,hm,cm=cite_reversals(m);db,hb,cb=cite_reversals(b)
    g0m=v(G0,"source_comparison",m,"probe_cells");g0b=v(G0,"source_comparison",b,"probe_cells")
    nA=v(PROTOCOL,"split","A");nH=v(PROTOCOL,"split","H")
    n=v(G1,"systems");pairs=v(G1,"pairs")
    lines=[
        "# Do favorable benchmark weights transfer to new questions?", "",
        "## Abstract", "",
        "Stress tests of language-model rankings often choose task weights and measure their effect on the same questions. "
        "We ask how much of the resulting change in a pairwise accuracy gap survives when the weights are frozen and the questions change. "
        f"Across {n} published systems and {pairs} cross-group pairs, the average gain from reweighting falls from {a(m,'apparent')} to {a(m,'census_gain')} percentage points on MMLU-Pro "
        f"and from {a(b,'apparent')} to {a(b,'census_gain')} on BIG-Bench Hard. The latter values are exact for the remaining questions in each archive. "
        f"Among {dm} and {db} discovery reversals, the same endpoint reverses the ordering on the remaining pool in {cm} and {cb} cases, respectively. "
        "Simple exchange between discovery panels estimates transferable gain closely in both suites. These findings distinguish how far a task mixture moves a score gap from whether the induced ordering repeats.", "",
        "## Introduction", "",
        "A reweighted leaderboard can answer a substantive question about the mix of tasks a user cares about. A different exercise searches for a mix that makes one specified model look best relative to another. "
        "Both can produce a large change in the reported gap. The second uses the observed task differences twice, first to select the weights and again to quantify their benefit. "
        "A plausible weight vector can therefore capitalize on accidental variation in the questions used to select it.", "",
        "Our experiment keeps the tasks, systems, prompts, answers, metric and selected weights fixed when it moves from discovery to confirmation. "
        "The question is whether favorable task composition captures stable specialization, sampling variation, or both. We also test the stronger claim made by a rank reversal: whether the same admissible composition again changes the sign of the gap.", "",
        "## Relation to existing work", "",
        "Benchmark-distribution sensitivity and social-choice analyses establish that changing how performance is aggregated can change model rankings. Family-DIF recomposition evaluates changes across held-out model owners with a shared item bank. "
        "We condition on fixed model pairs and hold out questions within task. Contemporary work on adaptive benchmark evaluation motivates the separate selection and confirmation stages. "
        "The new evidence is the size of transfer and the frequency of repeated reversals under an explicit evaluation design. "
        "[Ailem et al.](https://arxiv.org/abs/2404.16966) · [Zheng and Yang](https://arxiv.org/abs/2609.00482) · [Gordienko et al.](https://arxiv.org/abs/2605.23628) · [Zhang et al.](https://arxiv.org/abs/2605.05973).", "",
        "## Method", "",
        "For an oriented fixed pair, let $d_t$ be its paired difference in mean correctness on task $t$, and set $u_t=1/T$. A witness is a task mixture selected for this pair. "
        "Its objective is $(w-u)^\\top d$ over the simplex subject to $u_t/2\\leq w_t\\leq 3u_t/2$. The optimizer gives its largest weights to the largest task differences and averages boundary ties. "
        "Swapping the two models reflects the optimum about $u$. An ordering changes only when the signed gap crosses zero. A tie is excluded from reversal counts. "
        "Averaging each panel’s own optimum is always at least as large as exchanging their weights. The sign of optimism on a disjoint remainder is empirical. "
        "The finite-population derivation and the algebra are in [the mathematical appendix](THEORY.md). The distinction between optimizing a sample average and evaluating a frozen decision is classical. [Mak, Morton and Wood](https://doi.org/10.1016/S0167-6377(98)00054-6).", "",
        f"Within each task we reserve a small source-validation probe, create two disjoint discovery panels of {nA} items each, freeze both sets of weights, and then open {nH} confirmation items. "
        "We compute one joint influence per item, preserving correlations from pairs that share models or questions. A stratified finite-population variance with a Welch critical value and a Bonferroni correction gives simultaneous approximate bands over the two suites. "
        "Finally we open the reserve and calculate the exact mean over confirmation plus reserve. That census is the conditional target of the interval and contains the confirmation observations.", "",
        "## Evidence", "",
        f"**Source reproduction.** We reproduced {g0m} source-grade cells on MMLU-Pro and {g0b} on BBH using the original model-detail records for both named anchor models. "
        "We removed whole duplicate-stimulus classes and resolved items against source prompts before numerical evaluation. Source controls and the finite-population positive and null experiments are documented in the [G0 report](G0_REPORT.md).", "",
        "| Suite | Discovery | Confirmation [simultaneous band] | Exact residual | Share of discovery gain lost |", "|---|---:|---:|---:|---:|",
    ]
    for s,name in NAMES.items():
        lines.append(f"| {name} | {a(s,'apparent')} | {a(s,'transfer')} {ci(d,s)} | {a(s,'census_gain')} | {a(s,'census_lost_fraction')}% |")
    lines+=["","All entries except shares are percentage points of pairwise gap relative to equal task weights. "
                f"The lower bounds on optimism are {pct(d,G1,'suites',m,'optimism_ci',0)} points on MMLU-Pro and {pct(d,G1,'suites',b,'optimism_ci',0)} on BBH. Thus a real transferable signal and substantial discovery optimism coexist in both archives.","",
            f"**Changes in order.** Across {reverse(d,m,H,'denominator_pair_panels')} pair–panel witnesses per suite, {hm} of {dm} MMLU-Pro discovery reversals and {hb} of {db} BBH discovery reversals repeat on the confirmation panel. "
            f"The residual census repeats {cm} and {cb} of the original reversals. These are paired same-endpoint counts across dependent comparisons. Both ends of the symmetric stress set are tested on each evaluation panel.", "",
            "**Worked pair.** "+example_pair(d,m), "",
            f"**Estimating the deployable gain.** Exchanging the two discovery panels yields signed census errors of {pct(d,CENSUS,'suites',m,'baseline_errors','cross_exchange','signed_error')} and {pct(d,CENSUS,'suites',b,'baseline_errors','cross_exchange','signed_error')} percentage points. "
            f"Efron correction leaves positive errors of {pct(d,CENSUS,'suites',m,'baseline_errors','bootstrap_efron','signed_error')} and {pct(d,CENSUS,'suites',b,'baseline_errors','bootstrap_efron','signed_error')} points. "
            "The tables in the [full report](FINAL_REPORT.md) include out-of-bag estimates, the separately costed pooled fit, a score-independent cyclic reassignment, all prespecified resplits and leave-one-name-group-out ranges.", "",
            f"**Attribution.** On MMLU-Pro the frozen witness outperforms the cyclic reassignment on the remaining questions by only {sxy(m,'census_minus_cyclic')} points. The corresponding difference on BBH is {sxy(b,'census_minus_cyclic')} points. "
            "This comparison qualifies how much of the observed carryover can be attributed to the choice of task weights.", "",
            f"![Discovery and confirmed gap changes, with same-endpoint ranking reversals]({link(RUN/'figures/witness_transfer.png')})", "",
            f"**Figure.** Left, the same weights on discovery questions, confirmation questions, and the residual census. The interval is conditional on the discovery selection. Right, repetition requires a strict reversal at the same endpoint. Confirmation and census share observations. [Vector figure]({link(RUN/'figures/witness_transfer.pdf')}).", "",
            "## Limits and discussion", "",
            "The study samples questions within fixed tasks. Model identifiers define balancing strata and do not establish ancestry. We use the published correctness records and cannot identify training contamination or correct every historical scoring artifact. "
            "Shared templates can survive exact-text deduplication. The chosen weight range expresses a particular stress test and each pair receives its own optimal composition. "
            "Real domain priorities, different task sets and newly released models require fresh evidence. A prospective use of these results is to report how much movement persists on a reserved panel and to check actual rank reversals separately.", "",
            "## Evidence for the manuscript", "",
            f"[Preregistration](PREREG_GATES.json) · [Exact input and model roster]({link(MANIFEST)}) · [All model-level public and macro scores]({link(SENS)}) · "
            f"[Independent audit]({link(AUDIT)}) · [Claim registry](claims.json) · [RouterEval paper and public release](https://aclanthology.org/2025.findings-emnlp.208/)."]
    d.finish(WS/"PAPER_SKELETON.md","\n".join(lines))


def example_pair(d,suite):
    base=("suites",suite,"full_population_diagnostic","reversals","records")
    records=read(CENSUS)["suites"][suite]["full_population_diagnostic"]["reversals"]["records"]
    matches=[(i,r) for i,r in enumerate(records) if (r["paired"]["w"] or r["paired"]["reflected"]) and r["paired"]["same_uniform_direction"]]
    i,row=min(matches,key=lambda ir:(ir[1]["left"],ir[1]["right"],ir[1]["discovery_panel"]))
    endpoint="w_gap" if row["paired"]["w"] else "reflected_gap"
    left=d.value(CENSUS,*base,i,"left");right=d.value(CENSUS,*base,i,"right")
    def gap(stage,k):
        return pct(d,CENSUS,*base,i,stage,k)
    return (f"Take the first MMLU-Pro pair by archived identifier that repeats a same-direction reversal in the census. "
            f"The gap for `{left}` relative to `{right}` goes from {gap('discovery','uniform_gap')} to {gap('discovery',endpoint)} points on the discovery panel, "
            f"and from {gap('confirmation','uniform_gap')} to {gap('confirmation',endpoint)} points on the full residual pool. This is an illustration selected for exposition after the aggregate counts were fixed.")


def render(stage):
    book=ClaimBook()
    if not read(STATE)["gates"]["G0"]:
        raise ValueError("An official G0 decision is required")
    g0_status(book)
    bind_proposal(book)
    if stage=="final":
        s=read(STATE)
        if (s["gates"]["G1"] or {}).get("verdict")!="PASS" or read(AUDIT)["agree"] is not True:
            raise ValueError("An independently signed PASS is required for the final manuscript")
        if not (RUN/"figures/manifest.json").is_file() or not list((RUN/"jobs").glob("figures.a*/SEALED.json")):
            raise ValueError("The actual figure job must finish first")
        receipts = sorted(q for q in (RUN/"jobs").glob("*.a*/*.json") if q.name in {"SEALED.json","FAILED.json"})
        completed = [read(q) for q in receipts]
        end = max(datetime.fromisoformat(x["ended_utc"]) for x in completed)
        start = datetime.fromisoformat(s["started_utc"])
        write(OPERATIONS,dict(physical_gib=s["physical"]["physical_ram_bytes"]/(2**30),
              cumulative_job_wall_seconds=s["cumulative_job_wall_seconds"],
              from_freeze_through_figure_minutes=(end-start).total_seconds()/60,
              sealed=sum(x["returncode"]==0 for x in completed), attempts=len(completed),
              all_reaped=all(x["child_reaped"] for x in completed),
              sources={relative(q):sha(q) for q in receipts}),immutable=True)
        gate_one_status(book)
        final_report(book)
        manuscript(book)
    target=ANALYSIS/(("FINAL" if stage=="final" else "G0")+"_claims.json")
    book.save(target)
    verification=verify(target)
    if not verification["passed"]:
        raise ValueError(verification)
    write(WS/"claims.json",read(target))
    print(verification)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("stage",choices=["g0","final"])
    render(cmd.parse_args().stage)
