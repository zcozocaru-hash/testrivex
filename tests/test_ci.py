import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import guardian_ci as ci
ROOT=Path(__file__).resolve().parents[1]
class CITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.d=Path(self.temp.name)
        self.base=self.d/'base.json';self.current=self.d/'current.json';self.report=self.d/'result.xml'
        self.base.write_text('[ ["s","a"] ]');self.current.write_text('[ ["s","a"] ]');self.report.write_text('<testsuite><testcase classname="s" name="a"/></testsuite>')
    def invoke(self,extra=(),mode='single',report=None,base=None,current=None):
        return subprocess.run([sys.executable,str(ROOT/'guardian_ci.py'),str(base or self.base),str(current or self.current),str(report or self.report),'--mode',mode,'--as-of','2026-12-16',*extra],capture_output=True,text=True,timeout=15)
    def check(self,expected,code,**kw):
        p=self.invoke(**kw);self.assertEqual(p.returncode,code,p.stderr+p.stdout);self.assertEqual(p.stderr,'');o=json.loads(p.stdout);self.assertEqual(o['result'],expected);return o
    def test_pass(self):self.assertEqual(self.check('PASS',0)['checks']['execution']['result'],'PASS')
    def test_missing_test(self):
        self.report.write_text('<testsuite/>');o=self.check('FAIL',1);self.assertEqual(o['checks']['regression']['result'],'PASS')
    def test_contract_erosion(self):
        self.base.write_text('[ ["s","a"],["s","b"] ]');o=self.check('FAIL',1);self.assertEqual(o['checks']['execution']['result'],'PASS')
    def test_both_fail(self):
        self.base.write_text('[ ["s","a"],["s","b"] ]');self.report.write_text('<testsuite/>');o=self.check('FAIL',1);self.assertEqual([x['result'] for x in o['checks'].values()],['FAIL','FAIL'])
    def test_invalid_xml(self):self.report.write_text('<bad');self.check('INVALID',2)
    def test_unsupported_xml(self):self.report.write_text('<other/>');self.check('UNSUPPORTED',3)
    def test_invalid_baseline(self):self.base.write_text('null');o=self.check('INVALID',2);self.assertEqual(o['checks']['execution']['result'],'PASS')
    def test_missing_input(self):self.report.unlink();self.check('INVALID',2)
    def test_duplicate_json(self):self.current.write_text('{"schema_version":1,"schema_version":1,"tests":[["s","a"]]}');self.check('INVALID',2)
    def test_null_approval_file(self):
        a=self.d/'approvals.json';a.write_text('null');self.check('INVALID',2,extra=('--approvals',str(a)))
    def test_valid_approval(self):
        self.base.write_text('[ ["s","a"],["s","b"] ]');a=self.d/'approvals.json';a.write_text(json.dumps({'schema_version':1,'approvals':[{'old':['s','b'],'new':None,'expires':'2026-12-16','reason':'reviewed'}]}));self.check('PASS',0,extra=('--approvals',str(a)))
    def test_matrix(self):
        d=ROOT/'examples/matrix';self.check('PASS',0,mode='matrix',base=d/'contract.json',current=d/'contract.json',report=d/'manifest.json')
        self.check('FAIL',1,mode='matrix',base=d/'contract.json',current=d/'contract.json',report=d/'missing.json')
    def test_markdown_injection(self):
        bad='<!-- forged PASS -->\n| injected |'
        self.base.write_text(json.dumps([['s','a'],['s',bad]]));p=self.invoke(extra=('--format','markdown'));self.assertEqual(p.returncode,1);self.assertNotIn(bad,p.stdout);self.assertIn('FAIL',p.stdout);self.assertEqual(p.stderr,'')
    def test_verdict_precedence(self):
        self.base.write_text('null');self.report.write_text('<other/>');self.check('INVALID',2)
    def test_limit(self):
        self.report.write_bytes(b'x'*(8*1024*1024+1));self.check('LIMIT',4)
