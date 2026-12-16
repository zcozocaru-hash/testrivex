import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import guardian_assertions as a

BASE='def test_a():\n    assert value == 1\n'
TWO='def test_a():\n    assert value == 1\n    assert other == 2\n'
class AssertionRiskTests(unittest.TestCase):
    def check(self,old,new,expected='NO_SIGNALS'):
        result=a.compare(old,new);self.assertEqual(result['result'],expected,result);return result
    def kinds(self,result):return {x['kind'] for x in result['problems']}
    def test_unchanged(self):self.check(BASE,BASE)
    def test_added_assertion(self):self.check(BASE,TWO)
    def test_removed_assertion(self):self.assertEqual(self.kinds(self.check(TWO,BASE,'REVIEW')),{'assertion_count_decreased'})
    def test_removed_test(self):self.assertEqual(self.kinds(self.check(BASE,'pass\n','REVIEW')),{'test_removed'})
    def test_trivial_assertion(self):self.assertEqual(self.kinds(self.check(BASE,'def test_a():\n    assert True\n','REVIEW')),{'literal_pass_increased'})
    def test_existing_trivial_not_new(self):self.check('def test_a():\n    assert True\n','def test_a():\n    assert True\n')
    def test_new_test_trivial(self):self.assertIn('literal_pass_increased',self.kinds(self.check('', 'def test_new():\n    assert 1\n','REVIEW')))
    def test_false_literal_not_pass(self):self.check(BASE,'def test_a():\n    assert False\n')
    def test_unittest_calls(self):
        old='class T:\n    def test_x(self):\n        self.assertEqual(a,b)\n        self.assertTrue(x)\n'
        new='class T:\n    def test_x(self):\n        self.assertTrue(True)\n'
        self.assertEqual(self.kinds(self.check(old,new,'REVIEW')),{'assertion_count_decreased','literal_pass_increased'})
    def test_unittest_false_literal(self):self.assertIn('literal_pass_increased',self.kinds(self.check('', 'class T:\n    def test_x(self):\n        self.assertFalse(False)\n','REVIEW')))
    def test_nested_function_not_counted(self):
        self.assertIn('assertion_count_decreased',self.kinds(self.check(BASE,'def test_a():\n    def helper():\n        assert True\n','REVIEW')))
    def test_lambda_not_counted(self):
        self.check('def test_a():\n    x = lambda: self.assertTrue(True)\n','def test_a():\n    pass\n')
    def test_nested_class_scopes(self):
        old='class A:\n    class B:\n        async def test_x(self):\n            assert x\n'
        out=self.check(old,'class A:\n    class B:\n        async def test_x(self):\n            pass\n','REVIEW');self.assertEqual(out['problems'][0]['test'],'A.B.test_x')
    def test_duplicate_test(self):self.check(BASE,BASE+BASE,'UNSUPPORTED')
    def test_duplicate_class(self):self.check('', 'class A:\n    def test_x(self): pass\nclass A:\n    def test_y(self): pass\n','UNSUPPORTED')
    def test_invalid_syntax(self):self.check(BASE,'def test_a(:','INVALID')
    def test_invalid_encoding(self):self.check(BASE,'\ud800','INVALID')
    def test_null(self):self.check(BASE,'\x00','INVALID')
    def test_exact_byte_limit(self):self.check('', '#'+'x'*(256*1024-1));self.check('', '#'+'x'*(256*1024),'LIMIT')
    def test_multibyte_limit(self):self.check('', '#'+'é'*(128*1024),'LIMIT')
    def test_node_limit(self):self.check('', 'x=1\n'*5000,'LIMIT')
    def test_depth_limit(self):self.check('', 'x='+('1+'*200)+'1\n','LIMIT')
    def test_no_execution(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'marker';src=f'from pathlib import Path\nPath({str(p)!r}).write_text("bad")\nraise RuntimeError()\n'+BASE
            self.check(src,src);self.assertFalse(p.exists())
    def test_deterministic(self):
        old=BASE+'def test_b():\n    assert x\n';new='def test_a():\n    pass\n'
        self.assertEqual(self.check(old,new,'REVIEW'),self.check('def test_b():\n    assert x\n'+BASE,new,'REVIEW'))
    def test_finding_truncation(self):
        old=''.join(f'def test_{i}(): pass\n' for i in range(1001));out=self.check(old,'','REVIEW');self.assertEqual(out['finding_count'],1001);self.assertEqual(len(out['problems']),1000);self.assertTrue(out['findings_truncated'])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/'old.py';new=Path(d)/'new.py';old.write_text(BASE);new.write_text('def test_a(): pass\n');out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(a.main([str(old),str(new)]),1)
            self.assertEqual(json.loads(out.getvalue())['result'],'REVIEW')
    def test_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(a.main([str(Path(d)/'none'),str(Path(d)/'none')]),2)
            self.assertEqual(json.loads(out.getvalue())['result'],'INVALID')
    def test_conflicting_encoding_cookie(self):
        self.check(BASE, '# coding: latin-1\n'+BASE, 'UNSUPPORTED')
    def test_utf8_encoding_cookie(self):self.check(BASE,'# coding: utf-8\n'+BASE)
    def test_class_overwritten_by_function(self):
        old='class A:\n    def test_x(self): assert x\n'
        self.check(old,old+'def A(): pass\n','UNSUPPORTED')
