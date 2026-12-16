import unittest
from pathlib import Path
import guardian_benchmark as b

class BenchmarkTests(unittest.TestCase):
    def test_corpus(self):
        cases=b.load_cases(Path(__file__).resolve().parents[1]/'benchmark/cases.json')
        self.assertGreaterEqual(len(cases),50)
        self.assertEqual(len(cases),len({c['id'] for c in cases}))
        out=b.run(cases)
        self.assertEqual(out['matched'],len(cases)); self.assertEqual(out['mismatches'],0)
        self.assertEqual(set(c['mode'] for c in cases),{'single','matrix'})
    def test_bad_label_detected(self):
        c={'id':'x','mode':'single','contract':[['s','a']], 'evidence':'<testsuite><testcase classname="s" name="a"/></testsuite>','expected':'FAIL'}
        self.assertEqual(b.run([c])['mismatches'],1)
    def test_wrong_kind_detected(self):
        c={'id':'x','mode':'single','contract':[['s','a']], 'evidence':'<testsuite/>','expected':'FAIL','kind':'duplicate'}
        self.assertEqual(b.run([c])['mismatches'],1)
    def test_permutation(self):
        cases=b.load_cases(Path(__file__).resolve().parents[1]/'benchmark/cases.json')
        self.assertEqual(b.run(cases),b.run(list(reversed(cases))))
    def test_invalid_label(self):
        with self.assertRaises(ValueError): b.run([{'id':'bad','mode':'invalid'}])
    def test_duplicate_case_id(self):
        c={'id':'x','mode':'single','contract':[['s','a']], 'evidence':'<testsuite/>','expected':'FAIL'}
        with self.assertRaises(ValueError): b.run([c,c])
    def test_invalid_expected_type(self):
        c={'id':'bad','mode':'single','contract':[['s','a']],'evidence':'<testsuite/>','expected':[]}
        with self.assertRaises(ValueError): b.run([c])
