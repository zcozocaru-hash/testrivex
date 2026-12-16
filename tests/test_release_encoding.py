"""Release compatibility regressions: actual file-backed CLI and API."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import guardian_assertions as analyzer

BODY = 'def test_a(): assert "שלום"\n'
class ReleaseEncodingTests(unittest.TestCase):
    def check(self, source, verdict):
        out = analyzer.compare(source, source)
        self.assertEqual(out['result'], verdict, out)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'sample.py'; f.write_bytes(source.encode('utf-8'))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = analyzer.main([str(f), str(f)])
            self.assertEqual(rc, {'NO_SIGNALS':0,'INVALID':2,'UNSUPPORTED':3,'LIMIT':4}[verdict])
            self.assertEqual(json.loads(buf.getvalue()), out)
    def test_utf8_aliases(self):
        for alias in ('utf8','UTF8','u8','cp65001','UTF_8','utf-8-sig','utf-8'):
            with self.subTest(alias=alias):self.check('# coding: '+alias+'\n'+BODY,'NO_SIGNALS')
    def test_non_utf8_and_unknown(self):
        for alias,expected in [('latin-1','UNSUPPORTED'),('ascii','UNSUPPORTED'),('not-a-codec','INVALID')]:
            with self.subTest(alias=alias):self.check('# coding: '+alias+'\n'+BODY,expected)
    def test_bom_policy_preserved(self):
        for alias,expected in [('utf-8','NO_SIGNALS'),('UTF_8','NO_SIGNALS'),('latin-1','INVALID'),('utf8','INVALID')]:
            with self.subTest(alias=alias):self.check('\ufeff# coding: '+alias+'\n'+BODY,expected)
    def test_third_logical_line_is_not_cookie(self):
        for newline in ('\r','\n','\r\n'):
            for alias in ('latin-1','not-a-codec'):
                with self.subTest(newline=newline,alias=alias):self.check(newline.join(['# first','# second','# coding: '+alias,'def test_a(): assert 1','']),'NO_SIGNALS')
    def test_first_two_logical_lines_are_cookies(self):
        for prefix in ('','# first\r','# first\r\n'):
            for alias,expected in [('utf8','NO_SIGNALS'),('latin-1','UNSUPPORTED'),('not-a-codec','INVALID')]:
                with self.subTest(prefix=prefix,alias=alias):self.check(prefix+'# coding: '+alias+'\rdef test_a(): assert 1\r',expected)
    def test_mixed_newline_third_line(self):
        self.check('# first\r\n# second\r# coding: bogus\ndef test_a(): assert 1\r','NO_SIGNALS')
    def test_byte_limit_precedes_normalization(self):
        self.check('#'+'\r\n'*(128*1024),'LIMIT')
