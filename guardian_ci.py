"""Combine reviewed-contract regression and execution evidence for local CI gates."""
import argparse
import json
from pathlib import Path
import sys
import guardian_check as single
import guardian_matrix as matrix
import guardian_regression as regression


def guarded(fn):
    try:return fn()
    except single.EvidenceError as exc:return matrix.error_result(exc)
    except OSError:return matrix.error_result(single.EvidenceError('INVALID','input_io','could not read CI input'))


def run(baseline,candidate,evidence,as_of,mode='single',approvals=None):
    def read_approvals():
        if approvals is None:return None
        value=regression.load(approvals)
        if value is None:single.reject('invalid_approvals','approval file must contain an object')
        return value
    # Load candidate exactly once. Both checks must share the same contract snapshot.
    try:current=regression.load(candidate)
    except (single.EvidenceError,OSError) as exc:
        err=guarded(lambda: (_ for _ in ()).throw(exc))
        return {'result':err['result'],'checks':{'regression':err,'execution':err}}
    def check_regression():return regression.compare(regression.load(baseline),current,read_approvals(),as_of,mode)
    def check_execution():
        if mode=='single':return single.verify(single.read_utf8(evidence),current)
        if mode=='matrix':return matrix.evaluate(current,regression.load(evidence),'file',matrix.file_reader(Path(evidence).parent))
        single.reject('invalid_mode','expected single or matrix mode')
    reg=guarded(check_regression);exe=guarded(check_execution)
    return {'result':max((reg['result'],exe['result']),key=matrix.RANK.get),'checks':{'regression':reg,'execution':exe}}


def markdown(out):
    # Only fixed labels, known verdict enums and integer counts; never report identities or raw messages.
    lines=['# Guardian Check CI','',f"**Overall: {out['result']}**",'', '| Check | Verdict | Findings |','| --- | --- | ---: |']
    for name in ('regression','execution'):
        result=out['checks'][name];count=result.get('finding_count',len(result.get('problems',[])))
        lines.append(f"| {name} | {result['result']} | {count} |")
    lines+=['','PASS means supplied evidence conforms; it does not establish provenance or test quality.']
    return '\n'.join(lines)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline');p.add_argument('candidate');p.add_argument('evidence');p.add_argument('--mode',choices=['single','matrix'],default='single');p.add_argument('--as-of',required=True);p.add_argument('--approvals');p.add_argument('--format',choices=['json','markdown'],default='json');a=p.parse_args(argv)
    result=run(a.baseline,a.candidate,a.evidence,a.as_of,a.mode,a.approvals)
    print(markdown(result) if a.format=='markdown' else json.dumps(result,indent=2,ensure_ascii=True));return single.EXIT_CODES[result['result']]

if __name__=='__main__':sys.exit(main())
