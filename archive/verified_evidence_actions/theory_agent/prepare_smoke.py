"""Prepare the public, answer-blind Cryptonite validation interface smoke panel."""
import hashlib
import json
import pathlib
import re
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
REV = '5b1fa5ef584ad621aab15494842913752c7cb70e'
URL = f'https://raw.githubusercontent.com/aviaefrat/cryptonite/{REV}/data/cryptonite-official-split.zip'
SEED = 'icml2027-cryptic-interface-20261126-v1'
CUES = re.compile(r'\b(initially|initials|first letters|regularly|alternately|hidden|concealed|mixed|jumbled|rearranged|scrambled)\b', re.I)


def prepare():
    cache = ROOT / '_scratch_inputs' / 'official.zip'
    cache.parent.mkdir(exist_ok=True)
    if not cache.exists():
        cache.write_bytes(urllib.request.urlopen(URL, timeout=45).read())
    public = []
    with zipfile.ZipFile(cache) as archive, archive.open('cryptonite-val.jsonl') as source:
        for i, line in enumerate(source):
            record = json.loads(line)
            if record.get('quick'):
                continue
            clue = re.sub(r'\s*\([0-9][0-9, -]*\)\s*$', '', record['clue']).strip()
            if not re.fullmatch(r'\([3-9]\)|\(1[0-2]\)', record['enumeration']):
                continue
            case_id = f'cryptonite-val-{i}'
            priority = hashlib.sha256((SEED + case_id).encode()).hexdigest()
            public.append((priority, bool(CUES.search(clue)), {'id':case_id,'clue':clue,'enumeration':record['enumeration'],'orientation':record['orientation']}))
    public.sort()
    selected = [next_row for flag in [True,False] for next_row in [row for _,has_cue,row in public if has_cue==flag][:4]]
    selected.sort(key=lambda row: row['id'])
    target = ROOT / 'cryptonite_interface_smoke_blind.jsonl'
    target.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in selected))
    manifest = {'source':URL,'source_sha256':hashlib.sha256(cache.read_bytes()).hexdigest(),'split':'validation','sampling_seed':SEED,'sampling':'four explicit supported cue strings and four without, ranked by SHA256(seed+id); nonquick, singleword enumeration 3..12','exposes':['id','clue','enumeration','orientation'],'records':len(selected),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    (ROOT/'smoke_source_receipt.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    prepare()
