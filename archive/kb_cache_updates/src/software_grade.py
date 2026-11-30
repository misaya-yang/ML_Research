"""Grade short, typed software support responses against actual versioned executions."""
import argparse
import json
import re

from study import WS, sha


def answer_payload(record):
    raw=record.get("raw","").strip()
    for m in re.finditer(r'\{',raw):
        try:obj,_=json.JSONDecoder().raw_decode(raw[m.start():])
        except ValueError:continue
        if isinstance(obj,dict) and "answer" in obj:
            return obj["answer"]
    return record.get("answer","")


def interpret(value):
    if isinstance(value,bool):
        return ("boolean",value)
    if isinstance(value,int):
        return ("integer",value)
    if isinstance(value,dict):
        n={str(k).lower():v for k,v in value.items()}
        if "dtype" in n and "missing_scalar" in n and len(n)==2:
            value=[n["dtype"],n["missing_scalar"]]
        elif n and set(n)<={"bronze","silver"} and all(type(v) is int for v in n.values()):
            return ("counts",n)
        else:
            return None
    if isinstance(value,list):
        value=", ".join(str(x) for x in value)
    if not isinstance(value,str):
        return None
    s=value.strip().replace("`","").strip().strip('"')
    if not s:return None
    if s[0] in "[{":
        try:
            parsed=json.loads(s)
            if isinstance(parsed,(dict,list)):
                return interpret(parsed)
        except ValueError:pass
    lower=s.casefold().strip(" .!")
    binary=re.match(r"^(yes|no|true|false)\b",lower)
    if binary:
        if len(set(re.findall(r"\b(?:yes|no|true|false)\b",lower)))>1:
            return None
        return ("boolean",binary[1] in ("yes","true"))
    if re.fullmatch(r"(?:raises?\s+(?:an?\s+)?)?[A-Za-z]+Error(?:[.:].*)?",s,flags=re.I):
        exc=re.search(r"\b([a-z]+error)\b",lower)
        return ("exception",exc[1]) if exc else None
    if re.fullmatch(r"(?:the (?:first |original )?(?:value|entry) is\s+)?-?\d+\.?",lower):
        return ("integer",int(re.search(r"-?\d+",lower)[0]))
    if re.search(r"\b(?:bronze|silver)\b",lower):
        matches=re.findall(r"\b(bronze|silver)\b[\s'\x22|:=(),\-]*(\d+)\b",lower)
        mentioned=set(re.findall(r"\b(?:bronze|silver)\b",lower))
        by={}
        for k,v in matches:
            if k in by and by[k]!=int(v):return None
            by[k]=int(v)
        return ("counts",by) if mentioned and mentioned==set(by) else None
    dtypes=set(re.findall(r"\b(?:str|object|string)\b",lower))
    missing=set(re.findall(r"(?<!\w)(?:numpy\.nan|np\.nan|nan|none|pd\.na|pandas\.na|<na>)(?!\w)",lower))
    mapped={"numpy.nan":"nan","np.nan":"nan","pandas.na":"pd.na","<na>":"pd.na"}
    missing={mapped.get(k,k) for k in missing}
    if len(dtypes)==1 and len(missing)==1:
        return ("dtype_missing",(next(iter(dtypes)),next(iter(missing))))
    return None


def grade(record,target):
    prediction=answer_payload(record)
    predicted=interpret(prediction);actual=interpret(target)
    if actual is None:
        raise ValueError("Oracle returned an unhandled type")
    return dict(correct=predicted==actual,parsed=predicted is not None,predicted=predicted,actual=actual,raw_answer=prediction)


def check():
    trials=[("14",14,True),("4 or 14",14,False),("no",True,False),("false",False,True),
            ("ValueError","ValueError",True),("raises a TypeError","ValueError",False),
            ("bronze 2, silver 0",{"bronze":2},False),("bronze: 2",{"bronze":2},True),
            ("bronze: 2",{"bronze":2,"silver":0},False),("bronze: 2; silver",{"bronze":2},False),
            ("object, None",{"dtype":"object","missing_scalar":"None"},True),
            ("str, np.nan",{"dtype":"str","missing_scalar":"NaN"},True),
            ("string, pandas.NA",{"dtype":"str","missing_scalar":"NaN"},False),
            ("yes or no",True,False)]
    for p,t,expected in trials:
        if grade({"answer":p},t)["correct"]!=expected:raise AssertionError((p,t))
    if answer_payload({"raw":'{"answer":{"bronze":2},"source":"D1"}'})!={"bronze":2}:raise AssertionError("nested response")
    return len(trials)+1


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--selfcheck",action="store_true",required=True);ap.parse_args()
    print(json.dumps(dict(synthetic_checks=check(),script_sha256=sha(WS/"src/software_grade.py"))))
