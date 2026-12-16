"""Check the qualification harness's output-safety boundaries."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).with_name('qualify.py').resolve()

class OutputSafety(unittest.TestCase):
    def invoke(self, path, no_site=False):
        return subprocess.run([sys.executable, *(['-S'] if no_site else []), str(RUNNER), '--family', 'xunit1', '--skip-node', '--output', str(path)], capture_output=True, text=True, timeout=30)

    def test_existing_directory_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); (p/'sentinel').write_text('keep')
            result = self.invoke(p)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('already exists', result.stderr)
            self.assertEqual(list(p.iterdir()), [p/'sentinel'])
            self.assertEqual((p/'sentinel').read_text(), 'keep')

    def test_dangling_output_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'missing'; alias = Path(tmp)/'alias'
            try:
                alias.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('symlink creation unavailable')
            # -S ensures a defective implementation fails quickly before running probes.
            result = self.invoke(alias, no_site=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('already exists', result.stderr)
            self.assertFalse(target.exists())
            self.assertTrue(alias.is_symlink())

    def test_missing_pytest_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'fresh'
            result = self.invoke(p, no_site=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('pytest required', result.stderr)
            self.assertFalse(p.exists())

if __name__ == '__main__':
    unittest.main(verbosity=2)
