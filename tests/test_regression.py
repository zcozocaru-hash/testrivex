import unittest
import guardian_regression as r
A=[['s','a']]; AB=A+[['s','b']]; C=[['s','c']]; TODAY='2026-12-16'
def approval(old, new=None, until='2026-12-16'):
    return {'old':old,'new':new,'expires':until,'reason':'reviewed migration'}
def policy(*a):return {'schema_version':1,'approvals':list(a)}
def matrix(tests,attempts=1,env='linux'):
    return {'schema_version':1,'lanes':[{'lane':['unit',env,'1'],'attempts':attempts,'tests':tests}]}
class RegressionTests(unittest.TestCase):
    def check(self,base,current,approvals=None,mode='single',want='PASS'):
        out=r.compare(base,current,approvals,TODAY,mode);self.assertEqual(out['result'],want);return out
    def test_same(self): self.assertEqual(self.check(A,A)['removed'],0)
    def test_addition(self): self.assertEqual(self.check(A,AB)['added'],1)
    def test_removed(self): self.assertEqual(self.check(AB,A,want='FAIL')['problems'][0]['kind'],'unapproved_removal')
    def test_approved_removal(self): self.assertEqual(self.check(AB,A,policy(approval(['s','b'])))['approved'],1)
    def test_rename(self): self.assertEqual(self.check(A,C,policy(approval(['s','a'],['s','c'])))['approved'],1)
    def test_expired(self): self.assertEqual(self.check(AB,A,policy(approval(['s','b'],until='2026-12-15')),want='FAIL')['problems'][0]['kind'],'expired_approval')
    def test_unused(self): self.check(A,A,policy(approval(['s','a'])),want='FAIL')
    def test_rename_to_existing(self): self.check(AB,A,policy(approval(['s','b'],['s','a'])),want='FAIL')
    def test_duplicate_source(self): self.check(AB,A,policy(approval(['s','b']),approval(['s','b'])),want='INVALID')
    def test_duplicate_target(self): self.check(AB,C,policy(approval(['s','a'],['s','c']),approval(['s','b'],['s','c'])),want='INVALID')
    def test_matrix_lanes(self): self.assertEqual(self.check(matrix(A),matrix(A,env='windows'),mode='matrix',want='FAIL')['removed'],1)
    def test_matrix_retry(self): self.assertEqual(self.check(matrix(A,2),matrix(A),mode='matrix',want='FAIL')['removed'],1)
    def test_matrix_approval(self): self.check(matrix(A,2),matrix(A),policy(approval(['unit','linux','1',2,'s','a'])),mode='matrix')
    def test_malformed_approval(self): self.check(AB,A,policy({'old':['s','b']}),want='INVALID')
    def test_invalid_date(self): self.assertEqual(r.compare(A,A,None,'20261216','single')['result'],'INVALID')
    def test_invalid_reason(self):
        a=approval(['s','b']);a['reason']=' ';self.check(AB,A,policy(a),want='INVALID')
    def test_invalid_contract(self): self.check([],A,want='INVALID')
    def test_permutation(self): self.assertEqual(self.check(AB,C,want='FAIL'),self.check(AB[::-1],C,want='FAIL'))
    def test_truncation(self):
        base=A+[['s',str(i)] for i in range(1001)]
        out=self.check(base,A,want='FAIL');self.assertEqual(out['finding_count'],1001);self.assertEqual(len(out['problems']),1000);self.assertTrue(out['findings_truncated'])
    def test_cli_null_approval(self):
        import contextlib, io, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.json';p.write_text('[["s","a"]]');a=Path(d)/'approval.json';a.write_text('null')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(r.main([str(p),str(p),'--as-of',TODAY,'--approvals',str(a)]),2)
