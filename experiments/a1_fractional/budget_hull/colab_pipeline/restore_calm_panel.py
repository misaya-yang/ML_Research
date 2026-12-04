#!/usr/bin/env python3
"""Reconstruct the same public CALM panel from a verified LAMBADA source."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'Claude_worksapce/A_STAR_Long/calm_quality'))
from dataset import GOLD,URL
def digest(raw):return sha256(raw).hexdigest()
def canonical(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
def load_panel(raw,index):
    if digest(raw)!=index['dataset_sha256']:raise ValueError('not the pinned LAMBADA file')
    rows=[json.loads(x)['text'].rstrip() for x in raw.splitlines()]
    out={}
    for name,items in index['panels'].items():
        out[name]=[]
        for x in items:
            if not x['id'].startswith('lambada-'):raise ValueError('unexpected dataset id')
            m=GOLD.fullmatch(rows[int(x['id'].split('-')[-1])])
            if m is None or digest(m['context'].encode())!=x['prompt_sha256']:
                raise ValueError(f"prompt hash mismatch: {x['id']}")
            out[name].append(dict(x,prompt=m['context']))
    result=canonical(out)
    if digest(result)!=index['panel_sha256']:raise ValueError('rebuilt panel hash mismatch')
    return result
def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--download-if-missing',action='store_true')
    a=ap.parse_args()
    idx=json.loads((HERE/'inputs/calm_panel_indices.json').read_text())
    hist=(HERE/'inputs/calm_history.json').read_bytes()
    if digest(hist)!=idx['history_sha256']:raise ValueError('history hash mismatch')
    if not a.cache.is_file():
        if not a.download_if_missing:raise FileNotFoundError(a.cache)
        with urlopen(URL,timeout=30) as f: raw=f.read(3_000_001)
        if digest(raw)!=idx['dataset_sha256']:raise ValueError('download source mismatched pinned hash')
        a.cache.parent.mkdir(parents=True,exist_ok=True);a.cache.write_bytes(raw)
    result=load_panel(a.cache.read_bytes(),idx)
    a.out.mkdir(parents=True,exist_ok=True)
    for name,v in [('fresh_panel.json',result),('history.json',hist)]:
        f=a.out/name
        if f.exists() and f.read_bytes()!=v:raise ValueError('existing output differs: '+name)
        if not f.exists():f.write_bytes(v)
    print('CALM frozen panel verified:',digest(result))
if __name__=='__main__':main()
