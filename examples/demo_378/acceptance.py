"""Independent literal expectations for the controlled demonstration."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().with_name('run_demo.py')

class DemoAcceptance(unittest.TestCase):
    def invoke(self, target, no_site=False):
        cmd = [sys.executable] + (['-S'] if no_site else []) + [str(RUNNER), '--output', str(target)]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60)

    def test_five_scenarios(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'fresh'
            p = self.invoke(out)
            self.assertEqual(p.returncode, 0, p.stderr)
            rows = json.loads((out/'summary.json').read_text())
            self.assertEqual([(x['scenario'], x['actual_passing_test_bodies'], x['pytest_exit'], x['testrivex_exit'], x['finding_count']) for x in rows], [
                ('01_complete',378,0,0,0), ('02_omitted',300,0,1,78), ('03_skipped',366,0,1,12), ('04_false_count_378',300,0,1,79), ('05_fabricated_all_378',0,None,0,0)])
            self.assertEqual(rows[1]['finding_kinds'], {'missing':78})
            self.assertEqual(rows[2]['finding_kinds'], {'nonpassing':12})
            self.assertEqual(rows[3]['finding_kinds'], {'missing':78,'counter_mismatch':1})
            self.assertTrue(rows[4]['synthetic'])
            expected = {('test_shop',f'test_{op}[case{i:03d}]') for op in ('subtotal','discount','refund') for i in range(101,127)}
            for label in ('02_omitted','04_false_count_378'):
                data=json.loads((out/f'{label}.testrivex.json').read_text())
                self.assertEqual({tuple(x['test']) for x in data['problems'] if x['kind']=='missing'},expected)
            skipped=json.loads((out/'03_skipped.testrivex.json').read_text())
            self.assertEqual({tuple(x['test']) for x in skipped['problems']}, {('test_shop',f'test_{op}[case{i:03d}]') for op in ('subtotal','discount','refund') for i in range(123,127)})
            for label,n in [('01_complete',378),('02_omitted',300),('03_skipped',366)]:
                markers=(out/f'{label}.executed.txt').read_text().splitlines()
                self.assertEqual(len(markers),n)
                self.assertEqual(len(set(markers)),n)
            self.assertFalse((out/'05_fabricated_all_378.executed.txt').exists())

    def test_existing_directory_is_untouched(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root); sentinel=out/'sentinel'; sentinel.write_text('keep')
            p=self.invoke(out)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('already exists',p.stderr)
            self.assertEqual(sentinel.read_text(),'keep')
            self.assertEqual(list(out.iterdir()),[sentinel])

    def test_missing_pytest_rejects_before_writing(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/'fresh'
            p=self.invoke(out,True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('pytest required',p.stderr)
            self.assertFalse(out.exists())

if __name__=='__main__': unittest.main(verbosity=2)
