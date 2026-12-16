"""GC-OSS-304: no encoding auto-detection may reinterpret UTF-8 text."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from guardian_check import EvidenceError, main, verify

XML = '<testsuite><testcase classname="s" name="a"/></testsuite>'
DECL = '<?xml version="1.0" encoding="UTF-8"?>'
INV = [['s', 'a']]


class UTF8ParserBoundary(unittest.TestCase):
    def cli(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            rp, ip = Path(tmp)/'report.xml', Path(tmp)/'inventory.json'
            rp.write_bytes(raw)
            ip.write_text(json.dumps(INV), encoding='utf-8')
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main([str(rp), str(ip)])
            self.assertEqual(err.getvalue(), '')
            return code, json.loads(out.getvalue())['result']

    def test_bomless_utf16_cli_rejected(self):
        for enc in ('utf-16-le', 'utf-16-be'):
            for prefix in ('', DECL):
                for lead in ('', ' '):
                    with self.subTest(enc=enc, prefix=bool(prefix), lead=bool(lead)):
                        self.assertEqual(self.cli((prefix+lead+XML).encode(enc)), (2,'INVALID'))

    def test_bomless_utf16_direct_api_rejected(self):
        for enc in ('utf-16-le', 'utf-16-be'):
            for prefix in ('', DECL):
                for lead in ('', ' '):
                    with self.subTest(enc=enc, prefix=bool(prefix), lead=bool(lead)):
                        report = (prefix+lead+XML).encode(enc).decode('utf-8')
                        with self.assertRaises(EvidenceError) as cm:
                            verify(report, INV)
                        self.assertEqual(cm.exception.verdict, 'INVALID')

    def test_nul_anywhere_in_xml_rejected(self):
        for doc in ('\x00'+XML, XML+'\x00', XML.replace('name="a"','name="a\x00"'),
                    XML.replace('<testcase','<!--\x00--><testcase'),
                    XML.replace('</testsuite>','<system-out><![CDATA[\x00]]></system-out></testsuite>')):
            with self.subTest(doc=repr(doc)):
                self.assertEqual(self.cli(doc.encode()), (2,'INVALID'))
                with self.assertRaises(EvidenceError) as cm:
                    verify(doc, INV)
                self.assertEqual(cm.exception.verdict, 'INVALID')

    def test_utf8_controls_preserved(self):
        for prefix in ('', '\ufeff', DECL, '\ufeff'+DECL):
            doc = prefix+XML.replace('</testsuite>','<system-out>שלום é 漢字 😀 <![CDATA[\\x00]]></system-out></testsuite>')
            with self.subTest(prefix=repr(prefix)):
                self.assertEqual(self.cli(doc.encode()), (0,'PASS'))
                self.assertEqual(verify(doc, INV)['result'], 'PASS')

    def test_numeric_nul_reference_remains_invalid(self):
        doc = XML.replace('name="a"','name="a&#0;"')
        self.assertEqual(self.cli(doc.encode()), (2,'INVALID'))
        with self.assertRaises(EvidenceError) as cm:
            verify(doc, INV)
        self.assertEqual(cm.exception.verdict, 'INVALID')
