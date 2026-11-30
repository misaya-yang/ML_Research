"""Render the user decision, independent-wave results and verified evidence requirements."""
import os
from study import CAP, DESIGN, FIRST_SRC, RUN, STATE, WAVE, WS, module, read, relative, sha, write

claims=module(FIRST_SRC/"claims_tools.py")
RES=WAVE/"results.json";PRE=WAVE/"before_reveal.json";READ=WAVE/"decision_readout.json"
COST=WAVE/"minimum_packets.json";AD=WAVE/"adjudication.json";REG=WS/"PREREG_GATES.json";AUD=RUN/"audit/G1.json";POWER=CAP/"planning_table.json"
LABEL={"heldout_increment":"上一轮的新题增量规则","pooled_margin":"合并历史题的分差","pooled_standardized":"合并历史题的标准化分差",
       "validation_margin":"只在 B 估分差","validation_standardized":"只在 B 估标准化分差","discovery_margin":"只在 A 估分差",
       "consensus_margin":"A、B 两次取较弱边际","paired_predictive":"主规则：联合反超概率","joint_empirical":"纯经验联合概率","joint_bayes_unshrunk":"无收缩的联合概率"}


def link(p):return os.path.relpath(p,WS)


class Doc:
    def __init__(self,book):self.book=book;self.ids=set()
    def v(self,path,*keys,fmt="raw",scale=1):
        key="|".join(map(str,[relative(path),*keys,fmt,scale]));self.ids.add(key)
        return self.book.add(key,path,list(keys),format_spec=fmt,multiplier=scale)
    def pc(self,path,*keys):return self.v(path,*keys,fmt=".1f",scale=100)+"%"
    def save(self,path,text):
        text=text.strip()+"\n"
        if path.exists() and path.read_text()!=text:raise ValueError("Refuse to replace "+path.name)
        if not path.exists():path.write_text(text)
        self.book.bind(path,sorted(self.ids))


