"""Snapshot BM25 with a latest-visible-version filter and a separately ranked insertion stream."""
from collections import defaultdict
import hashlib
import re
import time
import unicodedata

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

TOKEN=re.compile(r"[^\W_]+(?:'[^\W_]+)?",re.UNICODE)


def terms(s):
    return TOKEN.findall(unicodedata.normalize("NFKC",s).casefold())


def chunks(text,width=88,overlap=18):
    ps=[s.strip() for s in text.splitlines() if s.strip()]
    if not ps:return []
    title=ps[0][:220]
    body=" ".join(ps[1:]).split() if len(ps)>1 else ps[0].split()
    if not body:return [title]
    return [(title+"\n"+" ".join(body[start:start+width])).strip() for start in range(0,len(body),width-overlap)]


class SnapshotIndex:
    def __init__(self,documents):
        self.documents={d["event_id"]:d for d in documents}
        self.items=[];self.by_event=defaultdict(list);self.snapshots={}
        for d in sorted(documents,key=lambda x:(x["observed_at"],x["event_id"])):
            for i,txt in enumerate(chunks(d["text"])):
                pid=d["event_id"]+"."+str(i)
                self.by_event[d["event_id"]].append(len(self.items))
                self.items.append(dict(id=pid,event=d["event_id"],url=d["canonical_url"],date=d["observed_at"],text=txt))
        # Vocabulary indices only. IDF, size, length normalization and eligibility are
        # computed within each visible snapshot. Unseen terms have no matching postings.
        vect=CountVectorizer(tokenizer=terms,token_pattern=None,lowercase=False,dtype=np.float64)
        self.counts=vect.fit_transform(x["text"] for x in self.items).tocsr()
        self.vocab=vect.vocabulary_
        self.lengths=np.asarray(self.counts.sum(1)).ravel()
        self.all_dates=np.array([x["date"] for x in self.items])

    def view(self,date):
        if date in self.snapshots:return self.snapshots[date]
        latest={}
        for d in self.documents.values():
            if d["observed_at"]<=date:
                key=(d["observed_at"],d["event_id"])
                if key>latest.get(d["canonical_url"],("","")):latest[d["canonical_url"]]=key
        ix=np.array(sorted(i for _,ev in latest.values() for i in self.by_event[ev]),dtype=int)
        if not len(ix):
            result=(ix,None,None,latest)
        else:
            mat=self.counts[ix,:].tocsc()
            df=np.diff(mat.indptr);idf=np.log1p((len(ix)-df+.5)/(df+.5))
            norm=1.2*(.25+.75*self.lengths[ix]/self.lengths[ix].mean())
            result=(ix,(mat,idf),norm,latest)
        self.snapshots[date]=result
        return result

    def rank(self,q,date,*,after=None,k=4):
        ix,doc,norm,_=self.view(date)
        if doc is None:return []
        mat,idf=doc;score=np.zeros(len(ix),dtype=float)
        for term in set(terms(q)):
            j=self.vocab.get(term)
            if j is None:continue
            start,end=mat.indptr[j:j+2];at=mat.indices[start:end];tf=mat.data[start:end]
            score[at]+=idf[j]*tf*2.2/(tf+norm[at])
        if after is not None:score[self.all_dates[ix]<=after]=-1
        # Different sources can repeat the same boilerplate. Avoid letting a long
        # article take every slot, but allow a second chunk when sources are sparse.
        ordered=np.argsort(-score,kind="stable")
        picked=[];numbers=defaultdict(int)
        for j in ordered:
            if score[j]<=0:break
            i=int(ix[j]);item=self.items[i]
            if numbers[item["event"]]>=2:continue
            picked.append((i,float(score[j])));numbers[item["event"]]+=1
            if len(picked)==k:break
        return picked

    def passages(self,hits):
        return [dict(id="D"+str(i),date=self.items[i]["date"][:10],text=self.items[i]["text"]) for i,_ in hits]

    def ids(self,hits):
        return [self.items[i]["id"] for i,_ in hits]


def add_first(new,top,k=4):
    checked=set();out=[]
    for i,s in [*new[:2],*top]:
        if i in checked:continue
        checked.add(i);out.append((i,s))
        if len(out)==k:break
    return out
