"""Fetch only the prelisted public, benign developer questions; no answers or user code execution."""
import hashlib
import html
import json
import os
import re
import time
from datetime import datetime,timezone
import requests
from bs4 import BeautifulSoup
from study import DEV, INPUT, RUN, protocol, read, relative, sha, write


def prose(s):
    soup=BeautifulSoup(s,'html.parser')
    for tag in soup.find_all(['script','style','img']):tag.decompose()
    for b in soup.find_all('br'):b.replace_with('\n')
    for a in soup.find_all('a'):a.replace_with(a.get_text())
    for block in soup.find_all(['p','pre','li','blockquote']):block.append('\n')
    t=html.unescape(soup.get_text()).strip()
    t=re.sub(r'(?<!\w)[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b','[contact omitted]',t)
    return re.sub(r'\n{3,}','\n\n',t)


def main():
    if os.environ.get('WITNESS_STAGE')!='natural_pandas_intake' or os.environ.get('KB_JOB_KIND') not in ('io','io_aux'):
        raise PermissionError('Use the designated public-source job')
    protocol()
    # Sampling was completed before this ingestion. No selection on our answer
    # model, the runtime outcome, or the ability to generate a good response.
    design=RUN/'reviews/theory/natural_pandas_case_rubrics.json'
    allowed={int(x['id']) for x in read(design)['cases']}
    url="https://api.stackexchange.com/2.3/questions/"+';'.join(str(i) for i in sorted(allowed))
    args={'site':'stackoverflow','filter':'withbody','pagesize':len(allowed)}
    tick=time.perf_counter()
    resp=requests.get(url,params=args,headers={'User-Agent':'LocalAcademicSupportStudy/1.0'},timeout=(12,45))
    resp.raise_for_status();data=resp.json()
    if data.get('error_id') or data.get('has_more') or {r['question_id'] for r in data['items']}!=allowed:
        raise ValueError('Expected only the prelisted question identities')
    out=[]
    for row in sorted(data['items'],key=lambda r:r['question_id']):
        i=row['question_id'];body=prose(row['body'])
        # Later edits cannot be used as an original historical question. Their
        # dates are retained, and subsequent intake will gate each actual replay.
        observed=row.get('last_edit_date',row['creation_date'])
        out.append(dict(qid=str(i),question=html.unescape(row['title'])+'\n\n'+body,
            posted_utc=datetime.fromtimestamp(row['creation_date'],timezone.utc).isoformat(),
            rendered_revision_utc=datetime.fromtimestamp(observed,timezone.utc).isoformat(),
            public_source=row['link'],content_license=row.get('content_license'),
            rendered_body_sha256=hashlib.sha256(row['body'].encode()).hexdigest()))
    folder=DEV/'natural_pandas';folder.mkdir(exist_ok=True)
    with (folder/'questions.jsonl').open('x') as f:
        for row in out:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    write(folder/'source_receipt.json',dict(endpoint=url,fields_used=['question_id','title','body','creation_date','last_edit_date','link','content_license'],
        response_bytes_sha256=hashlib.sha256(resp.content).hexdigest(),requested_ids=sorted(allowed),network_s=time.perf_counter()-tick,
        original_source_role='Public Stack Overflow questions only. No accepted answer, comments, user identity or votes were used. Local research replay of these questions; no claim of a production cache request.',
        selection_sha256=sha(design),output_sha256=sha(folder/'questions.jsonl')),immutable=True)
    print(len(out))


if __name__=='__main__':main()
