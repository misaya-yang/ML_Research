"""Build the article-facing text and link every displayed study number to its JSON."""
import argparse
import os
from pathlib import Path
from study import DESIGN, DISC, EVAL, REPO, RUN, STATE, WS, library, log, read, relative, sha, write

claimlib=library("claims_tools")
REG=WS/"PREREG_GATES.json"
G0=DESIGN/"G0.json"
F=DISC/"predictions_frozen.json"
RESULT=EVAL/"results.json"
AUDIT=RUN/"audit/G1.json"
LABEL={"heldout_increment":"新题估计加权增量（主规则）","pooled_margin":"合并 A、B 的分差","pooled_standardized":"合并 A、B 的标准化分差",
       "validation_margin":"只用 B 验证分差","validation_standardized":"只用 B 验证标准化分差","discovery_margin":"原发现题分差","consensus_margin":"A、B 分差取较弱者"}


def link(p):
    return os.path.relpath(p,WS)


class Doc:
    def __init__(self,b):
        self.b=b;self.ids=set()

    def v(self,path,*keys,fmt="raw",scale=1):
        ident="|".join(map(str,(relative(path),*keys,fmt,scale)))
        self.ids.add(ident)
        return self.b.add(ident,path,list(keys),format_spec=fmt,multiplier=scale)

    def percent(self,path,*keys):
        return self.v(path,*keys,fmt=".1f",scale=100)+"%"

    def finish(self,p,text):
        out=text.strip()+"\n"
        if p.exists() and p.read_text()!=out:raise ValueError("Preserving earlier signed text "+p.name)
        if not p.exists():p.write_text(out)
        self.b.bind(p,sorted(self.ids))


def g0_page(book):
    d=Doc(book)
    struct=lambda name:d.v(G0,"structure",name)
    text=(f"在做什么　在独立发布的 LiveBench 上预报哪一对模型会因改变任务权重而反超。\n"
          f"门槛　G0 {d.v(G0,'verdict')}。来源、题目隔离、模型覆盖和严格翻转对照均合格。\n"
          f"关键数字　{struct('models')} 个具名系统，{struct('unordered_pairs')} 对，{struct('task_count')} 项任务；留出 {d.v(G0,'structure','roles','H')} 道题。\n"
          "下一步　用两个发现面板确定每对模型的配比和方向，封存主规则及全部对照的名单。\n"
          "预计耗时　本机预报与揭盲约数分钟，独立复核另计。")
    d.finish(WS/"status/G0.md",text)


def register_stage(name,book):
    target=DESIGN/(name+"_claims.json")
    book.save(target)
    verdict=claimlib.verify(target)
    if not verdict["passed"]:raise ValueError(verdict)
    write(WS/"claims.json",read(target))
    log(name+" 逐数登记",[relative(target)+" SHA-256 "+sha(target)])
    return verdict


def final_status(b):
    d=Doc(b)
    m=lambda k:d.v(RESULT,"metrics","heldout_increment",k)
    txt=(f"在做什么　检验事先点名的模型对是否在冻结配比下严格反超。\n"
         f"门槛　G1 {d.v(AUDIT,'verdict')}，独立复核同意。\n"
         f"关键数字　预报 {m('calls')} 对，命中 {m('tp')} 对，误报 {m('fp')} 对，漏报 {m('fn')} 对；同预算最强对照命中 {d.v(RESULT,'best_control_hits')} 对。\n"
         "下一步　正文保留平均分差的迁移结论，并将逐对预报的适用边界写入实证章节。\n"
         "预计耗时　本轮计算、审计和正文材料均已完成。")
    d.finish(WS/"status/G1.md",txt)


