"""Blind recovery from archived cryptic traces. The English parse is a hypothesis.

The program checks letters, indices and dictionary relations exactly. Its scores are fitted
only on the fixed development half. No held-out answer is loaded in the prediction process.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import hashlib
import json
import pathlib
import re
import time
import zipfile

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from guardian_panel import CACHE, ROOT

WORD = re.compile(r'[A-Za-z]+')
QUOTE = re.compile(r'''(?<!\w)["'“‘]([A-Za-z][A-Za-z -]{0,42}?)["'”’](?!\w)''')
ENDPOINT = re.compile(r'(?im)^\s*(?:\*{0,2})?(?:(?:final\s+)?answer)\s*[:=\-]\s*(.+?)\s*$')
STOP = set('a an of at the to if with in for by is be or and on it as that can could should word words letter letters clue answer means synonym synonyms suggests might may this'.split())
REL = re.compile(r'(?i)\b(mean|refer|synonym|abbreviat|represent|short|indicate|stand|could be|can be|might be)')
METHODS = ('anagram','hidden','revhidden','initials','finals','alternate','join','insert')
OP_TEXT = {'anagram':r'anagram|rearrang|jumbl|scrambl','hidden':r'hidden|hidden word|contained in|buried','revhidden':r'revers|backward|backwards','initials':r'initial|first letter|starting letter','finals':r'final letter|last letter|ending letter','alternate':r'alternat|every (?:other|second)|regularly','join':r'combin|join|concaten|together|followed by|before|after|charade','insert':r'insert|including|inside|contain|enclos|surround|around'}
MODES = ('literal', 'clue_grammar', 'literal_and_clue', 'same_trace', 'pooled_parts')


def chars(s):
    return ''.join(WORD.findall(s)).lower()


def words(s):
    return [w.lower() for w in WORD.findall(s)]


def endpoint(trace):
    hits=ENDPOINT.findall(trace)
    if not hits:
        return ''
    clean=re.split(r'\s*[().,!;:\n]|\s+[-–—]\s+',hits[-1])[0]
    return chars(clean)


class Lexicon:
    def __init__(self):
        self.syn=defaultdict(set)
        self.gloss=defaultdict(set)
        self.count=Counter()
        with zipfile.ZipFile(CACHE/'wordnet.zip') as z:
            for pos in ('noun','verb','adj','adv'):
                with z.open('wordnet/data.'+pos) as source:
                    for raw in source:
                        line=raw.decode('utf8','replace')
                        if not line[0].isdigit(): continue
                        data,desc=line.split('|',1); fields=data.split(); n=int(fields[3],16)
                        lemmas={chars(re.sub(r'\([a-z]+\)$','',fields[4+i*2])) for i in range(n)}
                        vocab=set(words(desc.split(';')[0]))-STOP
                        for w in lemmas:
                            self.syn[w].update(lemmas);self.gloss[w].update(vocab)
            with z.open('wordnet/cntlist.rev') as source:
                for raw in source:
                    line=raw.decode().split()
                    if len(line)>=3:self.count[chars(line[0].split('%')[0])]+=int(line[-1])
        self.abbr={chars(k):set(map(chars,v)) for k,v in json.loads((CACHE/'abbreviations.json').read_bytes()).items()}
        self.original_words=set(self.syn)
        with (CACHE/'cmudict.dict').open() as f:
            for line in f:
                w=line.split(' ',1)[0];w=re.sub(r'\(\d+\)$','',w)
                if w.isalpha():self.original_words.add(w.lower())
        self.anagrams=defaultdict(list)
        for w in sorted(self.original_words): self.anagrams[''.join(sorted(w))].append(w)
        self.cues={op:set((CACHE/('indicators_'+fname)).read_text().lower().splitlines()) for op,fname in [('anagram','Anagram'),('initials','Initials'),('revhidden','Reversal'),('insert','InsertAB')]}
        self.cues['insert'].update((CACHE/'indicators_InsertBA').read_text().lower().splitlines())
        self.cues.update({'hidden':{'hidden','some','part','among','contained','within','hiding','buried','in','hides','found'},'finals':{'finally','finally in','last','ends','ending'},'alternate':{'regularly','oddly','evenly','alternately','alternating'},'join':{'then','after','with','and','before','on','follows','following'}})


def time_features(trace, answer, length, lex):
    tokenized=words(trace);freq=Counter(tokenized)
    rated={};phrase=set()
    for i in range(len(tokenized)):
        run=''
        for t in tokenized[i:i+7]:
            run+=t
            if len(run)>=length:
                if len(run)==length and (run in lex.original_words or t==run):
                    rated[run]=max(rated.get(run,0),(i+1)/len(tokenized))
                    if run!=t:phrase.add(run)
                break
    return {'tokens':freq,'quoted':{chars(x) for x in QUOTE.findall(trace)},'rated':rated,'phrase':phrase,'folded':trace.lower(),'answer':answer,'ops':{k for k,v in OP_TEXT.items() if re.search(v,trace,re.I)}}


def grammatical_features(row, lex):
    n=sum(map(int,re.findall(r'\d+',row['enumeration'])))
    clue=words(row['clue']);full=''.join(clue);ts=[time_features(t,endpoint(t),n,lex) for t in row['traces']]
    if not clue or not n:return {}, n
    spanned={' '.join(clue[i:i+j]) for i in range(len(clue)) for j in range(1, min(4,len(clue)-i)+1)}
    cues={op:bool(spanned & lex.cues[op]) for op in METHODS}
    candidates=defaultdict(lambda:{'surface':False,'dict':False,'lexical':False,'single':False,'cross':False,'ops':{'surface':{},'dict':{},'single':{},'cross':{}},'own':0,'unlicensed':False})
    def update(w,op,spans=(),masks=(),extra=False,scope='surface'):
        if len(w)!=n or w not in lex.original_words:return
        cand=candidates[w];cand[scope]=True
        if extra:cand['unlicensed']=True
        nonzero=[m for m in masks if m!=8]
        support=sum(op in t['ops'] for t in ts)
        cited=sum(any(s and s in t['folded'] for s in spans) for t in ts)
        vals=cand['ops'][scope].setdefault(op,[0,0,0,0,0,0])
        z=(1,int(cues[op]),support,cited,sum(m.bit_count() for m in nonzero),int(not extra))
        for i,x in enumerate(z):vals[i]=max(vals[i],x)
    for t in ts:
        for w in t['rated']:
            candidates[w]['lexical']=True
        if t['answer']:candidates[t['answer']]['lexical']=True
    edge=[]
    for j in range(1,min(4,len(clue))+1):
        edge.extend((''.join(clue[:j]),''.join(clue[-j:])))
    edge_words={k for k in edge if k not in STOP}
    defsyn={w for key in edge_words for w in lex.syn.get(key,()) if len(w)==n}
    for w in defsyn:candidates[w]['surface']=True
    start=0; boundaries=set()
    for tok in clue:
        start+=len(tok);boundaries.add(start)
    for start in range(len(full)-n+1):
        if not any(start<b<start+n for b in boundaries):continue
        piece=full[start:start+n];update(piece,'hidden',(piece,));update(piece[::-1],'revhidden',(piece,))
    for i in range(len(clue)):
        for j in range(i+1,len(clue)+1):
            tokens=clue[i:j];span=' '.join(tokens);piece=''.join(tokens)
            if len(piece)==n:
                for w in lex.anagrams.get(''.join(sorted(piece)),()):
                    if w!=piece:update(w,'anagram',(span,))
            if len(tokens)==n:
                update(''.join(x[0] for x in tokens),'initials',(span,));update(''.join(x[-1] for x in tokens),'finals',(span,))
            if 2*n-1<=len(piece)<=2*n+1:
                update(piece[::2],'alternate',(span,));update(piece[1::2],'alternate',(span,))
    # A wordplay part can be a clue token, its conventional abbreviation, or a
    # dictionary-verified synonym cited by a paid trace. An uncatalogued quoted
    # mapping requires its cue on the same line, and is separately marked conjectural.
    part_mappings=[]
    for token in clue:
        pool={}
        if 0<len(token)<n:pool[token]=(8,False)
        for w in lex.abbr.get(token,()):
            if 0<len(w)<n:pool[w]=(8,False)
        if token not in STOP:
            verified=lex.syn.get(token,set())
            for w in verified:
                if 0<len(w)<n and w not in STOP:pool.setdefault(w,(0,False))
            for j,t in enumerate(ts):
                for w in t['tokens'].keys() & verified:
                    if 0<len(w)<n and w not in STOP:
                        old=pool.get(w,(0,False));pool[w]=(8 if old[0]==8 else old[0]|(1<<j),False)
            for j,trace in enumerate(row['traces']):
                for line in trace.splitlines():
                    if not REL.search(line) or not re.search(r'(?i)\b'+re.escape(token)+r'\b',line): continue
                    for cited in QUOTE.findall(line):
                        w=chars(cited)
                        if w in STOP or not 0<len(w)<n or w not in lex.original_words:continue
                        old=pool.get(w,(0,True));pool[w]=(8 if old[0]==8 else old[0]|(1<<j),old[1] and w not in verified and w!=token)
        part_mappings.append(pool)
    for i,first in enumerate(part_mappings):
        for j in range(i+1,len(part_mappings)):
            second=part_mappings[j]
            for a,(ma,ua) in first.items():
                for b,(mb,ub) in second.items():
                    if len(a)+len(b)!=n:continue
                    scopes=[]
                    if not (ua or ub):scopes.append('dict')
                    if ma and mb:
                        scopes.append('surface' if ma==mb==8 else 'single' if ma==8 or mb==8 or ma&mb else 'cross')
                    for scope in scopes:
                        masks=() if scope=='dict' else (ma,mb)
                        update(a+b,'join',(clue[i],clue[j]),masks,ua or ub,scope)
                        update(b+a,'join',(clue[i],clue[j]),masks,ua or ub,scope)
                        for host,inner in ((a,b),(b,a)):
                            for k in range(1,len(host)):
                                update(host[:k]+inner+host[k:],'insert',(clue[i],clue[j]),masks,ua or ub,scope)
    source_tokens=set.union(*(set(t['tokens']) for t in ts))-STOP
    feats={}
    for w,c in candidates.items():
        literal=[t for t in ts if w in t['rated']]
        e=[t['answer']==w for t in ts];native=sum(e)
        # Features available to both the simple reader and the construction policy.
        prior=[int(w in lex.original_words),np.log1p(lex.count[w]),int(w in defsyn),len((set(clue)-STOP)&lex.gloss.get(w,set())),len(source_tokens&lex.gloss.get(w,set())),int(len(w)==n)]
        text=[native,int(e[0]),len(literal),sum(w in t['quoted'] for t in ts),sum(t['tokens'][w] for t in ts),max([t['rated'][w] for t in literal] or [0]),sum(w in t['phrase'] for t in ts),int(w in full)]
        geo={scope:[p for op in METHODS for p in by_op.get(op,[0]*6)] for scope,by_op in c['ops'].items()}
        conventional=c['surface'] or c['dict']
        feats[w]={'eligible':[c['lexical'],conventional,c['lexical'] or conventional,c['lexical'] or conventional or c['single'],True], 'prefix':prior,'text':text,'geom':geo,'single':c['single'],'cross':c['cross'],'unlicensed':c['unlicensed']}
    return feats,n


def candidate_features(raw,mode):
    idx=MODES.index(mode)
    if not raw['eligible'][idx]:return None
    prior=raw['prefix'].copy();text=raw['text'].copy()
    scopes=['surface','dict']+(['single'] if mode in ('same_trace','pooled_parts') else [])+(['cross'] if mode=='pooled_parts' else [])
    geom=[max(values) for values in zip(*(raw['geom'][scope] for scope in scopes))]
    if mode=='clue_grammar':
        prior[4]=0;text=[0]*len(text)
        for j in range(len(geom)):
            if j%6 not in (0,1,5):geom[j]=0
    if mode=='literal':geom=[0]*len(geom)
    if mode in ('literal','clue_grammar','literal_and_clue'):
        return prior+text+geom
    return prior+text+geom+[int(raw['single']),int(raw['cross'] and mode=='pooled_parts')]


def render(w,enumeration):
    lens=list(map(int,re.findall(r'\d+',enumeration)))
    if sum(lens)!=len(w):return w
    pos=0;chunks=[]
    for n in lens:chunks.append(w[pos:pos+n]);pos+=n
    seps=re.findall(r'\d+([^\d]+)(?=\d)',enumeration)
    return ''.join(chunk+('-' if i<len(seps) and '-' in seps[i] else ' ' if i<len(chunks)-1 else '') for i,chunk in enumerate(chunks))


def run():
    t0=time.monotonic(); rows=[json.loads(line) for line in (CACHE/'guardian_blind.jsonl').open()]
    # Only development labels are projected. Never include the label or a reference
    # solution in features, eligibility, gating, or the held-out score output.
    dev_ids={r['id'] for r in rows if r['split']=='dev'}
    gold={key:chars(value['answer']) for key,value in json.loads((CACHE/'init_query.json').read_bytes()).items() if key in dev_ids}
    assert len(gold)==1000
    lex=Lexicon();cases={};target=CACHE/'guardian_feature_cache.jsonl.gz'
    with gzip.open(target,'wt') as f:
        for row in rows:
            case,_=grammatical_features(row,lex); cases[row['id']]=case
            f.write(json.dumps([row['id'],case],separators=(',',':'))+'\n')
    preds={row['id']:{'id':row['id'],'split':row['split']} for row in rows}
    for mode in MODES:
        xx=[];yy=[];ww=[]
        for key in sorted(dev_ids):
            feats=cases[key];eligible=[(w,x) for w,raw in feats.items() if (x:=candidate_features(raw,mode)) is not None]
            if not eligible:continue
            for w,x in eligible:
                xx.append(x);yy.append(w==gold[key]);ww.append(1/len(eligible)**0.5)
        clf=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=12,learning_rate=.09,min_samples_leaf=25,l2_regularization=3,random_state=234,early_stopping=False)
        with threadpool_limits(limits=2):
            clf.fit(np.asarray(xx),np.asarray(yy),sample_weight=np.asarray(ww))
            for row in rows:
                case=cases[row['id']]; eligible=sorted((w,x) for w,raw in case.items() if (x:=candidate_features(raw,mode)) is not None)
                if not eligible:out=''
                else:
                    score=clf.predict_proba(np.asarray([x for _,x in eligible]))[:,1];out=eligible[int(np.argmax(score))][0]
                preds[row['id']][mode]=render(out,row['enumeration'])
    output=ROOT/'guardian_predictions.jsonl'
    output.write_text(''.join(json.dumps(preds[r['id']])+'\n' for r in rows))
    receipt={'rows':len(rows),'elapsed_seconds':time.monotonic()-t0,'prediction_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'inputs':{n:hashlib.sha256((CACHE/n).read_bytes()).hexdigest() for n in ['guardian_blind.jsonl','wordnet.zip','cmudict.dict','abbreviations.json']},'code_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'eligibility':MODES}
    (ROOT/'guardian_prediction_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    run()
