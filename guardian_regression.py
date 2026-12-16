"""Compare reviewed contracts; never generate approvals or execute tests."""
import argparse
from datetime import date
import json
import re
import sys
import guardian_check as single
import guardian_matrix as matrix

MAX_APPROVALS=1000

def day(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',value):
        single.reject('invalid_date','expected YYYY-MM-DD date')
    try:return date.fromisoformat(value)
    except ValueError:single.reject('invalid_date','invalid calendar date')


def flatten(value,mode):
    if mode=='single':return single.contract(value)
    if mode!='matrix':single.reject('invalid_mode','expected single or matrix mode')
    return {lane+(attempt,)+tuple(test) for (lane,attempt),tests in matrix.expected_slots(value).items() for test in tests}


def key(value,mode):
    if not isinstance(value,list):single.reject('invalid_approval_key','expected exact identity array')
    if mode=='single':return single.identity(value)
    if len(value)!=6:single.reject('invalid_approval_key','expected lane, attempt and test identity')
    return matrix.lane_key(value[:3])+(matrix.attempt_number(value[3]),)+single.identity(value[4:])


def approved_entries(obj,mode):
    if obj is None:return {}
    if (not isinstance(obj,dict) or set(obj)!={'schema_version','approvals'} or type(obj['schema_version']) is not int or obj['schema_version']!=1 or not isinstance(obj['approvals'],list)):
        single.reject('invalid_approvals','expected schema_version 1 and approvals array')
    if len(obj['approvals'])>MAX_APPROVALS:single.reject('approval_limit','too many approvals','LIMIT')
    found={};targets=set()
    for entry in obj['approvals']:
        if not isinstance(entry,dict) or set(entry)!={'old','new','expires','reason'}:single.reject('invalid_approval','expected old, new, expires and reason')
        old=key(entry['old'],mode);new=None if entry['new'] is None else key(entry['new'],mode)
        reason=entry['reason']
        if not isinstance(reason,str) or not reason.strip() or len(reason)>512 or '\x00' in reason:single.reject('invalid_approval','reason must be nonblank, at most 512 characters, without NUL')
        single.bounded_text(reason)
        if old in found or (new is not None and (new in targets or new==old)):single.reject('duplicate_approval','duplicate source or target, or self rename')
        found[old]=(new,day(entry['expires']))
        if new is not None:targets.add(new)
    return found


def compare(baseline,candidate,approvals,as_of,mode='single'):
    try:
        now=day(as_of);before=flatten(baseline,mode);after=flatten(candidate,mode);exceptions=approved_entries(approvals,mode)
        removed=before-after;added=after-before;problems=[];total=0;approved=0
        def finding(kind,identity):
            nonlocal total
            total+=1
            if len(problems)<single.MAX_FINDINGS:problems.append({'kind':kind,'identity':list(identity)})
        for old in sorted(removed | exceptions.keys()):
            if old not in removed:finding('unused_approval',old);continue
            if old not in exceptions:finding('unapproved_removal',old);continue
            new,expires=exceptions[old]
            if expires<now:finding('expired_approval',old);continue
            if new is not None and new not in added:finding('invalid_rename_target',old);continue
            approved+=1
        return {'result':'FAIL' if total else 'PASS','baseline_count':len(before),'candidate_count':len(after),'removed':len(removed),'added':len(added),'approved':approved,'finding_count':total,'findings_truncated':total>len(problems),'problems':problems}
    except single.EvidenceError as exc:return matrix.error_result(exc)


def load(path):return single.load_inventory(single.read_utf8(path))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline');p.add_argument('candidate');p.add_argument('--mode',choices=['single','matrix'],default='single');p.add_argument('--approvals');p.add_argument('--as-of',required=True);a=p.parse_args(argv)
    try:
        approvals=load(a.approvals) if a.approvals else None
        if a.approvals and approvals is None:single.reject('invalid_approvals','approval file must contain an object')
        out=compare(load(a.baseline),load(a.candidate),approvals,a.as_of,a.mode)
    except single.EvidenceError as exc:out=matrix.error_result(exc)
    except OSError:out=matrix.error_result(single.EvidenceError('INVALID','input_io','could not read regression input'))
    print(json.dumps(out,indent=2,ensure_ascii=True));return single.EXIT_CODES[out['result']]

if __name__=='__main__':sys.exit(main())
