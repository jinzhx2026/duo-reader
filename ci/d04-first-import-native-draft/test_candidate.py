"""Actual source render and synthetic state-contract negative tests, no ACK/native."""
import copy
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
import uuid
import contract as c
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
TOKEN="12345678-1234-4ABC-8DEF-123456789ABC"
NONCE1="11111111-1111-4111-8111-111111111111"
NONCE2="22222222-2222-4222-8222-222222222222"
def raw(x):return json.dumps(x,sort_keys=True).encode()
def req(phase,kind,nonce,epoch):return raw(dict(phase=phase,kind=kind,token=TOKEN,nonce=nonce,epoch=str(epoch)))
def cb(event,pid,epoch):
    return raw(dict(schema="D04-FIRST-FILES-1",token=TOKEN,bundle=c.DONOR if event=="export" else c.APP,
                    pid=str(pid),epoch=str(epoch),event=event,file=c.FILENAME,digest=c.sha(c.PAYLOAD) if event=="export" else "-"))
def leaf(path,bytes_):
    path.write_bytes(bytes_);s=path.stat()
    return dict(bytes=path.read_bytes(),stamp=(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns))
def empty():return dict(catalog=None,prefs=None,originals={},incoming={})
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r,cls.d=p.render(REPO)
    def test_exact_source_route_and_observers(self):
        self.assertEqual(p.mapsha({n:p.sha(v) for n,v in self.r.items()}),p.POST_MAP)
        t=self.r[p.TEST].decode()
        for method in ("testFirstImportAbsentTXT","testExactOrphanTXT","testCorruptOrphanTXT"):
            self.assertEqual(t.count("func "+method+"()"),1)
        self.assertLess(t.index('checkpoint("before-pick")'),t.index('tap(item, "reader-select")'))
        self.assertGreater(t.index('checkpoint("after-result")'),t.index('待入馆原件无法核对'))
        self.assertNotIn("launchArguments",t);self.assertNotIn("coordinate(withNormalizedOffset",t)
        self.assertIn("D04FirstImportActualHostRequired",t)
        # The source only reads a real nonce ACK, never writes one.
        self.assertIn("String(contentsOf: ack",t);self.assertNotIn("write(to: ack",t)
        for src in (self.r[p.LIB],self.d["Donor/Courier.swift"]):
            self.assertIn(b"options: .withoutOverwriting",src)
            self.assertIn(b"D04OrphanFilesTrace",src)
        self.assertEqual(self.r[p.LIB].count(b"collection.receive(urls)"),1)
    def fixtures(self,kind,root):
        base=empty()
        plan=c.before(kind,c.PAYLOAD,base,req("before-pick",kind,NONCE1,10),cb("export",42,9),TOKEN,42,8)
        armed=empty();dest=root/plan["filename"]
        if plan["orphan"] is not None:armed["originals"][plan["filename"]]=leaf(dest,plan["orphan"])
        armed=c.armed(plan,armed)
        after=copy.deepcopy(armed)
        if kind=="missing":after["originals"][plan["filename"]]=leaf(dest,c.PAYLOAD)
        if kind=="corrupt":
            n=NONCE2+"-"+c.FILENAME;after["incoming"][n]=leaf(root/n,c.PAYLOAD)
        else:
            after["catalog"]=raw(dict(groups=[dict(id="inbox",name="待整理",words=[])],automatic=True,
                                 volumes=[dict(id=c.sha(c.PAYLOAD),file=plan["filename"],title="OrbitHarbor",manual=False,group="inbox")]))
        return plan,armed,after
    def finish(self,plan,armed,after):
        return c.after(plan,armed,after,c.PAYLOAD,req("after-result",plan["kind"],NONCE2,20),cb("select",43,15),43)
    def test_all_three_synthetic_contracts_never_native_proof(self):
        for kind in c.KINDS:
            with tempfile.TemporaryDirectory() as d:
                plan,armed,after=self.fixtures(kind,Path(d));result=self.finish(plan,armed,after)
                self.assertFalse(result["hostIdentityProven"] or result["nativeAccepted"])
                self.assertEqual(result["sourceSHA256"],c.sha(c.PAYLOAD))
                if kind=="corrupt":self.assertNotEqual(plan["orphan"],c.PAYLOAD);self.assertEqual(len(plan["orphan"]),len(c.PAYLOAD))
    def test_corrupt_catalog_row_or_discarded_stage_or_changed_orphan(self):
        for fault in ("catalog","incoming","changed","stamp"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,armed,after=self.fixtures("corrupt",root)
                if fault=="catalog":after["catalog"]=raw(dict(groups=[dict(id="inbox",name="待整理",words=[])],automatic=True,volumes=[{"id":"bad"}]))
                if fault=="incoming":after["incoming"]={}
                if fault=="changed":after["originals"][plan["filename"]]=leaf(root/plan["filename"],c.PAYLOAD)
                if fault=="stamp":
                    v=after["originals"][plan["filename"]];v["stamp"]=tuple(x+1 if i==1 else x for i,x in enumerate(v["stamp"]))
                with self.subTest(fault=fault),self.assertRaises(ValueError):self.finish(plan,armed,after)
    def test_healthy_existing_replaced_or_wrong_positive_id(self):
        for fault in ("stamp","id","incoming"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,armed,after=self.fixtures("healthy",root)
                if fault=="stamp":
                    q=after["originals"][plan["filename"]];q["stamp"]=tuple(x+1 if i==1 else x for i,x in enumerate(q["stamp"]))
                if fault=="id":
                    cat=json.loads(after["catalog"]);cat["volumes"][0]["id"]="0"*64;after["catalog"]=raw(cat)
                if fault=="incoming":after["incoming"][NONCE2+"-"+c.FILENAME]=leaf(root/"stage",c.PAYLOAD)
                with self.subTest(fault=fault),self.assertRaises(ValueError):self.finish(plan,armed,after)
    def test_bad_setup_or_injected_catalog_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan,armed,after=self.fixtures("healthy",root)
            armed["catalog"]=raw(dict(groups=[dict(id="inbox",name="待整理",words=[])],automatic=True,volumes=[]))
            with self.assertRaises(ValueError):c.armed(plan,armed)
            initial=empty(); initial["originals"]["other.txt"]=leaf(root/"other",b"other")
            with self.assertRaises(ValueError):c.before("healthy",c.PAYLOAD,initial,req("before-pick","healthy",NONCE1,10),cb("export",42,9),TOKEN,42,8)
            with self.assertRaises(ValueError):c.before("healthy",b"wrong",empty(),req("before-pick","healthy",NONCE1,10),cb("export",42,9),TOKEN,42,8)
    def test_stale_wrong_callback_or_duplicate_nonce(self):
        with tempfile.TemporaryDirectory() as d:
            plan,armed,after=self.fixtures("corrupt",Path(d))
            for request,callback,pid in ((req("after-result","corrupt",NONCE1,20),cb("select",43,15),43),
                                         (req("after-result","corrupt",NONCE2,20),cb("select",43,9),43),
                                         (req("after-result","corrupt",NONCE2,20),cb("select",43,15),44),
                                         (req("after-result","healthy",NONCE2,20),cb("select",43,15),43)):
                with self.assertRaises(ValueError):c.after(plan,armed,after,c.PAYLOAD,request,callback,pid)
if __name__=="__main__":unittest.main()
