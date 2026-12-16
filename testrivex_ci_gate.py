"""Source-only CI integration: require both runner success and reviewed evidence."""
import os
import sys

import guardian_ci
import guardian_check


def main() -> int:
    if sys.version_info[:2] != (3, 13):
        print('Overall gate: INVALID (requires Python 3.13.x)')
        return 2
    baseline, candidate, evidence, as_of, mode, outcome = (
        os.environ.get('TRX_' + key, '') for key in
        ('BASELINE', 'CANDIDATE', 'EVIDENCE', 'AS_OF', 'MODE', 'RUNNER_OUTCOME'))
    if (not all((baseline, candidate, evidence, as_of)) or
            mode not in ('single', 'matrix') or
            outcome not in ('success', 'failure', 'cancelled', 'skipped')):
        print('Overall gate: INVALID (missing or invalid input)')
        return 2
    result = guardian_ci.run(baseline, candidate, evidence, as_of, mode,
                             os.environ.get('TRX_APPROVALS') or None)
    code = guardian_check.EXIT_CODES[result['result']]
    print(guardian_ci.markdown(result))
    print('Runner outcome: ' + outcome)
    verdict = result['result'] if code else ('PASS' if outcome == 'success' else 'FAIL')
    print('Overall gate: ' + verdict)
    return code or (0 if outcome == 'success' else 1)


if __name__ == '__main__':
    sys.exit(main())
