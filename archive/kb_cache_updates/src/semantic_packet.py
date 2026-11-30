"""Blindly transcribe delivered software answers before comparing with executable truth."""
import hashlib
import json
from build_cases import jl
from software_grade import answer_payload
from study import DEV, DESIGN, finished, read, sha, write, log, relative


GUIDE="""Extract the answer that the response actually asserted about the user's example, without solving the pandas question yourself.
Return one entry per opaque ID. Use integer, boolean, an exact mapping from returned group labels to numeric counts, an exception class string, or {"dtype": "...", "missing_scalar": "..."}.
For numeric answers the referenced row index is not its value. A group reported with zero rows is different from a group omitted from the result. Preserve None, NaN and pd.NA and the literal dtype. Distinguish object, str, and string. If the response explicitly distinguishes a historical example, transcribe what it ultimately states for this user.
Where equally plausible mutually inconsistent alternatives remain, or truncation omits a necessary part, use status ambiguous and null. An explicit UNKNOWN is status unknown and null. If unambiguous, use status definite and the extracted value. Do not infer any missing result from the question. Do not correct a wrong answer. No web, oracle, source passages or policy names. Add a short reason only for ambiguous entries."""


def main():
    for stage in ("pandas_reader_large","pandas_repair_answers_large","pandas_admission_answers_large"):
        finished(stage)
    base=DEV/"pandas_docs";root=DEV/"software_semantic_review";root.mkdir(exist_ok=True)
    questions={v['qid']:v['question'] for v in jl(DEV/'software_questions/requests.jsonl')}
    plans=[(base,read(base/'cases.json'),lambda c:{k:z['call'] for k,z in c['controls'].items()}),
           (base/'repair_large',read(base/'repair_large/cases.json'),lambda c:c['controls']),
           (base/'admission_large',read(base/'admission_large/cases.json'),lambda c:{k:z['call'] for k,z in c['controls'].items()})]
    bank={};receipts={}
    for folder in (base/'reader_large',base/'repair_large/answers',base/'admission_large/answers'):
        p=folder/"SEALED.json";rec=read(p);data=folder/"rows.jsonl"
        if rec['rows_sha256']!=sha(data):raise ValueError("Unsealed response bank")
        bank.update({x['id']:x for x in jl(data)});receipts[relative(p)]=sha(p)
    mapping=[];blinded={}
    for _,cases,get in plans:
        for c in cases:
            for name,call in get(c).items():
                r=bank[call];response=answer_payload(r)
                # The parser can leave an incomplete JSON object as a string; readers
                # should see exactly what was delivered, including any truncation.
                text=response if isinstance(response,str) else json.dumps(response,ensure_ascii=False,sort_keys=True)
                data=dict(question=questions[c['qid']],response=text)
                code=hashlib.sha256(("software-blind-v1|"+json.dumps(data,sort_keys=True,ensure_ascii=False)).encode()).hexdigest()[:18]
                public=dict(id=code,**data)
                if code in blinded and public!=blinded[code]:raise ValueError("ID collision")
                blinded[code]=public;mapping.append(dict(qid=c['qid'],arm=name,call=call,id=code))
    fp=root/'blinded.jsonl'
    with fp.open('x') as f:
        for k in sorted(blinded):f.write(json.dumps(blinded[k],ensure_ascii=False)+"\n")
    write(root/'mapping_scoring_only.json',mapping,immutable=True)
    write(root/'rubric.json',dict(instructions=GUIDE,rows=len(blinded),packet_sha256=sha(fp)),immutable=True)
    write(root/'receipt.json',dict(packets=len(blinded),instance_arm_pairs=len(mapping),reader_sha256=receipts,
        sha256=sha(fp),mapping_sha256=sha(root/'mapping_scoring_only.json'),rubric_sha256=sha(root/'rubric.json'),
        ground_truth_access=False,raters="separate blinded AI transcriptions; no claim of human annotation"),immutable=True)
    log('Blind typed-answer transcription materials frozen',[relative(root/'receipt.json')+' SHA-256 '+sha(root/'receipt.json'),
        'All delivered answers, including parsed results and all preexisting/repair/admission arms. Raters see only question and response.'])
    print(len(blinded),len(mapping))


if __name__=="__main__":main()
