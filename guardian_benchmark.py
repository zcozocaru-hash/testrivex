"""Transparent, original conformance corpus runner; not a performance benchmark."""
import argparse
import json
from pathlib import Path
import sys
import guardian_check as single
import guardian_matrix as matrix


def load_cases(path):
    return single.load_inventory(single.read_utf8(path))


def run(cases):
    if not isinstance(cases,list) or not 1 <= len(cases) <= 1000:
        raise ValueError('expected 1–1000 benchmark cases')
    seen=set()
    for c in cases:
        if (not isinstance(c,dict) or set(c) not in ({'id','mode','contract','evidence','expected'}, {'id','mode','contract','evidence','expected','kind'})
            or not isinstance(c['id'],str) or not c['id'] or c['id'] in seen
            or c['mode'] not in ('single','matrix') or not isinstance(c['expected'],str) or c['expected'] not in single.EXIT_CODES
            or ('kind' in c and not isinstance(c['kind'],str))):
            raise ValueError('invalid or duplicate benchmark case')
        seen.add(c['id'])
    results=[]
    for c in sorted(cases,key=lambda c:c['id']):
        try:
            result=(single.verify(c['evidence'],c['contract']) if c['mode']=='single' else matrix.verify_matrix(c['contract'],c['evidence']))
        except single.EvidenceError as exc:
            result=matrix.error_result(exc)
        kinds=sorted({p['kind'] for p in result['problems']})
        matched=result['result']==c['expected'] and ('kind' not in c or c['kind'] in kinds)
        results.append({'id':c['id'],'expected':c['expected'],'actual':result['result'],'kinds':kinds,'matched':matched})
    n=sum(x['matched'] for x in results)
    return {'total':len(results),'matched':n,'mismatches':len(results)-n,'cases':results}


def main(argv=None):
    # Source checkout and installed wheel carry the same corpus in distinct locations.
    corpus=Path(__file__).resolve().parent/'benchmark/cases.json'
    if not corpus.is_file():
        corpus=Path(__file__).resolve().parent/'_guardian_check_corpus/cases.json'
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases',nargs='?',default=str(corpus))
    args=p.parse_args(argv)
    try: result=run(load_cases(args.cases))
    except (ValueError,OSError,TypeError) as exc:
        print(json.dumps({'error':str(exc)}));return 2
    print(json.dumps(result,indent=2,ensure_ascii=True));return int(bool(result['mismatches']))

if __name__=='__main__':sys.exit(main())
