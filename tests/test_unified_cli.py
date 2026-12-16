"""TRX-2 acceptance tests exercise the real command-line interface."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'testrivex_cli.py'

class UnifiedCLI(unittest.TestCase):
    def run_cli(self, *args, script=CLI):
        return subprocess.run([sys.executable, str(script), *map(str,args)], cwd=ROOT,
                              capture_output=True, text=True, timeout=20)

    def test_check_parity(self):
        for report in ('passing.xml', 'missing.xml', 'not-found.xml'):
            with self.subTest(report=report):
                path=ROOT/'examples'/report; contract=ROOT/'examples/contract.json'
                a=self.run_cli('check','--report',path,'--contract',contract)
                b=self.run_cli(path,contract,script=ROOT/'guardian_check.py')
                self.assertEqual((a.returncode,a.stdout),(b.returncode,b.stdout))
                self.assertEqual(a.returncode,{'passing.xml':0,'missing.xml':1,'not-found.xml':2}[report])

    def test_legacy_forwarding(self):
        tests=[('matrix','guardian_matrix.py',['examples/matrix/contract.json','examples/matrix/manifest.json']),
               ('diff','guardian_regression.py',['examples/contract.json','examples/contract.json','--as-of','2026-12-16']),
               ('ci','guardian_ci.py',['examples/contract.json','examples/contract.json','examples/missing.xml','--as-of','2026-12-16']),
               ('assertions','guardian_assertions.py',['tests/test_guardian_check.py','tests/test_guardian_check.py']),
               ('benchmark','guardian_benchmark.py',[])]
        for name,script,args in tests:
            with self.subTest(name=name):
                a=self.run_cli(name,*args);b=self.run_cli(*args,script=ROOT/script)
                self.assertEqual((a.returncode,a.stdout),(b.returncode,b.stdout))

    def test_help_and_doctor(self):
        a=self.run_cli('--help');self.assertEqual(a.returncode,0)
        for cmd in ('check','init','doctor','matrix','diff','ci','assertions','benchmark'):
            self.assertIn(cmd,a.stdout)
        a=self.run_cli('doctor');self.assertEqual(a.returncode,0)
        self.assertEqual(json.loads(a.stdout)['qualification'],'NOT_VERIFIED')
        self.assertEqual(self.run_cli('nonsense').returncode,2)
        self.assertEqual(self.run_cli('check','--report','x').returncode,2)

    def test_init_reviewable_sorted_draft_and_check(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);report=root/'report.xml';out=root/'draft.json'
            report.write_text('<testsuite tests="2"><testcase classname="suite" name="b"/><testcase classname="suite" name="a"/></testsuite>')
            original=report.read_bytes()
            p=self.run_cli('init','--report',report,'--output',out)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['result'],'DRAFT')
            self.assertIn('review',p.stderr.lower());self.assertEqual(json.loads(out.read_text()),{'schema_version':1,'tests':[['suite','a'],['suite','b']]})
            before=out.read_bytes();self.assertEqual(self.run_cli('check','--report',report,'--contract',out).returncode,0)
            self.assertEqual(out.read_bytes(),before);self.assertEqual(report.read_bytes(),original)

    def test_rejected_reports_leave_no_draft(self):
        cases=[('<testsuite tests="2"><testcase classname="s" name="a"/></testsuite>',1),
               ('<testsuite><testcase classname="s" name="a"><skipped/></testcase></testsuite>',1),
               ('<testsuite><testcase classname="s" name="a"><failure/></testcase></testsuite>',1),
               ('<testsuite><testcase classname="s" name="a"/><testcase classname="s" name="a"/></testsuite>',1),
               ('<testsuite/>',2),('<testsuite>',2),('<unsupported/>',3),
               ('<testsuite><testcase classname="s" name="a" status="passed"/></testsuite>',3),
               ('<!DOCTYPE testsuite><testsuite/>',2),(' '* (8*1024*1024+1),4)]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);report=root/'report.xml';out=root/'draft.json'
            for xml,code in cases:
                with self.subTest(sample=xml[:60],code=code):
                    report.write_text(xml)
                    p=self.run_cli('init','--report',report,'--output',out)
                    self.assertEqual(p.returncode,code,p.stdout+p.stderr);self.assertFalse(out.exists())

    def test_output_collision_and_missing_parent(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'draft.json';out.write_bytes(b'keep me')
            report=ROOT/'examples/passing.xml'
            p=self.run_cli('init','--report',report,'--output',out)
            self.assertEqual(p.returncode,2);self.assertEqual(out.read_bytes(),b'keep me')
            missing=root/'missing'/'draft.json'
            self.assertEqual(self.run_cli('init','--report',report,'--output',missing).returncode,2)
            self.assertFalse(missing.parent.exists())
            if os.name=='posix':
                dangling=root/'dangling';target=root/'target';dangling.symlink_to(target)
                self.assertEqual(self.run_cli('init','--report',report,'--output',dangling).returncode,2)
                self.assertTrue(dangling.is_symlink());self.assertFalse(target.exists())
