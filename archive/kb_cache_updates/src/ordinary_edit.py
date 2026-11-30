"""Strong low-complexity baseline: patch affected sentences and preserve the rest."""
import json
import os
import re
import time
from reader import model_dir
from study import DESIGN,DEV,WS,finished,protocol,read,sha,write


def spans(answer):
    marks=[0]
    for m in re.finditer(r'(?<=[.!?])\s+(?=[A-Z0-9])|\n+',answer):
        if m.end()<len(answer):marks.append(m.end())
    marks.append(len(answer));out=[]
    for a,b in zip(marks,marks[1:]):
        s=answer[a:b].strip()
        if s:
            start=a+answer[a:b].index(s)
            out.append(dict(id='S'+str(len(out)+1),start=start,end=start+len(s),text=s))
    return out


def apply(old,segments,model_text):
    obj=None
    for m in re.finditer(r'\{',model_text):
        try:v,_=json.JSONDecoder().raw_decode(model_text[m.start():])
        except ValueError:continue
        if isinstance(v,dict) and isinstance(v.get('edits'),list):obj=v;break
    if obj is None:return old,[],False
    table={x['id']:x for x in segments};done=set();replacements=[]
    for e in obj['edits']:
        if not isinstance(e,dict) or e.get('id') not in table or e['id'] in done or e.get('source') not in ('D1','D2'):
            return old,[],False
        if not isinstance(e.get('replacement'),str):return old,[],False
        done.add(e['id']);replacements.append((table[e['id']],e['replacement'].strip(),e['source']))
    result=old
    for row,value,_ in sorted(replacements,key=lambda t:t[0]['start'],reverse=True):
        if result[row['start']:row['end']]!=row['text']:raise ValueError('Misaligned old span')
        result=result[:row['start']]+value+result[row['end']:]
    return result,[dict(id=r['id'],old=r['text'],new=v,source=s) for r,v,s in replacements],True


def main():
    if os.environ.get('WITNESS_STAGE')!='real_revision_ordinary_edit' or os.environ.get('KB_JOB_KIND')!='gpu':raise PermissionError('Supervised research job')
    protocol();finished('real_revision_sources')
    from mlx_lm import load,generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    path=DEV/'real_answer_revision';x=read(path/'inputs.json');old=x['old_public_answer'];parts=spans(old)
    sys=("Maintain a previously published answer. New evidence may invalidate a particular statement while other recommendations remain correct. "
         "Read every numbered sentence, including repeated statements. Output only JSON of the form "
         "{\"edits\":[{\"id\":\"S1\",\"replacement\":\"A corrected complete sentence.\",\"source\":\"D2\"}]}. "
         "Edit each outdated statement and preserve all unaffected ones. You may use an empty replacement to remove an obsolete assertion. "
         "Do not change the question or claim an action that the evidence does not support.")
    prompt=(x['title']+'\n'+x['question']+'\nPublished answer, numbered by sentence:\n'+'\n'.join(f"[{s['id']}] {s['text']}" for s in parts)+
        '\n[D1] Previous official document:\n'+x['documentation_before']+'\n[D2] Newly published official document:\n'+x['new_announcement'])
    started=time.perf_counter();model,tok=load(str(model_dir('large')));load_s=time.perf_counter()-started
    ids=tok.apply_chat_template([dict(role='system',content=sys),dict(role='user',content=prompt)],tokenize=True,add_generation_prompt=True,enable_thinking=False)
    tic=time.perf_counter();txt=generate(model,tok,prompt=ids,max_tokens=360,sampler=make_sampler(temp=0.),verbose=False)
    mx.synchronize();wall=time.perf_counter()-tic;answer,edits,parsed=apply(old,parts,txt)
    dest=path/'ordinary_edit.json'
    write(dest,dict(answer=answer,edits=edits,parsed=parsed,model_output=txt,input_tokens=len(ids),output_tokens=len(tok.encode(txt,add_special_tokens=False)),
        model_s=wall,load_s=load_s,recipe_sha256=sha(WS/'src/ordinary_edit.py'),input_sha256=sha(path/'inputs.json'),prereg_sha256=sha(DESIGN/'ordinary_minimal_edit.json'),
        scope='Existing minimal-edit baseline on one retrospectively selected human-maintained answer. All unedited spans survive verbatim. No claim of a novel algorithm or deployment incidence.'),immutable=True)
    print(parsed,len(edits))


if __name__=='__main__':main()
