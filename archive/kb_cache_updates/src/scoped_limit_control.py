"""An ordinary rule-based baseline for an explicitly documented change of a limit.

It requires a unique old table row and a new notice that names both bounds.
It cannot resolve general semantic changes. Its role is to test whether an
apparently difficult public correction actually needs a learned method.
"""
import json
import os
import re
from ordinary_edit import spans
from study import DEV,WS,finished,protocol,read,sha,write


QTY=r'(\d[\d,]*(?:\.\d+)?)\s*(KB|MB|GB|TB)'
RESTRICT=re.compile(r"\b(only|limited?|restricted|at most|maximum|ceiling|fixed)\b",re.I)
PERSISTENT=re.compile(r"\b(default|included|free|minimum|charged|price)\b",re.I)


def quantities(s):
    return {(n.replace(',',''),u.upper()) for n,u in re.findall(QTY,s,re.I)}


def binding(old_table,release):
    rows=[]
    for line in old_table.splitlines():
        parts=line.strip().strip('|').split('|')
        if len(parts)<2:continue
        label=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',parts[0]).strip().replace('\\','').replace('`','')
        rows.append((label,quantities(parts[1])))
    proposed=[]
    for sentence in [s['text'] for s in spans(release)]:
        if not re.search(r'\bconfigur\w*\b',sentence,re.I):continue
        before=re.search(r'\bprevious(?:ly)?(?:\s+(?:limit|maximum|of|was|at|set|fixed)){0,5}\s+'+QTY,sentence,re.I)
        after=re.search(r'\bup to\s+'+QTY,sentence,re.I)
        if not before or not after:continue
        old=(before[1].replace(',',''),before[2].upper());new=(after[1].replace(',',''),after[2].upper())
        if new==old or new[1]!=old[1]:continue
        candidates=[label for label,values in rows if old in values]
        # If distinct fields shared the old value, an unqualified match is unsafe.
        if len(candidates)!=1:continue
        label=candidates[0]
        terms={t.casefold() for t in re.findall(r'/?[A-Za-z][\w/-]+',label)
               if t.casefold() not in ('size','limit','maximum','quota','directory','function','storage','resource')}
        if not terms or not any(t in release.casefold() for t in terms):continue
        proposed.append((label,old,new,sorted(terms),sentence))
    unique={(x[0],x[1],x[2]) for x in proposed}
    return proposed[0] if len(unique)==1 else None


def apply_control(answer,table,notice):
    event=binding(table,notice)
    if event is None:return dict(status='fallback',answer=answer,reason='No unique extractable old/new resource bound')
    label,old,new,terms,quote=event;rows=spans(answer);selected={}
    for j,s in enumerate(rows):
        text=s['text'];lower=text.casefold()
        if old in quantities(text) and any(t in lower for t in terms) and RESTRICT.search(text) and not PERSISTENT.search(text):
            selected[j]='old limit in the matching resource scope'
            if j+1<len(rows):
                follow=rows[j+1]['text']
                if (not quantities(follow) and re.search(r'\b(?:beyond|above|over|exceeds?|larger than)\s+(?:this|that)(?:\s+limit)?\b',follow,re.I)
                    and re.search(r"won['’]t|cannot|fails?|no longer|would not",follow,re.I)):
                    selected[j+1]='consequence of immediately preceding bound'
    if not selected:return dict(status='unchanged_or_unresolved',answer=answer,reason='No safely editable stale claim')
    number=f'{int(new[0]):,}' if new[0].isdigit() else new[0]
    insertion=f"The maximum for {label} can now be configured up to {number} {new[1]}. [D2]"
    out=answer
    for i in sorted(selected,reverse=True):
        a=rows[i]
        replacement=insertion if i==min(selected) else ''
        out=out[:a['start']]+replacement+out[a['end']:]
    return dict(status='edited',answer=out,field=label,old_bound=old,new_bound=new,evidence=quote,
                edits=[dict(id=rows[i]['id'],before=rows[i]['text'],why=why) for i,why in sorted(selected.items())])


def main():
    if os.environ.get('WITNESS_STAGE')!='real_revision_scoped_control':raise PermissionError('Supervised ordinary control')
    protocol();finished('real_revision_sources')
    root=DEV/'real_answer_revision';x=read(root/'inputs.json')
    out=apply_control(x['old_public_answer'],x['documentation_before'],x['new_announcement'])
    write(root/'simple_structured_control.json',dict(**out,input_sha256=sha(root/'inputs.json'),recipe_sha256=sha(WS/'src/scoped_limit_control.py'),
          qualification="A hand-designed positive control after inspecting one development failure. It assumes uniquely linkable numeric constraints. One repaired case provides no evidence of method novelty or out-of-scope coverage."),
          immutable=True)
    print(out['status'],len(out.get('edits',[])))


if __name__=='__main__':main()
