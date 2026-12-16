"""Release identity and explicit unsupported-runtime policy controls."""
import contextlib
import io
from pathlib import Path
import sys
import tomllib
import unittest
from unittest.mock import patch

import testrivex_ci_gate as gate

ROOT = Path(__file__).resolve().parents[1]

class ReleaseCandidateTests(unittest.TestCase):
    def test_candidate_distribution_identity(self):
        project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']
        self.assertEqual(project['name'], 'testrivex')
        self.assertEqual(project['version'], '0.4.0')
        self.assertEqual(project['requires-python'], '>=3.13,<3.14')
        self.assertEqual(project['dependencies'], [])
        self.assertEqual(set(project['scripts']), {'testrivex', 'guardian-check', 'guardian-matrix', 'guardian-regression', 'guardian-ci', 'guardian-assertions', 'guardian-benchmark'})

    def test_unsupported_runtime_guard(self):
        # Simulates only the version guard, not the other interpreter's behavior.
        for version in ((3, 12, 0), (3, 14, 0)):
            with self.subTest(version=version), patch.object(sys, 'version_info', version), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(gate.main(), 2)
                self.assertIn('INVALID (requires Python 3.13.x)', out.getvalue())
