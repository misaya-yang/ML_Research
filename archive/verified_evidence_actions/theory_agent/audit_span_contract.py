"""Check the pre-existing resources for the single post-hoc AWOKE diagnostic."""
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from guardian_panel import CACHE, ROOT


def run():
    pairs=[('wonder','awe'),('endorsement','ok'),('come_to','awake'),('come_to','wake')]
    needles={a for a,_ in pairs}
    synonyms=defaultdict(set)
    with zipfile.ZipFile(CACHE/'wordnet.zip') as archive:
        for name in ('noun','verb','adj','adv'):
            with archive.open('wordnet/data.'+name) as source:
                for raw in source:
                    line=raw.decode('utf8')
                    if not line[0].isdigit():continue
                    fields=line.split('|',1)[0].split()
                    lemmas={fields[4+2*i].lower() for i in range(int(fields[3],16))}
                    for headword in lemmas & needles:
                        synonyms[headword].update(lemmas)
        exceptions={}
        for line in archive.read('wordnet/verb.exc').decode().splitlines():
            word,*lemmas=line.split()
            if word in {'came','awoke'}:exceptions[word]=lemmas
    abbreviations=json.loads((CACHE/'abbreviations.json').read_bytes())
    indicators=set((CACHE/'indicators_InsertAB').read_text().splitlines())|set((CACHE/'indicators_InsertBA').read_text().splitlines())
    check={
        'purpose':'post-hoc resource coverage for the one observed cross-trace support expansion; no held-out outcome re-evaluation',
        'guardian_id':'126997',
        'direct_wordnet_licensed':{a+' -> '+b: b in synonyms[a] for a,b in pairs},
        'abbreviation_licensed':{a+' -> '+b:b in abbreviations.get(a,[]) for a,b in pairs},
        'wordnet_verb_exceptions':exceptions,
        'published_about_insertion_indicator':'about' in indicators,
        'exact_letter_operation':'awe'[:2]+'ok'+'awe'[2:],
        'licensed_direct_synset_neighborhoods':{k:sorted(v) for k,v in synonyms.items()},
    }
    (ROOT/'span_contract_audit.json').write_text(json.dumps(check,indent=2)+'\n')


if __name__=='__main__':
    run()
