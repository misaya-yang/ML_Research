"""Pin the publisher's archives and inventory metadata without decoding scores."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import time
import unicodedata

import pyarrow.parquet as pq
import requests

from study import DESIGN, INPUT, OLD, WS, read, relative, sha, stage, write


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def get(url):
    error=None
    for wait in (0,1,3):
        if wait: time.sleep(wait)
        try:
            r=requests.get(url,timeout=(12,75))
            r.raise_for_status()
            return r
        except requests.RequestException as exc: error=exc
    raise error


def acquire(spec):
    name,rev=spec
    folder=INPUT/name
    folder.mkdir(exist_ok=True)
    host="https://huggingface.co"
    meta=get(f"{host}/api/datasets/livebench/{name}/tree/{rev}/data").json()
    files={}
    for f in meta:
        if f["type"]!="file" or not f["path"].endswith(".parquet"):continue
        lfs=f["lfs"]["oid"]
        path=folder/f["path"].split("/")[-1]
        if not path.exists():
            data=get(f"{host}/datasets/livebench/{name}/resolve/{rev}/{f['path']}").content
            if hashlib.sha256(data).hexdigest()!=lfs or len(data)!=f["size"]:
                raise ValueError("Publisher digest differs: "+name)
            with path.open("xb") as out:out.write(data)
        if sha(path)!=lfs:raise ValueError("Changed local source")
        files[path.name]={"file":relative(path),"sha256":lfs,"bytes":f["size"],"member":f["path"]}
    if not files:raise ValueError("No publisher data files: "+name)
    return name,dict(repo="livebench/"+name,revision=rev,files=files)


def catalog_path(release):
    files=release["model_judgment"]["files"]
    if len(files)!=1:raise ValueError("Unexpected judgement part count")
    return INPUT/"model_judgment"/next(iter(files))


def axes(frame):
    names=frame.schema_arrow.names
    cols=["question_id","task","category","model","turn","tstamp"]
    if not set(cols+["score"])<=set(names):raise ValueError("Score archive schema")
    return frame.read(columns=cols).to_pylist()


def question_index(release):
    questions=defaultdict(list)
    for cat,info in release.items():
        if cat=="model_judgment":continue
        for name in sorted(info["files"]):
            file=pq.ParquetFile(INPUT/cat/name)
            cols=[n for n in ("question_id","task","category","turns","livebench_release","livebench_removal_date") if n in file.schema_arrow.names]
            for row in file.read(columns=cols).to_pylist():
                turns=row.get("turns")
                if not isinstance(turns,list) or not all(isinstance(s,str) for s in turns) or not turns:continue
                qid=str(row["question_id"])
                questions[qid].append(dict(qid=qid,task=str(row["task"]),category=cat,turns=turns,
                   release=str(row.get("livebench_release","")),part=name))
    return questions


def main():
    stage("metadata")
    scope=read(WS/"SCOPE.json")
    revs=scope["repo_revisions"]
    # Fetch the score file as opaque bytes. Read only identifier/time columns here.
    name,info=acquire(("model_judgment",revs["model_judgment"]))
    src={name:info}
    archive=pq.ParquetFile(catalog_path(src))
    rows=axes(archive)
    categories=sorted({r["category"] for r in rows})
    tasks=defaultdict(set);models=defaultdict(set)
    for r in rows:
        tasks[(r["category"],r["task"])].add(str(r["question_id"]))
        models[(r["category"],r["task"])].add(str(r["model"]))
    with ThreadPoolExecutor(max_workers=4) as threads:
        src.update(threads.map(acquire,[(c,revs[c]) for c in categories if c in revs]))
    questions=question_index(src)
    info=[]
    for (cat,t),ids in sorted(tasks.items()):
        dates=Counter()
        for i in ids:
            hits=[q for q in questions[i] if q["task"]==t and q["category"]==cat]
            for date in {q['release'] for q in hits}:dates[date]+=1
        info.append(dict(category=cat,task=t,score_ids=len(ids),with_question=sum(any(q["task"]==t and q["category"]==cat for q in questions[i]) for i in ids),models=len(models[cat,t]),release_counts=dict(dates)))
    descriptions=dict(physical_rows=archive.metadata.num_rows,score_column_was_read=False,
            source_model_count=len({r["model"] for r in rows}),n_questions=len({str(r["question_id"]) for r in rows}),
            tasks=info,turn_counts=dict(Counter(map(str,[r["turn"] for r in rows]))))
    write(DESIGN/"sources.json",src,immutable=True);write(DESIGN/"metadata.json",descriptions,immutable=True)
    print([(r["category"],r["task"],r["score_ids"],r["with_question"]) for r in info],flush=True)


if __name__=="__main__":main()
