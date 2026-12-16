"""Exercise report command against actual accepted engines, not claimed verdicts."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import testrivex_cli

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples'


class ProfessionalReporting(unittest.TestCase):
    def invoke(self, evidence, contract=EX/'contract.json', *extra):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = testrivex_cli.main(['report', '--evidence', str(evidence), '--contract', str(contract), *map(str, extra)])
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def test_single_verdict_counts_and_actions(self):
        code, text, _ = self.invoke(EX/'passing.xml')
        self.assertEqual(code, 0)
        self.assertIn('Verdict: PASS', text)
        self.assertIn('Required identities: 2', text)
        self.assertIn('Observed unique identities: 2', text)
        self.assertIn('Findings: 0 (showing 0)', text)
        self.assertIn('does not authenticate execution', text)
        code, text, _ = self.invoke(EX/'missing.xml')
        self.assertEqual(code, 1)
        self.assertIn('Verdict: FAIL', text)
        self.assertIn('Required identities: 2', text)
        self.assertIn('Observed unique identities: 1', text)
        self.assertIn('Findings: 2 (showing 2)', text)
        self.assertIn('"kind": "missing"', text)
        self.assertIn('Restore the required test', text)
        self.assertIn('"kind": "counter_mismatch"', text)

    def test_rejected_evidence_not_zero_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'report.xml'
            for body, expected in [('<testsuite>', 2), ('<unknown/>', 3), (' '*(8*1024*1024+1), 4)]:
                p.write_text(body)
                code, text, _ = self.invoke(p)
                self.assertEqual(code, expected)
                self.assertIn('Test or slot counts: not evaluated', text)
                self.assertNotIn('Required identities: 0', text)
            self.assertEqual(self.invoke(Path(tmp)/'absent.xml')[0], 2)

    def test_matrix_and_combined_sections(self):
        contract = EX/'matrix/contract.json'
        code, text, _ = self.invoke(EX/'matrix/missing.json', contract, '--mode', 'matrix')
        self.assertEqual(code, 1)
        self.assertIn('Required slots: 2', text)
        self.assertIn('Provided slots: 1', text)
        self.assertIn('Passed slots: 1', text)
        self.assertIn('"kind": "missing_report"', text)
        self.assertIn('"windows"', text)
        code, text, _ = self.invoke(EX/'missing.xml', EX/'contract.json', '--mode', 'ci-single', '--baseline', EX/'contract.json', '--as-of', '2026-12-16')
        self.assertEqual(code, 1)
        self.assertIn('Regression: PASS', text)
        self.assertIn('Execution: FAIL', text)
        self.assertIn('runner outcome must be checked separately', text)

    def test_node_mode(self):
        from test_node_adapter import report
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'node.xml').write_text(report())
            (root/'contract.json').write_text(json.dumps([['test','alpha'], ['test','beta']]))
            code, text, _ = self.invoke(root/'node.xml', root/'contract.json', '--mode', 'node')
            self.assertEqual(code, 0)
            self.assertIn('Verdict: PASS', text)
            self.assertIn('Node reporter counters:', text)

    def test_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'contract.json'
            p.write_text(json.dumps([['suite','a'], *[['suite', f'x{i:04}'] for i in range(1001)]]))
            xml = Path(tmp)/'report.xml'
            xml.write_text('<testsuite tests="1"><testcase classname="suite" name="a"/></testsuite>')
            code, text, _ = self.invoke(xml, p)
            self.assertEqual(code, 1)
            self.assertIn('Findings: 1001 (showing 1000)', text)
            self.assertIn('1 additional finding(s) not listed', text)
            self.assertEqual(text.count('"kind": "missing"'),1000)

    def test_offline_html_escaping_and_safe_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); p = root/'contract.json'; out = root/'report.html'
            payload = '<script>alert(1)</script>\u009b\u202e\n'
            p.write_text(json.dumps([['suite','a'],['suite',payload]]))
            evidence = root/'evidence.xml'
            evidence.write_text('<testsuite><testcase classname="suite" name="a"/></testsuite>')
            code, text, _ = self.invoke(evidence, p, '--html', out)
            self.assertEqual(code, 1)
            self.assertIn(r'\u009b\u202e\n', text)
            self.assertNotIn('\u009b', text); self.assertNotIn('\u202e', text)
            doc = out.read_text()
            self.assertIn('Verdict: FAIL', doc)
            self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', doc)
            self.assertNotIn('<script>', doc)
            self.assertIn('Content-Security-Policy', doc)
            self.assertNotIn('<script ', doc)
            self.assertNotIn('src=', doc)
            self.assertIn('does not authenticate execution', doc)
            self.assertIn('Findings: 1 (showing 1)', doc)
            before = out.read_bytes()
            self.assertEqual(self.invoke(EX/'passing.xml', EX/'contract.json', '--html', out)[0], 2)
            self.assertEqual(out.read_bytes(), before)
            self.assertEqual(self.invoke(EX/'missing.xml', EX/'contract.json', '--html', out)[0], 1)

    def test_simultaneous_input_errors_preserve_engine_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root/'too-large.xml'
            evidence.write_text(' '*(8*1024*1024+1))
            missing_contract = root/'not-found.json'
            for mode in ('single', 'node'):
                with self.subTest(mode=mode):
                    code, text, _ = self.invoke(evidence, missing_contract, '--mode', mode)
                    self.assertEqual(code, 4)
                    self.assertIn('Verdict: LIMIT', text)

    def test_ci_matrix_and_regression_failure_cannot_be_hidden(self):
        contract = EX/'matrix/contract.json'
        code, text, _ = self.invoke(EX/'matrix/missing.json', contract, '--mode', 'ci-matrix', '--baseline', contract, '--as-of', '2026-12-16')
        self.assertEqual(code, 1)
        self.assertIn('Regression: PASS', text)
        self.assertIn('Execution: FAIL', text)
        self.assertIn('Required slots: 2', text)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); contract = root/'candidate.json'; evidence = root/'report.xml'
            contract.write_text(json.dumps([['suite','a']]))
            evidence.write_text('<testsuite><testcase classname="suite" name="a"/></testsuite>')
            code, text, _ = self.invoke(evidence, contract, '--mode', 'ci-single', '--baseline', EX/'contract.json', '--as-of', '2026-12-16')
            self.assertEqual(code, 1)
            self.assertIn('Regression: FAIL', text)
            self.assertIn('Execution: PASS', text)
            self.assertIn('"kind": "unapproved_removal"', text)

    def test_output_collision_and_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); target = root/'target'; link = root/'link'
            link.symlink_to(target)
            self.assertEqual(self.invoke(EX/'passing.xml', EX/'contract.json','--html',link)[0],2)
            self.assertTrue(link.is_symlink()); self.assertFalse(target.exists())
            self.assertEqual(self.invoke(EX/'passing.xml', EX/'contract.json','--html',root/'missing'/'report.html')[0],2)
            self.assertEqual(self.invoke(EX/'passing.xml', EX/'contract.json','--baseline',EX/'contract.json')[0],2)
            self.assertEqual(self.invoke(EX/'passing.xml', EX/'contract.json','--mode','ci-single')[0],2)
