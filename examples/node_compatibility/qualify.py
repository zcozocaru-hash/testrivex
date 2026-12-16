"""Run trusted local synthetic Node fixtures; retain reports and exit statuses."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CASES = {'full': (0, 0), 'omit': (0, 1), 'skip': (0, 1), 'fail': (1, 1),
         'duplicate': (0, 1), 'unexpected': (0, 1), 'todo': (0, 3), 'nested': (0, 3)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    out = args.output.absolute()
    # The output is a newly created caller-selected directory, never reused.
    out.mkdir(exist_ok=False)
    env = dict(os.environ)
    env.pop('NODE_OPTIONS', None)
    version = subprocess.run(['node', '--version'], env=env, capture_output=True, timeout=10, check=True, text=True).stdout.strip()
    if version != 'v22.16.0':
        print('unqualified Node version:', version, file=sys.stderr)
        return 2
    summary = []
    for mode, expected in CASES.items():
        env['TRX_NODE_CASE'] = mode
        runner = subprocess.run(['node','--test','--test-reporter=junit',str(HERE/'flat.cjs')], env=env, cwd=HERE, capture_output=True, timeout=20)
        report = out/(mode+'.xml')
        report.write_bytes(runner.stdout)
        (out/(mode+'.runner.stderr')).write_bytes(runner.stderr)
        gate = subprocess.run([sys.executable,str(ROOT/'testrivex_cli.py'),'node-check','--report',str(report),'--contract',str(HERE/'contract.json')], cwd=ROOT, capture_output=True, timeout=20)
        (out/(mode+'.gate.json')).write_bytes(gate.stdout)
        (out/(mode+'.gate.stderr')).write_bytes(gate.stderr)
        actual = (runner.returncode,gate.returncode)
        record = {'mode': mode, 'expected': list(expected), 'actual': list(actual), 'match': actual == expected}
        summary.append(record)
        print(json.dumps(record),flush=True)
    (out/'summary.json').write_text(json.dumps({'node':version,'scenarios':summary},indent=2)+'\n',encoding='utf-8')
    print(f'{sum(r["match"] for r in summary)}/{len(summary)} matched')
    return 0 if all(r['match'] for r in summary) else 1

if __name__ == '__main__':
    sys.exit(main())
