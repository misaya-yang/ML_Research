"""Pinned public LAMBADA/OpenAI English cloze, no dataset or model text bundled."""
import json
import re
import urllib.request
from pathlib import Path
from protocol import sha, seed, atomic_bytes, RULE, SIZES

URL="https://openaipublic.blob.core.windows.net/gpt-2/data/lambada_test.jsonl"
DATA_SHA="4aa8d02cd17c719165fc8a7887fddd641f43fcafa4b1c806ca8abc31fabdb226"
CITATION="https://aclanthology.org/P16-1144/"
WORD=r"[A-Za-z]+(?:['’\-][A-Za-z]+)*"
GOLD=re.compile(r"^(?P<context>.*?)\s+(?P<gold>"+WORD+r")$",re.DOTALL)
VISIBLE=re.compile(r"^\s*[\"'“‘]?(?P<word>"+WORD+r")")
MOCK_WORDS=['river','paper','oak','window','summer','street','lantern']

def normalize(w):
    return w.replace("’","'").casefold()

def visible_word(continuation,closed_by_eos=False):
    """First closed ASCII lexical word; leading whitespace/open quote only.

    A trailing patch fragment, apostrophe, hyphen, non-ASCII letter, wrapping
    byte error, or a word glued to a digit/underscore is NOT a complete word.
    Multiple variant 4-token suffixes collapse to the same user-visible action.
    """
    m=VISIBLE.match(continuation)
    if not m:return None
    pos=m.end('word')
    if pos==len(continuation):
        if not closed_by_eos:return None
    else:
        c=continuation[pos]
        if c.isalnum() or c in "_-\u0301\ufffd":return None
        if c in "'’" and (pos+1<len(continuation) and not continuation[pos+1].isspace()
                          and continuation[pos+1] not in '.?!,;:\")]}'):
            return None
    return normalize(m['word'])

def load_public(cache):
    p=Path(cache)
    if not p.exists():
        with urllib.request.urlopen(URL,timeout=45) as f:
            raw=f.read(3_000_000)
        if sha(raw)!=DATA_SHA:raise RuntimeError("LAMBADA download digest mismatch")
        atomic_bytes(p,raw)
    raw=p.read_bytes()
    if sha(raw)!=DATA_SHA:raise RuntimeError("LAMBADA cache digest mismatch")
    records=[json.loads(line) for line in raw.splitlines()]
    if len(records)!=5153:raise RuntimeError("unexpected number of OpenAI LAMBADA records")
    groups={}; unique=set()
    for i,record in enumerate(records):
        text=record['text'].rstrip()
        m=GOLD.fullmatch(text)
        if not m:continue
        ctx=m['context'];w=normalize(m['gold'])
        # Exact prefix dedup, not just row dedup. Any duplicate cannot leak.
        if ctx in unique:continue
        unique.add(ctx)
        copy=w in {normalize(y) for y in re.findall(WORD,ctx)}
        identity=sha(ctx.encode())
        groups[identity]=dict(id='lambada-%05d'%i,prompt=ctx,gold=w,
                       copy=copy,digest=sha(text.encode()),source_index=i)
    ordered=sorted(groups.values(),key=lambda x:seed(RULE,'dataset-shuffle',x['digest']))
    ans={};start=0
    for name,n in SIZES.items():
        ans[name]=ordered[start:start+n];start+=n
        if len(ans[name])!=n:raise RuntimeError("incomplete language split")
    return ans

def mock_public():
    ans={};i=0
    for name,n in {'canary':2,'dev':4,'holdout':8}.items():
        ans[name]=[]
        for _ in range(n):
            w=i%5
            ans[name].append(dict(id=f'mock-{i:03d}',prompt=f'mock scenario {w+1}',
                    gold=MOCK_WORDS[w],copy=bool(i%2),digest=sha(str(i).encode()),source_index=i))
            i+=1
    return ans