def final_report(b):
    d=Doc(b)
    v=d.v;diag=EVAL/"diagnosis.json"
    val=lambda k:v(RESULT,"metrics","heldout_increment",k)
    pc=lambda k:d.percent(RESULT,"metrics","heldout_increment",k)
    structure=lambda k:v(G0,"structure",k)
    r=read(RESULT)
    if r["verdict"]!="KILL_G1" or read(AUDIT)["agree"] is not True:raise ValueError("Report must describe the independently audited outcome")
    lines=["# 独立榜单盲测：哪些模型对会反超？","",
           f"**{v(AUDIT,'verdict')}。** 在打开留出题之前，我们在本地实验台账预先登记了 {val('calls')} 对具体预报与各自的任务权重。"
           f"其中 {val('tp')} 对确实由落后变为领先，{val('fp')} 对误报。所有冻结模型对和端点中实际有 {val('actual_positives')} 对反超，漏报 {val('fn')} 对。"
           f"精确率为 **{pc('precision')}**，召回率为 **{pc('recall')}**。同预算的简单对照最高命中 {v(RESULT,'best_control_hits')} 对。"
           "这次盲测未支持“事先可信地点名会反超的模型对”这一主张。","",
           "## 先点名，再看成绩","",
           f"数据来自 LiveBench 作者发布的同一历史裁判文件。它有 {v(G0,'structure','source_axes','original_rows')} 条记录。官方题库、题号、任务和模型标识均按固定版本核对。"
           f"保留 {structure('eligible_questions')} 道题、{structure('categories')} 个类别、{structure('task_count')} 项任务，以及在保留题目上有完整记录的 {structure('models')} 个具名模型配置。"
           "同题同模型若有多条记录，按时间戳取最后一次。直接派生自旧 BBH 的 Web of Lies 任务、共享上游原题和达到文本重复判据的题目在分题前排除。"
           "各任务采用等权作为研究参照；发布者首页使用的聚合方法不同。[官方裁判快照](https://huggingface.co/datasets/livebench/model_judgment/tree/5896e3b11081702c7f93f4733605fa4f5a072a11) · "
           f"[来源与任务谱系核查]({link(DESIGN/'source_provenance.json')})。","",
           f"按任务内固定哈希分题。A 的 {v(G0,'roles','A','valid_questions')} 道题用来为每对模型拟合有利配比及其镜像；"
           f"B 的 {v(G0,'roles','B','valid_questions')} 道题用于估计这些配比带来的分差变化。H 的 {v(diag,'heldout_questions')} 道题只在登记完整预报名单、方向和权重后开放。"
           "主规则用 A 与 B 合并估计等权分差，把 B 上估计的加权增量加回去，再按翻转所需两侧边际中较弱的一侧排序。分数是排序依据。"
           "每种方法报告同样多的模型对。H 中必须同一方在等权时严格落后、换上冻结配比后严格领先才算命中，平局计为未命中。","",
           f"分母覆盖 {structure('unordered_pairs')} 个模型对、{v(F,'directed_endpoints')} 个有方向的候选端点。每份名单覆盖全部模型对的 {d.percent(RESULT,'fraction_of_pairs_called')}。"
           "每项任务的权重在等权的一半至一点五倍之间，每个模型对有自己的权重。[揭盲前逐对名单与权重]("+link(DISC/'shortlist.csv')+") · "
           f"[全部候选和对照预报]({link(DISC/'all_forecasts.csv')}) · [先后顺序与冻结哈希](LEDGER.md)。","",
           "## 同样的出单预算","",
           "| 预报规则 | 命中 | 误报 | 漏报 | 精确率 | 召回率 |","|---|---:|---:|---:|---:|---:|"]
    for method,name in LABEL.items():
        vals=[v(RESULT,"metrics",method,k) for k in ("tp","fp","fn")]+[d.percent(RESULT,"metrics",method,k) for k in ("precision","recall")]
        lines.append("| "+" | ".join([name,*vals])+" |")
    lines+=["",f"主规则预注册的精确率门槛为 {d.percent(REG,'G1','minimum_precision')}、召回率门槛为 {d.percent(REG,'G1','minimum_recall')}，"
                f"而且须比最强对照多命中至少 {v(RESULT,'extra_hits_required')} 对。实际相差 {v(RESULT,'extra_hits')} 对。真反超数量超过了预设的稀有正例止损下限。"
                f"按本轮的真实反超数和出单预算，即使名单完全正确，最高也只能召回 {d.percent(diag,'maximum_possible_recall_at_K')}；"
                f"达到注册的召回门槛需要至少命中 {v(diag,'registered_recall_implied_hits')} 对。","",
            f"冻结名单后，按任务对整道题做 {v(RESULT,'bootstrap','replicates')} 次共同重采样，每次把同一份问题样本用于所有模型和方法。"
            f"精确率的中央题目重采样区间为 [{d.percent(RESULT,'bootstrap','precision',0)}, {d.percent(RESULT,'bootstrap','precision',1)}]，"
            f"召回率为 [{d.percent(RESULT,'bootstrap','recall',0)}, {d.percent(RESULT,'bootstrap','recall',1)}]，"
            f"相对当次最强对照的精确率差为 [{v(RESULT,'bootstrap','advantage',0,fmt='.1f',scale=100)}, {v(RESULT,'bootstrap','advantage',1,fmt='.1f',scale=100)}] 个百分点。"
            "这些区间描述对换题的敏感性。固定 H 上的计数是全量普查，各模型对共享问题，不能当成彼此独立的试验。","",
            "## 误报发生在哪一步？","",
            f"误报中有 {v(diag,'outcome_counts','already_ahead_or_tied_under_uniform')} 对在 H 按等权评分时，被预测反超的一方已经领先或打平；"
            f"另有 {v(diag,'outcome_counts','still_behind_or_tied_after_reweighting')} 对起初确实落后，加权后仍落后或平局。这两种错误都能让一份看起来有利的配比失去反超意义。","",
            "以下是揭盲前排在最前并向用户点名的两对。分差均从预报反超的一方看，单位为百分点。","",
            "| 预报反超方 | 对手 | 留出题等权分差 | 留出题冻结配比分差 | 判定 |","|---|---|---:|---:|---|"]
    for i in (0,1):
        a=[v(diag,"calls",i,k) for k in ("overtaker","opponent")]
        a+=[v(diag,"calls",i,k,fmt="+.2f",scale=100) for k in ("uniform_gap_for_overtaker","weighted_gap_for_overtaker")]
        a.append("命中" if read(diag)["calls"][i]["observed"] else "误报");lines.append("| "+" | ".join(a)+" |")
    lines+=["",f"[所有逐项判定，包括漏报]({link(EVAL/'pair_outcomes.csv')}) · [每个预报的实际起止分差]({link(diag)})。","",
            "## 对论文的判断","",
            "上一轮测到的是许多模型对的平均分差增益。均值可以随任务配比稳定移动，具体的一对模型要反超还须同时判断等权起点与加权终点。这次外测为这一更强主张给出了预注册的负结果。"
            "正文可以并列呈现平均效应与逐对预报的失败。现有资料支持对指定配比保留新题做直接验证。其他预测方法、更大的发现集、真正按时间到来的新题，属于新的问题。","",
            "本轮使用已发布历史档案，在同一任务内按题隔离，这是预注册的回顾性档案盲测。保留下来的模型要求完整覆盖；不同配置之间可能有关联，语义近似题也可能通过文本筛选。"
            "结果针对这一套评分、配比范围、样本量和出单预算。","",
            f"独立实现复算了 {v(AUDIT,'checked_fields',fmt=',d')} 项字段，审计签字为 `agree={v(AUDIT,'agree')}`。"
            f"[签字]({link(AUDIT)}) · [预注册](PREREG_GATES.json) · [逐数索引](claims.json) · [正文段落](PAPER_SECTION.md) · [止损简报](KILL_REPORT.md)。"]
    d.finish(WS/"FINAL_REPORT.md","\n".join(lines))


