"""Check one JUnit report against a maintainer-controlled test contract."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import xml.etree.ElementTree as ET
from xml.parsers import expat

MAX_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 32
MAX_JSON_DEPTH = 32
MAX_NODES = 100_000
MAX_ATTRIBUTES = 32
MAX_CASES = 20_000
MAX_IDENTITY = 512
MAX_FINDINGS = 1_000
COUNTERS = ('tests', 'failures', 'errors', 'skipped')
STATUS = {'failure': 'failures', 'error': 'errors', 'skipped': 'skipped'}
ATTRIBUTES = {
    'testsuites': set(COUNTERS) | {'name', 'time', 'timestamp'},
    'testsuite': set(COUNTERS) | {'name', 'time', 'timestamp', 'hostname', 'id', 'package', 'file'},
    'testcase': {'classname', 'name', 'time', 'file', 'line', 'url'},
    'failure': {'message', 'type'}, 'error': {'message', 'type'},
    'skipped': {'message', 'type'}, 'properties': set(),
    'property': {'name', 'value'}, 'system-out': set(), 'system-err': set(),
}
EXIT_CODES = {'PASS': 0, 'FAIL': 1, 'INVALID': 2, 'UNSUPPORTED': 3, 'LIMIT': 4}


class EvidenceError(ValueError):
    def __init__(self, verdict, kind, message):
        super().__init__(message)
        self.verdict = verdict
        self.kind = kind


def reject(kind, message, verdict='INVALID'):
    raise EvidenceError(verdict, kind, message)


def bounded_text(value):
    if not isinstance(value, str):
        reject('invalid_text', 'expected UTF-8 text')
    if len(value) > MAX_BYTES:
        reject('input_limit', 'input exceeds byte limit', 'LIMIT')
    try:
        raw = value.encode('utf-8')
    except UnicodeError:
        reject('invalid_encoding', 'input is not UTF-8 encodable')
    if len(raw) > MAX_BYTES:
        reject('input_limit', 'input exceeds byte limit', 'LIMIT')
    return raw


def read_utf8(path):
    # Nonblocking open on POSIX prevents FIFO reads; local paths are caller-selected.
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0))
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            reject('invalid_file', 'input must be a regular file')
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        reject('input_limit', 'input exceeds byte limit', 'LIMIT')
    try:
        # Preserve the exact Unicode stream; the format parser owns BOM handling.
        return data.decode('utf-8')
    except UnicodeError:
        reject('invalid_encoding', 'input is not valid UTF-8')


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            reject('duplicate_json_key', 'duplicate JSON field')
        result[key] = value
    return result


def invalid_constant(_):
    reject('invalid_json_constant', 'nonfinite JSON constant')


def load_inventory(text):
    bounded_text(text)
    # JSON accepts one optional leading BOM; XML delegates this to Expat.
    if text.startswith('\ufeff'):
        text = text[1:]
    # Bound nesting before decoding; braces inside JSON strings are not structural.
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in '[{':
            depth += 1
            if depth > MAX_JSON_DEPTH:
                reject('json_depth', 'JSON nesting exceeds depth limit', 'LIMIT')
        elif char in ']}':
            depth -= 1
            if depth < 0:
                reject('invalid_json', 'malformed JSON')
    try:
        return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant)
    except RecursionError:
        reject('json_depth', 'JSON nesting exceeds parser capacity', 'LIMIT')
    except EvidenceError:
        raise
    except ValueError:
        reject('invalid_json', 'malformed or unsupported JSON number')


def identity(parts):
    if not isinstance(parts, (list, tuple)) or len(parts) != 2 or any(not isinstance(s, str) or not s.strip() for s in parts):
        reject('invalid_identity', 'test identity requires nonblank classname and name')
    for part in parts:
        if len(part) > MAX_IDENTITY:
            reject('identity_limit', 'test identity exceeds character limit', 'LIMIT')
        try:
            part.encode('utf-8')
        except UnicodeError:
            reject('invalid_identity', 'test identity is not UTF-8 encodable')
        if any(not (c in '\t\n\r' or 0x20 <= ord(c) <= 0xD7FF
                    or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF) for c in part):
            reject('invalid_identity', 'test identity contains a forbidden XML 1.0 character')
    return tuple(parts)


def contract(inventory):
    if isinstance(inventory, dict):
        if set(inventory) != {'schema_version', 'tests'} or type(inventory['schema_version']) is not int or inventory['schema_version'] != 1:
            reject('invalid_contract', 'expected schema_version 1 and tests only')
        inventory = inventory['tests']
    if not isinstance(inventory, list) or not inventory:
        reject('invalid_contract', 'expected nonempty test inventory')
    if len(inventory) > MAX_CASES:
        reject('inventory_limit', 'inventory exceeds test limit', 'LIMIT')
    expected = set()
    for item in inventory:
        if not isinstance(item, list):
            reject('invalid_identity', 'inventory identity must be a JSON array')
        key = identity(item)
        if key in expected:
            reject('duplicate_inventory', 'duplicate inventory identity')
        expected.add(key)
    return expected


def parse_report(report):
    raw = bounded_text(report)
    # XML 1.0 forbids NUL. Reject before Expat can auto-detect UTF-16
    # from a NUL-interleaved byte pattern despite the UTF-8 declaration.
    if b'\x00' in raw:
        reject('invalid_encoding', 'NUL characters are forbidden in UTF-8 XML')
    parser = expat.ParserCreate(encoding='UTF-8', namespace_separator='}')
    builder = ET.TreeBuilder()
    depth = nodes = pending_namespaces = 0

    def namespace_decl(prefix, uri):
        nonlocal pending_namespaces
        pending_namespaces += 1
        if pending_namespaces > MAX_ATTRIBUTES:
            reject('xml_limit', 'XML attribute limit exceeded', 'LIMIT')

    def start(tag, attrs):
        nonlocal depth, nodes, pending_namespaces
        depth += 1
        nodes += 1
        if depth > MAX_DEPTH or nodes > MAX_NODES or len(attrs) + pending_namespaces > MAX_ATTRIBUTES:
            reject('xml_limit', 'XML depth, node or attribute limit exceeded', 'LIMIT')
        pending_namespaces = 0
        if '}' in tag or any('}' in a for a in attrs):
            reject('xml_namespace', 'namespaced XML is not supported', 'UNSUPPORTED')
        builder.start(tag, attrs)

    def end(tag):
        nonlocal depth
        builder.end(tag)
        depth -= 1

    def declaration(version, encoding, standalone):
        if version != '1.0' or (encoding and encoding.lower() not in {'utf-8', 'utf8'}):
            reject('xml_declaration', 'only XML 1.0 UTF-8 is supported', 'UNSUPPORTED')

    def dtd(*args):
        reject('xml_dtd', 'DTD and entity declarations are forbidden')

    def processing_instruction(target, data):
        reject('xml_processing_instruction', 'XML processing instructions are not supported', 'UNSUPPORTED')

    parser.ProcessingInstructionHandler = processing_instruction
    parser.StartNamespaceDeclHandler = namespace_decl
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = builder.data
    parser.XmlDeclHandler = declaration
    parser.StartDoctypeDeclHandler = dtd
    parser.EntityDeclHandler = dtd
    parser.ExternalEntityRefHandler = dtd
    try:
        parser.Parse(raw, True)
    except expat.ExpatError:
        reject('malformed_xml', 'malformed XML')
    return builder.close()


def validate_element(node, children, allow_text=False):
    if node.tag not in ATTRIBUTES:
        reject('unknown_element', 'unsupported XML element', 'UNSUPPORTED')
    if set(node.attrib) - ATTRIBUTES[node.tag]:
        reject('unknown_attribute', 'unsupported XML attribute', 'UNSUPPORTED')
    if not allow_text and node.text and node.text.strip(' \t\r\n'):
        reject('unexpected_text', 'unexpected structural text', 'UNSUPPORTED')
    for child in node:
        if child.tag not in children:
            if child.tag in ATTRIBUTES:
                reject('misplaced_element', 'misplaced known XML element')
            reject('unknown_element', 'unsupported XML element', 'UNSUPPORTED')
        if not allow_text and child.tail and child.tail.strip(' \t\r\n'):
            reject('unexpected_text', 'unexpected structural text', 'UNSUPPORTED')


def metadata(node):
    if node.tag == 'properties':
        validate_element(node, {'property'})
        for child in node:
            validate_element(child, set(), allow_text=True)
    else:
        validate_element(node, set(), allow_text=True)


def verify(report, inventory):
    expected = contract(inventory)
    root = parse_report(report)
    if root.tag not in {'testsuite', 'testsuites'}:
        reject('unknown_root', 'unsupported XML root', 'UNSUPPORTED')
    seen = set()
    cases = finding_count = 0
    problems = []

    def finding(item):
        nonlocal finding_count
        finding_count += 1
        if len(problems) < MAX_FINDINGS:
            problems.append(item)

    def visit_case(node):
        nonlocal cases
        cases += 1
        if cases > MAX_CASES:
            reject('case_limit', 'report exceeds test entry limit', 'LIMIT')
        validate_element(node, set(STATUS) | {'properties', 'system-out', 'system-err'})
        key = identity([node.get('classname', ''), node.get('name', '')])
        statuses = set()
        for child in node:
            metadata(child)
            if child.tag in STATUS:
                statuses.add(child.tag)
        if len(statuses) > 1:
            reject('contradictory_status', 'testcase contains conflicting statuses')
        if key in seen:
            finding({'kind': 'duplicate', 'test': list(key)})
        seen.add(key)
        counts = dict.fromkeys(COUNTERS, 0)
        counts['tests'] = 1
        if statuses:
            status = next(iter(statuses))
            counts[STATUS[status]] = 1
            finding({'kind': 'nonpassing', 'test': list(key), 'statuses': [status]})
        return counts

    def visit_suite(node, scope):
        allowed = {'testsuite', 'properties', 'system-out', 'system-err'}
        if node.tag == 'testsuite':
            allowed.add('testcase')
        validate_element(node, allowed)
        counts = dict.fromkeys(COUNTERS, 0)
        suite_index = 0
        for child in node:
            if child.tag == 'testsuite':
                suite_index += 1
                child_counts = visit_suite(child, scope + '/testsuite[' + str(suite_index) + ']')
            elif child.tag == 'testcase':
                child_counts = visit_case(child)
            else:
                metadata(child)
                continue
            for counter in COUNTERS:
                counts[counter] += child_counts[counter]
        for counter in COUNTERS:
            if counter in node.attrib:
                raw = node.attrib[counter]
                if re.fullmatch(r'[0-9]{1,9}', raw) is None:
                    reject('invalid_counter', 'counter must be 1–9 ASCII decimal digits')
                declared = int(raw)
                if declared != counts[counter]:
                    finding({'kind': 'counter_mismatch', 'scope': scope, 'counter': counter, 'declared': declared, 'observed': counts[counter]})
        return counts

    observed = visit_suite(root, '/' + root.tag + '[1]')
    for key in sorted(expected - seen):
        finding({'kind': 'missing', 'test': list(key)})
    for key in sorted(seen - expected):
        finding({'kind': 'unexpected', 'test': list(key)})
    return {'result': 'FAIL' if finding_count else 'PASS', 'expected': len(expected),
            'observed_unique': len(seen), 'observed_counts': observed,
            'finding_count': finding_count, 'findings_truncated': finding_count > len(problems),
            'problems': problems}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report', help='UTF-8 JUnit XML report')
    p.add_argument('inventory', help='JSON test contract')
    args = p.parse_args(argv)
    try:
        result = verify(read_utf8(args.report), load_inventory(read_utf8(args.inventory)))
    except EvidenceError as exc:
        result = {'result': exc.verdict, 'problems': [{'kind': exc.kind, 'message': str(exc)}]}
    except OSError:
        result = {'result': 'INVALID', 'problems': [{'kind': 'input_io', 'message': 'could not read input file'}]}
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return EXIT_CODES[result['result']]


if __name__ == '__main__':
    sys.exit(main())
