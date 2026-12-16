"""Opt-in verification for a strictly bounded flat Node.js JUnit dialect.

Qualified against the built-in Node 22.16.0 reporter, not arbitrary JUnit.
No report authenticity or original test-name fidelity is inferred.
"""
import argparse
import json
import re
import xml.etree.ElementTree as ET
from xml.parsers import expat

import guardian_check as single

DIALECT = 'node-junit-flat-v1'
FIELDS = ('tests', 'suites', 'pass', 'fail', 'cancelled', 'skipped', 'todo', 'duration_ms')


def unsupported(message):
    single.reject('node_dialect', message, 'UNSUPPORTED')


def summary_comments(report):
    # Called only after the identical input passed the bounded, DTD-free parser.
    # That parser deliberately discards comments; here comments are evidence.
    parser = expat.ParserCreate(encoding='UTF-8', namespace_separator='}')
    depth = 0
    comments = []

    def start(tag, attrs):
        nonlocal depth
        if comments:
            unsupported('elements after Node summary comments')
        depth += 1

    def end(tag):
        nonlocal depth
        depth -= 1

    def comment(value):
        if depth != 1:
            unsupported('only root summary comments are supported')
        match = re.fullmatch(r' ([a-z_]+) ([0-9]+(?:\.[0-9]+)?) ', value)
        if not match or match[1] not in FIELDS:
            unsupported('unexpected Node diagnostic comment')
        key, raw = match.groups()
        if any(key == k for k, _ in comments):
            single.reject('node_summary', 'duplicate summary counter')
        if key != 'duration_ms' and not re.fullmatch(r'[0-9]{1,9}', raw):
            single.reject('node_summary', 'invalid summary counter')
        comments.append((key, raw))

    def dtd(*args):
        single.reject('xml_dtd', 'DTD and entity declarations are forbidden')

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CommentHandler = comment
    parser.StartDoctypeDeclHandler = dtd
    parser.EntityDeclHandler = dtd
    parser.ExternalEntityRefHandler = dtd
    try:
        parser.Parse(report.encode('utf-8'), True)
    except expat.ExpatError:
        single.reject('malformed_xml', 'malformed XML')
    if tuple(k for k, _ in comments) != FIELDS:
        single.reject('node_summary', 'missing or out-of-order summary counters')
    return {k: int(v) for k, v in comments if k != 'duration_ms'}


def verify(report, inventory):
    """Verify the report against a separate contract; no automatic normalization."""
    single.contract(inventory)
    root = single.parse_report(report)
    if root.tag != 'testsuites' or root.attrib:
        unsupported('expected attribute-free testsuites root')
    if (root.text or '').strip(' \t\r\n'):
        unsupported('unexpected root text')
    counters = summary_comments(report)
    if any(counters[k] for k in ('suites', 'todo', 'cancelled')):
        unsupported('nested suites, todo and cancelled tests are not qualified')
    observed = dict.fromkeys(('tests', 'pass', 'fail', 'skipped'), 0)
    normalized = ET.Element('testsuite')
    for node in root:
        if node.tag != 'testcase':
            unsupported('only direct flat testcase elements are supported')
        if (node.tail or '').strip(' \t\r\n') or (node.text or '').strip(' \t\r\n'):
            unsupported('unexpected testcase structural text')
        observed['tests'] += 1
        if observed['tests'] > single.MAX_CASES:
            single.reject('case_limit', 'report exceeds test entry limit', 'LIMIT')
        required = {'name', 'classname', 'time'}
        if not required <= set(node.attrib) or set(node.attrib) - required - {'failure'}:
            unsupported('unexpected Node testcase attributes')
        if not re.fullmatch(r'[0-9]+\.[0-9]{6}', node.get('time', '')):
            unsupported('unexpected Node testcase duration')
        key = single.identity([node.get('classname'), node.get('name')])
        children = list(node)
        if len(children) > 1:
            single.reject('node_status', 'ambiguous or conflicting testcase statuses')
        if children and children[0].tag not in {'failure', 'skipped'}:
            unsupported('unsupported Node testcase child')
        child = children[0] if children else None
        failure = child is not None and child.tag == 'failure'
        if ('failure' in node.attrib) != failure:
            single.reject('node_status', 'failure attribute and child disagree')
        case = ET.SubElement(normalized, 'testcase', {'classname': key[0], 'name': key[1]})
        if child is None:
            observed['pass'] += 1
            continue
        single.validate_element(child, set(), allow_text=True)
        if set(child.attrib) != {'type', 'message'} or (child.tail or '').strip(' \t\r\n'):
            unsupported('unexpected Node status attributes or text')
        if failure:
            if child.get('message') != node.get('failure'):
                single.reject('node_status', 'failure messages disagree')
            observed['fail'] += 1
        else:
            if child.get('type') != 'skipped' or (child.text or '').strip(' \t\r\n'):
                unsupported('only ordinary skipped tests are qualified')
            observed['skipped'] += 1
        # Preserve exact identity and nonpassing status. Diagnostic text is not
        # part of the conformance decision and is never reinterpreted as XML.
        ET.SubElement(case, child.tag)
    if any(counters[k] != v for k, v in observed.items()):
        single.reject('node_summary', 'declared Node counters contradict testcase entries')
    result = single.verify(ET.tostring(normalized, encoding='unicode'), inventory)
    result['dialect'] = DIALECT
    result['node_declared_counts'] = counters
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog='testrivex node-check', description=__doc__)
    parser.add_argument('--report', required=True)
    parser.add_argument('--contract', required=True)
    args = parser.parse_args(argv)
    try:
        result = verify(single.read_utf8(args.report), single.load_inventory(single.read_utf8(args.contract)))
    except single.EvidenceError as exc:
        result = {'result': exc.verdict, 'problems': [{'kind': exc.kind, 'message': str(exc)}], 'dialect': DIALECT}
    except OSError:
        result = {'result': 'INVALID', 'problems': [{'kind': 'input_io', 'message': 'could not read local report or contract'}], 'dialect': DIALECT}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return single.EXIT_CODES[result['result']]