def main_report(book):
    d=Doc(book);v=d.v;P="paired_predictive";pc=d.pc
    prim=lambda k:v(RES,"metrics",P,k)
    reg=lambda k:v(REG,"wave",k)
    a=d.v(PRE,"max_mean_precision_prefix")
    lines=["# 什么时候值得预报反超，什么时候需要再看题？","",
           f"工具在揭盲之前给出了明确的预算判断。按 {pc(PRE,'required_precision')} 的名单期望精确率要求，最多支持发出排序最前的 **{a} 条**。"
           f"这两条在后续发布的新题上均严格翻转。若按原定 {prim('calls')} 条全部发布，模型事前预计命中 {v(PRE,'estimated_hits',fmt='.2f')} 条，实际命中 {prim('tp')} 条，"
           f"与最好的简单对照持平。小名单验证了两个具体预报；其样本量及同预算对照不足以建立方法优势。"
           f"[揭盲前预算判断]({link(PRE)}) · [冻结的全部预报与权重]({link(WAVE/'shortlist.csv')})。","",
           "对实际反超还可以给出无需分布假设的证明：当未检查的每一题都允许取任意合法分数时，哪些已核查题足以把两种评分方式的胜负同时定死？"
           f"在这批 {v(RES,'target_items')} 道题中，对 {prim('tp')} 条真实命中的预报逐对求解，最小证据包分别落在 **{v(COST,'min_lower')} 至 {v(COST,'max_lower')} 道**之间。"
           "这是每对模型在这份已评分题集上的精确最小值，允许事后挑选最有利的题目作为证据。另行计算了按揭盲前既定顺序查题时的实际开销。","",
           "## 时间外推的真实结果","",
           f"历史波次中 {v(RES,'models')} 个同名配置在两个任务的 A、B 面板均有完整记录，共 {v(RES,'pairs')} 个模型对。用历史 {v(RES,'historical_items')} 道题确定配比和名单，再用随后发布的整波 {v(RES,'target_items')} 道题判分。"
           "两项任务分别是按指令改写文章与词语联想。新题按原始文章、谜面和官方标识与旧材料核对。两个波次的题目及作答时间均严格分开。"
           "其他任务缺少可验证的后续原文，因此结果只覆盖这两个任务。上次已揭盲的 H 成绩未进入此次拟合或容量模拟。"
           f"[题目与版本]({link(DESIGN/'wave_source.json')}) · [LiveBench 官方文档](https://github.com/LiveBench/LiveBench)。","",
           "主规则在整道题上同时模拟两个模型、等权分差和加权分差，估算“原先落后且加权后领先”的联合概率。跨任务的模型表现差异按历史两个面板的一致性收缩。"
           "同一模型对最多报一个方向。对于给定的事件概率模型，按各对的最佳方向概率排序，取前 K 对即可最大化预期命中数。这个性质不需要假设各模型对独立。概率模型能否描述真实后续题目则必须另验。","",
           "| 揭盲前排序 | 预报反超方 | 对手 | 改写 / 联想权重 | 原等权分差 | 加权分差 | 任意顺序最少核查题 |",
           "|---:|---|---|---|---:|---:|---:|"]
    for case in read(COST)["calls"]:
        j=case["rank"]-1;k=next(k for k,x in enumerate(read(COST)["calls"]) if x["rank"]==case["rank"])
        fields=[v(READ,"examples",j,"rank"),v(READ,"examples",j,"overtaker"),v(READ,"examples",j,"opponent"),
                " / ".join(v(READ,"examples",j,"weights",i) for i in range(2)),
                v(READ,"examples",j,"uniform_margin",fmt="+.2f",scale=100),v(READ,"examples",j,"weighted_margin",fmt="+.2f",scale=100),
                v(COST,"calls",k,"lower")]
        lines.append("| "+" | ".join(fields)+" |")
    lines+=["","上表列出全部命中，分差从反超方看，单位为百分点。其余预报和漏报可逐对查询。"
            f"[完整逐对成绩]({link(WAVE/'outcomes.csv')}) · [每个最小证据包的题号与有理数界]({link(COST)})。","",
            "| 方法 | 固定预算命中 | 误报 | 漏报 | 精确率 | 召回率 | 同样只发前两条时命中 |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for name in [P,*[n for n in LABEL if n!=P]]:
        vals=[v(RES,"metrics",name,k) for k in ("tp","fp","fn")]
        vals+=[pc(RES,"metrics",name,k) for k in ("precision","recall")]
        vals.append(v(READ,"smaller_budget_comparators",name,"tp"))
        lines.append("| "+" | ".join([LABEL[name],*vals])+" |")
    lines+=["",f"全部固定候选有 {v(RES,'true_pairs')} 对实际严格反超。主方法的精确率为 {pc(RES,'metrics',P,'precision')}，召回率为 {pc(RES,'metrics',P,'recall')}，"
                f"未达到 {pc(REG,'wave','precision_min')}、{pc(REG,'wave','recall_min')} 的要求。其相对最强对照的额外命中为 {v(RES,'extra_hits')}。"
                f"按题共同重采样得到的精确率中央区间是 [{pc(RES,'bootstrap','precision',0)}, {pc(RES,'bootstrap','precision',1)}]。"
                f"固定预算的独立判决是 **{v(AUD,'verdict')}**。较短名单扩大了可放弃预报的自由度，所以同表给出其他方法在相同较短预算上的成绩。"
                "此次真实结果支持对这两个具体模型对的事先记录，无法据此承诺普遍的精确率或有竞争优势的自动预报。","",
            "## 题量和排序分别影响多少？","",
            "另做了一个可控制的计算，只读上轮旧榜单的 A、B 开发题。把每个任务的完整模型分数行当作有放回抽取的题目总体。"
            "在这个指定总体里，可以计算一个事前知道题目分布、仍看不到未来考卷的最优排序者能命中多少。下表区间同时控制各候选和设置的 Monte Carlo 误差。它不覆盖开发题与现实新题之间的分布差异。","",
            "| 作为总体的开发题 | 未来考卷题数 | 最优名单的期望精确率区间 | 旧规则固定名单的模拟精确率（容差下计数） |",
            "|---|---:|---:|---:|"]
    for world,tag in (("validation_only","仅独立面板 B"),("pooled_discovery","开发面板 A+B")):
        for sc in ("0.5","1","2","4"):
            path=("worlds",world,sc)
            size=v(POWER,*path,"target_rows")
            interval="–".join(pc(POWER,*path,"oracle_precision_MC_band",i) for i in (0,1))
            est=pc(POWER,*path,"estimated_rate_numerical_envelopes","heldout_increment",0)
            lines.append(f"| {tag} | {size} | {interval} | {est} |")
    lines+=["","同样大的考卷下，假定的总体不同，原排序和最优排序之间的差距也不同。"
             "这一计算能量出给定分布下改进排序的空间；不能将旧榜单上的失误全部归因于题量，也不能将这个最优者写成能在真实未来实现的方法。"
             f"[八种设定与完整数值界]({link(POWER)})。","",
            "## 直接使用判定工具","",
            "尚无新成绩时，用预测文件和需要的精确率计算能发出多少条。只在模型预期意义下达到要求；若要数学保证，需提供已核实的新题得分。以下命令从仓库根目录执行。","",
            "```sh","~/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/operating_point.py results/local_runs/rank_reversal_decisions_20261129/wave/forecast.json --precision 0.5","```","",
            f"重跑预测可把[输入示例]({link(WAVE/'forecast_input.json')})传给 [decision.py](src/decision.py)，通过 `--output` 指定一个新 JSON 文件。"
            "输入包含任务、模型顺序、历史两个面板的逐题分数、未来各任务题数和出单预算。本机已从这个用户入口重现全部预测和排序。","",
            "查到部分新成绩后，将每任务总题数、已核题数、有向分差之和及固定权重传给证书程序。它返回必然反超、可以排除或暂不可判。"
            "暂不可判会给出与当前观测同时相容、答案相反的两种补全；这时任何声称在这些约束下零误差的程序都无法提前给这个模型对定案。","",
            "```sh","~/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/certificate.py results/local_runs/rank_reversal_decisions_20261129/wave/pair_before.json",
            "~/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/certificate.py results/local_runs/rank_reversal_decisions_20261129/wave/pair_verified.json","```","",
            f"按事先冻结的读题顺序，在 {v(AD,'snapshots','90','prefix')} 道题时所有 {v(PRE,'fixed_calls')} 条仍有相反的可行补全。首个结论在第 {v(AD,'first_resolution')} 题出现；"
            f"全部定案用了 {v(AD,'shared_questions_for_all')} 道题，共有 {v(AD,'incorrect_certificates')} 个错误证书。"
            "不同读题顺序或许能提前处理个别模型对。为回答最有利的顺序能省多少，另对所有真实正例事后求了与顺序无关的精确下界和达到下界的题目子集。"
            "这项计算使用完整评分来挑选最小证据包，不能计为提前预报的收益。"
            f"[固定顺序成本]({link(AD)}) · [最小证据包]({link(COST)}) · [证明与适用条件](THEORY.md)。","",
            f"[预注册](PREREG_GATES.json) · [独立主审]({link(AUD)}) · [揭盲前台账](LEDGER.md) · [所有报告数值](claims.json)。"]
    d.save(WS/"FINAL_REPORT.md","\n".join(lines))


def status_pages(book):
    sd=WS/"status";sd.mkdir(exist_ok=True)
    d=Doc(book)
    d.save(sd/"G0.md",f"""在做什么　用历史面板预报同一发布方后一波的模型反超。
门槛　G0 PASS，核实新题原文、发布时间和共同模型身份。
关键数字　两任务、{d.v(RES,'models')} 个同名系统、{d.v(RES,'historical_items')} 道历史题、{d.v(RES,'target_items')} 道自然新题。
下一步　冻结新波次的全部方向、权重与模型预算读数，再揭开后发题成绩。
预计耗时　算法和证书均在本机运行。""")
    d=Doc(book)
    d.save(sd/"G1.md",f"""在做什么　检验事前具名的长名单并核算哪些反超可获得零误差证书。
门槛　G1 {d.v(AUD,'verdict')}，独立复算一致。
关键数字　{d.v(RES,'K')} 对中 {d.v(RES,'metrics','paired_predictive','tp')} 对，最强对照中 {d.v(RES,'best_control_hits')} 对；事前较短名单命中 {d.v(READ,'smaller_budget_comparators','paired_predictive','tp')} 对。
下一步　按证据强度使用预算提示或核查证书；主研究保留本次外推未建立方法优势的结论。
预计耗时　本轮实验、复核及判定工具均已完成。""")


if __name__=="__main__":
    book=claims.ClaimBook();main_report(book);status_pages(book)
    reg=DESIGN/"report_claims.json";book.save(reg);q=claims.verify(reg)
    if not q["passed"]:raise ValueError(q)
    write(WS/"claims.json",read(reg));print(q)
