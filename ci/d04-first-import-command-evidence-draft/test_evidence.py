import copy
from pathlib import Path
import subprocess
import sys
import time
import types
import unittest

import evidence as e
import source as s

REPO=Path(sys.argv.pop(1)).resolve()
NAME="DuoD04First-12345678-1234-4abc-8def-123456789abc"
U="A1234567-1234-4ABC-8DEF-123456789ABC"
C="B1234567-1234-4ABC-8DEF-123456789ABC"
PROBE="/tmp/synthetic-d04/d04-first-process-probe"
CASE=e.CASES["corrupt"]
EXE=f"/tmp/synthetic-d04/{U}/data/Containers/Bundle/Application/{C}/DuoReader.app/DuoReader"
INV=["xcrun","simctl","list","devices","-j"]
CREATE=["xcrun","simctl","create",NAME,e.TYPE,e.RUNTIME]
APP=["xcrun","simctl","get_app_container",U,e.APP,"app"]
PROBE_ARGS=[PROBE,"42",EXE]
class SyntheticCollector:
    """Test double only, never launches a command or grants native authority."""
    class AdmissionError(ValueError):pass
    class CommandTimeout(TimeoutError):pass
    class UnreapedChild(RuntimeError):pass
    class OutputLimit(ValueError):pass
    def __init__(self):self.calls=[];self.outcomes=[]
    def collect(self,a,d,m):
        self.calls.append((a,d,m));v=self.outcomes.pop(0)
        if isinstance(v,BaseException):raise v
        return subprocess.CompletedProcess(a,*v)
def ledger():
    lease=types.SimpleNamespace(name=NAME,issued=False,udid=None)
    collector=SyntheticCollector();l=e.Ledger(lease,PROBE,CASE,collector)
    return lease,collector,l
def call(l,c,a,v,m=5):
    c.outcomes.append(v)
    return l.command(a,time.monotonic()+m+3,m)
def prefix():
    # Synthetic bytes test only. No real simctl/probe calls or state ACK.
    lease,c,l=ledger()
    call(l,c,INV,(0,b'{"devices":{}}',b""))
    lease.issued=True
    call(l,c,CREATE,(0,U.encode()+b"\n",b""),90);lease.udid=U
    call(l,c,APP,(0,str(Path(EXE).parent).encode()+b"\n",b""))
    return lease,c,l
def rewrite(rows,at,field,value):
    out=[];prev=e.ZERO
    for i,r in enumerate(rows):
        x=e.parse(r)
        if i==at:x[field]=value
        x["previousSHA256"]=prev
        raw=e.canon(x);out.append(raw);prev=e.sha(raw)
    return out,prev
