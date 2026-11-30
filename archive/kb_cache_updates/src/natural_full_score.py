"""Join independent whole-answer judgments only after both graders finish."""
import json
import os
from collections import Counter,defaultdict
from build_cases import jl
from study import DEV, DESIGN, RUN, finished,protocol,read,relative,sha,write


GRADES={'complete','partial','incorrect','unknown'}


def main():
    if os.environ.get('WITNESS_STAGE')!='natural_full_score':raise PermissionError('Separate assessment worker')
    protocol();finished('natural_full_blind')
    root=DEV/'natural_pandas';blind=root/'blinded';receipt=read(blind/'receipt.json')
    ids=set()
    for name,value in receipt['files'].items():
        f=blind/name
        if sha(f)!=value:raise ValueError("Blinded records changed")
        ids.update(v['id'] for v in read(f)['replies'])
    raters=[RUN/'reviews/theory/natural_full_grade_a.jsonl',RUN/'reviews/auditor/natural_full_grade_b.jsonl']
    assessments=[]
    for path in raters:
        raw=jl(path);judge={r['id']:r for r in raw}
        if set(judge)!=ids or len(raw)!=len(ids) or any(r['grade'] not in GRADES for r in raw):
            raise ValueError("Rater coverage or categories do not match")
        assessments.append(judge)
    mapfile=blind/'scoring_map.json'
    if sha(mapfile)!=receipt['map_sha256']:raise ValueError("Scoring map changed")
    mapping=read(mapfile);group=defaultdict(Counter);record={};pairs=defaultdict(dict)
    for x in mapping:
        i=x['id'];grades=tuple(a[i]['grade'] for a in assessments)
        complete=all(g=='complete' for g in grades)
        tag=x['when']+'_'+x['arm'];c=group[tag]
        c['all_questions']+=1;c['both_complete']+=complete;c['either_complete']+=any(g=='complete' for g in grades)
        c['both_incorrect']+=all(g=='incorrect' for g in grades);c['any_unknown']+=any(g=='unknown' for g in grades)
        c['exact_agreement']+=grades[0]==grades[1]
        r=dict(**x,grades=list(grades),both_complete=complete,either_complete=any(g=='complete' for g in grades),
               reasons=[a[i]['reason'] for a in assessments])
        record[(x['qid'],tag)]=r;pairs[tag][x['qid']]=r
    comparisons={}
    for name,docs in pairs.items():
        if not name.startswith('new_'):continue
        c={}
        for comp in ('new_fresh','new_with_observation','new_retain_fresh','new_repair_prior'):
            card=Counter();wins=[];broke=[]
            for qid,mine in docs.items():
                other=pairs[comp][qid]
                if mine['both_complete'] and not other['both_complete']:wins.append(qid)
                if other['both_complete'] and not mine['both_complete']:broke.append(qid)
                card['unanimous_completes_difference']+=int(mine['both_complete'])-int(other['both_complete'])
                card['strict_unanimous_rescue']+=mine['both_complete'] and not other['either_complete']
                card['strict_unanimous_regression']+=other['both_complete'] and not mine['either_complete']
            c[comp]=dict(**card,improved_by_both_complete_rule=wins,lost_by_both_complete_rule=broke)
        comparisons[name]=c
    answerbank=root/'full_large';counter=defaultdict(Counter)
    for a in jl(answerbank/'responses.jsonl'):
        k=a['when']+'_'+a['arm'];counter[k]['actual_answers']+=1;counter[k]['model_s']+=a['model_s'];counter[k]['encode_s']+=a['encode_s']
        counter[k]['input_tokens']+=a['input_tokens'];counter[k]['output_tokens']+=a['output_tokens'];counter[k]['truncated']+=a['truncated']
    out=root/'whole_question_results'
    write(out/'graded_arms.json',list(record.values()),immutable=True)
    paths=[*raters,blind/'receipt.json',mapfile,answerbank/'SEALED.json',DESIGN/'natural_full_blind_review.json']
    write(out/'metrics.json',dict(arms=group,comparisons=comparisons,generation_costs=counter,unique_blind_replies=len(ids),
        rater_exact_agreements=sum(assessments[0][i]['grade']==assessments[1][i]['grade'] for i in ids),
        sources={relative(p):sha(p) for p in paths},graded_arms_sha256=sha(out/'graded_arms.json'),
        note="Eight authentic questions from the developer scope screen. Both-complete requires two independent AI reviewers. Different correct answers and uncertain historical dependencies remain possible. Model time excludes the extra plan admission and runtime verification, and is not complete field service cost."),immutable=True)
    print(json.dumps({k:[v['both_complete'],v['either_complete'],v['all_questions']] for k,v in group.items()}))


if __name__=='__main__':main()
