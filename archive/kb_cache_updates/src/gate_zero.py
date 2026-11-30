"""Record the prospective G0 decision from frozen controls and the independent verdict."""
import importlib.util
import math
from study import DESIGN,DEV,REPO,RUN,WS,finished,log,read,relative,sha,write
from job import state_access


def main():
    gate=WS/'PREREG_GATES.json';ref=RUN/'reviews/auditor/G0.json';r=read(ref)
    src=DEV/'software_solution/g0_witnesses.json';facts=read(src)
    service=DEV/'g0_service_fixture/SEALED.json';parity=RUN/'reviews/auditor/g0_grounded_parity.json'
    for stage in ('pandas_g0_witnesses','g0_service_fixture','pandas_dev_oracle'):
        finished(stage)
    if (sha(gate)!=sha(DESIGN/'confirmatory_gates.frozen.json') or sha(gate)!=r['checks']['frozen_prereg_sha256']
        or r['gate']!='G0' or r['verdict']!='PASS' or not r['agree'] or not read(service)['passed']):
        raise ValueError('Missing registered controls or independent agreement')
    signed_files=r['raw_sha256']
    for p in (gate,src,service,parity):
        if signed_files.get(relative(p))!=sha(p):raise ValueError('Auditor hash mismatch: '+relative(p))
    nr=facts['controls_total'];f=r['checks']['independent_four_mechanism_pandas'];real=r['checks']['chronological_real_document_development']
    if not (facts['controls_correct_old']==facts['controls_correct_new']==nr==f['rows'] and f['endpoints']==2*nr
        and f['mismatched_shared_dependency_rejected'] and real['positive_transitions']>=2 and real['same_release_stable_controls']>=1):
        raise ValueError('Actual two-time behavioral controls failed')
    prior=finished('calendar_reader_pilot_large')
    t=read(prior)['wall_seconds'];n=read(DEV/'calendar_pilot/reader_large/SEALED.json')['rows']
    with (DEV/'calendar_pilot/hybrid/requests.jsonl').open() as inp:m=sum(1 for line in inp if line.strip())
    forecast=math.ceil(t*m/n/60)
    out=RUN/'analysis/gates/G0.json'
    write(out,dict(gate='G0',verdict='PASS',independent_agree=True,prereg_sha256=sha(gate),
         sources={relative(p):sha(p) for p in (ref,src,service,parity,prior,DEV/'calendar_pilot/reader_large/SEALED.json',DEV/'calendar_pilot/hybrid/requests.jsonl')},
         cases=nr,old_new_endpoints=f['endpoints'],affected_corrected=facts['repaired_stale'],regressions=facts['introduced_regressions'],
         direct_rag_checked_changes=real['positive_transitions'],next_run_estimate_minutes=forecast,
         estimate_basis='Ceiling of wall time for the full prior 8B FAQ reader run, scaled by exact counterfactual prompt count. This estimates a developer run, not a paper decision or referee outcome.',
         scope='Development pipeline gate only. The registered evaluator checks actual old and new runtimes, source availability and fallbacks. Literal-binding corrections were developed on the fixed examples.'),
         immutable=True)
    spec=importlib.util.spec_from_file_location('claims_api',REPO/'experiments/benchmark_witness_transfer/src/claims_tools.py')
    lib=importlib.util.module_from_spec(spec);spec.loader.exec_module(lib)
    book=lib.ClaimBook()
    def m(k):return book.add('g0_'+k,out,[k])
    lines=['# G0 开发验证通过','',
          '在做什么：知识库发版后，定位哪些已有支持答复会失效，并用新证据或可执行操作修正。',
          '过了哪道门：独立审计通过 G0，核实真实版本、缓存准入、来源、失败回退和计费。',
          f"关键数字：pandas 的 {m('cases')} 道开发控制题在旧新两个版本共 {m('old_new_endpoints')} 个端点符合独立实测；修回 {m('affected_corrected')} 个已过时的正确旧答，新引入错误 {m('regressions')} 个。",
          '下一步：在更强的检索和读者下，比较真实新文档到达与延迟到达，并把用户原问的完整作答要求纳入评估。',
          f"预计时间：下一轮包含交叉编码器检索的本机读者回放估计约 {m('next_run_estimate_minutes')} 分钟。独立多来源验证尚未完成，论文结论仍待实证。",'',
          '这些控制题来自同一真实发布系列，问法由研究者编写。开发阶段先后发现并修正了句末版本号和调用中省略参数的解析错误。封存的早期失败均保留。']
    report=WS/'G0_REPORT.md';body='\n'.join(lines)+'\n'
    if report.exists() and report.read_text()!=body:raise ValueError('G0 report already differs')
    if not report.exists():
        with report.open('x') as f:f.write(body)
    names=['g0_'+k for k in ('cases','old_new_endpoints','affected_corrected','regressions','next_run_estimate_minutes')]
    book.bind(report,names);add=out.parent/'claims_G0.json';book.save(add)
    current=read(WS/'claims.json');extra=read(add)
    current['claims'].update(extra['claims']);current['reports'].update(extra['reports'])
    snapshot=out.parent/'claims_after_G0.json';write(snapshot,current,immutable=True)
    if not lib.verify(snapshot)['passed']:raise ValueError('Claims failed')
    write(WS/'claims.json',current)
    with state_access() as state:
        state['gates']={'G0':dict(verdict='PASS',decision=relative(out),sha256=sha(out),review=relative(ref),
                                    reviewer_sha256=sha(ref)),'G1':dict(verdict=None)}
        state['phase']='G0 passed independently; substantive method refinement and prospective comparison underway'
    log('Decision memo — G0 PASS',[relative(out)+' SHA-256 '+sha(out),relative(ref)+' SHA-256 '+sha(ref),
       'Evidence: independently executed both versions and recorded changed and stable answers, while the live serving fixture distinguishes a miss, abstention and charged failed repair.',
       'Alternatives: treating RAG text alone as authority failed on two documented updates. Earlier typed plans invented or lost explicit bindings. The current program preserves them on the registered controls.',
       'Action: keep the trained-on controls as development evidence and continue with stronger retrieval, source-delay interventions, independently sourced user needs and full implementation cost. G1 is untested.'])
    print(relative(report),forecast)


if __name__=='__main__':main()
