"""Project the NAACL 2025 archived prompts and frozen GPT-4 completions to a label-blind panel."""
import hashlib
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '_scratch_inputs'
REVISION = 'b46914556a6aae859752b2c66818e131dd4956f0'
FILES = {
    'init_cot.json': 'Data/Raw Outputs/Section 5.1/gpt_4t_(Init_CoT_1_shot_3_SC).json',
    'init_cot_prompts.json': 'Data/Prompts/Section 5.1/SOTA_CoT_1_SC_3_results_disjoint_init.json',
    'init_processed.json': 'Data/Raw Outputs/Section 5.1/gpt_4t_(Init_CoT_1_shot_3_SC)PROCESSED.json',
    'init_query.json': 'Data/Datasets/Init-Clues/init_query.json',
}
BASE = f'https://raw.githubusercontent.com/espressoVi/LMCrossword/{REVISION}/'
SPLIT = 'guardian-init-2000-20261126-v1:'


def priority(case_id):
    return hashlib.sha256((SPLIT + case_id).encode()).hexdigest(), case_id


def run():
    CACHE.mkdir(exist_ok=True)
    for short, path in FILES.items():
        target = CACHE / short
        if not target.exists():
            target.write_bytes(urllib.request.urlopen(BASE + urllib.parse.quote(path), timeout=45).read())
    prompts = json.loads((CACHE/'init_cot_prompts.json').read_bytes())
    traces = json.loads((CACHE/'init_cot.json').read_bytes())
    assert set(prompts)==set(traces) and len(prompts)==2000
    rows = []
    for i, case_id in enumerate(sorted(traces, key=priority)):
        user = prompts[case_id][-1]
        assert user['role']=='user'
        clues = re.findall(r'(?im)^Clue: (.*?)//', user['content'])
        text = clues[-1]
        number = re.search(r'\(([\d,\s-]+)\)\s*$', text)
        assert number and len(traces[case_id])==3
        assert not re.search(r'(?im)^Answer:', user['content'].rsplit('Clue: ',1)[-1])
        rows.append({'id':case_id,'split':'dev' if i<1000 else 'holdout','clue':text[:number.start()].strip(), 'enumeration':number.group(1),'traces':traces[case_id]})
    dest = CACHE/'guardian_blind.jsonl'
    dest.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows))
    receipt = {'revision':REVISION,'base_url':BASE,'source_paths':FILES,'input_sha256':{name:hashlib.sha256((CACHE/name).read_bytes()).hexdigest() for name in FILES},'questions':len(rows),'traces':sum(len(row['traces']) for row in rows),'test_family':'Guardian word-initially disjoint test subset, NAACL 2025 section 5.1','replay_split':'SHA256('+SPLIT+'+ string id), first 1000 development, second 1000 evaluation. The benchmark itself calls all rows test.','blind_sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
    (ROOT/'guardian_source_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    run()
