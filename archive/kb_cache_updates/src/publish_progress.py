"""Produce a versioned, hash-bound research readout from sealed development evidence."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from study import DEV, REPO, RUN, WS, finished, log, read, relative, sha, write


def publish(version):
    toolspec=importlib.util.spec_from_file_location("development_claims_tools",REPO/'experiments/benchmark_witness_transfer/src/claims_tools.py')
    module=importlib.util.module_from_spec(toolspec);toolspec.loader.exec_module(module)
    previous=RUN/'reviews/summaries/development_claims_v1/claims.json'
    if not module.verify(previous)['passed']:raise ValueError("Archived base claims failed")
    b=module.ClaimBook()
    active=[]
    def a(label,p,keys,fmt="raw"):
        active.append(label);return b.add(label,p,keys,format_spec=fmt)
    for job in ('score_all_small','slot_score_pilot_small_small','pandas_dev_oracle','strong_calendar_score_pilot_small',
                'calendar_evidence_score_pilot_small','live_service_pilot_v1'):
        # Previous work uses a four-part name for the slot score; its sealed job
        # is already independently bound to the first claims bundle.
        if job.startswith('slot_score'):continue
        finished(job)
    event=DEV/'all/score_small/metrics.json';slot=DEV/'pilot/slot_small/score_small/metrics.json'
    strong=DEV/'calendar_pilot/strong_small/metrics.json';signal=DEV/'calendar_pilot/support/metrics_small.json'
    oracle=DEV/'software_pandas_oracle/SEALED.json';wall=DEV/'live_service/live_service_pilot_v1.a1/SEALED.json'
    lines=['# 动态知识库的缓存修复开发记录','',
      '维护支持问答的人要在来源变化后决定，哪些已有答复仍然成立，哪些答复需要新证据或重新执行。所有方法都要对同一问题在当时的真实答案负责。','',
      '## 在哪里真的答错了','',
      f"在按更新选取的新闻开发样本中，{a('clark_graded',event,['graded'])} 条案例有明确的双时点参考。最初答对的 {a('clark_start_right',event,['classes','start_correct'])} 条里，有 {a('clark_stale',event,['classes','previously_correct_now_wrong'])} 条缓存答复随后失效。重新检索并生成修回了其中 {a('clark_repaired',event,['classes','stale_fixed_by_fresh'])} 条。这个抽样特意富集变更，不能估计线上错误率。",'',
      f"把阅读的问题改为查询当前事实、固定所读文章，在 {a('slot_n',slot,['controls','schema_reading_only','n'])} 个有金标的案例中救回 {a('slot_rescue',slot,['controls','schema_reading_only','rescued'])} 个直接读者的错误，也破坏了 {a('slot_harm',slot,['controls','schema_reading_only','broke'])} 个正确答案。证据是否明确结束了旧关系，会影响否定旧答案的合理性。",'',
      '## 固定请求流','',
      f"在由固定日期重复提问的新闻回放里，密集检索加生成答对 {a('dense_calendar_fresh',strong,['policy_metrics','fresh','correct'])}/{a('dense_calendar_n',strong,['policy_metrics','fresh','graded'])}，源码核对过的 GroundedCache 对照答对 {a('dense_calendar_grounded',strong,['policy_metrics','grounded_cache','correct'])}。这条流量是时间表驱动的 FAQ。",'',
      f"在相同的时间表上，词项检索始终刷新答对 {a('lex_calendar_fresh',signal,['arms','always_fresh','correct'])}，按有序证据指纹决定是否刷新答对 {a('lex_calendar_fp',signal,['arms','fingerprint','correct'])}。新增来源的蕴含检查在预设阈值下答对 {a('lex_calendar_nli',signal,['arms','direct_0.8_fresh','correct'])}。保留、参考时点不明和回退均记录在请求明细。",'',
      f"按同一断言在旧资料、新资料中的支持变化作判断后，答对 {a('signed_calendar_correct',signal,['arms','signed_0.8_fresh','correct'])}/{a('signed_calendar_n',signal,['arms','signed_0.8_fresh','graded'])}。相对每次重新生成，救回 {a('signed_calendar_rescues',signal,['arms','signed_0.8_fresh','rescued_vs_fresh'])} 个错误，另有 {a('signed_calendar_breaks',signal,['arms','signed_0.8_fresh','broke_vs_fresh'])} 个答复被改错。在包含冷启动的 {a('signed_calendar_requests',signal,['arms','signed_0.8_fresh','requests'])} 个请求上，这一策略实际选择重新生成 {a('signed_calendar_generations',signal,['arms','signed_0.8_fresh','generate'])} 次。该策略另付验证和索引成本。",'',
      '## 版本化软件支持','',
      f"同一 Python 和相同依赖下，{a('pandas_controls',oracle,['rows'])} 个开发请求已分别在旧、新的实际 pandas 包上执行。它们覆盖一个发布系列，问法由研究者根据公开支持问题编写。",'',
      '## 成本和未决事项','',
      f"本机已从空缓存启动服务，在相同顺序现场执行模型与索引，完成 {a('live_repeats',wall,['repeats'])} 次小规模三策略计时。组合各批读者的耗时只供开发比较。正式成本与准确性验证要用完整端到端运行。",'',
      '正式未见集仍封闭。控制题、已见新闻和这一版软件均不能单独支持会议录用判断。']
    out=RUN/'analysis'/'progress'/version
    out.mkdir(exist_ok=False,parents=True)
    report=out/'DEVELOPMENT_REPORT.md';report.write_text('\n'.join(lines)+'\n')
    b.bind(report,active);new=out/'additions.json';b.save(new);reg=read(previous);extra=read(new)
    for ident,row in extra['claims'].items():
        if ident in reg['claims'] and reg['claims'][ident]!=row:raise ValueError('Conflicting number ID')
    reg['claims'].update(extra['claims']);reg['reports'].update(extra['reports']);versioned=out/'claims.json'
    write(versioned,reg,immutable=True)
    verdict=module.verify(versioned)
    if not verdict['passed']:raise ValueError(verdict)
    # The published registry is a current index; immutable snapshots remain in analysis.
    live_report=WS/'DEVELOPMENT_REPORT.md'
    pend=live_report.with_suffix('.md.pending')
    pend.write_bytes(report.read_bytes());os.replace(pend,live_report)
    write(WS/'claims.json',reg)
    write(out/'verification.json',verdict,immutable=True)
    log('Published developer evidence and verified claims',[relative(versioned)+' SHA-256 '+sha(versioned),
        relative(report)+' SHA-256 '+sha(report),relative(out/'verification.json')+' SHA-256 '+sha(out/'verification.json')])
    print(json.dumps(verdict))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--version',required=True)
    a=ap.parse_args();publish(a.version)
