"""Full synthetic v3 state+original receipt, no native/content/audio."""
import ast,io,json,math,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import outer as o
import pack_worker as w
ROOT=Path.cwd().resolve();WORKER=Path(__file__).resolve().with_name("pack_worker.py")
RUN="1234567"
class Worker(unittest.TestCase):
    def fixture(self):
        commit=sp.check_output(["git","rev-parse","HEAD"],text=True).strip();adapter=w.load(ROOT,commit);r,v=adapter.load(ROOT,commit)
        path=ROOT/"ci/knowledge-two-files-structural-receipt-draft/test_receipt.py";raw=path.read_bytes();self.assertEqual(o.sha(raw),"b45b87d347934b44a2954f4b3dfc7feb22678f6895ecdd1ea513de8aa9295031")
        text=raw.decode().replace("import receipt as r\n","");line="REPO=Path.cwd().resolve();RUN='987654321';COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()";self.assertEqual(text.count(line),1);text=text.replace(line,"")
        ns=dict(__name__="k2_wrapper_v3_synthetic_fixture",REPO=ROOT,RUN=RUN,COMMIT=commit,r=r);exec(compile(text,str(path),"exec"),ns)
        fixture=ns["Receipt"]("test_exact_private_round_trip_and_negative_transport");self.addCleanup(fixture.doCleanups);out,udid=fixture.fixture()
        self.assertEqual(json.loads((out/"state-evidence/integration.json").read_bytes())["schema"],"K2-STATE-3")
        events=[json.loads(x) for x in (out/"events.jsonl").read_text().splitlines()]
        # Only synthetic fixture original metadata changes. State/request/
        # ACK timings and source hashes stay the exact historical fixture.
        ticks=math.floor((events[-2]["epoch"]-events[1]["epoch"])*600)
        self.rewrite(out,events,[0,ticks//2/600,ticks/600],r,v)
        return adapter,r,v,out,udid,commit,events
    def rewrite(self,out,events,pts,r,v):
        rev,state,comp,life,host=v.bound(ROOT);g=comp.load(comp.source(ROOT,comp.ORIGINAL),ROOT/comp.ORIGINAL,"k2_test_original")
        raw=(ROOT/"ci/knowledge-two-files-original-draft/test_gate.py").read_bytes()
        self.assertEqual(o.sha(raw),"4ae27071cf4a7ad28e08834c8cecc16cb8afdd982aa5e8036073a6f277c7a114")
        import struct
        nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name in ("box","full","metadata_only")]
        self.assertEqual(len(nodes),3);env=dict(g=g,struct=struct)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"synthetic metadata exact builder","exec"),env)
        env["metadata_only"](out/(g.STEM+".mp4"),pts)
        identity=g.movie_identity(out);events[-2].update(identity)
        text="".join(f"{g.STEM} {i} {p}\n" for i,p in enumerate(pts))+f"DECODED {g.STEM} {len(pts)} maxGap {max(b-a for a,b in zip(pts,pts[1:]))} codec hevc\n"
        for name,content in (("events.jsonl","\n".join(json.dumps(x) for x in events)),("pts.txt",text),("decoder.json",json.dumps(dict(sourceSHA256=g.sha(g.decoder_source(ROOT)),original=identity,ledgerSHA256=g.sha(text.encode()),toolchain=["Xcode 27.3","Build version 27C47","27.3"],architecture="arm64")))):
            (out/name).write_text(content);(out/name).chmod(0o600)
    def receive(self,adapter,raw,commit,udid):
        with tempfile.TemporaryDirectory() as t:
            return adapter.receive(ROOT,io.BytesIO(raw),Path(t).resolve(),run=RUN,commit=commit,udid=udid)
    def test_v3_roundtrip_and_old_version_isolation(self):
        adapter,r,v,out,udid,commit,events=self.fixture();stream=io.BytesIO();m=adapter.pack(ROOT,out,stream,run=RUN,commit=commit,udid=udid)
        self.assertEqual(m["version"],"K2-STRUCTURAL-3")
        actual=self.receive(adapter,stream.getvalue(),commit,udid);self.assertEqual((actual["semanticReplay"],actual["visualReview"]),("verified","not-evaluated"))
        import tarfile
        with tarfile.open(fileobj=io.BytesIO(stream.getvalue()),mode="r:") as archive:
            report=json.load(archive.extractfile("structural.json"))
        self.assertEqual(report["evaluator"]["originalCoverage"]["requiredMarkers"],13)
        self.assertEqual(report["evaluator"]["stateSnapshotReplay"]["callbackEvents"],6)
        self.assertEqual(report["evaluator"]["stateSnapshotReplay"]["stateSnapshots"],7)
        old=adapter.module(ROOT,commit,adapter.V2,"old_v2_negative")
        with self.assertRaisesRegex(ValueError,"manifest identity"):self.receive(old,stream.getvalue(),commit,udid)
        old_stream=io.BytesIO();old.pack(ROOT,out,old_stream,run=RUN,commit=commit,udid=udid)
        with self.assertRaisesRegex(ValueError,"manifest identity"):self.receive(adapter,old_stream.getvalue(),commit,udid)
    def test_short_original_and_prefix_rejected_before_stream(self):
        adapter,r,v,out,udid,commit,events=self.fixture()
        old=adapter.module(ROOT,commit,adapter.V2,"old_v2_negative")
        # Keep coherent raw/decoder/hash but remove 50ms of duration.
        ticks=math.floor((events[-2]["epoch"]-events[1]["epoch"])*600)
        saved=[0,ticks//2/600,ticks/600];short=max(2,ticks-30)
        self.rewrite(out,events,[0,short//2/600,short/600],r,v)
        old.pack(ROOT,out,io.BytesIO(),run=RUN,commit=commit,udid=udid)
        stream=io.BytesIO()
        with self.assertRaisesRegex(ValueError,"cannot guarantee"):adapter.pack(ROOT,out,stream,run=RUN,commit=commit,udid=udid)
        self.assertEqual(stream.getvalue(),b"")
        self.rewrite(out,events,saved,r,v)
        stage=out/"state-evidence/02-epub-export-confirmed";p=stage/"state.json";oldraw=p.read_bytes();ack=stage/"ack.json";oldack=ack.read_bytes();meta=json.loads(oldraw);row=meta["callbacks"][0];row["time"]=(meta["since"]+row["time"])/2
        raw=o.canonical(meta);p.write_bytes(raw);a=json.loads(oldack);a["stateSHA256"]=o.sha(raw);ack.write_bytes(o.canonical(a))
        with self.assertRaisesRegex(ValueError,"previous ACKed callback rows changed"):adapter.pack(ROOT,out,io.BytesIO(),run=RUN,commit=commit,udid=udid)
        p.write_bytes(oldraw);ack.write_bytes(oldack);(out/"state-evidence/13-txt_reader/ack.bin").unlink()
        with self.assertRaises(FileNotFoundError):adapter.pack(ROOT,out,io.BytesIO(),run=RUN,commit=commit,udid=udid)
    def test_exact_frozen_span_tree_rejects_tracked_drift(self):
        commit=sp.check_output(["git","rev-parse","HEAD"],text=True).strip();adapter=w.load(ROOT,commit)
        with tempfile.TemporaryDirectory() as t:
            repo=Path(t)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(ROOT),str(repo)],check=True)
            def git(*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],text=True)
            git("checkout","-q","--detach",commit)
            p=repo/"ci/knowledge-two-files-span-draft/README.md";p.write_text(p.read_text()+"drift\n")
            git("add",str(p));git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic span tree drift")
            with self.assertRaisesRegex(ValueError,"exact historical span source tree"):
                adapter.load(repo,git("rev-parse","HEAD").strip())
    def test_actual_age_pipe_synthetic(self):
        adapter,r,v,out,udid,commit,events=self.fixture()
        age=ROOT.parent/"tools-local/age/age"
        if not age.is_file():self.skipTest("authorized local age unavailable; exact v3 pack/replay covered separately")
        self.assertEqual(sp.check_output([str(age),"--version"],text=True).strip(),"v1.3.1")
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();root.chmod(0o700);folder=root/"boundary";transfer=root/"transfer";transfer.mkdir(mode=0o700);cancel=o.Cancel()
            import time
            o.init(ROOT,folder,time.monotonic(),RUN,commit,cancel)
            left=[sys.executable,"-I","-B",str(WORKER),"--repo",str(ROOT),"--out",str(out),"--run",RUN,"--commit",commit,"--udid",udid]
            digest=o.seal(folder,transfer,RUN,commit,udid,left,age,cancel)
            self.assertEqual(o.guard(folder,transfer,RUN,commit,cancel),digest)
            state=o.read(folder/"transfer.json");self.assertEqual((state["receiptVersion"],state["stateSchema"],state["result"]),("K2-STRUCTURAL-3","K2-STATE-3","structural-only"))
            self.assertTrue((transfer/"object.age").is_file())
            ticks=math.floor((events[-2]["epoch"]-events[1]["epoch"])*600);short=max(2,ticks-30)
            self.rewrite(out,events,[0,short//2/600,short/600],r,v)
            folder2=root/"boundary2";transfer2=root/"transfer2";transfer2.mkdir(mode=0o700);o.init(ROOT,folder2,time.monotonic(),RUN,commit,cancel)
            with self.assertRaises(RuntimeError):o.seal(folder2,transfer2,RUN,commit,udid,left,age,cancel)
            self.assertEqual(list(transfer2.iterdir()),[])
if __name__=="__main__":unittest.main()
