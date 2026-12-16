"""Regression cases for OSS-3A.1 review findings GC-OSS-301/302/303."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from guardian_check import EvidenceError, main, verify, load_inventory

XML = '<testsuite><testcase classname="s" name="a"/></testsuite>'
INV = [['s', 'a']]
BOM = '\ufeff'

class EncodingBoundary(unittest.TestCase):
    def cli(self, report, inventory='[["s","a"]]'):
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = Path(tmp)/'report.xml', Path(tmp)/'inventory.json'
            rp.write_bytes(report.encode('utf-8') if isinstance(report, str) else report)
            ip.write_bytes(inventory.encode('utf-8') if isinstance(inventory, str) else inventory)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(rp), str(ip)])
            return code, json.loads(out.getvalue())['result']

    def assert_api_verdict(self, xml, expected):
        if expected == 'PASS':
            self.assertEqual(verify(xml, INV)['result'], expected)
        else:
            with self.assertRaises(EvidenceError) as cm:
                verify(xml, INV)
            self.assertEqual(cm.exception.verdict, expected)

    def test_cli_xml_bom_counts(self):
        for n, expected in [(0,(0,'PASS')), (1,(0,'PASS')), (2,(2,'INVALID')), (3,(2,'INVALID'))]:
            with self.subTest(n=n): self.assertEqual(self.cli(BOM*n+XML), expected)

    def test_direct_xml_bom_counts(self):
        for n, expected in [(0,'PASS'), (1,'PASS'), (2,'INVALID'), (3,'INVALID')]:
            with self.subTest(n=n): self.assert_api_verdict(BOM*n+XML, expected)

    def test_bom_with_xml_declaration(self):
        doc = '<?xml version="1.0" encoding="UTF-8"?>'+XML
        for n, expected in [(0,(0,'PASS')), (1,(0,'PASS')), (2,(2,'INVALID')), (3,(2,'INVALID'))]:
            with self.subTest(n=n): self.assertEqual(self.cli(BOM*n+doc), expected)

    def test_cli_inventory_bom_counts(self):
        for n, expected in [(0,(0,'PASS')), (1,(0,'PASS')), (2,(2,'INVALID')), (3,(2,'INVALID'))]:
            with self.subTest(n=n): self.assertEqual(self.cli(XML, BOM*n+'[["s","a"]]'), expected)

    def test_direct_inventory_bom_counts(self):
        for n in (0,1):
            with self.subTest(n=n): self.assertEqual(load_inventory(BOM*n+'[["s","a"]]'), INV)
        for n in (2,3):
            with self.subTest(n=n), self.assertRaises(EvidenceError) as cm:
                load_inventory(BOM*n+'[["s","a"]]')
            self.assertEqual(cm.exception.verdict,'INVALID')

    def test_pi_before_inside_after_root_and_metadata(self):
        pi = '<?retry status="failed"?>'
        docs = [pi+XML, XML+pi, XML.replace('<testcase',pi+'<testcase'), XML.replace('</testsuite>','<system-out>'+pi+'</system-out></testsuite>')]
        for doc in docs:
            with self.subTest(doc=doc):
                self.assert_api_verdict(doc,'UNSUPPORTED')
                self.assertEqual(self.cli(doc),(3,'UNSUPPORTED'))

    def test_pi_like_comment_and_cdata_are_not_pi(self):
        doc = '<?xml version="1.0"?>'+XML.replace('<testcase','<!-- <?retry?> --><testcase').replace('</testsuite>','<system-out><![CDATA[<?retry?>]]></system-out></testsuite>')
        self.assert_api_verdict(doc,'PASS')

    def test_structural_unicode_whitespace(self):
        for char in ('\u00a0','\u2003','\u2028','\u0085'):
            for doc in (XML.replace('<testcase',char+'<testcase'), XML.replace('</testsuite>',char+'</testsuite>')):
                with self.subTest(char=repr(char),doc=doc): self.assert_api_verdict(doc,'UNSUPPORTED')

    def test_legal_xml_whitespace_and_metadata_unicode(self):
        doc = XML.replace('<testcase',' \t\r\n<testcase').replace('</testsuite>',' \t\r\n<system-out>\u00a0\u2003</system-out></testsuite>')
        self.assert_api_verdict(doc,'PASS')

    def test_invalid_utf8_still_invalid(self):
        self.assertEqual(self.cli(b'\xff'+XML.encode()),(2,'INVALID'))
        self.assertEqual(self.cli(XML,b'\xff'),(2,'INVALID'))

if __name__ == '__main__': unittest.main()
