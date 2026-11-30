"""Fetch the published wordplay resources used by the frozen Guardian replay."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from urllib.request import urlopen

from guardian_panel import CACHE, ROOT

NLP = 'https://raw.githubusercontent.com/nltk/nltk_data/550b6625bcef1f2abff2ff770a5a0d272c9c6b2a/packages/corpora/wordnet.zip'
CMU = 'https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict'
CRYPTIC = 'https://raw.githubusercontent.com/rdeits/CrypticCrosswords.jl/28c640ff2e4805851242ad1f00fbfd831051c711/corpora/'
PATHS = ['abbreviations.json','indicators/Anagram','indicators/Initials','indicators/Reversal','indicators/InsertAB','indicators/InsertBA','indicators/InitialSubstring','indicators/FinalSubstring']
URLS = {'wordnet.zip':NLP,'cmudict.dict':CMU,**{p.replace('/','_'):CRYPTIC+p for p in PATHS}}


def prepare(item):
    name,url=item
    target=CACHE/name
    if not target.exists():
        with urlopen(url,timeout=50) as stream:
            candidate=stream.read()
        partial=target.with_suffix(target.suffix+'.tmp')
        partial.write_bytes(candidate)
        partial.replace(target)
    content=target.read_bytes()
    return name,{'url':url,'nbytes':len(content),'sha256':hashlib.sha256(content).hexdigest()}


if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        receipt=dict(pool.map(prepare,URLS.items()))
    (ROOT/'guardian_resource_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
