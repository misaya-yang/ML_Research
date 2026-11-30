"""Diagnose which correct words actually required new support under each frozen grammar."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import time


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--features',type=Path,required=True)
    parser.add_argument('--scores',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    rows={r['id']:r for r in map(json.loads,args.scores.read_text().splitlines())}
    assert len(rows)==1000
    names=['literal','clue_grammar','literal_and_clue','same_trace','pooled_parts']
    reach=Counter(); exclusives=defaultdict(list); correct_by_pool=Counter()
    details={}
    with gzip.open(args.features,'rt') as f:
        for line in f:
            key, pool=json.loads(line)
            if key not in rows: continue
            r=rows[key]; gold=r['gold']
            sol=pool.get(gold,{'eligible':[False]*5})['eligible']
            assert len(sol)==len(names)
            for name, yes in zip(names,sol):
                reach[name]+=yes
                if r['correct']['pooled_parts'] and yes:
                    correct_by_pool[name]+=1
            facts={'novel_vs_literal_plus_clue':bool(sol[4] and not sol[2]),
                   'requires_cross_trace':bool(sol[4] and not sol[3])}
            for tag, condition in facts.items():
                if condition:
                    exclusives[tag+'_covered'].append(key)
                    if r['correct']['pooled_parts']:
                        exclusives[tag+'_delivered'].append(key)
            details[key]={'gold':gold,'eligible':dict(zip(names,sol)),**facts,
                          'primary_correct':r['correct']['pooled_parts']}
    assert set(details)==set(rows)
    out={'supports_sha256':hashlib.sha256(args.features.read_bytes()).hexdigest(),
         'scores_sha256':hashlib.sha256(args.scores.read_bytes()).hexdigest(),
         'n':len(rows),'gold_candidate_coverage':dict(reach),
         'primary_correct_and_available':dict(correct_by_pool),
         'exclusives':{tag:exclusives[tag] for tag in (
             'novel_vs_literal_plus_clue_covered','novel_vs_literal_plus_clue_delivered',
             'requires_cross_trace_covered','requires_cross_trace_delivered')}}
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    args.out.with_name('item_supports.jsonl').write_text(''.join(json.dumps({'id':k,**v})+'\n' for k,v in details.items()))
    print(json.dumps(out,indent=2))


if __name__=='__main__': main()
