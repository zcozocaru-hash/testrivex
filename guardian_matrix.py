"""Verify explicit CI execution slots using the accepted single-report checker."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

import guardian_check as single

MAX_SLOTS = 64
MAX_ATTEMPTS = 3
MAX_TOTAL_CASES = 50_000
MAX_TOTAL_BYTES = 32 * 1024 * 1024
LANE_PART = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', re.ASCII)
FILE_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,123}\.xml', re.ASCII)
DEVICES = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}
RANK = {'PASS': 0, 'FAIL': 1, 'UNSUPPORTED': 2, 'INVALID': 3, 'LIMIT': 4}


def reject(kind, message, verdict='INVALID'):
    single.reject(kind, message, verdict)


def envelope(obj, field):
    if (not isinstance(obj, dict) or set(obj) != {'schema_version', field}
            or type(obj['schema_version']) is not int or obj['schema_version'] != 1
            or not isinstance(obj[field], list)):
        reject('invalid_matrix_schema', 'expected schema_version 1 and ' + field + ' array only')
    if len(obj[field]) > MAX_SLOTS:
        reject('matrix_slot_limit', 'matrix exceeds lane or report limit', 'LIMIT')
    return obj[field]


def lane_key(value):
    if (not isinstance(value, list) or len(value) != 3
            or any(not isinstance(part, str) or not LANE_PART.fullmatch(part) for part in value)):
        reject('invalid_lane', 'lane requires job, environment and shard identifiers')
    return tuple(value)


def attempt_number(n):
    if type(n) is not int or not 1 <= n <= MAX_ATTEMPTS:
        reject('invalid_attempt', 'attempt must be an integer from 1 to 3')
    return n


def expected_slots(obj):
    slots = {}
    lanes = set()
    expected_cases = 0
    for entry in envelope(obj, 'lanes'):
        if not isinstance(entry, dict) or set(entry) != {'lane', 'attempts', 'tests'}:
            reject('invalid_lane_schema', 'lane requires lane, attempts and tests only')
        key = lane_key(entry['lane'])
        if key in lanes:
            reject('duplicate_lane', 'duplicate contract lane')
        lanes.add(key)
        attempts = attempt_number(entry['attempts'])
        # Use the original inventory rules, without changing accepted semantics.
        inv = entry['tests']
        if not isinstance(inv, list):
            reject('invalid_lane_schema', 'lane tests must be an inventory array')
        tests = single.contract(inv)
        expected_cases += len(tests) * attempts
        if len(slots) + attempts > MAX_SLOTS or expected_cases > MAX_TOTAL_CASES:
            reject('matrix_contract_limit', 'matrix exceeds required slot or expected test execution limit', 'LIMIT')
        canonical = [list(t) for t in sorted(tests)]
        for attempt in range(1, attempts + 1):
            slots[(key, attempt)] = canonical
    if not slots:
        reject('empty_matrix', 'matrix must declare at least one required lane')
    return slots


def filename(value):
    if (not isinstance(value, str) or not FILE_NAME.fullmatch(value)
            or value.split('.')[0].upper() in DEVICES):
        reject('invalid_report_file', 'report file must be a portable flat XML filename')
    return value


def provided_slots(obj, field):
    slots = {}
    filenames = set()
    for entry in envelope(obj, 'reports'):
        if not isinstance(entry, dict) or set(entry) != {'lane', 'attempt', field}:
            reject('invalid_report_schema', 'report requires lane, attempt and ' + field + ' only')
        key = (lane_key(entry['lane']), attempt_number(entry['attempt']))
        if key in slots:
            reject('duplicate_report_slot', 'duplicate evidence slot')
        value = entry[field]
        if field == 'file':
            value = filename(value)
            folded = value.casefold()
            if folded in filenames:
                reject('duplicate_report_file', 'same filename assigned to multiple slots')
            filenames.add(folded)
        elif not isinstance(value, str):
            reject('invalid_report_text', 'report must be UTF-8 text')
        slots[key] = value
    return slots


def file_reader(directory):
    """Trust the selected directory, but reject manifest-controlled path aliases."""
    seen = set()

    def read(name, remaining):
        path = directory / name
        try:
            before = path.lstat()
            if not stat.S_ISREG(before.st_mode):
                reject('invalid_report_file', 'report must be a regular nonsymlink file')
            flags = os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
            fd = os.open(path, flags)
            with os.fdopen(fd, 'rb') as stream:
                after = os.fstat(stream.fileno())
                if not stat.S_ISREG(after.st_mode) or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                    reject('invalid_report_file', 'report identity changed or is not a regular file')
                identity = (after.st_dev, after.st_ino)
                if after.st_ino and identity in seen:
                    reject('duplicate_report_file', 'same file identity assigned to multiple slots')
                if after.st_ino:
                    seen.add(identity)
                limit = min(single.MAX_BYTES, remaining)
                raw = stream.read(limit + 1)
        except FileNotFoundError:
            reject('missing_report_file', 'listed report file is missing', 'FAIL')
        except OSError:
            reject('report_io', 'could not read report file')
        if len(raw) > limit:
            reject('matrix_byte_limit', 'report exceeds per-report or remaining aggregate byte budget', 'LIMIT')
        return raw
    return read


def text_reader(value, remaining):
    if len(value) > min(single.MAX_BYTES, remaining):
        reject('matrix_byte_limit', 'report exceeds per-report or remaining aggregate byte budget', 'LIMIT')
    raw = single.bounded_text(value)
    if len(raw) > remaining:
        reject('matrix_byte_limit', 'report exceeds remaining aggregate byte budget', 'LIMIT')
    return raw


def error_result(exc):
    return {'result': exc.verdict, 'finding_count': 1, 'findings_truncated': False,
            'problems': [{'kind': exc.kind, 'message': str(exc)}]}


def evaluate(contract, manifest, field, reader):
    try:
        expected = expected_slots(contract)
        supplied = provided_slots(manifest, field)
        verdict = 'PASS'
        problems = []
        summaries = []
        count = observed = report_bytes = passed = 0

        def worsen(status):
            nonlocal verdict
            if RANK[status] > RANK[verdict]:
                verdict = status

        def add(key, items, total):
            nonlocal count
            count += total
            remaining = single.MAX_FINDINGS - len(problems)
            for item in items[:remaining]:
                problems.append({**item, 'lane': list(key[0]), 'attempt': key[1]})

        for key in sorted(expected.keys() | supplied.keys()):
            if key not in expected:
                worsen('FAIL')
                add(key, [{'kind': 'unexpected_report'}], 1)
                continue
            summary = {'lane': list(key[0]), 'attempt': key[1], 'expected': len(expected[key])}
            if key not in supplied:
                status = 'FAIL'
                add(key, [{'kind': 'missing_report'}], 1)
            else:
                try:
                    raw = reader(supplied[key], MAX_TOTAL_BYTES - report_bytes)
                    report_bytes += len(raw)
                    try:
                        xml = raw.decode('utf-8')
                    except UnicodeError:
                        reject('invalid_encoding', 'report is not valid UTF-8')
                    result = single.verify(xml, expected[key])
                    status = result['result']
                    cases = result['observed_counts']['tests']
                    observed += cases
                    if observed > MAX_TOTAL_CASES:
                        reject('matrix_case_limit', 'matrix exceeds aggregate observed test entry limit', 'LIMIT')
                    summary['observed_counts'] = result['observed_counts']
                    summary['observed_unique'] = result['observed_unique']
                    add(key, result['problems'], result['finding_count'])
                except single.EvidenceError as exc:
                    if exc.verdict == 'LIMIT':
                        # Bound work immediately. Never return a partial success.
                        return {'result': 'LIMIT', 'finding_count': 1, 'findings_truncated': False,
                                'problems': [{'kind': exc.kind, 'message': str(exc), 'lane': list(key[0]), 'attempt': key[1]}]}
                    status = exc.verdict
                    add(key, [{'kind': exc.kind, 'message': str(exc)}], 1)
            worsen(status)
            if status == 'PASS':
                passed += 1
            summary['result'] = status
            summaries.append(summary)
        return {'result': verdict, 'required_slots': len(expected), 'provided_slots': len(supplied),
                'passed_slots': passed, 'observed_cases': observed, 'report_bytes': report_bytes,
                'slots': summaries, 'finding_count': count, 'findings_truncated': count > len(problems),
                'problems': problems}
    except single.EvidenceError as exc:
        return error_result(exc)


def verify_matrix(contract, manifest):
    """Validate decoded objects containing inline report strings, without file I/O."""
    return evaluate(contract, manifest, 'report', text_reader)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', help='maintainer-controlled matrix contract JSON')
    parser.add_argument('manifest', help='manifest JSON alongside its report files')
    args = parser.parse_args(argv)
    try:
        contract = single.load_inventory(single.read_utf8(args.contract))
        manifest = single.load_inventory(single.read_utf8(args.manifest))
        result = evaluate(contract, manifest, 'file', file_reader(Path(args.manifest).parent))
    except single.EvidenceError as exc:
        result = error_result(exc)
    except OSError:
        result = error_result(single.EvidenceError('INVALID', 'input_io', 'could not read matrix input file'))
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return single.EXIT_CODES[result['result']]


if __name__ == '__main__':
    sys.exit(main())
