"""Reproducible local integration checks; optional preinstalled pytest probe."""
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from xml.parsers import expat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import guardian_check as gc


def cli(report, contract, expected):
    result = subprocess.run([sys.executable, str(ROOT/'guardian_check.py'), str(report), str(contract)], capture_output=True, text=True, timeout=15)
    payload = json.loads(result.stdout)
    assert result.returncode == gc.EXIT_CODES[expected] and payload['result'] == expected and not result.stderr, (result.returncode, payload, result.stderr)
    return payload


def run():
    print('Python:',sys.version.split()[0], 'Expat:',expat.EXPAT_VERSION, 'Platform:',sys.platform)
    for report, expected in [('passing.xml','PASS'),('missing.xml','FAIL'),('inconsistent.xml','FAIL'),('unsupported.xml','UNSUPPORTED')]:
        print(report, cli(ROOT/'examples'/report, ROOT/'examples'/'contract.json',expected)['result'])
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp); report=d/'r.xml'; contract=d/'c.json'
        contract.write_text('{"schema_version":1,"tests":[["s","a"]]}',encoding='utf-8')
        a='<testcase classname="s" name="a"/>'
        for label, xml, expected in [
            ('malformed', '<testsuite>', 'INVALID'),
            ('external_entity', '<!DOCTYPE testsuite [<!ENTITY x SYSTEM "file:///not-a-real-file">]><testsuite>&x;</testsuite>', 'INVALID'),
            ('case_limit', '<testsuite>'+a*(gc.MAX_CASES+1)+'</testsuite>', 'LIMIT'),
            ('node_limit', '<testsuite>'+'<system-out/>'*gc.MAX_NODES+'</testsuite>', 'LIMIT'),
            ('depth_limit', '<testsuite>'*(gc.MAX_DEPTH+1)+a+'</testsuite>'*(gc.MAX_DEPTH+1), 'LIMIT'),
            ('exact_byte_bound', '<testsuite>'+a+' '*(gc.MAX_BYTES-len('<testsuite>'+a+'</testsuite>'))+'</testsuite>', 'PASS'),
            ('byte_limit', ' '* (gc.MAX_BYTES+1), 'LIMIT'),
            ('finding_limit', '<testsuite>'+a*(gc.MAX_FINDINGS+2)+'</testsuite>', 'FAIL')]:
            report.write_text(xml,encoding='utf-8')
            payload=cli(report,contract,expected)
            if label=='finding_limit':
                assert payload['finding_count']==gc.MAX_FINDINGS+1 and len(payload['problems'])==gc.MAX_FINDINGS and payload['findings_truncated']
            print(label, payload['result'])
        report.write_text('<testsuite>'+a+'</testsuite>',encoding='utf-8')
        contract.write_text('['*3000+']'*3000,encoding='utf-8')
        print('deep_json',cli(report,contract,'LIMIT')['result'])
        contract.write_text('[["s","a"]]',encoding='utf-8')
        if hasattr(os,'mkfifo'):
            fifo=d/'fifo';os.mkfifo(fifo)
            print('nonregular_file',cli(fifo,contract,'INVALID')['result'])
        else: print('nonregular_file: SKIPPED (mkfifo unavailable)')
        # Real report emitted by preinstalled pytest; no network or installation.
        if importlib.util.find_spec('pytest'):
            (d/'test_sample.py').write_text('import pytest\ndef test_pass(): assert True\n@pytest.mark.skip(reason="synthetic")\ndef test_skip(): pass\ndef test_fail(): assert False\n',encoding='utf-8')
            run=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(report),str(d/'test_sample.py')],cwd=d,capture_output=True,text=True,timeout=30,env={**os.environ,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1'})
            assert run.returncode==1, (run.returncode,run.stdout,run.stderr)
            contract.write_text(json.dumps([['test_sample','test_pass'],['test_sample','test_skip'],['test_sample','test_fail']]),encoding='utf-8')
            p=cli(report,contract,'FAIL'); assert p['observed_counts']=={'tests':3,'failures':1,'errors':0,'skipped':1} and p['finding_count']==2, p
            print('real_pytest_report',p['result'],p['observed_counts'])
        else: print('real_pytest_report: SKIPPED (pytest unavailable)')
    # Seeded generated controls with independent expected-count oracle.
    rng=random.Random(731)
    for i in range(150):
        names=['t'+str(j) for j in range(rng.randint(1,25))]
        entries=[(n,rng.choice(['pass','pass','failure','error','skipped'])) for n in names if rng.random()>.18]
        if rng.random()<.4 and entries: entries.append(rng.choice(entries))
        rng.shuffle(entries)
        counts={'tests':len(entries),'failures':sum(s=='failure' for n,s in entries),'errors':sum(s=='error' for n,s in entries),'skipped':sum(s=='skipped' for n,s in entries)}
        body=''.join(f'<testcase classname="s" name="{n}">'+('' if s=='pass' else f'<{s}/>')+'</testcase>' for n,s in entries)
        xml='<testsuite '+' '.join(f'{k}="{v}"' for k,v in counts.items())+'>'+body+'</testsuite>'
        expected='PASS' if len(entries)==len(names) and len(set(n for n,s in entries))==len(names) and all(s=='pass' for n,s in entries) else 'FAIL'
        inv=[['s',n] for n in names]; result=gc.verify(xml,inv)
        assert result['result']==expected and result['observed_counts']==counts,(i,result)
        assert result==gc.verify(xml,list(reversed(inv))),i
        invalid=xml.replace(f'tests="{counts["tests"]}"',f'tests="{counts["tests"]+1}"',1)
        bad=gc.verify(invalid,inv)
        assert bad['result']=='FAIL' and any(x['kind']=='counter_mismatch' for x in bad['problems']),i
    print('seeded oracle: 150 scenarios, each with repeat and counter mutation; all matched')

if __name__=='__main__': run()
