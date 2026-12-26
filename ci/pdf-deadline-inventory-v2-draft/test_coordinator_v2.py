"""Exact original coordinator fixture plus strict actual query/binding negatives; no Mac/native."""
import hashlib,json,shutil,subprocess as sp,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=Path.cwd();sys.path.insert(0,str(HERE));import coordinator_v2 as v;import evidence_v2 as evidence
sys.path.insert(0,str(v.CI/'pdf-deadline-coordinator-draft'));import test_coordinator as old
U='B067D601-F6FD-426C-9832-0BAEC78CDC2A'
def inv(obj):return v.Inventory(json.dumps(obj).encode())
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):old.CoordinatorTests.setUpClass();cls.c=v.coordinator()
    def fixture(self):
        t=old.CoordinatorTests();self.addCleanup(t.doCleanups);root,ledger=t.fixture();return root,ledger,t.a,t.d
    def test_exact_derived_runner_and_only_inventory_delta(self):
        raw=v.pin(v.OLD,v.OLD_SHA);derived=v.derive(raw);self.assertEqual(v.sha(derived),v.DERIVED_SHA)
        self.assertEqual(self.c.CASE,old.c.CASE);self.assertEqual(self.c.DERIVED,old.c.DERIVED)
        for func in ('run','gate','native_cleanup_ok','reserve_log','append_bytes'):
            import ast
            get=lambda src:next(ast.dump(x,include_attributes=False) for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name==func)
            self.assertEqual(get(raw),get(derived),func)
    def test_old_false_absence_counterexamples_rejected(self):
        for obj in ({'devices':{v.RUNTIME:[{'udid':U}]}},{'devices':{v.RUNTIME:[{'udid':U,'state':'Alien'}]}},{'devices':{v.RUNTIME:[{'udid':U,'state':'Shutdown'}],'other':[{'udid':U.lower(),'state':'Shutdown'}]}}):
            root,ledger,a,d=self.fixture();calls=[]
            with self.assertRaises((RuntimeError,ValueError)):self.c.finish(root,a,d,ledger,True,now=lambda:103,query=lambda:inv(obj),strict=lambda r:calls.append(r))
            self.assertEqual(calls,[]);self.assertNotIn(v.MARK,(root/self.c.LOG).read_text())
    def test_late_or_regressing_independent_query_never_strict(self):
        for late in (164.,102.):
            root,ledger,a,d=self.fixture();clock=[103.];calls=[]
            def query():clock[0]=late;return inv({'devices':{v.RUNTIME:[]}})
            with self.assertRaises(RuntimeError):self.c.finish(root,a,d,ledger,True,now=lambda:clock[0],query=query,strict=lambda r:calls.append(r))
            self.assertEqual(calls,[]);self.assertNotIn('D09 PDF_DEADLINE_COOPERATIVE_OK',(root/self.c.LOG).read_text())
    def test_bounded_actual_inventory_collector(self):
        raw=json.dumps({'devices':{v.RUNTIME:[]}}).encode()
        with patch.object(v.v2,'bounded_run',return_value=sp.CompletedProcess([],0,raw,b'')) as run:
            self.assertEqual(v.fresh_inventory().raw,raw);run.assert_called_once_with(['xcrun','simctl','list','devices','-j'],timeout=60,check=True,capture_output=True,text=True)
        for bad in (b'\xff',b'{"devices":{},"devices":{}}',b'x'*(v.v2.OUTPUT_LIMIT+1)):
            with self.assertRaises((RuntimeError,ValueError,UnicodeError)):v.Inventory(bad)
        with self.assertRaises(v.v2.OutputLimit):v.v2.bounded_run([sys.executable,'-c','import sys;sys.stdout.write("x"*(3*1024*1024))'],timeout=10,check=True,capture_output=True,text=True)
    def test_strict_once_and_actual_private_inventory_replay(self):
        root,ledger,a,d=self.fixture();calls=[]
        for path in self.c.PINS:
            dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,dest)
        helper=old.CoordinatorTests.old.HELPER;dest=root/helper;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/helper,dest)
        actual=inv({'devices':{v.RUNTIME:[{'udid':U,'state':'Shutdown'}]}})
        def strict(r):calls.append(r);self.c.append_log(r,'D09 ORIGINAL SAMPLE GATE OK {}')
        self.assertTrue(self.c.finish(root,a,d,ledger,True,now=lambda:103,query=lambda:actual,strict=strict));self.assertEqual(calls,[root]);self.assertTrue(evidence.verify(root))
        path=root/self.c.LOG;original=path.read_text();rows=original.splitlines();packet=next(x for x in rows if x.startswith(v.MARK));record=next(x for x in rows if x.startswith(v.RECORDED))
        badpacket=json.loads(packet[len(v.MARK):]);badpacket['inventory_sha256']='a'*64
        for change in (original.replace(packet,v.MARK+json.dumps(badpacket)),original.replace(record,'D09 MISSING RECORD'),original+record+'\n',original.replace(packet,'D09 MISSING INVENTORY')):
            path.write_text(change)
            with self.assertRaises((RuntimeError,ValueError)):evidence.verify(root)
        path.write_text(original)
if __name__=='__main__':unittest.main()
