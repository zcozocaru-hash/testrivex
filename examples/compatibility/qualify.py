"""Controlled compatibility probes. Not independent execution authentication."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PYTEST_SOURCE = '''import os
import pytest
MODE = os.environ["TRX_COMPAT_MODE"]

def test_alpha():
    assert 2 + 2 == 4

@pytest.fixture
def setup_beta():
    if MODE == "setup_error":
        raise RuntimeError("controlled setup error")

@pytest.mark.xfail(condition=MODE in ("xfail", "xpass"), reason="controlled", strict=True)
def test_beta(setup_beta):
    if MODE == "skip":
        pytest.skip("controlled")
    assert MODE not in ("fail", "xfail")
'''
NODE_SOURCE = '''const {test} = require('node:test');
const assert = require('node:assert/strict');
test('alpha', () => assert.equal(2+2,4));
test('beta', {skip: process.env.TRX_COMPAT_MODE === 'skip'}, () => {
  assert.notEqual(process.env.TRX_COMPAT_MODE, 'fail');
});
'''
# Independently specified expected identities and outcomes; never derive the contract from XML.
PYTEST_CASES = (
    ('full', 0, 0, None, None),
    ('deselected', 0, 1, 'missing', None),
    ('skip', 0, 1, 'nonpassing', 'skipped'),
    ('fail', 1, 1, 'nonpassing', 'failure'),
    ('setup_error', 1, 1, 'nonpassing', 'error'),
    ('xfail', 0, 1, 'nonpassing', 'skipped'),
    ('xpass', 1, 1, 'nonpassing', 'failure'),
)


def invoke(cmd, cwd, env, log):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=30)
    log.with_suffix('.stdout').write_bytes(p.stdout)
    log.with_suffix('.stderr').write_bytes(p.stderr)
    return p


def verify(report, contract, cwd, env, log):
    return invoke([sys.executable, str(ROOT/'guardian_check.py'), str(report), str(contract)], cwd, env, log)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--skip-node', action='store_true', help='explicitly leave Node controls untested')
    parser.add_argument('--family', choices=['xunit1', 'xunit2', 'both', 'none'], default='both', help='select pytest probe batch; none runs only Node controls')
    args = parser.parse_args(argv)
    if args.family == 'none' and args.skip_node:
        parser.error('at least one probe batch is required')
    if args.output.exists() or args.output.is_symlink():
        parser.error('output directory already exists')
    out = args.output.absolute()
    if out.exists() or out.is_symlink():
        parser.error('output directory already exists')
    try:
        import pytest
    except ImportError:
        parser.error('pytest required for this optional qualification')
    node = shutil.which('node')
    if not node and not args.skip_node:
        parser.error('node required for controls; use --skip-node to mark them untested')
    out.mkdir(parents=False, exist_ok=False)
    env = os.environ.copy()
    env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    env.pop('PYTEST_ADDOPTS', None)
    env.pop('PYTEST_PLUGINS', None)
    (out/'test_compat.py').write_text(PYTEST_SOURCE, encoding='utf-8')
    contract = out/'pytest-contract.json'
    contract.write_text(json.dumps({'schema_version':1,'tests':[['test_compat','test_alpha'],['test_compat','test_beta']]}), encoding='utf-8')
    rows = []
    families = ('xunit1', 'xunit2') if args.family == 'both' else (() if args.family == 'none' else (args.family,))
    for family in families:
        for mode, runner_exit, gate_exit, kind, status in PYTEST_CASES:
            name = f'{family}-{mode}'
            report = out/(name+'.xml')
            env['TRX_COMPAT_MODE'] = mode
            cmd = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-o', f'junit_family={family}', f'--junitxml={report}', 'test_compat.py']
            if mode == 'deselected':
                cmd.extend(['-k', 'test_alpha'])
            run = invoke(cmd, out, env, out/(name+'-runner'))
            gate = verify(report, contract, out, env, out/(name+'-gate'))
            result = json.loads(gate.stdout)
            expected_problems = [] if kind is None else [(kind, ['test_compat','test_beta'], [status] if status else None)]
            observed_problems = [(x['kind'], x.get('test'), x.get('statuses')) for x in result.get('problems', [])]
            ok = (run.returncode == runner_exit and gate.returncode == gate_exit and result.get('result') == ('PASS' if gate_exit == 0 else 'FAIL') and observed_problems == expected_problems and result.get('finding_count') == len(expected_problems) and result.get('observed_unique') == (1 if mode == 'deselected' else 2))
            rows.append(dict(case=name, runner_exit=run.returncode, gate_exit=gate.returncode, expected_runner_exit=runner_exit, expected_gate_exit=gate_exit, verdict=result.get('result'), problems=result.get('problems'), matched=ok, command=cmd))
            print(f'{name}: runner={run.returncode} gate={gate.returncode} {"MATCH" if ok else "MISMATCH"}', flush=True)
    # Node 22.16.0 emits testcase directly beneath testsuites; rejected by strict validator.
    if not args.skip_node:
        (out/'node-compat.cjs').write_text(NODE_SOURCE, encoding='utf-8')
        nc = out/'node-contract.json'
        nc.write_text(json.dumps({'schema_version':1,'tests':[['test','alpha'],['test','beta']]}), encoding='utf-8')
        for mode, expected_runner in [('full',0),('skip',0),('fail',1)]:
            name = 'node-'+mode
            env['TRX_COMPAT_MODE'] = mode
            cmd = [node, '--test', '--test-reporter=junit', 'node-compat.cjs']
            run = invoke(cmd, out, env, out/(name+'-runner'))
            report = out/(name+'.xml')
            report.write_bytes(run.stdout)
            gate = verify(report, nc, out, env, out/(name+'-gate'))
            result = json.loads(gate.stdout)
            ok = run.returncode == expected_runner and gate.returncode == 2 and result.get('result') == 'INVALID' and result.get('problems',[{}])[0].get('kind') == 'misplaced_element'
            rows.append(dict(case=name, runner_exit=run.returncode, gate_exit=gate.returncode, expected_runner_exit=expected_runner, expected_gate_exit=2, verdict=result.get('result'), problems=result.get('problems'), matched=ok, command=cmd))
            print(f'{name}: runner={run.returncode} gate={gate.returncode} {"MATCH" if ok else "MISMATCH"}', flush=True)
    summary = {'python':sys.version, 'pytest':pytest.__version__, 'node_untested':args.skip_node, 'pytest_families':list(families), 'cases':rows}
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(f'{sum(x["matched"] for x in rows)}/{len(rows)} matched; Node untested={args.skip_node}')
    return 0 if all(x['matched'] for x in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
