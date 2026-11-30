"""Retrieve versioned official documentation for the full public pandas requests."""
import importlib.util
import os
import re
import time
from collections import Counter,defaultdict
import numpy as np
from build_cases import jl
from dense_replay import encode
from retrieval import SnapshotIndex
from study import DEV,INPUT,RUN,WS,finished,protocol,read,sha,write


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    if os.environ.get('WITNESS_STAGE')!='natural_pandas_contexts':raise PermissionError('Registered CPU stage')
    protocol();finished('natural_pandas_intake');finished('pandas_docs_build')
    import torch
    from transformers import AutoModel,AutoTokenizer
    torch.set_num_threads(3)
    ds=module(RUN/'reviews/data/pandas_docs.py','natural_official_docs')
    hybrid=module(RUN/'reviews/code/hybrid_rank.py','natural_hybrid_rank')
    plan=read(ds.PLAN);pack=ds.verify_archive(plan);docs=ds.make_documents(pack)
    qdir=DEV/'natural_pandas';raw=jl(qdir/'questions.jsonl')
    enc=INPUT/'encoders/minilm';tic=time.perf_counter()
    tok=AutoTokenizer.from_pretrained(str(enc),local_files_only=True)
    model=AutoModel.from_pretrained(str(enc),local_files_only=True).eval()
    rerank=hybrid.CrossEncoder(INPUT/'encoders/rerank',3)
    load_s=time.perf_counter()-tic
    questions={x['qid']:x['question'] for x in raw}
    axes=sorted(questions)
    queries=[questions[q].split('\n',1)[0]+' '+questions[q][:1000] for q in axes]
    qvec,qcost=encode(queries,model,tok)
    input_rows={q:{} for q in axes};price={}
    for when,ver in (('old',plan['old_version']),('new',plan['current_version'])):
        edition=[d for d in docs if d['version']==ver]
        tic=time.perf_counter();idx=SnapshotIndex(edition);setup=time.perf_counter()-tic
        alphabet={d['event_id']:d for d in edition}
        passage_text=[x['text'] for x in idx.items];vec,dcost=encode(passage_text,model,tok)
        asof=pack['releases'][ver]['first_public_upload_utc']
        query_s=0.;cross_s=0.
        for qi,qid in enumerate(axes):
            tick=time.perf_counter();question=questions[qid];title=question.split('\n',1)[0]
            api_terms=re.findall(r"\b(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*|\b[A-Za-z]+_[A-Za-z_]+\b",question)
            scores=Counter()
            for search in (title, title+' '+' '.join(dict.fromkeys(api_terms)),question):
                for pos,(i,_) in enumerate(idx.rank(search,asof,k=24)):
                    scores[i]+=1./(60+pos)
            dense=vec@qvec[qi]
            for pos,i in enumerate(np.argsort(-dense,kind='stable')[:36]):
                scores[int(i)]+=1./(60+pos)
            pool=sorted(scores,key=lambda i:(-scores[i],idx.items[i]['id']))[:hybrid.DEPTH]
            query_s+=time.perf_counter()-tick;tick=time.perf_counter()
            # The official-document context is identical for the with/without
            # observation and cached/fresh comparisons.
            logits=rerank(queries[qi],[passage_text[i] for i in pool])
            if isinstance(logits,tuple):logits=logits[0]
            ranked=sorted(zip(pool,logits),key=lambda p:(-float(p[1]),idx.items[p[0]]['id']))
            cross_s+=time.perf_counter()-tick;used=set();hits=[]
            for i,score in ranked:
                item=idx.items[i];d=alphabet[item['event']]
                if item['event'] in used:continue
                used.add(item['event'])
                members=idx.by_event[item['event']];j=members.index(i)
                # Include the winning chunk with an adjacent passage from the same
                # exact section. Remove the duplicated title/overlap at the boundary.
                nxt=idx.items[members[j+1]]['text'].split('\n',1)[-1].split()[18:] if j+1<len(members) else []
                text=item['text']+(' '+' '.join(nxt) if nxt else '')
                hits.append(dict(id='D'+str(len(hits)+1),edition=ver,url=d['source_url'],source_sha256=d['source_sha256'],
                    source_chunk=item['id'],section=d['section'],text=text,reranker_score=float(score)))
                if len(hits)==4:break
            input_rows[qid][when]=dict(asof=asof,edition=ver,passages=hits)
        price[when]=dict(index_setup_s=setup,document_embedding=dcost,query_search_s=query_s,rerank_s=cross_s)
    write(qdir/'contexts.json',dict(rows=input_rows,source_docs_receipt=sha(INPUT/'pandas_docs/receipt.json'),
        public_questions_sha256=sha(qdir/'questions.jsonl'),rules_sha256=sha(WS/'src/natural_contexts.py'),load_s=load_s,
        query_embeddings=qcost,edition_costs=price,no_ground_truth_or_editorial_mapping=True),immutable=True)
    print(len(axes),{k:round(v['query_search_s']+v['rerank_s'],3) for k,v in price.items()})


if __name__=='__main__':main()
