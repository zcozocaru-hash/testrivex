import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CIGateTests(unittest.TestCase):
    def gate(self, cwd=None, **overrides):
        env = dict(os.environ, TRX_ACTION_PATH=str(ROOT),
                   TRX_BASELINE=str(ROOT/'examples/contract.json'),
                   TRX_CANDIDATE=str(ROOT/'examples/contract.json'),
                   TRX_EVIDENCE=str(ROOT/'examples/passing.xml'),
                   TRX_MODE='single', TRX_AS_OF='2026-12-16',
                   TRX_APPROVALS='', TRX_RUNNER_OUTCOME='success')
        env.update(overrides)
        return subprocess.run(['bash', str(ROOT/'examples/ci/gate.sh')], env=env,
                              capture_output=True, text=True, timeout=15, cwd=cwd)

    def test_conforming_evidence_and_successful_runner(self):
        p = self.gate()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('Overall gate: PASS', p.stdout)

    def test_non_success_runner_cannot_be_rescued(self):
        for outcome in ('failure','cancelled','skipped'):
            with self.subTest(outcome=outcome):
                p = self.gate(TRX_RUNNER_OUTCOME=outcome)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn('Overall gate: FAIL', p.stdout)
        for outcome in ('','unknown','success\n::warning::injected'):
            self.assertEqual(self.gate(TRX_RUNNER_OUTCOME=outcome).returncode, 2)

    def test_evidence_errors_propagate(self):
        for filename, code in [('missing.xml',1), ('unsupported.xml',3), ('does-not-exist.xml',2)]:
            with self.subTest(filename=filename):
                p = self.gate(TRX_EVIDENCE=str(ROOT/'examples'/filename))
                self.assertEqual(p.returncode, code, p.stdout+p.stderr)
        self.assertEqual(self.gate(TRX_BASELINE='').returncode, 2)
        self.assertEqual(self.gate(TRX_MODE='other').returncode, 2)
        self.assertEqual(self.gate(TRX_AS_OF='').returncode, 2)

    def test_invalid_and_limit_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp)/'report.xml'
            report.write_text('<testsuite>')
            self.assertEqual(self.gate(TRX_EVIDENCE=str(report)).returncode, 2)
            report.write_bytes(b'x' * (8 * 1024 * 1024 + 1))
            self.assertEqual(self.gate(TRX_EVIDENCE=str(report)).returncode, 4)

    def test_matrix_missing_slot(self):
        d=ROOT/'examples/matrix'
        args=dict(TRX_MODE='matrix',TRX_BASELINE=str(d/'contract.json'),TRX_CANDIDATE=str(d/'contract.json'))
        self.assertEqual(self.gate(**args,TRX_EVIDENCE=str(d/'manifest.json')).returncode,0)
        self.assertEqual(self.gate(**args,TRX_EVIDENCE=str(d/'missing.json')).returncode,1)

    def test_literal_path_and_pythonpath_shadowing(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); marker=d/'injected'; report=d/'report $(touch injected);.xml'
            report.write_bytes((ROOT/'examples/passing.xml').read_bytes())
            (d/'guardian_ci.py').write_text('raise RuntimeError("shadowed")\n')
            p=self.gate(cwd=d, TRX_EVIDENCE=str(report),PYTHONPATH=str(d))
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertFalse(marker.exists())

if __name__ == '__main__': unittest.main()
