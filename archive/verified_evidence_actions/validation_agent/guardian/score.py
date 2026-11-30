"""Paired final scoring for frozen text/wordplay readers. Never called by training."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from scipy.stats import binomtest

ROOT=Path(__file__).resolve().parent


def norm(word):
    return ''.join(re.findall('[a-zA-Z]+',word)).lower()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path):
    rows=[json.loads(l) for l in path.read_text().splitlines() if l]
    keys=[v['id'] for v in rows]
    assert len(keys)==len(set(keys)), 'Duplicate question ids'
    return {v['id']:v for v in rows}


def compare(pairs):
    diff=np.array([int(a)-int(b) for a,b in pairs],dtype=int)
    n=len(diff)
    w,l=int(np.sum(diff>0)),int(np.sum(diff<0))
    # Bootstrap the observed discrete paired differences, exactly as resampling clues with replacement.
    b=np.random.default_rng(419503).multinomial(n,[w/n,l/n,1-(w+l)/n],size=50000)
    delta=(b[:,0]-b[:,1])/n
    return {'n':n,'wins':w,'losses':l,'ties':n-w-l,'difference_pp':100*(w-l)/n,
            'paired_percentile_95_pp':(100*np.quantile(delta,[.025,.975])).tolist(),
            'exact_discordant_sign_p':float(binomtest(w,w+l).pvalue) if w+l else 1.}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',required=True,type=Path)
    parser.add_argument('--readers',type=Path,default=ROOT/'outputs')
    parser.add_argument('--treatment',type=Path,required=True)
    parser.add_argument('--frozen-sha256',required=True)
    parser.add_argument('--primary-field',default='pooled_parts')
    parser.add_argument('--alternative-fields',nargs='*',default=[])
    parser.add_argument('--out',type=Path,default=ROOT/'outputs')
    args=parser.parse_args()
    assert sha(args.treatment)==args.frozen_sha256, 'Treatment freeze differs'
    info=json.loads((args.readers/'readout_freeze.json').read_text())
    assert sha(args.readers/'readouts.jsonl')==info['readouts_sha256']
    assert sha(args.readers/'coverage.jsonl')==info['coverage_sha256']
    baselines=read_jsonl(args.readers/'readouts.jsonl')
    coverage=read_jsonl(args.readers/'coverage.jsonl')
    treatment=read_jsonl(args.treatment)
    assert len(baselines)==2000 and set(baselines)==set(treatment)==set(coverage)
    # Gold is loaded only after all output manifests and their immutable digests were checked.
    labels=json.loads((args.cache/'init_query.json').read_text())
    assert set(labels)==set(baselines)
    control=info['selected']
    names=[args.primary_field]+args.alternative_fields
    rows=[]
    for key,r in baselines.items():
        if r['split']!='holdout': continue
        row=treatment[key]
        y=norm(labels[key]['answer'])
        n=r['enumerated_length']
        methods={**r['answers'], **{name:row[name] for name in names}}
        assert all(isinstance(value,str) for value in methods.values())
        methods={name:norm(value) for name,value in methods.items()}
        correct={name:bool(value and len(value)==n and value==y) for name,value in methods.items()}
        native=set(r['finals']+r['author_finals'])
        places={'in_explicit_finals':y in r['finals'],
                'in_author_extraction':y in r['author_finals'],
                'in_any_root_readout':y in native,'in_any_paid_surface':y in coverage[key]['mentions'],
                'in_ordinary_clue_pool':y in coverage[key]['clue_only']}
        rows.append({'id':key,'gold':y,'enumerated_length':n,
                     'first_explicit_correct':bool(r['finals'][0] and r['finals'][0]==y and len(y)==n),
                     'root_answers':r['finals'],'published_extractor_roots':r['author_finals'],
                     'answers':methods,'correct':correct,'coverage':places})
    assert len(rows)==1000
    all_names=list(rows[0]['answers'])
    def hits(rs, method): return sum(r['correct'][method] for r in rs)
    def split_stats(rs):
        if not rs: return None
        return {'n':len(rs),'primary_hits':hits(rs,args.primary_field),'control_hits':hits(rs,control),
                'paired':compare([(r['correct'][args.primary_field],r['correct'][control]) for r in rs])}
    result={'source_revision':info['source_revision'],'primary':args.primary_field,'baseline':control,
            'reader_sha256':info['readouts_sha256'],'treatment_sha256':args.frozen_sha256,
            'holdout_n':len(rows),'gold_length_mismatch':sum(len(r['gold'])!=r['enumerated_length'] for r in rows),
            'unique_gold':len({r['gold'] for r in rows}),'distinct_ids':len({r['id'] for r in rows}),
            'hits':{m:hits(rows,m) for m in all_names},
            'primary_vs':{m:compare([(r['correct'][args.primary_field],r['correct'][m]) for r in rows]) for m in all_names},
            'coverage':{k:sum(r['coverage'][k] for r in rows) for k in rows[0]['coverage']},
            'diagnostics':{'first_root_wrong':split_stats([r for r in rows if not r['first_explicit_correct']]),
                           'all_root_readouts_wrong':split_stats([r for r in rows if not r['coverage']['in_any_root_readout']]),
                           'gold_absent_all_paid_surfaces':split_stats([r for r in rows if not r['coverage']['in_any_paid_surface']]),
                           'absent_all_surfaces_and_ordinary_pool':split_stats([r for r in rows if not r['coverage']['in_any_paid_surface'] and not r['coverage']['in_ordinary_clue_pool']])},
            'discordant_ids':{'rescues':[r['id'] for r in rows if r['correct'][args.primary_field] and not r['correct'][control]],
                              'harms':[r['id'] for r in rows if r['correct'][control] and not r['correct'][args.primary_field]]}}
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/'item_scores.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (args.out/'score.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Delivered exact counts',result['hits'])
    print('Primary vs strongest',result['primary_vs'][control])
    print('Coverage and diagnostics',result['coverage'],result['diagnostics'])


if __name__=='__main__': main()
