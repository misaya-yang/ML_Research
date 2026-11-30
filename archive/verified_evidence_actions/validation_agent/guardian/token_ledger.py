"""Count released GPT-4-Turbo prompt content and response text with the cl100k BPE."""
import argparse
import base64
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import time
import unicodedata

ROOT=Path(__file__).resolve().parent
RANK_SHA='223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7'
SEED='guardian-init-2000-20261126-v1:'


def count_encoder(characters,table):
    # Expand Unicode categories on the complete finite archive alphabet so that
    # Python re can implement the published tiktoken PCRE pattern without a wheel.
    letter=''.join(re.escape(c) for c in sorted(characters) if unicodedata.category(c)[0]=='L')
    number=''.join(re.escape(c) for c in sorted(characters) if unicodedata.category(c)[0]=='N')
    pat=re.compile(r"'(?i:[sdmt]|ll|ve|re)|[^\r\n"+letter+number+r"]?+["+letter+
                   r"]++|["+number+r"]{1,3}+| ?[^\s"+letter+number+
                   r"]++[\r\n]*+|\s++\Z|\s*[\r\n]|\s+(?!\S)|\s")
    @lru_cache(maxsize=100000)
    def encode_piece(text):
        data=text.encode('utf8')
        if data in table:
            return (table[data],)
        parts=[bytes([v]) for v in data]
        while len(parts)>1:
            pairs=[table.get(a+b,10**9) for a,b in zip(parts,parts[1:])]
            minimum=min(pairs)
            if minimum==10**9:
                break
            k=pairs.index(minimum)
            parts[k:k+2]=[parts[k]+parts[k+1]]
        return tuple(table[p] for p in parts)
    def tokens(text):
        pos=0
        output=[]
        for m in pat.finditer(text):
            assert m.start()==pos
            pos=m.end()
            output.extend(encode_piece(m[0]))
        assert pos==len(text)
        return output
    return tokens


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cache',required=True,type=Path)
    ap.add_argument('--ranks',type=Path,default=ROOT/'_cache'/'cl100k_base.tiktoken')
    ap.add_argument('--out',type=Path,default=ROOT/'outputs')
    args=ap.parse_args()
    start=time.perf_counter()
    data=args.ranks.read_bytes()
    assert hashlib.sha256(data).hexdigest()==RANK_SHA
    ranks={base64.b64decode(word):int(idx) for word,idx in (x.split() for x in data.splitlines())}
    assert len(ranks)==100256
    traces=json.loads((args.cache/'init_cot.json').read_text())
    prompts=json.loads((args.cache/'init_cot_prompts.json').read_text())
    assert set(traces)==set(prompts) and len(traces)==2000
    probes={'antidisestablishmentarianism':[519,85342,34500,479,8997,2191],
            '2 + 2 = 4':[17,489,220,17,284,220,19],
            'お誕生日おめでとう':[33334,45918,243,21990,9080,33334,62004,16556,78699]}
    chars=set(''.join(probes))
    for k,raw in traces.items():
        for s in raw: chars.update(s)
        for m in prompts[k]:
            chars.update(m['role']); chars.update(m['content'])
    enc=count_encoder(chars,ranks)
    for case, reference in probes.items():
        assert enc(case)==reference,(case,enc(case))
    order=sorted(traces,key=lambda k:(hashlib.sha256((SEED+k).encode()).hexdigest(),k))
    rows=[]
    for i,k in enumerate(order):
        msgs=prompts[k]; raw=traces[k]
        response=[len(enc(text)) for text in raw]
        contents=[len(enc(m['content'])) for m in msgs]
        roles=[len(enc(m['role'])) for m in msgs]
        rows.append({'id':k,'split':'dev' if i<1000 else 'holdout',
                     'prompt_content_tokens_once':sum(contents),'message_roles_tokens_once':sum(roles),
                     'prompt_bytes_once':sum(len(m['content'].encode()) for m in msgs),
                     'generated_text_tokens_by_trace':response,'generated_text_tokens':sum(response),
                     'generated_text_bytes_by_trace':[len(s.encode()) for s in raw],
                     'visible_input_including_roles_once':sum(contents+roles),
                     'visible_input_including_roles_three_times':3*sum(contents+roles)})
    args.out.mkdir(exist_ok=True,parents=True)
    target=args.out/'token_ledger.jsonl'
    target.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    out={'rank_sha256':RANK_SHA,'official_encoding':'cl100k_base',
         'public_code_requests':'One Chat Completions request with n samples for GPT (api_llm.py).',
         'chat_envelope_stop_retries_latencies_cache':'Unobserved by the published archive. Text-only reconstruction.',
         'test_vectors_passed':len(probes),'rows_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
         'body_regex':'Official cl100k pretokenization on all characters present in the corpus.',
         'ledger_cpu_analysis_wall_seconds':time.perf_counter()-start}
    for name,rr in [('all',rows),('holdout',rows[1000:])]:
        out[name]={field:sum(item[field] for item in rr) for field in
                   ['prompt_content_tokens_once','message_roles_tokens_once','generated_text_tokens',
                    'visible_input_including_roles_once','visible_input_including_roles_three_times']}
        sample_lengths=sorted(t for r in rr for t in r['generated_text_tokens_by_trace'])
        out[name]['completed_response_count']=len(sample_lengths)
        out[name]['response_length_min_median_max']=[sample_lengths[0],sample_lengths[len(sample_lengths)//2],sample_lengths[-1]]
    (args.out/'token_summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))


if __name__=='__main__': main()
