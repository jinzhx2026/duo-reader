"""Actual frozen source and local dirFD scratch tests. No native/ACK execution."""
import copy
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
import source as s
import host as h
REPO=Path(sys.argv.pop(1)).resolve()
TOKEN="12345678-1234-4ABC-8DEF-123456789ABC"
NONCE="11111111-1111-4111-8111-111111111111"
def raw(v):return json.dumps(v,sort_keys=True).encode()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.n,cls.fs,cls.c=s.support(REPO)
    def test_exact_versioned_source_and_probe(self):
        rows,donors=s.render(REPO)
        self.assertEqual(s.sha(rows[s.TEST]),s.POST[s.TEST])
        t=rows[s.TEST].decode();self.assertIn("ProcessInfo.processInfo.processIdentifier",t);self.assertIn('"runnerBundle":Bundle.main.bundleIdentifier',t)
        self.assertEqual(t.count("waitUntil(75"),1)
        self.assertIn('checkpoint("before-pick")',t);self.assertIn('checkpoint("after-result")',t)
        self.assertNotIn("write(to: ack",t)
        lib=rows[s.LIB].decode();self.assertIn('record("inventory", "-", "-")',lib)
        self.assertIn("D04-FIRST-FILES-2",lib)
        original=s.exact(REPO,s.PROBE);probe=s.probe_source(REPO)
        self.assertEqual(s.sha(probe),s.PROBE_POST)
        for suffix in (b"/DuoReader.app/DuoReader",b"/OrbitCourier.app/OrbitCourier",b"/DuoReaderUITests-Runner.app/DuoReaderUITests-Runner"):
            self.assertIn(suffix,probe)
        self.assertEqual(original[original.index(b"    int er=0,"):],probe[probe.index(b"    int er=0,"):])
    def test_request_pid_bundle_and_version(self):
        x=dict(phase="before-pick",kind="corrupt",token=TOKEN,nonce=NONCE,epoch="10",schema=h.FORMAT,runnerPID="41",runnerBundle=s.RUNNER)
        req,pid,projected=h.request_v2(self.c,raw(x),"corrupt","before-pick",TOKEN)
        self.assertEqual(pid,41);self.assertNotIn("runnerPID",req)
        for k,v in (("runnerPID","0"),("runnerPID","9999999999"),("runnerBundle",s.APP),("schema","old")):
            bad={**x,k:v}
            with self.assertRaises(ValueError):h.request_v2(self.c,raw(bad),"corrupt","before-pick",TOKEN)
    def test_callback_inventory_pid_and_exact_source(self):
        for event,bundle,pid,file,digest in (("inventory",s.APP,42,"-","-"),("export",s.DONOR,43,self.c.FILENAME,self.c.sha(self.c.PAYLOAD)),("select",s.APP,42,self.c.FILENAME,"-")):
            x=dict(schema=h.TRACE,token=TOKEN,bundle=bundle,pid=str(pid),epoch="9",event=event,file=file,digest=digest)
            obj,seen,projected=h.callback_v2(self.c,raw(x),event,bundle,TOKEN,8,10)
            self.assertEqual(seen,pid);self.assertEqual(json.loads(projected)["schema"],"D04-FIRST-FILES-1")
            for k,v in (("bundle","wrong"),("pid","0"),("digest","wrong"),("epoch","11"),("token","wrong")):
                with self.assertRaises(ValueError):h.callback_v2(self.c,raw({**x,k:v}),event,bundle,TOKEN,8,10)
    def test_actual_prior_kernel_result_gate(self):
        x=dict(pid=42,status="matched",pathBracketMatched=True,effectiveUIDMatchesHost=True,startSec=9,startUsec=0,bsdStatus=2,processState="non-zombie",userCPU=1,systemCPU=1)
        self.assertEqual(self.n.proc_result(raw(x),42,8,10),(42,9,0))
        for k,v in (("pid",41),("pathBracketMatched",False),("effectiveUIDMatchesHost",False),("startSec",7),("processState","zombie")):
            with self.assertRaises(ValueError):self.n.proc_result(raw({**x,k:v}),42,8,10)
    def setup_tree(self,root):
        (root/Path(*h.COL)).mkdir(parents=True)
        return self.fs.Tree(root)
    def plan(self,kind,tree):
        base=h.snapshot(tree)
        req=dict(phase="before-pick",kind=kind,token=TOKEN,nonce=NONCE,epoch="10")
        cb=dict(schema="D04-FIRST-FILES-1",token=TOKEN,bundle=s.DONOR,pid="43",epoch="9",event="export",file=self.c.FILENAME,digest=self.c.sha(self.c.PAYLOAD))
        return self.c.before(kind,self.c.PAYLOAD,base,raw(req),raw(cb),TOKEN,43,8)
    def test_synthetic_full_inventory_delta_and_unknown_create(self):
        # Mock native inventory/commands only; no real simctl invocation.
        new="A1234567-1234-4ABC-8DEF-123456789ABC";old="B1234567-1234-4ABC-8DEF-123456789ABC"
        def row(u,name):return (self.n.RUNTIME,dict(udid=u,name=name,deviceTypeIdentifier=self.n.TYPE,state="Shutdown",isAvailable=True))
        for extra in (False,True):
            lease=self.n.Lease();before=[row(old,"unrelated")]
            after=before+[row(new,lease.name)]
            if extra:after.append(row("C1234567-1234-4ABC-8DEF-123456789ABC","unrelated-new"))
            with patch.object(self.n.platform,"system",return_value="Darwin"),patch.object(self.n.platform,"machine",return_value="arm64"),patch.object(self.n,"inventory",side_effect=[before,after]),patch.object(self.n,"command",return_value=new) as command:
                if extra:
                    with self.assertRaisesRegex(ValueError,"sole newly added"):lease.create(999)
                    self.assertIsNone(lease.created_epoch)
                else:
                    self.assertEqual(lease.create(999),new);self.assertIsNotNone(lease.created_epoch)
                command.assert_called_once()
        lease=self.n.Lease();lease.issued=True
        with patch.object(self.n,"inventory") as inventory,self.assertRaisesRegex(ValueError,"no guessed cleanup"):
            lease.cleanup(999)
        inventory.assert_not_called()
    def test_actual_dirfd_exclusive_only_expected_orphan(self):
        for kind in ("healthy","corrupt","missing"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);tree=self.setup_tree(root)
                try:
                    plan=self.plan(kind,tree);calls=[]
                    def guard(temp):
                        calls.append(temp);self.assertEqual(h.snapshot(tree,temp=temp),plan["baseline"])
                    if kind=="missing":
                        with self.assertRaises(ValueError):h.write_orphan(self.c,tree,plan,guard)
                        self.assertFalse(calls);continue
                    state=h.write_orphan(self.c,tree,plan,guard)
                    self.assertEqual(len(calls),1);self.assertEqual(set(state["originals"]),{plan["filename"]})
                    self.assertEqual(state["originals"][plan["filename"]]["bytes"],plan["orphan"])
                    self.assertEqual(state["catalog"],None);self.assertEqual(state["prefs"],None)
                    before=h.snapshot(tree)
                    with self.assertRaises(ValueError):h.write_orphan(self.c,tree,plan,guard)
                    self.assertEqual(h.snapshot(tree),before)
                finally:tree.close()
    def test_actual_no_overwrite_race_and_no_arbitrary_leaf(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);tree=self.setup_tree(root)
            try:
                plan=self.plan("corrupt",tree)
                for bad in ({**plan,"filename":"index.json"},{**plan,"orphan":b"arbitrary"}):
                    with self.assertRaises(ValueError):h.write_orphan(self.c,tree,bad,lambda _:None)
                dest=root/Path(*h.COL)/plan["filename"]
                def guard(temp):dest.write_bytes(b"competing")
                with self.assertRaises(FileExistsError):h.write_orphan(self.c,tree,plan,guard)
                self.assertEqual(dest.read_bytes(),b"competing")
                self.assertFalse(any(n.startswith(".f04-owned-") for n in tree.names(h.COL)))
                self.assertFalse((root/Path(*h.COL)/"index.json").exists())
            finally:tree.close()
    def test_actual_dirfd_parent_and_source_symlink_reject(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);tree=self.setup_tree(root)
            try:
                plan=self.plan("healthy",tree)
                target=root/"target";target.write_bytes(b"unrelated")
                dest=root/Path(*h.COL)/plan["filename"];dest.symlink_to(target)
                with self.assertRaises((ValueError,OSError)):h.snapshot(tree)
                self.assertEqual(target.read_bytes(),b"unrelated")
                dest.unlink()
                folder=root/Path(*h.COL);folder.rename(root/"oldcollection");folder.symlink_to(root/"oldcollection",target_is_directory=True)
                with self.assertRaises((ValueError,OSError)):h.write_orphan(self.c,tree,plan,lambda _:None)
                self.assertFalse((root/"oldcollection"/plan["filename"]).exists())
            finally:tree.close()
if __name__=="__main__":unittest.main()
