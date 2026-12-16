"""Original matrix oracle and production-boundary integration probes."""
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from xml.sax.saxutils import quoteattr

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from guardian_matrix import verify_matrix

A=['unit','linux','1']; B=['unit','windows','1']
X='<testsuite tests="1"><testcase classname="s" name="a"/></testsuite>'

def lane(key, attempts=1, tests=None):
    return {'lane':key,'attempts':attempts,'tests':[['s','a']] if tests is None else tests}
def contract(lanes): return {'schema_version':1,'lanes':lanes}
def report(key,text=X,attempt=1): return {'lane':key,'attempt':attempt,'report':text}
def manifest(reports): return {'schema_version':1,'reports':reports}
def cli(co,ev,expected, env=None):
    p=subprocess.run([sys.executable,str(ROOT/'guardian_matrix.py'),str(co),str(ev)],capture_output=True,text=True,timeout=30,env=env)
    out=json.loads(p.stdout)
    assert not p.stderr and p.returncode=={'PASS':0,'FAIL':1,'INVALID':2,'UNSUPPORTED':3,'LIMIT':4}[expected] and out['result']==expected,(p.returncode,out,p.stderr)
    return p.stdout

def run():
    d=ROOT/'examples/matrix'
    cli(d/'contract.json',d/'manifest.json','PASS'); cli(d/'contract.json',d/'missing.json','FAIL')
    print('example CLI: PASS and missing-lane FAIL',flush=True)
    rng=random.Random(3817)
    rank={'PASS':0,'FAIL':1,'UNSUPPORTED':2,'INVALID':3}
    for index in range(300):
        lanes=[]; reports=[]; expected_status=[]; missing=nonpassing=badcounter=invalid=unsupported=passed=observed=0
        for i in range(rng.randint(1,8)):
            key=['job'+str(i%2),'env'+str(i%3),str(i)]
            n=rng.randint(1,3); lanes.append(lane(key,n))
            for a in range(1,n+1):
                mode=rng.choice(['pass','pass','missing','failure','error','skipped','counter','invalid','unsupported'])
                if mode=='missing': missing+=1; expected_status.append('FAIL'); continue
                if mode=='pass': text=X; passed+=1; observed+=1; status='PASS'
                elif mode in ('failure','error','skipped'):
                    text='<testsuite><testcase classname="s" name="a"><'+mode+'/></testcase></testsuite>'; status='FAIL'; nonpassing+=1; observed+=1
                elif mode=='counter': text=X.replace('tests="1"','tests="2"'); status='FAIL'; badcounter+=1; observed+=1
                elif mode=='invalid': text='<testsuite>'; status='INVALID'; invalid+=1
                else: text=X.replace('name="a"','name="a" status="passed"'); status='UNSUPPORTED'; unsupported+=1
                reports.append(report(key,text,a)); expected_status.append(status)
        co=contract(lanes); ev=manifest(reports); out=verify_matrix(co,ev)
        assert out['result']==max(expected_status,key=rank.get),index
        assert out['required_slots']==len(expected_status) and out['provided_slots']==len(reports) and out['passed_slots']==passed and out['observed_cases']==observed,index
        assert out['finding_count']==missing+nonpassing+badcounter+invalid+unsupported,index
        rng.shuffle(lanes); rng.shuffle(reports)
        assert json.dumps(out)==json.dumps(verify_matrix(co,ev)),index
    print('matrix oracle: 300 generated cases with independently computed verdict, totals and permutation check',flush=True)
    # Actual production caps, without monkeypatching constants.
    size=8*1024*1024; pre='<testsuite><testcase classname="s" name="a"/><system-out>'; post='</system-out></testsuite>'
    large=pre+'x'*(size-len(pre)-len(post))+post
    keys=[['j','e',str(i)] for i in range(5)]
    co=contract([lane(k) for k in keys[:4]]); ev=manifest([report(k,large) for k in keys[:4]])
    out=verify_matrix(co,ev); assert out['result']=='PASS' and out['report_bytes']==32*1024*1024,out
    co['lanes'].append(lane(keys[4])); ev['reports'].append(report(keys[4],X))
    assert verify_matrix(co,ev)['result']=='LIMIT'
    print('aggregate bytes: exact 32 MiB PASS; additional report LIMIT',flush=True)
    tests=[['s',str(i)] for i in range(20000)]
    tests10=tests[:10000]
    def xml(t): return '<testsuite tests="'+str(len(t))+'">'+''.join('<testcase classname="s" name='+quoteattr(k[1])+'/>' for k in t)+'</testsuite>'
    co=contract([lane(keys[0],tests=tests),lane(keys[1],tests=tests),lane(keys[2],tests=tests10)])
    ev=manifest([report(keys[0],xml(tests)),report(keys[1],xml(tests)),report(keys[2],xml(tests10))])
    out=verify_matrix(co,ev); assert out['result']=='PASS' and out['observed_cases']==50000,out
    ev['reports'][2]['report']=xml(tests[:10001]); assert verify_matrix(co,ev)['result']=='LIMIT'
    co['lanes'][2]['tests']=tests[:10001]; assert verify_matrix(co,ev)['result']=='LIMIT'
    print('aggregate expected and observed cases: exact 50,000 PASS; 50,001 LIMIT',flush=True)
    keys=[['j','e',str(i)] for i in range(64)]
    out=verify_matrix(contract([lane(k) for k in keys]),manifest([report(k) for k in keys])); assert out['result']=='PASS' and out['passed_slots']==64,out
    print('64 required slots: PASS',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp); co=p/'contract.json'; ev=p/'manifest.json'
        co.write_text(json.dumps(contract([lane(A),lane(B)])),encoding='utf-8')
        ev.write_text(json.dumps(manifest([{'lane':A,'attempt':1,'file':'a.xml'},{'lane':B,'attempt':1,'file':'b.xml'}])),encoding='utf-8')
        (p/'a.xml').write_text(X,encoding='utf-8'); (p/'b.xml').write_text(X,encoding='utf-8')
        results=[cli(co,ev,'PASS',{**os.environ,'PYTHONHASHSEED':seed}) for seed in ('0','1','17','123','random')]; assert len(set(results))==1
        print('cross-process determinism: 5 hash seeds, byte-identical output',flush=True)
        if importlib.util.find_spec('pytest'):
            (p/'test_real.py').write_text('def test_a(): assert True\n',encoding='utf-8')
            for name in ('a.xml','b.xml'):
                proc=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(p/name),str(p/'test_real.py')],cwd=p,capture_output=True,text=True,timeout=30,env={**os.environ,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1'})
                assert proc.returncode==0,(proc.stdout,proc.stderr)
            inv=[['test_real','test_a']]; co.write_text(json.dumps(contract([lane(A,tests=inv),lane(B,tests=inv)])),encoding='utf-8')
            cli(co,ev,'PASS'); (p/'b.xml').unlink(); cli(co,ev,'FAIL')
            print('two locally generated real pytest reports: complete PASS; deleted report FAIL (not actual multi-OS CI)',flush=True)
        else: print('real pytest matrix: SKIPPED (pytest unavailable)',flush=True)
    print('OSS-3B integration qualification PASS',flush=True)

if __name__=='__main__': run()
