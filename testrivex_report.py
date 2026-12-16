"""Readable local presentation of a fresh, bounded evidence verification."""
import argparse
import html
import json
from pathlib import Path
import sys

import guardian_check as single
import guardian_ci as ci
import guardian_matrix as matrix
import testrivex_node as node

MODES = ('single', 'matrix', 'node', 'ci-single', 'ci-matrix')
DISCLAIMER = ('PASS means supplied evidence conforms. This report does not authenticate execution, '
              'prove freshness, coverage or correctness; runner outcome must be checked separately.')
ACTIONS = {
    'missing': 'Restore the required test and regenerate evidence against the reviewed contract.',
    'unexpected': 'Review the extra identity; update the contract only after independent approval.',
    'duplicate': 'Check for duplicate test identities or repeated report entries.',
    'nonpassing': 'Investigate the failing, erroneous or skipped test and rerun it.',
    'counter_mismatch': 'Regenerate the report; reconcile declared counters with explicit entries.',
    'missing_report': 'Restore the required job, environment, shard and attempt report.',
    'unexpected_report': 'Review the unexpected slot and the independently maintained matrix contract.',
    'unapproved_removal': 'Restore the required test or obtain an exact reviewed removal/rename approval.',
    'expired_approval': 'Review the expired approval using the trusted evaluation date.',
    'unused_approval': 'Review or remove the unused approval.',
    'invalid_rename_target': 'Review the exact approved rename target.',
}
METRICS = (
    ('expected', 'Required identities'), ('observed_unique', 'Observed unique identities'),
    ('required_slots', 'Required slots'), ('provided_slots', 'Provided slots'),
    ('passed_slots', 'Passed slots'), ('observed_cases', 'Observed test entries'),
    ('report_bytes', 'Report bytes'), ('baseline_count', 'Baseline identities'),
    ('candidate_count', 'Candidate identities'), ('removed', 'Removed identities'),
    ('added', 'Added identities'), ('approved', 'Approved changes'),
)


def evaluate(args: argparse.Namespace) -> dict:
    """Delegate to accepted APIs. Never consume a user-supplied claimed verdict."""
    if args.mode.startswith('ci-'):
        return ci.run(args.baseline, args.contract, args.evidence, args.as_of,
                      args.mode[3:], args.approvals)
    try:
        if args.mode == 'matrix':
            contract = single.load_inventory(single.read_utf8(args.contract))
            manifest = single.load_inventory(single.read_utf8(args.evidence))
            return matrix.evaluate(contract, manifest, 'file', matrix.file_reader(Path(args.evidence).parent))
        verifier = node.verify if args.mode == 'node' else single.verify
        return verifier(single.read_utf8(args.evidence), single.load_inventory(single.read_utf8(args.contract)))
    except single.EvidenceError as exc:
        return {'result': exc.verdict, 'problems': [{'kind': exc.kind, 'message': str(exc)}]}
    except OSError:
        return {'result': 'INVALID', 'problems': [{'kind': 'input_io', 'message': 'could not read local input file'}]}


def safe_record(value) -> str:
    """ASCII JSON makes controls, bidi characters and embedded newlines literal."""
    return json.dumps(value, ensure_ascii=True, sort_keys=True)


def section(result: dict, name: str) -> list[str]:
    lines = [f'{name}: {result["result"]}']
    metrics = [f'{label}: {result[key]}' for key, label in METRICS if key in result]
    lines.extend(metrics or ['Test or slot counts: not evaluated'])
    if 'observed_counts' in result:
        lines.append('Observed counters: ' + safe_record(result['observed_counts']))
    if 'node_declared_counts' in result:
        lines.append('Node reporter counters: ' + safe_record(result['node_declared_counts']))
    if 'slots' in result:
        lines.append('Execution slots:')
        lines.extend('  ' + safe_record(slot) for slot in result['slots'])
    problems = result.get('problems', [])
    count = result.get('finding_count', len(problems))
    lines.append(f'Findings: {count} (showing {len(problems)})')
    for problem in problems:
        lines.append('  - ' + safe_record(problem))
        lines.append('    Action: ' + ACTIONS.get(problem['kind'],
                     'Review the finding and supported input rules; regenerate evidence if needed.'))
    if result.get('findings_truncated', False):
        lines.append(f'{count - len(problems)} additional finding(s) not listed (engine limit).')
    return lines


