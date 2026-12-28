"""Synthetic receipt schema fixtures only; no age, Apple, native or upload."""
import copy
import os
from pathlib import Path
import plistlib
import struct
import sys
import subprocess
import tempfile
import unittest
import contract as c
import receipt as r
REPO=Path(sys.argv.pop(1)).resolve()
COMMIT=c.git(REPO,"rev-parse","HEAD").decode().strip()
RUN="123"
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s,cls.b=c.inputs(REPO);cls.seam,cls.prior,cls.g,cls.fl,cls.owned=cls.s.modules(REPO)
        _,cls.m=cls.s.source(REPO)
    def fixture(self):
        # Deliberately synthetic metadata/command rows for exercising receiver;
        # not an authenticated run, Apple build, signature or original.
        repo=Path("/private/synthetic/repo");scratch=Path("/private/synthetic/scratch")
        root,work,archive,derived=c.paths(scratch)
        python="/usr/bin/python3";plan=c.full_plan(self.s,self.b,REPO,scratch,python,repo)
        origin=100;deadline=origin+c.TOTAL
        audit=self.g.load_audit(REPO)
        generated=dict(sourceMapSHA256=self.s.POSTMAP,plists={n:self.g.blob(audit.canonical(v)) for n,v in audit.EXPECTED.items()},pbx=self.g.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;'))
        filelists={}
        for target,wanted in self.prior.targets(self.m).items():
            raw=b"\n".join(os.fsencode(str(root/n)) for n in wanted)+b"\n"
            filelists[target]=dict(path=f"Build/Intermediates.noindex/{target}.build/Objects-normal/arm64/{target}.SwiftFileList",raw=self.g.blob(raw),count=len(wanted),matchingSHA256=[c.sha(raw)])
        outputs={"prepare-source":(c.canon(dict(sourceMapSHA256=self.s.POSTMAP,sourceFiles=122))+b"\n",b""),
                 "xcode":(b"Xcode 27.3\nBuild version 27C47\n",b""),
                 "sdk-path":(b"/Applications/Xcode_27.3.app/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n",b""),
                 "sdk-version":(b"27.3\n",b""),"swift-version":(b"Apple Swift version synthetic\nTarget: arm64-apple-macosx26.0\n",b""),
                 "metal-probe":(b"Apple metal version 1\n",b""),"version":(b"Version: 2.46.0\n",b"")}
        signatures={};bins={}
        for kind,(bundle,bid,exe) in self.prior.BUNDLES.items():
            display=f"Identifier={bid}\nSignature=adhoc\nTeamIdentifier=not set\n".encode()
            ent=plistlib.dumps({self.s.GROUP:["group.com.jin.duoreader"]}) if kind in ("app","share") else b""
            signatures[kind]=self.s.signature(kind,bid,display,ent)
            outputs["arch-"+kind]=(b"arm64\n",b"")
            outputs["display-"+kind]=(b"",display);outputs["entitlements-"+kind]=(ent,b"")
            bins[kind]=dict(executable=bundle+"/"+exe,info=self.prior.payload(plistlib.dumps(dict(CFBundleIdentifier=bid,CFBundleExecutable=exe))),
                            binarySHA256=c.sha(kind.encode()),binaryBytes=32)
        t=dict(TestHostPath="__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app",UITargetAppPath="__TESTROOT__/Debug-iphonesimulator/DuoReader.app",TestBundlePath="__TESTHOST__/PlugIns/DuoReaderUITests.xctest")
        art=dict(planPath=self.prior.PLAN,plan=self.prior.payload(plistlib.dumps(dict(TestConfigurations=[dict(IsEnabled=True,TestTargets=[t])]))),binaries=bins)
        trace=[]
        for i,(label,cap,argv,cwd) in enumerate(plan):
            cutoff=deadline-sum(x[1]+c.REAP for x in plan[i+1:])-c.AUDIT-c.OUTER_RESERVE
            a,b=outputs.get(label,(b"",b""));start=origin+i*2
            trace.append(dict(label=label,start=start,end=start+1,cap=cap,cutoff=cutoff,argv=argv,cwd=str(cwd),status="ok",stdout=c.stream(a),stderr=c.stream(b)))
        result=dict(scope="precreate-signed-generic-build-only",sourceMapSHA256=self.s.POSTMAP,generatedBefore=generated,generatedAfter=generated,filelists=filelists,artifacts=art,signatures=signatures,metalSHA256="1"*64,generatorSHA256="2"*64,archiveSHA256=self.b.XCODEGEN_SHA,commands=trace,deviceCreated=False,appInstalled=False,nativeTest=False,visual="not-evaluated")
        return dict(schema=c.SCHEMA,run=RUN,commit=COMMIT,status="complete",origin=origin,deadline=deadline,repo=str(repo),scratch=str(scratch),python=python,trace=trace,finished=origin+2*len(plan),result=result)
    def parse(self,v,status="complete"):
        return r.parse(c.canon(v),RUN,COMMIT,REPO,status)
    def test_actual_local_prepare_worker_no_apple(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"build-source"
            p=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).with_name("sender.py").resolve()),"prepare","--repo",str(REPO),"--out",str(root)],capture_output=True,timeout=30,check=True)
            self.assertEqual(p.stdout,c.canon(dict(sourceMapSHA256=self.s.POSTMAP,sourceFiles=122))+b"\n")
            self.s.source_guard(REPO,root,self.m)
    def test_exact_instrumented_builder(self):
        raw=(REPO/c.DIR/"build.py").read_bytes()
        self.assertEqual(c.sha(c.derive(raw)),c.DERIVED_SHA)
        c.inputs(REPO,derived=True)
        with self.assertRaises(ValueError):c.derive(raw+b"\n")
    def test_synthetic_schema_complete_no_device(self):
        x=self.parse(self.fixture())
        self.assertTrue(x["complete"]);self.assertFalse(x["deviceCreated"] or x["appInstalled"] or x["nativeTest"])
        self.assertEqual(x["visual"],"not-evaluated")
    def test_bad_command_cap_argv_clock_and_incomplete(self):
        for mode in ("cap","argv","cutoff","clock","omit"):
            v=self.fixture();row=v["trace"][2]
            if mode=="cap":row["cap"]-=1
            if mode=="argv":row["argv"].append("simctl")
            if mode=="cutoff":row["cutoff"]+=1
            if mode=="clock":row["start"]=-1
            if mode=="omit":v["trace"].pop()
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.parse(v)
    def test_signature_and_raw_evidence_tamper(self):
        for mode in ("signature","display","filelist","generated","plan","archive"):
            v=self.fixture();q=v["result"]
            if mode=="signature":q["signatures"]["app"]["claims"]={}
            if mode=="display":
                row=next(x for x in v["trace"] if x["label"]=="display-app");row["stderr"]=c.stream(b"Signature=invalid\n")
            if mode=="filelist":
                f=q["filelists"]["DuoReader"];raw=self.g.decode_blob(f["raw"],self.fl.LIMIT);f["raw"]=self.g.blob(raw+raw.splitlines()[0]+b"\n")
            if mode=="generated":q["generatedBefore"]["pbx"]=self.g.blob(b"// INFOPLIST_FILE = Config/Reader.plist;")
            if mode=="plan":q["artifacts"]["planPath"]="wrong.xctestrun"
            if mode=="archive":q["archiveSHA256"]="0"*64
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.parse(v)
    def test_blocked_prefix_and_no_result(self):
        v=self.fixture();v.pop("result");v["status"]="blocked";v["trace"]=v["trace"][:3];v["blocker"]="OwnedError"
        row=v["trace"][-1];row.pop("stdout");row.pop("stderr");row.update(status="error",error="OwnedError")
        self.assertFalse(self.parse(v,"blocked")["actualSignedCompile"])
        v["blocker"]="OtherError"
        with self.assertRaises(ValueError):self.parse(v,"blocked")
        v["blocker"]="OwnedError";v["result"]={}
        with self.assertRaises(ValueError):self.parse(v,"blocked")
    def test_bounded_stream_and_wrong_identity(self):
        raw=b"x"*(c.TAIL+1);v=c.stream(raw);self.assertIsNone(c.replay_stream(v))
        v["tailSHA256"]="0"*64
        with self.assertRaises(ValueError):c.replay_stream(v)
        v=self.fixture()
        with self.assertRaises(ValueError):r.parse(c.canon(v),"999",COMMIT,REPO,"complete")
        # The frozen builder is a source ancestor, not the actual activation.
        wrong="0"*40 if COMMIT!="0"*40 else "1"*40
        with self.assertRaisesRegex(ValueError,"activation checkout"):r.parse(c.canon(v),RUN,wrong,REPO,"complete")
        v["commit"]=wrong
        with self.assertRaisesRegex(ValueError,"canonical signed-build envelope"):r.parse(c.canon(v),RUN,COMMIT,REPO,"complete")
if __name__=="__main__":unittest.main()