class Tests(unittest.TestCase):
    def test_actual_exact_wiring_isolated_without_native(self):
        old_modules={n:sys.modules.get(n) for n in ("source","owned_fs","d04_first_owned_command")}
        a=s.Context(REPO,"corrupt",PROBE);b=s.Context(REPO,"missing",PROBE)
        self.assertEqual(a.case,CASE);self.assertEqual(a.private_records(),((),e.ZERO))
        self.assertIsNot(type(a.lease),type(b.lease));self.assertIsNot(a._native.command,b._native.command)
        self.assertIs(a._host.s.support(REPO)[0],a._native)
        self.assertIs(b._host.s.support(REPO)[0],b._native)
        self.assertEqual({n:sys.modules.get(n) for n in old_modules},old_modules)
    def test_actual_local_collector_unchanged_disposable_child(self):
        _,collector,_,_=s.wired(REPO)
        p=collector.collect([sys.executable,"-I","-c","import os;os.write(1,b'local');os.write(2,b'diagnostic')"],time.monotonic()+7,3)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b"local",b"diagnostic"))
    def test_synthetic_exact_chain_case_and_scope(self):
        lease,c,l=prefix()
        call(l,c,PROBE_ARGS,(0,b'{"status":"synthetic-not-native"}',b""),2)
        call(l,c,["xcrun","simctl","shutdown",U],(0,b"",b""),90)
        call(l,c,INV,(0,b'{"devices":{}}',b""))
        call(l,c,["xcrun","simctl","delete",U],(0,b"",b""),90)
        call(l,c,INV,(0,b'{"devices":{}}',b""))
        rows,tail=l.private_records();report=e.replay(rows,tail,NAME,PROBE,CASE)
        self.assertEqual(report,dict(scope="command-record-shape-only",count=8,failureRecords=0,nativeAccepted=False,receiptCreated=False))
        self.assertEqual(e.unb64(e.parse(rows[3])["stdout"],e.STDOUT_CAP),b'{"status":"synthetic-not-native"}')
        with self.assertRaises(ValueError):e.replay(rows[:-1],tail,NAME,PROBE,CASE)
        with self.assertRaises(ValueError):e.replay(rows,tail,NAME,PROBE,e.CASES["healthy"])
        with self.assertRaises(ValueError):e.replay(rows,tail,NAME,PROBE+"x",CASE)
    def test_synthetic_no_arbitrary_queries_or_guessed_uuid(self):
        lease,c,l=prefix();n=len(c.calls)
        for a,m in ((["xcrun","simctl","listapps",U],5),(["xcrun","simctl","delete",C],90),(["xcrun","simctl","get_app_container",U,"com.other","app"],5),([PROBE,"42",EXE+"x"],2),([PROBE,"0",EXE],2),(CREATE,90),(INV,1)):
            with self.assertRaises(ValueError):l.command(a,time.monotonic()+100,m)
        lease.udid=C
        with self.assertRaises(ValueError):l.command(PROBE_ARGS,time.monotonic()+5,2)
        self.assertEqual(len(c.calls),n)
    def test_synthetic_failure_only_no_raw_stream(self):
        lease,c,l=prefix()
        c.outcomes.append(c.CommandTimeout())
        with self.assertRaises(c.CommandTimeout):l.command(PROBE_ARGS,time.monotonic()+5,2)
        rows,tail=l.private_records();r=e.parse(rows[-1])
        self.assertEqual((r["status"],r["returnCode"],r["stdout"],r["stderr"]),("timeout-reaped",None,"",""))
        self.assertEqual(e.replay(rows,tail,NAME,PROBE,CASE)["failureRecords"],1)
        with self.assertRaises(ValueError):l.command(PROBE_ARGS,time.monotonic()+5,2)
        call(l,c,INV,(0,b'{"devices":{}}',b"")) # cleanup inventory remains allowed
        out,new=rewrite(rows,len(rows)-1,"stdout",e.b64(b"fabricated"))
        with self.assertRaises(ValueError):e.replay(out,new,NAME,PROBE,CASE)
    def test_synthetic_tampering_even_rechained_rejected(self):
        _,c,l=prefix();call(l,c,PROBE_ARGS,(0,b"synthetic",b""),2)
        rows,tail=l.private_records()
        for i,k,v in ((3,"argv",[PROBE,"42",EXE+"x"]),(3,"deadline",0),(3,"maximum",5),(3,"stdout","=="),(2,"case",e.CASES["missing"]),(1,"leaseName","other"),(3,"monotonicStart",-1),(3,"returnCode",True)):
            out,new=rewrite(rows,i,k,v)
            with self.assertRaises(ValueError):e.replay(out,new,NAME,PROBE,CASE)
        with self.assertRaises(ValueError):e.replay(rows,"f"*64,NAME,PROBE,CASE)
    def test_synthetic_budget_prevents_collection(self):
        _,c,l=prefix();n=len(c.calls);l._size=e.MAX_TOTAL
        with self.assertRaisesRegex(ValueError,"reserve"):l.command(INV,time.monotonic()+8)
        self.assertEqual(len(c.calls),n)
    def test_synthetic_malformed_inventory_no_create(self):
        lease,c,l=ledger();call(l,c,INV,(0,b"not-json",b""));lease.issued=True
        with self.assertRaises(ValueError):l.command(CREATE,time.monotonic()+100,90)
        self.assertEqual(len(c.calls),1)
if __name__=="__main__":unittest.main()
