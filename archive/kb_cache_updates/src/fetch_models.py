"""Acquire public, revision-pinned encoder assets in verified independent ranges."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import time
import requests
from study import INPUT,protocol,relative,sha,write

SPECS={
 "minilm":("sentence-transformers/all-MiniLM-L6-v2","1110a243fdf4706b3f48f1d95db1a4f5529b4d41","53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"),
 "bge":("BAAI/bge-small-en-v1.5","5c38ec7c405ec4b44b94cc5a9bb96e735b38267a","3c9f31665447c8911517620762200d2245a2518d6e7208acc78cd9db317e21ad"),
 "rerank":("cross-encoder/ms-marco-MiniLM-L6-v2","233902d25c440f23af6f7d6e94d2946bac0bee0a","821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae")}
WANTED={"config.json","tokenizer.json","tokenizer_config.json","vocab.txt","special_tokens_map.json","sentencepiece.bpe.model","spm.model","vocab.json","merges.txt","model.safetensors"}


def get(url,headers=None,attempts=3):
    err=None
    for _ in range(attempts):
        try:
            r=requests.get(url,headers=headers,timeout=(12,60));r.raise_for_status();return r
        except requests.RequestException as ex:err=ex
    raise err


def part(url,start,end,total,partfile):
    if partfile.is_file() and partfile.stat().st_size==end-start:return
    err=None
    for _ in range(4):
        try:
            u=url+f"?download=true&block={start}-{end}&nonce={time.time_ns()}"
            r=get(u,{"Range":f"bytes={start}-{end-1}","Accept-Encoding":"identity"},1)
            if r.status_code!=206 or r.headers.get("Content-Range")!=f"bytes {start}-{end-1}/{total}" or len(r.content)!=end-start:
                raise ValueError("Wrong response length or byte interval")
            with partfile.open('xb') as f:f.write(r.content)
            return
        except (requests.RequestException,ValueError) as ex:err=ex
    raise ValueError("Could not acquire exact interval "+str((start,end))) from err


def main():
    ap=argparse.ArgumentParser();ap.add_argument("reader",choices=SPECS);a=ap.parse_args()
    if os.environ.get("KB_JOB_KIND") not in ("io","io_aux"):raise PermissionError("Use local acquisition supervisor")
    protocol();name,rev,weight=SPECS[a.reader];root=INPUT/"encoders"/a.reader;root.mkdir(parents=True,exist_ok=True)
    data=get("https://huggingface.co/api/models/"+name+"/tree/"+rev).json()
    files={}
    for item in data:
        member=item["path"]
        if member not in WANTED or item["type"]!="file":continue
        file=root/member;size=item["size"];url=f"https://huggingface.co/{name}/resolve/{rev}/{member}"
        digest=(item.get("lfs") or {}).get("oid");oid=item["oid"]
        if member=="model.safetensors" and digest!=weight:raise ValueError("Weight revision mismatch")
        if not file.exists():
            if size<4*1024**2:
                payload=get(url+"?download=true").content
                if len(payload)!=size:raise ValueError("Asset length")
                with file.open("xb") as f:f.write(payload)
            else:
                store=root/("."+member+".parts");store.mkdir(exist_ok=True)
                block=2*1024*1024;parts=[(i,min(i+block,size),store/f"{i:012d}.part") for i in range(0,size,block)]
                with ThreadPoolExecutor(4) as pool:
                    list(pool.map(lambda x:part(url,x[0],x[1],size,x[2]),parts))
                tmp=root/(member+".assembled")
                with tmp.open("wb") as out:
                    for _,__,p in parts:
                        with p.open("rb") as f:
                            while b:=f.read(1<<20):out.write(b)
                if digest and sha(tmp)!=digest:raise ValueError("Assembled model SHA differs")
                os.link(tmp,file);tmp.unlink()
        if digest:
            if sha(file)!=digest:raise ValueError("LFS digest")
        else:
            git=hashlib.sha1(b"blob "+str(size).encode()+b"\0"+file.read_bytes()).hexdigest()
            if git!=oid:raise ValueError("Git object digest")
        files[member]=dict(bytes=size,blob_oid=oid,sha256=sha(file),pinned_url=url)
    if "model.safetensors" not in files or "config.json" not in files:raise ValueError("No model/config")
    write(root/"READY.json",dict(repo=name,revision=rev,files=files),immutable=True)
    print(a.reader,files["model.safetensors"]["sha256"]);return 0


if __name__=="__main__":main()
