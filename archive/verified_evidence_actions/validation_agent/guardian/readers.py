"""Independent clue-only and complete-trace controls for the Guardian Init panel."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time
from zipfile import ZipFile

for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent
SEED = 'guardian-init-2000-20261126-v1:'
TOKEN = re.compile(r'[A-Za-z]+')
QUOTED = re.compile(r"""(?:["“`]([A-Za-z][A-Za-z' ’-]{0,45})["”`]|(?<![A-Za-z])['‘]([A-Za-z][A-Za-z ’-]{0,45})['’](?![A-Za-z]))""")
ANSWER = re.compile(r'(?im)^\s*[*#_ -]*(?:(?:final|the)\s+)?answer\s*[*_]*\s*:\s*([^\r\n]+)')
POS = re.compile(r'\b(?:answer|solution|fitting|correct|fits|likely|matches|plausible)\b',re.I)
NEG = re.compile(r"\b(?:not|unlikely|incorrect|wrong|doesn't|cannot|impossible)\b",re.I)
OPS = ('anagram','hidden','hidden_reverse','reverse','remove_first','remove_last','initials','finals','alternating')
OP_INDICATOR = ('Anagram','sub_','Reversal','Reversal','FinalSubstring','InitialSubstring','Initials','FinalSubstring','sub_')
CONTROLS = ('archive_3sc','answer_line_3sc','literal_reread','protected_literal',
            'ordinary_wordplay','protected_wordplay')
STOP = frozenset('a an the of for from by with as to and is in at on that then its after before again'.split())
DIGEST = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def norm(text):
    return ''.join(TOKEN.findall(text)).lower()


def uppercase_last(text):
    words = [word for word in text.split() if word.isupper()]
    return norm(words[-1]) if words else ''


def explicit_answer(text, n):
    lines = ANSWER.findall(text)
    if lines:
        line = lines[-1].strip().lstrip('*_"\'‘“(`')
        # Equal-length prefix at a word boundary. Do not trim inside a longer word.
        letters = ''
        for match in TOKEN.finditer(line):
            letters += match.group().lower()
            if len(letters) >= n:
                if len(letters) == n:
                    return letters
                break
    legacy = uppercase_last(text)
    return legacy if len(legacy) == n else ''


def plurality(words):
    valid = [w for w in words if w]
    return Counter(valid).most_common(1)[0][0] if valid else ''


class Lexicon:
    def __init__(self, cache):
        self.senses = defaultdict(set)
        self.neighbours = defaultdict(set)
        self.freq = Counter()
        words = set()
        with ZipFile(cache/'wordnet.zip') as z:
            for pos in ['noun','verb','adj','adv']:
                with z.open('wordnet/data.'+pos) as f:
                    for line in f:
                        if not line[:1].isdigit():
                            continue
                        toks = line.split(b'|',1)[0].decode().split()
                        def code(off, part):
                            return int(off) * 4 + 'nvar'.index('a' if part=='s' else part)
                        sid = code(toks[0],toks[2])
                        count = int(toks[3],16)
                        for j in range(count):
                            s = toks[4+2*j].split('(')[0]
                            if not re.fullmatch(r"[A-Za-z _'-]+", s):
                                continue
                            term=norm(s)
                            self.senses[term].add(sid)
                            words.add(term)
                        k = 4+2*count
                        for _ in range(int(toks[k])):
                            rel, target, part = toks[k+1:k+4]
                            if rel in {'@','~','&','^','+','='}:
                                self.neighbours[sid].add(code(target,part))
                            k += 4
            with z.open('wordnet/cntlist.rev') as f:
                for line in f:
                    term, _, count = line.decode().split()
                    self.freq[norm(term.split('%')[0])] += int(count)
        with (cache/'cmudict.dict').open() as f:
            for line in f:
                term = line.split(maxsplit=1)[0].split('(')[0]
                if re.fullmatch(r"[A-Za-z'-]+",term):
                    words.add(norm(term))
        self.vocab = words
        self.anagrams = defaultdict(list)
        for word in sorted(words):
            self.anagrams[''.join(sorted(word))].append(word)
        self.indicators = {op:{s.lower() for s in body['items']}
                           for op,body in json.loads((ROOT/'indicators.json').read_text()).items()}

    def clue_info(self,clue):
        tokens=[s.lower() for s in TOKEN.findall(clue)]
        sizes=range(1,min(len(tokens),4)+1)
        def end_sets(spans):
            direct=set().union(*(self.senses.get(w,set()) for w in spans if w not in STOP))
            near=set().union(*(self.neighbours.get(s,set()) for s in direct))
            return direct,near
        front=end_sets([''.join(tokens[:n]) for n in sizes])
        back=end_sets([''.join(tokens[-n:]) for n in sizes])
        all_spans={' '.join(tokens[i:i+k]) for i in range(len(tokens)) for k in range(1,5)
                   if i+k<=len(tokens)}
        indicators=[int(bool(self.indicators[marker]&all_spans)) for marker in OP_INDICATOR]
        return tokens, front, back, indicators

    def ordinary(self,tokens,n):
        out=defaultdict(set)
        def add(word,code):
            if len(word)==n and word in self.vocab:
                out[word].add(code)
        clue=''.join(tokens)
        for i in range(len(clue)-n+1):
            word=clue[i:i+n]
            add(word,1); add(word[::-1],2)
        for i in range(len(tokens)):
            take=tokens[i:i+n]
            if len(take)==n:
                add(''.join(w[0] for w in take),6); add(''.join(w[-1] for w in take),7)
            span=''
            for w in tokens[i:]:
                span+=w
                if len(span)>2*n+1:
                    break
                if len(span)==n:
                    for cand in self.anagrams.get(''.join(sorted(span)),[]):
                        if cand!=span:
                            add(cand,0)
                    add(span[::-1],3)
                add(span[1:],4); add(span[:-1],5)
                add(span[::2],8); add(span[1::2],8)
        return out


def surface_sets(text,n):
    tokens=list(TOKEN.finditer(text))
    all_words=set()
    for i in range(len(tokens)):
        letters=''
        for j in range(i,len(tokens)):
            letters+=tokens[j].group().lower()
            if len(letters)>=n:
                if len(letters)==n:
                    all_words.add(letters)
                break
    return all_words


def scan(text,n):
    # [occurrences, quoted, capitals, positive context, negative context, end position]
    evidence=defaultdict(lambda:[0,0,0,0,0,0.0])
    def mark(word, original, start, end, quoted):
        if len(word)!=n: return
        f=evidence[word]
        f[0]+=1; f[1]+=quoted; f[2]+=int(original.isupper())
        nearby=text[max(0,start-50):min(len(text),end+35)]
        f[3]+=bool(POS.search(nearby)); f[4]+=bool(NEG.search(nearby))
        f[5]=max(f[5],end/max(len(text),1))
    for match in TOKEN.finditer(text):
        mark(match[0].lower(),match[0],match.start(),match.end(),0)
    for match in QUOTED.finditer(text):
        token=match[1] or match[2]
        mark(norm(token),token,match.start(),match.end(),1)
    return evidence


def case_data(row, original, lex):
    n=sum(map(int,re.findall(r'\d+',row['enumeration'])))
    tokens, front, back, indicators = lex.clue_info(row['clue'])
    finals=[explicit_answer(t,n) for t in row['traces']]
    old=[uppercase_last(t) for t in row['traces']]
    literal=[scan(t,n) for t in row['traces']]
    complete_mentions=set().union(*(surface_sets(t,n) for t in row['traces']))
    ops=lex.ordinary(tokens,n)
    literal_words=set().union(*(set(d) for d in literal),[w for w in finals+old+[original] if len(w)==n])
    names=sorted(literal_words|set(ops))
    X=[]
    for w in names:
        ev=[d.get(w,[0,0,0,0,0,0.]) for d in literal]
        f=[int(w==original),finals.count(w),old.count(w),int(w==finals[0]),int(w==old[0]),
           int(w==plurality(finals)),sum(bool(r[0]) for r in ev),sum(bool(r[1]) for r in ev),
           sum(bool(r[2]) for r in ev),sum(bool(r[3]) for r in ev),sum(bool(r[4]) for r in ev)]
        for j in range(5):
            f.append(math.log1p(sum(r[j] for r in ev)))
        f.extend([max(r[5] for r in ev),sum(r[5] for r in ev)/3,int(w in tokens),
                  int(w in ''.join(tokens)),int(w in lex.vocab), math.log1p(lex.freq.get(w,0))])
        senses=lex.senses.get(w,set())
        for direct,near in [front,back]:
            f.extend([int(bool(senses & direct)), int(bool(senses & near))])
        for j in range(len(OPS)):
            f.extend([int(j in ops.get(w,())), int(j in ops.get(w,()) and indicators[j])])
        X.append(f)
    return {'id':row['id'],'split':row['split'],'n':n,'names':names,
            'X':np.array(X,dtype=float),'literal_mask':np.array([w in literal_words for w in names],bool),
            'finals':finals,'author_finals':old,'archive':original,'mentions':complete_mentions,
            'standard':set(ops)}


BASE_FEATURES = 26


def train(dev,labels,structural):
    pairs=[]; weights=[]
    for case in dev:
        target=labels[case['id']]
        mask=np.ones(len(case['names']),bool) if structural else case['literal_mask']
        selected=np.flatnonzero(mask)
        index={case['names'][i]:i for i in selected}
        if target not in index or len(selected)<2: continue
        others=selected[selected!=index[target]]
        matrix=case['X'][index[target]]-case['X'][others]
        if not structural: matrix=matrix[:,:BASE_FEATURES]
        pairs.append(matrix); weights.extend([1/len(others)]*len(others))
    X=np.vstack(pairs)
    weights=np.array(weights,dtype=float)
    fit=LogisticRegression(C=1.0,fit_intercept=False,max_iter=400,tol=1e-8)
    fit.fit(np.vstack([X,-X]),np.r_[np.ones(len(X)),np.zeros(len(X))],
            sample_weight=np.r_[weights,weights]*0.5)
    return fit.coef_[0]


def rank(case,coefficients,structural):
    mask=np.ones(len(case['names']),bool) if structural else case['literal_mask']
    index=np.flatnonzero(mask)
    if not len(index): return ''
    scores=case['X'][index,:len(coefficients)] @ coefficients
    return case['names'][index[int(np.argmax(scores))]]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cache',type=Path,required=True)
    ap.add_argument('--out',type=Path,default=ROOT/'outputs')
    args=ap.parse_args()
    start=time.perf_counter()
    cache=args.cache
    args.out.mkdir(exist_ok=True,parents=True)
    rows=[json.loads(l) for l in (cache/'guardian_blind.jsonl').read_text().splitlines()]
    original=json.loads((cache/'init_processed.json').read_text())
    order=sorted(original,key=lambda k:(hashlib.sha256((SEED+k).encode()).hexdigest(),k))
    assert [r['id'] for r in rows]==order and len(order)==2000
    assert [r['split'] for r in rows]==['dev']*1000+['holdout']*1000
    # This projection makes only the development labels available to training and selection.
    gold = {k:norm(v['answer']) for k,v in json.loads((cache/'init_query.json').read_text()).items()
            if k in set(order[:1000])}
    assert len(gold)==1000 and not (set(gold)&set(order[1000:]))
    lex=Lexicon(cache)
    prep=time.perf_counter()-start
    data=[]
    for r in rows:
        t=time.perf_counter()
        case=case_data(r,norm(original[r['id']]),lex)
        case['features_wall_seconds']=time.perf_counter()-t
        data.append(case)
    fit_start=time.perf_counter()
    coef_literal=train(data[:1000],gold,False)
    coef_ops=train(data[:1000],gold,True)
    fit_sec=time.perf_counter()-fit_start
    pred=[]; diag=[]
    for c in data:
        t=time.perf_counter()
        answer=plurality(c['finals'])
        protect=bool(answer and c['finals'].count(answer)>=2)
        lit=rank(c,coef_literal,False); ops=rank(c,coef_ops,True)
        answers=dict(zip(CONTROLS,[c['archive'],answer,lit,answer if protect else lit,
                                  ops,answer if protect else ops]))
        pred.append({'id':c['id'],'split':c['split'],'answers':answers,'finals':c['finals'],
                     'author_finals':c['author_finals'],'enumerated_length':c['n'],
                     'feature_wall_seconds':c['features_wall_seconds'],
                     'prediction_wall_seconds':time.perf_counter()-t})
        diag.append({'id':c['id'],'mentions':sorted(c['mentions']),'clue_only':sorted(c['standard']),
                     'reread_candidates':int(c['literal_mask'].sum())})
    acc={m:sum(r['answers'][m]==gold[r['id']] for r in pred[:1000]) for m in CONTROLS}
    selected=max(CONTROLS,key=acc.get)
    def save(name,body):
        (args.out/name).write_text(body)
    save('readouts.jsonl',''.join(json.dumps(v)+'\n' for v in pred))
    save('coverage.jsonl',''.join(json.dumps(v)+'\n' for v in diag))
    receipt={'source_revision':'b46914556a6aae859752b2c66818e131dd4956f0','protocol':DIGEST(ROOT/'PROTOCOL.md'),
             'source_sha256':{name:DIGEST(cache/name) for name in ['guardian_blind.jsonl','init_processed.json',
             'cmudict.dict','wordnet.zip']},'ranker_sha256':DIGEST(Path(__file__)),
             'indicators_sha256':DIGEST(ROOT/'indicators.json'),'readouts_sha256':DIGEST(args.out/'readouts.jsonl'),
             'coverage_sha256':DIGEST(args.out/'coverage.jsonl'),'dev_exact':acc,'selected':selected,
             'coefficients_literal':coef_literal.tolist(),'coefficients_ordinary':coef_ops.tolist(),
             'shared_offline_preparation_wall_seconds':prep,'dev_fit_wall_seconds':fit_sec,
             'offline_total_wall_seconds':time.perf_counter()-start,'incremental_model_calls':0}
    save('readout_freeze.json',json.dumps(receipt,indent=2)+'\n')
    print('Development only',acc,selected,'blind predictions',receipt['readouts_sha256'])


if __name__=='__main__':
    main()
