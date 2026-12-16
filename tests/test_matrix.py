"""Matrix conformance tests; independent expectations and actual file CLI."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from guardian_matrix import verify_matrix

A=['unit','linux','1']; B=['unit','windows','1']; C=['unit','linux','2']
PASS='<testsuite tests="1"><testcase classname="s" name="a"/></testsuite>'
FAIL='<testsuite tests="1" failures="1"><testcase classname="s" name="a"><failure/></testcase></testsuite>'
UNSUPPORTED='<testsuite><testcase classname="s" name="a" status="passed"/></testsuite>'
BAD='<testsuite>'

def lane(key, attempts=1, tests=None):
    return {'lane':key,'attempts':attempts,'tests':[['s','a']] if tests is None else tests}
def contract(*lanes): return {'schema_version':1,'lanes':list(lanes)}
def report(key, text=PASS, attempt=1): return {'lane':key,'attempt':attempt,'report':text}
def manifest(*reports): return {'schema_version':1,'reports':list(reports)}

class MatrixTests(unittest.TestCase):
    def test_complete_matrix(self):
        r=verify_matrix(contract(lane(A),lane(B),lane(C)),manifest(report(A),report(B),report(C)))
        self.assertEqual((r['result'],r['required_slots'],r['passed_slots'],r['observed_cases']),('PASS',3,3,3))
    def test_missing_report(self):
        r=verify_matrix(contract(lane(A),lane(B)),manifest(report(A)))
        self.assertEqual(r['result'],'FAIL'); self.assertIn({'kind':'missing_report','lane':B,'attempt':1},r['problems'])
    def test_empty_manifest_fails(self):
        self.assertEqual(verify_matrix(contract(lane(A)),manifest())['result'],'FAIL')
    def test_extra_lane_fails(self):
        r=verify_matrix(contract(lane(A)),manifest(report(A),report(B)))
        self.assertEqual(r['result'],'FAIL'); self.assertEqual(r['problems'][0]['kind'],'unexpected_report')
    def test_duplicate_slot_invalid(self):
        self.assertEqual(verify_matrix(contract(lane(A)),manifest(report(A),report(A)))['result'],'INVALID')
    def test_duplicate_contract_invalid(self):
        self.assertEqual(verify_matrix(contract(lane(A),lane(A)),manifest(report(A)))['result'],'INVALID')
    def test_retry_failure_cannot_be_laundered(self):
        r=verify_matrix(contract(lane(A,2)),manifest(report(A,FAIL),report(A,attempt=2)))
        self.assertEqual((r['result'],r['passed_slots']),('FAIL',1)); self.assertEqual(r['problems'][0]['attempt'],1)
    def test_all_attempts_pass(self):
        self.assertEqual(verify_matrix(contract(lane(A,2)),manifest(report(A),report(A,attempt=2)))['result'],'PASS')
    def test_retry_gap(self):
        r=verify_matrix(contract(lane(A,3)),manifest(report(A),report(A,attempt=3)))
        self.assertEqual(r['result'],'FAIL'); self.assertIn({'kind':'missing_report','lane':A,'attempt':2},r['problems'])
    def test_undeclared_retry(self):
        self.assertEqual(verify_matrix(contract(lane(A)),manifest(report(A),report(A,attempt=2)))['result'],'FAIL')
    def test_invalid_retry_number(self):
        for n in [True,0,-1,4,1.0,'1']:
            with self.subTest(n=n): self.assertEqual(verify_matrix(contract(lane(A)),manifest(report(A,attempt=n)))['result'],'INVALID')
    def test_invalid_attempt_contract(self):
        for n in [True,0,4,1.0,'1']:
            with self.subTest(n=n): self.assertEqual(verify_matrix(contract(lane(A,n)),manifest())['result'],'INVALID')
    def test_empty_lanes_invalid(self): self.assertEqual(verify_matrix(contract(),manifest())['result'],'INVALID')
    def test_lane_identity_strict(self):
        for key in [[],['a','b'],['a','b','c','d'],['a','b','/'],['a','b','a b'],['a','b','x'*65],['a','b',True]]:
            with self.subTest(key=key): self.assertEqual(verify_matrix(contract(lane(key)),manifest())['result'],'INVALID')
    def test_schema_strict(self):
        for value in [None,[],{'schema_version':True,'lanes':[lane(A)]},{**contract(lane(A)),'unknown':1}]:
            with self.subTest(value=value): self.assertEqual(verify_matrix(value,manifest())['result'],'INVALID')
        for value in [None,[],{'schema_version':True,'reports':[]},{**manifest(),'unknown':1}]:
            with self.subTest(value=value): self.assertEqual(verify_matrix(contract(lane(A)),value)['result'],'INVALID')
    def test_inventory_duplicates_invalid(self):
        self.assertEqual(verify_matrix(contract(lane(A,tests=[['s','a'],['s','a']])),manifest())['result'],'INVALID')
    def test_report_schema_strict(self):
        for item in [{**report(A),'extra':1},{'lane':A,'attempt':1,'file':'a.xml'},report(A,123)]:
            with self.subTest(item=item): self.assertEqual(verify_matrix(contract(lane(A)),manifest(item))['result'],'INVALID')
    def test_counter_mismatch_retained(self):
        r=verify_matrix(contract(lane(A)),manifest(report(A,PASS.replace('tests="1"','tests="2"'))))
        self.assertEqual(r['result'],'FAIL'); self.assertEqual(r['problems'][0]['kind'],'counter_mismatch')
    def test_duplicate_test_within_lane(self):
        r=verify_matrix(contract(lane(A)),manifest(report(A,'<testsuite><testcase classname="s" name="a"/><testcase classname="s" name="a"/></testsuite>')))
        self.assertEqual(r['result'],'FAIL'); self.assertEqual(r['problems'][0]['kind'],'duplicate')
    def test_verdict_precedence(self):
        co=contract(lane(A),lane(B),lane(C))
        for text,want in [(PASS,'FAIL'),(UNSUPPORTED,'UNSUPPORTED'),(BAD,'INVALID'),('x'*(8*1024*1024+1),'LIMIT')]:
            with self.subTest(want=want): self.assertEqual(verify_matrix(co,manifest(report(A,FAIL),report(B,text)))['result'],want)
    def test_permutation_determinism(self):
        co=contract(lane(A),lane(B),lane(C)); ev=manifest(report(A,FAIL),report(C,UNSUPPORTED))
        one=verify_matrix(co,ev); co['lanes'].reverse(); ev['reports'].reverse()
        self.assertEqual(json.dumps(one),json.dumps(verify_matrix(co,ev)))
    def test_max_slots(self):
        co=contract(*(lane(['j','e',str(n)]) for n in range(64)))
        self.assertEqual(verify_matrix(co,manifest())['result'],'FAIL')
        co['lanes'].append(lane(['j','e','64']))
        self.assertEqual(verify_matrix(co,manifest())['result'],'LIMIT')
    def test_attempts_count_toward_slots(self):
        self.assertEqual(verify_matrix(contract(*(lane(['j','e',str(n)],3) for n in range(22))),manifest())['result'],'LIMIT')
    def test_aggregate_inventory_limit(self):
        tests=[['s',str(n)] for n in range(17000)]
        self.assertEqual(verify_matrix(contract(lane(A,3,tests)),manifest())['result'],'LIMIT')
    def test_global_truncation_exact(self):
        tests=[['s',str(n)] for n in range(1100)]
        r=verify_matrix(contract(lane(A,tests=tests),lane(B,tests=tests)),manifest(report(A,'<testsuite/>'),report(B,'<testsuite/>')))
        self.assertEqual((r['result'],r['finding_count'],len(r['problems']),r['findings_truncated']),('FAIL',2200,1000,True))
    def test_aggregate_bytes_limit(self):
        text='<testsuite><testcase classname="s" name="a"/><system-out>'+'x'*(7*1024*1024)+'</system-out></testsuite>'
        keys=[['j','e',str(n)] for n in range(5)]
        self.assertEqual(verify_matrix(contract(*(lane(k) for k in keys)),manifest(*(report(k,text) for k in keys)))['result'],'LIMIT')
    def test_aggregate_observed_limit(self):
        text='<testsuite>'+ '<testcase classname="s" name="a"/>'*17000+'</testsuite>'
        self.assertEqual(verify_matrix(contract(lane(A,3)),manifest(*(report(A,text,n) for n in range(1,4))))['result'],'LIMIT')
    def test_report_count_limit(self):
        ev=manifest(*(report(['j','e',str(n)]) for n in range(65)))
        self.assertEqual(verify_matrix(contract(lane(A)),ev)['result'],'LIMIT')

class MatrixCLITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.d=Path(self.tmp.name)
        (self.d/'contract.json').write_text(json.dumps(contract(lane(A),lane(B))),encoding='utf-8')
        (self.d/'a.xml').write_text(PASS,encoding='utf-8'); (self.d/'b.xml').write_text(PASS,encoding='utf-8')
    def run_cli(self, items=None, raw=None):
        if items is None: items=[{'lane':A,'attempt':1,'file':'a.xml'},{'lane':B,'attempt':1,'file':'b.xml'}]
        (self.d/'manifest.json').write_text(json.dumps(manifest(*items)) if raw is None else raw,encoding='utf-8')
        p=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'guardian_matrix.py'),str(self.d/'contract.json'),str(self.d/'manifest.json')],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.stderr,''); return p.returncode,json.loads(p.stdout)
    def test_real_files_pass(self): self.assertEqual(self.run_cli()[0],0)
    def test_missing_required_slot(self): self.assertEqual(self.run_cli([{'lane':A,'attempt':1,'file':'a.xml'}])[0],1)
    def test_listed_file_missing(self):
        (self.d/'a.xml').unlink(); self.assertEqual(self.run_cli()[0],1)
    def test_duplicate_file_invalid(self):
        self.assertEqual(self.run_cli([{'lane':A,'attempt':1,'file':'a.xml'},{'lane':B,'attempt':1,'file':'A.xml'}])[0],2)
    def test_unsafe_paths(self):
        for path in ['../a.xml','/a.xml','a\\b.xml','a/b.xml','CON.xml','NUL.xml','x.txt','a..xml/']:
            with self.subTest(path=path): self.assertEqual(self.run_cli([{'lane':A,'attempt':1,'file':path}])[0],2)
    @unittest.skipUnless(hasattr(os,'symlink'),'symlink unavailable')
    def test_symlink_rejected(self):
        (self.d/'a.xml').unlink(); (self.d/'a.xml').symlink_to(self.d/'b.xml'); self.assertEqual(self.run_cli()[0],2)
    @unittest.skipUnless(hasattr(os,'link'),'hardlink unavailable')
    def test_hardlink_alias_rejected(self):
        (self.d/'a.xml').unlink(); os.link(self.d/'b.xml',self.d/'a.xml'); self.assertEqual(self.run_cli()[0],2)
    @unittest.skipUnless(hasattr(os,'mkfifo'),'FIFO unavailable')
    def test_fifo_rejected(self):
        (self.d/'a.xml').unlink(); os.mkfifo(self.d/'a.xml'); self.assertEqual(self.run_cli()[0],2)
    def test_malformed_manifest(self): self.assertEqual(self.run_cli(raw='{"schema_version":1,"schema_version":1,"reports":[]}')[0],2)
    def test_invalid_encoding(self):
        (self.d/'a.xml').write_bytes(PASS.encode('utf-16-le')); self.assertEqual(self.run_cli()[0],2)
    def test_unsupported_report(self):
        (self.d/'a.xml').write_text(UNSUPPORTED); self.assertEqual(self.run_cli()[0],3)
    def test_oversize_report(self):
        (self.d/'a.xml').write_bytes(b'x'*(8*1024*1024+1)); self.assertEqual(self.run_cli()[0],4)
    def test_cli_api_consistency(self):
        _,out=self.run_cli(); self.assertEqual(out,verify_matrix(contract(lane(A),lane(B)),manifest(report(A),report(B))))