def kill_report(b):
    d=Doc(b);v=d.v;pos=lambda k:v(RESULT,"metrics","heldout_increment",k)
    txt=f"""# KILL_REPORT · 独立榜单逐对预报

## What was tested

在 LiveBench 上先冻结具体模型对、反超方向及任务配比，再整批揭开留出题。预报对象是同一配比使同一个模型从严格落后变为严格领先。

## Evidence

主方法报 {pos('calls')} 对，命中 {pos('tp')} 对，误报 {pos('fp')} 对。实际 {pos('actual_positives')} 对反超，漏报 {pos('fn')} 对。最好简单对照以相同预算命中 {v(RESULT,'best_control_hits')} 对。[完整结果]({link(RESULT)}) · [独立审计]({link(AUDIT)})。

## Why killed

精确率 {d.percent(RESULT,'metrics','heldout_increment','precision')}、召回率 {d.percent(RESULT,'metrics','heldout_increment','recall')}，分别低于预注册的 {d.percent(REG,'G1','minimum_precision')} 与 {d.percent(REG,'G1','minimum_recall')}。方法对最强对照的增益和题目重采样稳定性也未达标。

## What survives

上轮关于平均分差跨题迁移的结果可独立成文。此次档案给出逐对主张所需的额外条件与实测误报，保存了每个方向的冻结配比、真实胜负和漏报清单。[首轮研究](../benchmark_witness_transfer/FINAL_REPORT.md) · [逐对明细]({link(EVAL/'pair_outcomes.csv')})。

## Next step

将这一负结果作为同一篇论文中“能否提前点名反超”的实证结论，正文段落已完成。若以后要考查新的预测规则，需另取独立的封存题池，本次留出题已完成其验证用途。[正文段落](PAPER_SECTION.md)。
"""
    d.finish(WS/"KILL_REPORT.md",txt)


