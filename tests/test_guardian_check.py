import unittest
from guardian_check import verify, main
from pathlib import Path
import tempfile
import contextlib
import io

A = '<testcase classname="suite" name="a"/>'
B = '<testcase classname="suite" name="b"/>'
INV = [['suite','a'],['suite','b']]
def wrap(*cases): return '<testsuite>'+''.join(cases)+'</testsuite>'

class Checks(unittest.TestCase):
    def test_pass(self): self.assertEqual(verify(wrap(A,B), INV)['result'], 'PASS')
    def test_missing(self): self.assertEqual(verify(wrap(A), INV)['problems'][0]['kind'],'missing')
    def test_extra(self): self.assertEqual(verify(wrap(A,B,'<testcase classname="suite" name="c"/>'), INV)['problems'][0]['kind'],'unexpected')
    def test_duplicate(self): self.assertEqual(verify(wrap(A,B,A), INV)['problems'][0]['kind'],'duplicate')
    def test_nonpassing(self):
        for status in ('failure','error','skipped'):
            with self.subTest(status=status):
                self.assertEqual(verify(wrap(A,B.replace('/>','><'+status+'/></testcase>')),INV)['result'],'FAIL')
    def test_nested(self): self.assertEqual(verify('<testsuites>'+wrap(A)+wrap(B)+'</testsuites>',INV)['result'],'PASS')
    def test_empty_inventory(self):
        with self.assertRaises(ValueError): verify(wrap(),[])
    def test_duplicate_inventory(self):
        with self.assertRaises(ValueError): verify(wrap(A),[INV[0],INV[0]])
    def test_dtd(self):
        with self.assertRaises(ValueError): verify('<!DOCTYPE testsuite>'+wrap(A,B),INV)
    def test_invalid_structure(self):
        with self.assertRaises(ValueError): verify('<testsuites>'+A+B+'</testsuites>',INV)
    def test_missing_identity(self):
        with self.assertRaises(ValueError): verify(wrap('<testcase name="a"/>'),INV)
    def test_unknown_status(self):
        with self.assertRaises(ValueError): verify(wrap(A,'<testcase classname="suite" name="b"><other/></testcase>'),INV)
    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            report, inventory = Path(d)/'report.xml',Path(d)/'inventory.json'
            inventory.write_text('[ ["suite","a"], ["suite","b"] ]')
            for data,code in [(wrap(A,B),0),(wrap(A),1),('<bad',2)]:
                report.write_text(data)
                self.assertEqual(main([str(report),str(inventory)]),code)
