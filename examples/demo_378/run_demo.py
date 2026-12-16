"""Controlled synthetic demonstration, not proof of execution authenticity."""
import argparse
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / 'guardian_check.py'
OPS = ('subtotal', 'discount', 'refund')


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + '\n', encoding='utf-8')


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(output):
    if importlib.util.find_spec('pytest') is None:
        raise RuntimeError('pytest required; install it separately in a trusted environment')
    # Atomic creation: never overwrite a file, directory, or symlink.
    try:
        output.mkdir(parents=False, exist_ok=False)
    except FileExistsError as exc:
        raise RuntimeError('output already exists; choose a new directory') from exc
    project = output / 'shop'
    project.mkdir()
    for name in ('shop.py', 'test_shop.py'):
        shutil.copyfile(HERE / name, project / name)
    config = project / 'pytest.ini'
    config.write_text('[pytest]\njunit_family = xunit2\n', encoding='utf-8')
    contract = {'schema_version': 1, 'tests': [['test_shop', f'test_{op}[case{i:03d}]'] for op in OPS for i in range(1, 127)]}
    inventory = output / 'expected_contract.json'
    write_json(inventory, contract)
    rows = []

    def verify(label, executed, pytest_exit, claimed, expected_exit, expected_kinds, synthetic=False):
        report = output / f'{label}.xml'
        p = subprocess.run([sys.executable, str(ENGINE), str(report), str(inventory)], capture_output=True, text=True, timeout=30)
        (output / f'{label}.testrivex.json').write_text(p.stdout, encoding='utf-8')
        (output / f'{label}.testrivex.stderr.txt').write_text(p.stderr, encoding='utf-8')
        data = json.loads(p.stdout)
        kinds = dict(Counter(item['kind'] for item in data['problems']))
        require(p.returncode == expected_exit and data['result'] == ('PASS' if expected_exit == 0 else 'FAIL') and not p.stderr, f'{label}: unexpected verifier result')
        require(kinds == expected_kinds and data['finding_count'] == sum(expected_kinds.values()), f'{label}: unexpected findings')
        rows.append({'scenario': label, 'synthetic': synthetic, 'claimed_passes': claimed, 'actual_passing_test_bodies': executed, 'pytest_exit': pytest_exit, 'testrivex_exit': p.returncode, 'verdict': data['result'], 'observed_counts': data['observed_counts'], 'finding_count': data['finding_count'], 'finding_kinds': kinds})

    for label, limit, skip, exit_code, kinds in (
        ('01_complete', 126, 0, 0, {}), ('02_omitted', 100, 0, 1, {'missing': 78}), ('03_skipped', 126, 4, 1, {'nonpassing': 12})
    ):
        marker = output / f'{label}.executed.txt'
        marker.write_text('', encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if not k.startswith('PYTEST_') and k != 'PYTHONPATH'}
        env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONDONTWRITEBYTECODE='1', CASE_LIMIT=str(limit), SKIP_TAIL=str(skip), EXECUTION_LOG=str(marker))
        argv = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-c', str(config), '--confcutdir', str(project), f'--junitxml={output / (label + ".xml")}', 'test_shop.py']
        p = subprocess.run(argv, cwd=project, env=env, capture_output=True, text=True, timeout=30)
        (output / f'{label}.pytest.log').write_text(f'Exit: {p.returncode}\n{p.stdout}\n{p.stderr}', encoding='utf-8')
        executed = marker.read_text(encoding='utf-8').splitlines()
        expected = {f'test_{op}[case{i:03d}]' for op in OPS for i in range(1, limit-skip+1)}
        require(p.returncode == 0 and len(executed) == len(expected) and set(executed) == expected, f'{label}: runner or execution-marker mismatch')
        verify(label, len(executed), p.returncode, len(executed), exit_code, kinds)

    tree = ET.parse(output / '02_omitted.xml')
    # Change only the actual suite counter, not testcase identities.
    suites = list(tree.iter('testsuite'))
    require(len(suites) == 1, 'unexpected pytest suite layout')
    suites[0].set('tests', '378')
    tree.write(output / '04_false_count_378.xml', encoding='utf-8', xml_declaration=True)
    verify('04_false_count_378', 300, 0, 378, 1, {'missing': 78, 'counter_mismatch': 1}, True)
    suite = ET.Element('testsuite', tests='378', failures='0', errors='0', skipped='0')
    for cls, name in contract['tests']:
        ET.SubElement(suite, 'testcase', classname=cls, name=name)
    ET.ElementTree(suite).write(output / '05_fabricated_all_378.xml', encoding='utf-8', xml_declaration=True)
    verify('05_fabricated_all_378', 0, None, 378, 0, {}, True)
    write_json(output / 'summary.json', rows)
    print(json.dumps(rows, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='new directory under an existing trusted parent')
    args = parser.parse_args()
    try:
        # abspath preserves a final symlink so mkdir rejects it.
        run(Path(os.path.abspath(args.output)))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f'Demo failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