def sections(result: dict) -> list[tuple[str, list[str]]]:
    if 'checks' in result:
        return [(name, section(result['checks'][key], name))
                for key, name in [('regression', 'Regression'), ('execution', 'Execution')]]
    return [('Evidence', section(result, 'Evidence'))]


def render_text(result: dict, mode: str) -> str:
    lines = ['Testrivex verification report', 'Mode: ' + mode, 'Verdict: ' + result['result'], '']
    for _, block in sections(result):
        lines.extend(block + [''])
    lines.append(DISCLAIMER)
    return '\n'.join(lines) + '\n'


CSS = '''body{margin:0;background:#f4f6f8;color:#17212e;font:16px/1.55 system-ui,sans-serif}
main{max-width:1000px;margin:auto;padding:24px}header,section{background:white;border:1px solid #d8dee7;border-radius:10px;padding:20px;margin:0 0 16px}h1,h2,p{margin:0 0 12px}h1{font-size:1.7rem}h2{font-size:1.2rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:0;font:0.9rem/1.6 ui-monospace,monospace} .verdict{font-weight:700;font-size:1.3rem}.pass{color:#17643a}.fail{color:#a12323}.rejected{color:#81500b}footer{padding:8px;color:#374151}'''


def render_html(result: dict, mode: str) -> str:
    esc = html.escape
    verdict = result['result']
    style = 'pass' if verdict == 'PASS' else 'fail' if verdict == 'FAIL' else 'rejected'
    blocks = ''.join('<section><h2>' + esc(name) + '</h2><pre>' + esc('\n'.join(block)) + '</pre></section>'
                     for name, block in sections(result))
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<title>Testrivex verification report</title><style>' + CSS + '</style></head><body><main>'
            '<header><h1>Testrivex verification report</h1><p>Mode: ' + esc(mode) + '</p>'
            '<p class="verdict ' + style + '">Verdict: ' + esc(verdict) + '</p></header>'
            + blocks + '<footer>' + esc(DISCLAIMER) + '</footer></main></body></html>\n')


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='testrivex report', description=__doc__)
    parser.add_argument('--mode', choices=MODES, default='single')
    parser.add_argument('--evidence', required=True, help='local report XML or matrix manifest JSON')
    parser.add_argument('--contract', required=True, help='reviewed inventory or candidate contract')
    parser.add_argument('--baseline', help='independently reviewed baseline (CI modes only)')
    parser.add_argument('--as-of', help='trusted evaluation date (CI modes only)')
    parser.add_argument('--approvals', help='reviewed approval file (CI modes only)')
    parser.add_argument('--html', help='optional new local HTML path; existing paths refused')
    args = parser.parse_args(argv)
    if args.mode.startswith('ci-'):
        if not args.baseline or not args.as_of:
            parser.error('CI modes require --baseline and --as-of')
    elif any(value is not None for value in (args.baseline, args.as_of, args.approvals)):
        parser.error('baseline, as-of and approvals require a CI mode')
    result = evaluate(args)
    code = single.EXIT_CODES[result['result']]
    print(render_text(result, args.mode), end='')
    if args.html is not None:
        try:
            # Exclusive creation also refuses dangling symlinks. No auto-opening.
            with Path(args.html).open('xb') as output:
                output.write(render_html(result, args.mode).encode('utf-8'))
        except OSError:
            print('HTML output failed: use a new writable local path. A partial new file may remain.', file=sys.stderr)
            return code or 2
    return code


if __name__ == '__main__':
    sys.exit(main())
