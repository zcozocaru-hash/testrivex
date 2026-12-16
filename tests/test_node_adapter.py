"""Exact flat Node JUnit dialect acceptance; independent expected literals."""
import json
import io
from contextlib import redirect_stdout, redirect_stderr
from types import SimpleNamespace
import testrivex_cli
from pathlib import Path
import tempfile
import unittest

A = '<testcase name="alpha" time="0.000001" classname="test"/>'
B = '<testcase name="beta" time="0.000002" classname="test"/>'
SKIP = '<testcase name="beta" time="0.000002" classname="test"><skipped type="skipped" message="true"/></testcase>'
FAIL = '<testcase name="beta" time="0.000002" classname="test" failure="bad"><failure type="testCodeFailure" message="bad">bad</failure></testcase>'

def report(cases=A+B, tests=2, passed=2, failed=0, skipped=0, suites=0, cancelled=0, todo=0):
    return '<?xml version="1.0" encoding="utf-8"?><testsuites>'+cases+''.join(f'<!-- {k} {v} -->' for k,v in [('tests',tests),('suites',suites),('pass',passed),('fail',failed),('cancelled',cancelled),('skipped',skipped),('todo',todo),('duration_ms','2.15')])+'</testsuites>'

class NodeAdapter(unittest.TestCase):
    def run_gate(self, xml, command='node-check'):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); r=p/'report.xml'; c=p/'contract.json'
            r.write_text(xml,encoding='utf-8'); c.write_text(json.dumps([['test','alpha'],['test','beta']]))
            before=(r.read_bytes(), c.read_bytes())
            stdout,stderr=io.StringIO(),io.StringIO()
            with redirect_stdout(stdout),redirect_stderr(stderr):
                try:
                    code=testrivex_cli.main([command,'--report',str(r),'--contract',str(c)])
                except SystemExit as exc:
                    code=exc.code
            proc=SimpleNamespace(returncode=code,stdout=stdout.getvalue(),stderr=stderr.getvalue())
            self.assertTrue(proc.stdout,proc.stderr)
            self.assertIn('result',json.loads(proc.stdout))
            self.assertEqual((r.read_bytes(),c.read_bytes()),before)
            return proc
    def test_full_and_legacy_rejection(self):
        p=self.run_gate(report()); self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(json.loads(p.stdout)['result'],'PASS')
        self.assertEqual(self.run_gate(report(),'check').returncode,2)
    def test_identity_and_status_preservation(self):
        for xml,kind in [(report(A,1,1),'missing'),(report(A+A),'duplicate'),(report(A+B.replace('beta','gamma')),'unexpected'),(report(A+SKIP,passed=1,skipped=1),'nonpassing'),(report(A+FAIL,passed=1,failed=1),'nonpassing')]:
            with self.subTest(kind=kind):
                p=self.run_gate(xml); self.assertEqual(p.returncode,1,p.stderr+p.stdout)
                self.assertIn(kind,[x['kind'] for x in json.loads(p.stdout)['problems']])
    def test_counter_and_failure_consistency(self):
        for xml in [report(A),report(passed=1,failed=1),report(A+FAIL.replace('failure="bad"','failure="other"'),passed=1,failed=1),report(A+B.replace('/>',' failure="bad"/>')),report(A+FAIL.replace(' failure="bad"',''),passed=1,failed=1),report().replace('<!-- tests 2 -->','<!-- tests 2 --><!-- tests 2 -->'),report().replace('<!-- pass 2 -->','')]:
            with self.subTest(xml=xml[:100]):
                p=self.run_gate(xml); self.assertEqual(p.returncode,2,p.stdout+p.stderr)
    def test_unsupported_dialects_and_hazards(self):
        for xml,code in [(report('<testsuite>'+A+B+'</testsuite>',suites=1),3),(report(A+B.replace('classname="test"','classname="test" status="ok"')),3),(report(todo=1),3),(report(cancelled=1),3),(report().replace('<!-- tests 2 -->','<!-- extra --><!-- tests 2 -->'),3),(report().replace(A,A.replace('/>','><!-- hidden --></testcase>')),3),('<!DOCTYPE testsuites>'+report().split('?>')[1],2),('<testsuites>',2),(' '*(8*1024*1024+1),4),(report().replace('<testsuites>','<testsuites xmlns="urn:x">'),3)]:
            with self.subTest(code=code,xml=xml[:100]):
                p=self.run_gate(xml); self.assertEqual(p.returncode,code,p.stdout+p.stderr)
