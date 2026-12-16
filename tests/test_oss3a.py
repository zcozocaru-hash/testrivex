import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import guardian_check as gc

A = '<testcase classname="s" name="a"/>'
B = '<testcase classname="s" name="b"/>'
INV = [['s','a'],['s','b']]

def suite(body, attrs=''):
    return '<testsuite '+attrs+'>'+body+'</testsuite>'

class Foundation(unittest.TestCase):
    def call(self, xml, inventory=INV):
        return gc.verify(xml, inventory)

    def reject(self, xml, inventory=INV, code='INVALID'):
        with self.assertRaises(ValueError) as ctx:
            self.call(xml, inventory)
        self.assertEqual(getattr(ctx.exception,'verdict',None),code)

    def test_versioned_contract(self):
        self.assertEqual(self.call(suite(A+B), {'schema_version':1,'tests':INV})['result'],'PASS')
    def test_bad_contract_fields(self):
        for inv in ({'schema_version':True,'tests':INV},{'schema_version':1,'tests':INV,'extra':0},{'schema_version':2,'tests':INV},{'schema_version':1},[['s','\ud800']]):
            with self.subTest(inv=repr(inv)):
                self.reject(suite(A+B),inv)
    def test_unrepresentable_xml_identity(self):
        for name in ('\x00', '\x01', '\ufffe', '\uffff'):
            with self.subTest(name=repr(name)):
                self.reject(suite(A), [['s', name]])
    def test_escaped_whitespace_and_unicode_identity(self):
        xml=suite('<testcase classname="s" name="a&#10;🙂"/>')
        self.assertEqual(self.call(xml,[['s','a\n🙂']])['result'],'PASS')
    def test_nested_counters(self):
        xml='<testsuites tests="2" failures="0" errors="0" skipped="0">'+suite(A,'tests="1"')+suite(B,'tests="1"')+'</testsuites>'
        self.assertEqual(self.call(xml)['result'],'PASS')
    def test_counter_mismatch(self):
        r=self.call(suite(A+B,'tests="99"'))
        self.assertEqual(r['result'],'FAIL')
        self.assertIn({'kind':'counter_mismatch','scope':'/testsuite[1]','counter':'tests','declared':99,'observed':2},r['problems'])
    def test_counter_nested_mismatch(self):
        r=self.call('<testsuites tests="2">'+suite(A,'tests="2"')+suite(B,'tests="1"')+'</testsuites>')
        self.assertEqual(r['result'],'FAIL')
        self.assertEqual([p['scope'] for p in r['problems'] if p['kind']=='counter_mismatch'],['/testsuites[1]/testsuite[1]'])
    def test_counter_status_mismatch(self):
        for counter in ('failures','errors','skipped'):
            with self.subTest(counter=counter):
                self.assertEqual(self.call(suite(A+B,counter+'="1"'))['result'],'FAIL')
    def test_counter_invalid(self):
        for x in ('-1','+2','2.0',' 2','٢','9999999999',''):
            with self.subTest(x=x): self.reject(suite(A+B,'tests="'+x+'"'))
    def test_counter_duplicate_entries_not_unique(self):
        r=self.call(suite(A+B+A,'tests="3"'))
        self.assertEqual([p['kind'] for p in r['problems']],['duplicate'])
    def test_repeated_failure_count_once(self):
        xml=suite(A+'<testcase classname="s" name="b"><failure>one</failure><failure>two</failure></testcase>','tests="2" failures="1"')
        r=self.call(xml); self.assertEqual(r['result'],'FAIL'); self.assertEqual([p['kind'] for p in r['problems']],['nonpassing'])
    def test_contradictory_status(self):
        self.reject(suite(A+'<testcase classname="s" name="b"><failure/><skipped/></testcase>'))
    def test_unknown_status_attribute(self):
        self.reject(suite(A+B.replace('/>',' status="notrun"/>')),code='UNSUPPORTED')
    def test_unknown_retry_element(self):
        self.reject(suite(A+B.replace('/>','><rerunFailure/></testcase>')),code='UNSUPPORTED')
    def test_namespace(self):
        self.reject('<testsuite xmlns="urn:other">'+A+B+'</testsuite>',code='UNSUPPORTED')
    def test_unknown_root(self): self.reject('<report/>',code='UNSUPPORTED')
    def test_hidden_case(self):
        self.reject(suite(A+B+'<system-out>'+A+'</system-out>'))
    def test_nonwhitespace_structure(self):
        self.reject(suite(A+B+'unexpected text'),code='UNSUPPORTED')
    def test_legitimate_metadata_and_entities(self):
        xml=suite('<properties><property name="x" value="y"/></properties><testcase classname="s" name="a&amp;b" time="0.1" file="test.py"/><system-out>some &lt;log&gt; text</system-out>','name="suite" tests="1" time="0.1"')
        self.assertEqual(self.call(xml,[['s','a&b']])['result'],'PASS')
    def test_comment_dtd_text_not_declaration(self):
        self.assertEqual(self.call(suite('<!-- <!DOCTYPE fake> -->'+A+B))['result'],'PASS')
    def test_real_dtd_rejected(self):
        self.reject('<!DOCTYPE testsuite [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+suite(A+B))
    def test_encoding_decl(self):
        self.reject('<?xml version="1.0" encoding="ISO-8859-1"?>'+suite(A+B),code='UNSUPPORTED')
    def test_depth_bound(self):
        self.reject('<testsuite>'*33+A+'</testsuite>'*33,code='LIMIT')
    def test_attribute_bound(self):
        self.reject(suite(A+B,' '.join('x%d="v"'%i for i in range(33))),code='LIMIT')
    def test_byte_bound_api(self):
        with patch.object(gc,'MAX_BYTES',100): self.reject(suite(A+B+' '*100),code='LIMIT')
    def test_identity_bound(self):
        self.reject(suite(A),[['s','a'*513]],code='LIMIT')
    def test_inventory_bound(self):
        with patch.object(gc,'MAX_CASES',1,create=True): self.reject(suite(A+B),code='LIMIT')
    def test_report_case_bound(self):
        with patch.object(gc,'MAX_CASES',2,create=True): self.reject(suite(A+B+A),code='LIMIT')
    def test_node_bound(self):
        with patch.object(gc,'MAX_NODES',2,create=True): self.reject(suite(A+B),code='LIMIT')
    def test_findings_cap(self):
        with patch.object(gc,'MAX_FINDINGS',1,create=True):
            r=self.call(suite('')); self.assertEqual(r['result'],'FAIL'); self.assertEqual(r['finding_count'],2); self.assertTrue(r['findings_truncated']); self.assertEqual(len(r['problems']),1)
    def test_deterministic(self):
        r=self.call(suite(A),[['s','c'],['s','b']]); self.assertEqual(r,self.call(suite(A),[['s','b'],['s','c']]))
    def test_json_depth_bound(self):
        with self.assertRaises(ValueError) as ctx:
            gc.load_inventory('['*33+']'*33)
        self.assertEqual(getattr(ctx.exception,'verdict',None),'LIMIT')
    def test_json_brackets_in_strings(self):
        inv=[['s','['*100+'"'+']'*100+'\\']]
        self.assertEqual(gc.load_inventory(json.dumps(inv)),inv)
    def test_cli_distinct_codes(self):
        for xml,inv,verdict,code in [(suite(A+B),'[["s","a"],["s","b"]]','PASS',0),(suite(A),'[["s","a"],["s","b"]]','FAIL',1),('<bad','[["s","a"]]','INVALID',2),('<other/>','[["s","a"]]','UNSUPPORTED',3),('<testsuite>'*33+A+'</testsuite>'*33,'[["s","a"]]','LIMIT',4),(suite(A),'{"schema_version":1,"schema_version":1,"tests":[["s","a"]]}','INVALID',2),(suite(A),'[["s",NaN]]','INVALID',2)]:
            with self.subTest(verdict=verdict,inv=inv), tempfile.TemporaryDirectory() as d:
                a,b=Path(d)/'r.xml',Path(d)/'i.json'; a.write_text(xml,encoding='utf-8'); b.write_text(inv,encoding='utf-8')
                out=io.StringIO()
                with contextlib.redirect_stdout(out): actual=gc.main([str(a),str(b)])
                self.assertEqual(actual,code); self.assertEqual(json.loads(out.getvalue())['result'],verdict)
