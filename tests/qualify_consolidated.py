"""Local integration and independently computed generated regression/AST controls."""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import importlib.util
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import guardian_regression as reg
import guardian_assertions as ast_risk
import guardian_benchmark as benchmark

def cli(script,args,code,verdict=None):
    p=subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],capture_output=True,text=True,timeout=30)
    assert p.returncode==code and not p.stderr,(script,p.returncode,p.stdout,p.stderr)
    out=json.loads(p.stdout)
    if verdict is not None:assert out['result']==verdict,out
    return out

def run():
    results=cli('guardian_benchmark.py',[],0);assert (results['total'],results['matched'],results['mismatches'])==(60,60,0)
    assert benchmark.run(benchmark.load_cases(ROOT/'benchmark/cases.json'))==results
    print('benchmark CLI/API: 60/60',flush=True)
    rng=random.Random(31745)
    for i in range(200):
        universe=[['s',str(j)] for j in range(1,11)]
        before=[x for x in universe if rng.random()<.7] or universe[:1]
        after=[x for x in universe if rng.random()<.7] or universe[:1]
        removed={tuple(x) for x in before}-{tuple(x) for x in after};added={tuple(x) for x in after}-{tuple(x) for x in before}
        approved={k for k in sorted(removed) if rng.random()<.5}
        p={'schema_version':1,'approvals':[{'old':list(k),'new':None,'expires':'2026-12-16','reason':'synthetic'} for k in sorted(approved)]}
        expected='PASS' if removed==approved else 'FAIL'
        out=reg.compare(before,after,p,'2026-12-16');assert out['result']==expected and out['finding_count']==len(removed-approved) and out['added']==len(added) and out['approved']==len(approved),(i,out)
        assert reg.compare(before[::-1],after[::-1],{'schema_version':1,'approvals':p['approvals'][::-1]},'2026-12-16')==out
    print('regression oracle: 200 generated scenarios + permutations',flush=True)
    for i in range(200):
        old_count=rng.randrange(5);new_count=rng.randrange(5);old_true=rng.randrange(old_count+1);new_true=rng.randrange(new_count+1)
        def source(n,t):return 'def test_a():\n    pass\n'+'    assert True\n'*t+'    assert x == 1\n'*(n-t)
        expected=set()
        if new_count<old_count:expected.add('assertion_count_decreased')
        if new_true>old_true:expected.add('literal_pass_increased')
        result=ast_risk.compare(source(old_count,old_true),source(new_count,new_true))
        assert result['result']==('REVIEW' if expected else 'NO_SIGNALS') and {x['kind'] for x in result['problems']}==expected,(i,result)
    print('assertion oracle: 200 generated scenarios',flush=True)
    out=cli('guardian_assertions.py',[ROOT/'examples/assertions/before.py',ROOT/'examples/assertions/after.py'],1,'REVIEW');assert out['finding_count']==2
    matrix=ROOT/'examples/matrix';base=matrix/'contract.json'
    args=[base,base,matrix/'manifest.json','--mode','matrix','--as-of','2026-12-16'];cli('guardian_ci.py',args,0,'PASS')
    args[2]=matrix/'missing.json';cli('guardian_ci.py',args,1,'FAIL')
    print('matrix CI example: complete PASS; missing FAIL',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);base=d/'baseline.json';candidate=d/'candidate.json';report=d/'report.xml'
        base.write_text(json.dumps([['test_sample','test_a'],['test_sample','test_b']]));candidate.write_text(json.dumps([['test_sample','test_a']]))
        if importlib.util.find_spec('pytest'):
            source=d/'test_sample.py';source.write_text('def test_a(): assert 2+2==4\n');p=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(report),str(source)],cwd=d,capture_output=True,text=True,timeout=45,env={**os.environ,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1'});assert p.returncode==0,(p.stdout,p.stderr)
            print('real pytest report produced, runner exit 0',flush=True)
        else:
            report.write_text('<testsuite><testcase classname="test_sample" name="test_a"/></testsuite>');print('pytest unavailable: synthetic report used',flush=True)
        args=[base,candidate,report,'--as-of','2026-12-16'];out=cli('guardian_ci.py',args,1,'FAIL');assert out['checks']['execution']['result']=='PASS' and out['checks']['regression']['result']=='FAIL'
        approvals=d/'approvals.json';approvals.write_text(json.dumps({'schema_version':1,'approvals':[{'old':['test_sample','test_b'],'new':None,'expires':'2026-12-16','reason':'synthetic approved removal'}]}));cli('guardian_ci.py',args+['--approvals',approvals],0,'PASS')
        cli('guardian_regression.py',[base,candidate,'--as-of','2026-12-16'],1,'FAIL')
        print('CI erosion rejected; exact approved removal accepted; standalone regression agrees',flush=True)
    print('consolidated qualification PASS',flush=True)

if __name__=='__main__':run()
