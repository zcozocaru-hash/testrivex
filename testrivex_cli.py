"""Unified local CLI for the existing Testrivex evidence-verification engines."""
import argparse
import json
import platform
import sys
from pathlib import Path

import guardian_check as single
import guardian_matrix as matrix
import guardian_regression as regression
import guardian_ci as ci
import guardian_assertions as assertions
import guardian_benchmark as benchmark
import testrivex_node as node
import testrivex_report as report

FORWARD = {'matrix': matrix.main, 'diff': regression.main, 'ci': ci.main,
           'assertions': assertions.main, 'benchmark': benchmark.main, 'node-check': node.main, 'report': report.main}


def draft_inventory(report: str) -> tuple[dict, dict]:
    """Build a *proposal* from one report snapshot, never an approved contract."""
    root = single.parse_report(report)
    if root.tag not in {'testsuite', 'testsuites'}:
        single.reject('unknown_root', 'unsupported XML root', 'UNSUPPORTED')
    keys = set()
    for count, node in enumerate(root.iter('testcase'), 1):
        if count > single.MAX_CASES:
            single.reject('case_limit', 'report exceeds test entry limit', 'LIMIT')
        keys.add(single.identity([node.get('classname', ''), node.get('name', '')]))
    if not keys:
        # Let the accepted validator reject malformed/unsupported structure first.
        single.verify(report, [['draft-validation', 'empty-inventory-sentinel']])
        single.reject('invalid_contract', 'cannot propose an empty inventory')
    draft = {'schema_version': 1, 'tests': [list(key) for key in sorted(keys)]}
    return draft, single.verify(report, draft)


def init_command(argv):
    parser = argparse.ArgumentParser(prog='testrivex init', description='Write an unapproved draft inventory from a conforming report. Review it independently.')
    parser.add_argument('--report', required=True, help='local UTF-8 JUnit XML report')
    parser.add_argument('--output', required=True, help='new draft JSON path; existing paths are refused')
    args = parser.parse_args(argv)
    try:
        draft, result = draft_inventory(single.read_utf8(args.report))
        if result['result'] != 'PASS':
            print(json.dumps(result, indent=2, ensure_ascii=True))
            return single.EXIT_CODES[result['result']]
        payload = json.dumps(draft, ensure_ascii=False, separators=(',', ':')) + '\n'
        # The generated contract itself must satisfy the accepted reader's limits.
        single.contract(single.load_inventory(payload))
        # Exclusive creation protects existing files and dangling symlinks.
        with Path(args.output).open('xb') as stream:
            stream.write(payload.encode('utf-8'))
    except single.EvidenceError as exc:
        result = {'result': exc.verdict, 'problems': [{'kind': exc.kind, 'message': str(exc)}]}
        print(json.dumps(result, ensure_ascii=True))
        return single.EXIT_CODES[exc.verdict]
    except OSError:
        print(json.dumps({'result': 'INVALID', 'problems': [{'kind': 'input_output_io', 'message': 'could not read report or create new draft file'}]}))
        return 2
    print('Review this draft independently before approving any baseline; a report does not establish required tests or authentic execution.', file=sys.stderr)
    print(json.dumps({'result': 'DRAFT', 'tests': len(draft['tests'])}))
    return 0


def check_command(argv):
    parser = argparse.ArgumentParser(prog='testrivex check', description='Verify supplied evidence against an independently maintained contract.')
    parser.add_argument('--report', required=True)
    parser.add_argument('--contract', required=True)
    args = parser.parse_args(argv)
    return single.main(['--', args.report, args.contract])


def doctor_command(argv):
    parser = argparse.ArgumentParser(prog='testrivex doctor', description='Display local environment information, not qualification.')
    parser.parse_args(argv)
    print(json.dumps({'python': platform.python_version(), 'system': platform.system(),
                      'machine': platform.machine(), 'qualification': 'NOT_VERIFIED',
                      'declared_python_range': '>=3.13,<3.14',
                      'historically_qualified': 'Linux x86-64, Python 3.13.5'}, ensure_ascii=True))
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog='testrivex', description=__doc__,
        epilog='PASS means evidence conforms, not that execution was authenticated. Use COMMAND --help for command options.')
    parser.add_argument('command', choices=['doctor', 'init', 'check', *FORWARD],
                        help='inspect environment, draft inventory, verify evidence, or use an existing tool')
    if not args or args[0] in {'-h', '--help'}:
        parser.print_help()
        return 0 if args else 2
    name = parser.parse_args(args[:1]).command
    handlers = {'doctor': doctor_command, 'init': init_command, 'check': check_command, **FORWARD}
    return handlers[name](args[1:])


if __name__ == '__main__':
    sys.exit(main())
