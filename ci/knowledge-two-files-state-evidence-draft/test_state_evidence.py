"""Synthetic-only local request/ACK and state replay tests; never native."""
import json,os,tempfile,time,unittest,uuid,sys,struct,subprocess
from pathlib import Path
from unittest.mock import patch
import compose
import state_evidence as e
REPO=Path(sys.argv.pop(1)).resolve()
ORIGINAL=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 and not sys.argv[1].startswith('-') else REPO/compose.ORIGINAL

class Offline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.top=Path(tmp.name).resolve()
        self.out=self.top/"private";self.out.mkdir(mode=0o700)
        self.device=self.top/"device";self.device.mkdir()
        self.folder=self.device/"runner/Documents"/("knowledge-two-files-"+str(uuid.uuid4()))
        self.folder.mkdir(parents=True)
        self.phone=dict(udid=str(uuid.uuid4()).upper(),name="DuoKnowledge-"+str(uuid.uuid4()))
        self.host=compose.compile_evidence_host(REPO)
        self.state=self.host.State(REPO)
        self.callbacks=[];self.current=None
        owner=self
        class Native:
            root=owner.device;udid=owner.phone["udid"];name=owner.phone["name"];since=time.time()-.1
            def runner(self):return owner.device/"runner"
            def snapshot(self,stage):return owner.current
            def callbacks(self):return list(owner.callbacks)
        self.native=Native();self.h=self.host.Host(self.native,self.state)
        self.h.evidence=e.EvidenceSink(self.out,self.native,self.state)
        self.events=[dict(epoch=self.native.since-1),dict(epoch=self.native.since+.01)]
        self.stages={}
    def snapshot(self,stage):
        if stage.endswith("-export-confirmed"):return None
        n=1 if stage=="txt-import-returned" else 2
        if stage.endswith("-import-returned"):anchors=None
        elif stage=="txt-target-dwell":anchors=(1,0)
        elif stage=="epub-target-dwell":anchors=(0,8)
        else:anchors=self.host.ANCHORS[self.state.contract.STAGES.index(stage)]
        rows=[];originals={};prefs={}
        import plistlib
        for i,(raw,title,ext,paras) in enumerate(self.state.specs[:n]):
            digest=e.sha(raw);f=digest+ext;k="owned."+digest;rev="import-1:"+digest;target=self.state.contract.TARGET[i]
            rows.append(dict(id=digest,title=title,file=f,source=None));originals[f]=raw
            if anchors is not None:
                p=anchors[i];prefs[k+".paragraph"]=p
                prefs[k]=json.dumps(dict(page=p,paragraphCount=len(paras),visited=[target],
                   extracts=[dict(index=target,text=paras[target],capturedRevision=rev,dwellRevision=rev)])).encode()
        return json.dumps(dict(volumes=rows,removed=[])).encode(),(plistlib.dumps(prefs) if anchors is not None else b""),originals
    def checkpoint(self,stage):
        self.current=self.snapshot(stage)
        plan=self.state.callback_plan(stage)
        for b,event,f,d in plan[len(self.callbacks):]:
            self.callbacks.append(dict(bundle=b,event=event,file=f,digest=d,time=time.time()))
        t=time.time();nonce=str(uuid.uuid4())
        path=self.folder/(stage+".request");path.write_text(json.dumps(dict(name=stage,nonce=nonce,time=str(t))))
        req=self.h.inspect(stage)
        plan,record=self.state.validate(stage,self.callbacks,self.current,self.native.since,t)
        begin=time.time();self.h.acknowledge(stage,req,self.current,plan,record);end=time.time()
        self.stages[stage]=(t,begin,end)
    def full(self):
        for s in e.STAGES:self.checkpoint(s)
        self.h.evidence.finish()
    def replay(self):return e.replay(REPO,self.out,self.phone,self.events,self.stages)
    def dir(self,stage):
        return e.stage_folder(self.out/"state-evidence",e.STAGES.index(stage),stage)
    def mutate_meta(self,stage,fn):
        d=self.dir(stage);p=d/"state.json";m=json.loads(p.read_bytes());fn(m)
        raw=e.canonical(m);p.write_bytes(raw)
        ack=d/"ack.json";a=json.loads(ack.read_bytes());a["stateSHA256"]=e.sha(raw);ack.write_bytes(e.canonical(a))
    def test_actual_local_ack_and_full_replay_synthetic_only(self):
        self.full();result=self.replay()
        self.assertEqual(result["checkpoints"],13);self.assertEqual(result["stateSnapshots"],7)
        self.assertEqual(result["prerequisiteSnapshots"],4);self.assertEqual(result["callbackEvents"],6)
        self.assertEqual(result["visual"],"not-evaluated")
    def test_missing_stage(self):
        self.full();(self.dir("txt_reader")/"ack.json").unlink()
        with self.assertRaises(ValueError):self.replay()
    def test_snapshot_original_changed(self):
        self.full();d=self.dir("epub_focus");p=next(d.glob("*.txt"));p.write_bytes(b"X"+p.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError,"snapshot bytes changed"):self.replay()
    def test_self_consistent_modified_record_rejected_by_existing_contract(self):
        import plistlib
        self.full();d=self.dir("child_focus");p=d/"prefs.bin"
        prefs=plistlib.loads(p.read_bytes());k=next(k for k in prefs if not k.endswith(".paragraph"))
        r=json.loads(prefs[k]);r["bookmarks"]=[0];prefs[k]=json.dumps(r).encode();raw=plistlib.dumps(prefs);p.write_bytes(raw)
        self.mutate_meta("child_focus",lambda m:m["files"].update({"prefs.bin":e.info(raw)}))
        with self.assertRaisesRegex(ValueError,"Atlas changed records"):self.replay()
    def test_wrong_callback_with_rehashed_meta(self):
        self.full()
        self.mutate_meta("txt-export-confirmed",lambda m:m["callbacks"][0].update(bundle="wrong"))
        with self.assertRaisesRegex(ValueError,"wrong callback"):self.replay()
    def test_callback_timestamp_stale(self):
        self.full()
        self.mutate_meta("txt-export-confirmed",lambda m:m["callbacks"][0].update(time=m["since"]-1))
        with self.assertRaisesRegex(ValueError,"stale"):self.replay()
    def test_wrong_session(self):
        self.full()
        self.mutate_meta("child_focus",lambda m:m.update(runnerSession="knowledge-two-files-"+str(uuid.uuid4())))
        with self.assertRaisesRegex(ValueError,"runner identity"):self.replay()
    def test_wrong_nonce_ack(self):
        self.full();d=self.dir("txt_reader");p=d/"ack.bin";p.write_bytes(str(uuid.uuid4()).encode())
        a=json.loads((d/"ack.json").read_bytes());a["ack"]=e.info(p.read_bytes());(d/"ack.json").write_bytes(e.canonical(a))
        with self.assertRaisesRegex(ValueError,"nonce"):self.replay()
    def test_duplicate_nonce_rejected(self):
        self.full()
        first=json.loads((self.dir("txt-export-confirmed")/"state.json").read_bytes())["nonce"]
        d=self.dir("epub-export-confirmed");f=d/"request.bin";r=json.loads(f.read_bytes());r["nonce"]=first;raw=e.canonical(r);f.write_bytes(raw)
        self.mutate_meta("epub-export-confirmed",lambda m:(m.update(nonce=first),m["files"].update({"request.bin":e.info(raw)})))
        ack=d/"ack.bin";ack.write_bytes(first.encode());a=json.loads((d/"ack.json").read_bytes());a["ack"]=e.info(ack.read_bytes());(d/"ack.json").write_bytes(e.canonical(a))
        with self.assertRaisesRegex(ValueError,"duplicate nonce"):self.replay()
    def test_extra_evidence_file(self):
        self.full();(self.dir("before_atlas")/"extra").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError,"unexpected checkpoint files"):self.replay()
    def test_symlink_rejected(self):
        self.full();p=self.dir("before_atlas")/"prefs.bin";p.unlink();p.symlink_to(self.dir("epub_focus")/"prefs.bin")
        with self.assertRaises(ValueError):self.replay()
    def test_permission_rejected(self):
        self.full();(self.dir("before_atlas")/"prefs.bin").chmod(0o644)
        with self.assertRaisesRegex(ValueError,"not private"):self.replay()
    def test_size_bound(self):
        self.full()
        with patch.object(e,"MAX_TOTAL",10):
            with self.assertRaisesRegex(ValueError,"total bound"):self.replay()
    def test_mutation_during_capture_prevents_actual_ack(self):
        self.checkpoint(e.STAGES[0]);self.checkpoint(e.STAGES[1])
        sink=self.h.evidence
        original=sink.before_ack
        def change(stage,request,snapshot,callbacks):
            original(stage,request,snapshot,callbacks)
            cat,prefs,files=self.current
            self.current=(cat,prefs+b"x",files)
        with patch.object(sink,"before_ack",side_effect=change):
            with self.assertRaisesRegex(ValueError,"native evidence changed before actual ACK"):
                self.checkpoint(e.STAGES[2])
        self.assertFalse((self.folder/(e.STAGES[2]+".ack")).exists())
        self.assertFalse((self.dir(e.STAGES[2])/"ack.json").exists())
    def test_missing_sink_prevents_ack(self):
        del self.h.evidence
        with self.assertRaisesRegex(ValueError,"private checkpoint evidence required"):self.checkpoint(e.STAGES[0])
        self.assertFalse((self.folder/(e.STAGES[0]+".ack")).exists())
    def test_preexisting_evidence_refuses_overwrite(self):
        with self.assertRaises(FileExistsError):e.EvidenceSink(self.out,self.native,self.state)
    def test_original_wrapper_synthetic_metadata_only(self):
        if not ORIGINAL.exists():self.skipTest("exact original evaluator draft not available; pass explicit pinned source path")
        self.full()
        g=compose.load(e.read(ORIGINAL.parent,ORIGINAL,2<<20),ORIGINAL,"k2_test_original")
        self.assertEqual(e.sha(ORIGINAL.read_bytes()),compose.PINS[compose.ORIGINAL])
        prep=g.module(REPO,"ci/knowledge-two-files-lifecycle-draft/prepare_build.py")
        commit=subprocess.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
        rows=prep.source_rows(REPO,commit)
        def put(name,value):
            p=self.out/name
            p.write_text(value if isinstance(value,str) else json.dumps(value));p.chmod(0o600)
        put("source-manifest.json",dict(sourceCommit=commit,trees=prep.TREES,sourceSHA256={k:e.sha(v) for k,v in rows.items()},case=g.CASE,scope="diagnostic source only"))
        put("binary-pins.json",dict(apps={b:"a"*64 for b in (prep.BUNDLE,prep.RUNNER,*prep.DONORS)},xctestPluginSHA256="b"*64,xctestrunSHA256="c"*64))
        phone=dict(self.phone,ios="27.3",model="iPhone18,3",kind=g.TYPE,display="0",pixels=g.PIXELS,case=g.CASE)
        put("phone.json",phone)
        put("displays.txt","(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206,2622}\n")
        since=self.native.since
        last=self.stages[e.STAGES[-1]][-1]
        put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0,startTime=since+.004,finishTime=last+.01,
             devicesAndConfigurations=[dict(device=dict(deviceId=phone["udid"],deviceName=phone["name"],modelName="iPhone 17",architecture="arm64",osVersion="27.3",osBuildNumber="24C64",platform="iOS Simulator"),passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)]))
        put("cleanup.json",dict(udid=phone["udid"],created=True,cleanupConfirmed=True))
        events=[dict(event="device-created",epoch=since-1,udid=phone["udid"],name=phone["name"]),
                dict(event="record-request",epoch=since+.001,codec="hevc",display="0"),dict(event="record-ready",epoch=since+.002),dict(event="test-start",epoch=since+.003)]
        log=["/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /build/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id="+phone["udid"]+"' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:"+g.CASE,
             "Test Case '-[DuoReaderUITests.KnowledgeTwoFilesTests testTwoFilesKnowledgeReturn]' started."]
        for stage,(req,begin,ack) in self.stages.items():
            events.extend([dict(event="checkpoint",epoch=begin,stage=stage,requestEpoch=req),dict(event="ack",epoch=ack,stage=stage)])
            log.append("D09 "+stage+" "+str(ack))
        log.append("Test Case '-[DuoReaderUITests.KnowledgeTwoFilesTests testTwoFilesKnowledgeReturn]' passed (1 seconds).")
        put("xctest.log","\n".join(log));put("record.log","Recording started\n")
        # Deliberately metadata-only MP4 atoms, no real compressed pixels or native decode.
        def box(k,v):return struct.pack(">I4s",len(v)+8,k)+v
        def full(k,v):return box(k,b"\0"*4+v)
        visual=bytearray(78);struct.pack_into(">HH",visual,24,*g.PIXELS)
        table=full(b"stsd",struct.pack(">I",1)+box(b"hvc1",visual))+full(b"stsz",struct.pack(">II",1,3))+full(b"stts",struct.pack(">III",1,3,150))
        mdhd=full(b"mdhd",struct.pack(">IIII",0,0,600,450)+b"\0"*4)
        handler=full(b"hdlr",b"\0"*4+b"vide"+b"\0"*12)
        movie=box(b"mdat",b"xxx")+box(b"moov",box(b"trak",box(b"mdia",mdhd+handler+box(b"minf",box(b"stbl",table)))))
        (self.out/(g.STEM+".mp4")).write_bytes(movie)
        identity=g.movie_identity(self.out)
        events.extend([dict(event="record-stop",epoch=last+.02,**identity),dict(event="diagnostic-complete",epoch=last+.03,state="state checkpoints only; native original recording and receipt still required",acceptance="unverified-original-sample-and-visual-gates")])
        put("events.jsonl","\n".join(json.dumps(r) for r in events))
        ledger="01-knowledge 0 0\n01-knowledge 1 0.25\n01-knowledge 2 0.5\nDECODED 01-knowledge 3 maxGap 0.25 codec hevc\n"
        put("pts.txt",ledger);put("decoder.json",dict(sourceSHA256=e.sha(g.decoder_source(REPO)),original=identity,ledgerSHA256=e.sha(ledger.encode()),toolchain=["Xcode 27.3","Build version 27C47","27.3"],architecture="arm64"))
        res=compose.evaluate_with_state(REPO,self.out,commit=commit,expected_udid=phone["udid"],original_gate_path=ORIGINAL)
        self.assertEqual(res["stateSnapshotReplay"]["stateSnapshots"],7)
        self.assertEqual(res["nativeVisualAcceptance"],"not-evaluated");self.assertEqual(res["receipt"],"not-created")
        original_replay=e.replay
        def tamper(*args):
            result=original_replay(*args);put("record.log","Recording started\nchanged after replay")
            return result
        with patch.object(e,"replay",side_effect=tamper):
            with self.assertRaisesRegex(ValueError,"original evidence changed"):compose.evaluate_with_state(REPO,self.out,commit=commit,expected_udid=phone["udid"],original_gate_path=ORIGINAL)
    def test_compose_exact_source_and_scope(self):
        self.assertEqual(e.sha(compose.render_host(REPO)),e.INTEGRATION["hostDiagnosticSHA256"])
        self.assertEqual(e.sha(compose.render_lifecycle(REPO)),e.INTEGRATION["lifecycleDiagnosticSHA256"])
        m=compose.compile_evidence_lifecycle(REPO)
        self.assertTrue(callable(m.diagnostic))
        with patch.dict(compose.PINS,{compose.HOST:"0"*64}):
            with self.assertRaises(ValueError):compose.render_host(REPO)
if __name__=="__main__":unittest.main()
