"""Synthetic regression fixtures for per-element namespace declaration budget."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import guardian_check as gc


def declarations(count):
    return ' '.join(f'xmlns:p{i}="urn:synthetic:{i}"' for i in range(count))


class NamespaceLimits(unittest.TestCase):
    def test_namespace_declarations_exceed_budget(self):
        xml = f'<testsuite {declarations(33)}><testcase classname="s" name="a"/></testsuite>'
        with self.assertRaises(gc.EvidenceError) as ctx:
            gc.verify(xml, [['s', 'a']])
        self.assertEqual(ctx.exception.verdict, 'LIMIT')

    def test_mixed_attributes_exceed_budget(self):
        xml = f'<testsuite {declarations(31)} tests="1" name="suite"><testcase classname="s" name="a"/></testsuite>'
        with self.assertRaises(gc.EvidenceError) as ctx:
            gc.verify(xml, [['s', 'a']])
        self.assertEqual(ctx.exception.verdict, 'LIMIT')

    def test_exact_budget_per_element_and_reset(self):
        xml = (f'<testsuite {declarations(32)}>'
               f'<testcase {declarations(30)} classname="s" name="a"/>'
               f'<testcase {declarations(30)} classname="s" name="b"/>'
               '</testsuite>')
        self.assertEqual(gc.verify(xml, [['s', 'a'], ['s', 'b']])['result'], 'PASS')

    def test_cli_limit_exit(self):
        xml = f'<testsuite {declarations(33)}><testcase classname="s" name="a"/></testsuite>'
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/'report.xml', Path(d)/'inventory.json'
            a.write_text(xml, encoding='utf-8')
            b.write_text('[ ["s", "a"] ]', encoding='utf-8')
            result = subprocess.run([sys.executable, str(Path(gc.__file__).resolve()), str(a), str(b)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)['result'], 'LIMIT')