def paper_section(b):
    d=Doc(b);v=d.v;m=lambda k:v(RESULT,"metrics","heldout_increment",k)
    txt=f"""# Can a task-mixture reversal be named in advance?

The mean effect of a task mixture can transfer while a specific model pair fails to exchange places. A reversal requires the unweighted and reweighted gaps to have opposite strict signs on the same new questions. We tested that stronger claim prospectively within a published historical archive. The rule and its control methods were specified before reading study scores, and their named shortlists and exact rational task weights were registered before opening the reserved questions. [Preregistration](PREREG_GATES.json) · [LiveBench](https://arxiv.org/abs/2406.19314).

We evaluated {v(G0,'structure','models')} fixed model configurations across {v(G0,'structure','task_count')} tasks in {v(G0,'structure','categories')} categories. Discovery panel A selected the favorable task weights for each pair and their reflection. Panel B estimated the gain of these fixed weights. Our primary rule added this held-out gain to the equal-task gap estimated from both discovery panels and ranked candidates by the smaller of two standardized directional margins. All methods nominated {m('calls')} distinct pairs. All directional candidates were adjudicated on the same {v(RESULT,'holdout_access','valid_questions')} reserved questions. [Named forecasts]({link(DISC/'shortlist.csv')}).

The primary rule correctly predicted {m('tp')} of its {m('calls')} calls ({d.percent(RESULT,'metrics','heldout_increment','precision')} precision) and recovered {m('tp')} of {m('actual_positives')} true reversals ({d.percent(RESULT,'metrics','heldout_increment','recall')} recall). The best prespecified simple controls each correctly called {v(RESULT,'best_control_hits')} pairs at the same budget. Of {m('fp')} false alarms, the nominated overtaker already led or tied under uniform weights in {v(EVAL/'diagnosis.json','outcome_counts','already_ahead_or_tied_under_uniform')} cases and remained behind or tied after reweighting in {v(EVAL/'diagnosis.json','outcome_counts','still_behind_or_tied_after_reweighting')} cases. Both the absolute utility criterion and the improvement criterion failed. Aggregate evidence of a transferable score shift therefore supplied insufficient evidence to identify reliable individual rank reversals with this forecast rule and budget. [Adjudicated pairs]({link(EVAL/'pair_outcomes.csv')}) · [Independent replication]({link(AUDIT)}).
"""
    d.finish(WS/"PAPER_SECTION.md",txt)


if __name__=="__main__":
    if read(STATE)["gates"]["G1"] is None:raise ValueError("Await the independent decision")
    b=claimlib.ClaimBook();g0_page(b);final_status(b);final_report(b);kill_report(b);paper_section(b)
    print(register_stage("DELIVERY",b))
