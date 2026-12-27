"""Exact V3 source and feedback proof regressions; synthetic, not a native rerun."""
import contextlib,hashlib,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
DIR="ci/a06-owned-cold-native-v3-draft"
BASE="3ad69e3740e5b8a511213b250d434ad4452cbe85"
FILES={"README.md","OwnedBrightnessFeedback.swift","OwnedBrightnessFeedbackChecks.swift","OwnedReadingAppearanceColdTests.swift","source_v3.py","v3.py","run.sh","test_v3.py"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        ref=sp.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
        cls.git("checkout","-q","--detach",ref)
        cls.dest=cls.root/DIR
        if cls.dest.exists():
            assert {p.name for p in cls.dest.iterdir()}==FILES
            assert all((cls.dest/n).read_bytes()==(HERE/n).read_bytes() for n in FILES)
        else:
            cls.dest.mkdir()
            for n in FILES:shutil.copyfile(HERE/n,cls.dest/n)
            cls.git("add",DIR);cls.git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic V3 source")
        cls.ref=cls.git("rev-parse","HEAD").decode().strip()
        sys.path[:0]=[str(cls.dest),str(cls.root/"ci")]
        import v3,test_d09_original_gate as synthetic
        cls.v=v3;cls.t=synthetic
    @classmethod
    def git(cls,*args):return sp.check_output(["git","-C",str(cls.root),*args],timeout=90)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_exact_reconstruct_and_strict_generated_filelist(self):
        v=self.v;root=self.root;cwd=Path.cwd()
        try:
            os.chdir(root)
            sp.run([sys.executable,"-I","-B",str(self.dest/"source_v3.py"),"prepare","--ref",self.ref],check=True,timeout=180)
            _,_,first,_,initial,final,capture=v.src3.reconstruct(root,self.ref,True)
            self.assertEqual(len(final),33);self.assertEqual(v.src3.mapsha({n:sha(b) for n,b in final.items()}),v.src3.FINAL_MAP)
            self.assertEqual(sha((root/v.src3.legacy.TEST_PATH).read_bytes()),v.src3.FIXTURE)
            for n,b in capture.items():self.assertEqual((root/n).read_bytes(),b)
            p=root/"DuoReader.xcodeproj";p.mkdir();(p/"project.pbxproj").write_text('INFOPLIST_FILE = "Config/Reader.plist";\nINFOPLIST_FILE = "Config/Share.plist";\n')
            for name,value in first.audit.EXPECTED.items():(root/name).write_bytes(plistlib.dumps(value))
            proof=root/"citation-proof";proof.mkdir()
            prior=v.src3.verify_generated(root,self.ref);(proof/"a06-generated.json").write_text(json.dumps(prior))
            products=root/"build/Build/Products/Debug-iphonesimulator"
            for rel in ("DuoReader.app/DuoReader","DuoReader.app/PlugIns/BookShare.appex/BookShare","DuoReaderUITests.xctest/DuoReaderUITests"):
                file=products/rel;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(b"synthetic binary presence only")
            inter=root/"build/Build/Intermediates.noindex"
            for target,prefix in (("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/")):
                file=inter/(target+".build/Objects-normal/arm64/Files.SwiftFileList");file.parent.mkdir(parents=True)
                file.write_text("\n".join(sorted(str((root/n).resolve()) for n in final if n.startswith(prefix)))+"\n")
            v.configure();report=v.old.build_report(root,self.ref)
            self.assertEqual(report["filelists"]["DuoReader"]["required"],31)
            self.assertEqual(report["filelists"]["DuoReaderUITests"]["required"],2)
            (proof/"run.log").write_text("A06_V2_COMPILED "+v.canonical(report)+"\n")
            with contextlib.redirect_stdout(io.StringIO()) as output:v.old.report_built(root,self.ref,final=True)
            self.assertIn("A06_V2_FINAL",output.getvalue())
            path=root/v.src3.legacy.TEST_PATH;original=path.read_bytes();path.write_bytes(original+b"\n")
            with self.assertRaises(RuntimeError):v.old.build_report(root,self.ref)
            path.write_bytes(original)
        finally:
            os.chdir(cwd);self.git("reset","--hard",self.ref);self.git("clean","-fd","--","DuoReader","DuoReaderUITests","Config","DuoReader.xcodeproj","citation-proof","build")
    def receipt(self,observed=(81,82)):
        v=self.v;t=self.t;v.configure();f=t.NativeOriginalGateTest();f.setUp();self.addCleanup(f.doCleanups);f.fixture(v.old.CASE);out=f.out
        rows=["A06_SOURCE_PREPARED "+v.src3.EXPERIMENT+" "+v.src3.FIXTURE,v.HOST,"A06_CREATED_UUID "+t.UDID,"A06_GENERATED_SCOPE audit-before"]
        plists={p:"a"*64 for p in ("Config/Reader.plist","Config/Share.plist")}
        for p,h in plists.items():rows.extend(["GENERATED_PLIST "+p+" "+h]*2)
        rows.append("A06_GENERATED_SCOPE audit-after")
        report=dict(plists=plists,filelists={p:dict(required=i,matchingFileSHA256=["b"*64]) for p,i in (("DuoReader",31),("DuoReaderUITests",2))})
        rows.extend(["A06_V2_COMPILED "+v.canonical(report),"A06_COLD no-reader-process"])
        storage=dict(archive_bytes=True,archive_single=True,catalog=True,no_pending=True,durable_single_callback=True);appearance=dict(points=22,paper="薄荷",brightness=82)
        for i,k in enumerate(v.old.MARKS):
            epoch=103+i*3 if i<2 else 153+(i-2)*5
            rows.append(f"D09 {k} {epoch}")
            if k=="a06-brightness-adjust":
                rows.append(f"A06_SLIDER_FEEDBACK_START 100 3 0.7 {epoch+0.8}")
                positions=[.5,.5+1/36,(.5+.5+1/36)/2]
                for idx,value in enumerate(observed,1):
                    rows.append(f"A06_SLIDER_FEEDBACK_STEP {idx} {positions[idx-1]} {value} 3 0.7 {epoch+0.8+idx*0.8}")
            if k in ("a06-before-restart","a06-reader-terminated","a06-cold-settings-verified"):
                stage,pids={"a06-before-restart":("first",[100]),"a06-reader-terminated":("stopped",[]),"a06-cold-settings-verified":("reopened",[101])}[k]
                rows.append("A06_CHECKPOINT "+stage+" "+json.dumps(dict(storage=storage,appearance=appearance,pids=pids)))
        rows.extend(["A06_FINAL "+json.dumps(dict(storage=storage,appearance=appearance)),"A06_CLEANUP "+json.dumps(dict(steps=dict(shutdown="ok",delete="ok",cleanupVerify="ok"),observations=dict(cleanupVerify="absent"),shutdownConfirmed=True,deleteConfirmed=True,shutdownStateObserved=False,cleanupAbsenceConfirmed=True,cleanupConfirmed=True)),"A06_V2_FINAL "+v.canonical(report)])
        f.put("run.log","\n".join(rows)+"\n");f.put("checks.json",dict(callback=True,byte_match=True,catalog=True,lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True)))
        events=[json.loads(x) for x in (out/"clips.jsonl").read_text().splitlines()];pts=[]
        for name,endspan in (("01-export",8),("02-import",178)):
            movie=out/(name+".mp4");values=[i/4 for i in range(endspan*4+1)]
            t.make_fixture(movie,values,v.old.gate.PIXELS);pts.extend([f"{name} {i} {x}" for i,x in enumerate(values)]+[f"DECODED {name} {len(values)} maxGap 0.25"])
            for row in events:
                if row["clip"]!=name:continue
                start,end=(100,110) if name=="01-export" else (150,330)
                row["epoch"]={"request":start,"ready":start+1,"released":start+2,"result":end,"stop":end+1,"original":end+2}[row["phase"]]
                if row["phase"]=="request":row["runner"]=start-.1
                if row["phase"]=="result":row["runner"]=end-.1
                if row["phase"]=="stop":row["size"]=movie.stat().st_size
                if row["phase"]=="original":row["sha256"]=v.d09.movie_digest(movie)
        f.put("clips.jsonl","\n".join(json.dumps(x) for x in events));f.put("pts.txt","\n".join(pts));return f
    def test_full_feedback_manifest_and_strict_old_gates(self):
        v=self.v
        for observed in ((81,82),(81,83,82)):
            f=self.receipt(observed)
            with contextlib.redirect_stdout(io.StringIO()) as out:v.validate(f.out)
            log=f.out/"run.log";log.write_text(log.read_text()+out.getvalue());f.manifest()
            old,span,trace=v.binding(f.out,"123","a"*40)
            self.assertEqual(old["mode"],"manifest-bound-replay")
            self.assertEqual(span["02-import"]["decodedSpan"],178)
            self.assertEqual(tuple(x["percent"] for x in trace["steps"]),observed)
            raw=log.read_text()
            for bad in (raw.replace("A06 SLIDER FEEDBACK GATE OK ","A06 WRONG "),raw.replace(v.src3.EXPERIMENT,"a06-owned-real-files-cold-v1"),raw.replace(v.MARKER,"A06_REAL_FILES_COLD_APPEARANCE_V2_PASS"),raw.replace(v.HOST,"A06_HOST_MISSING"),raw.replace(v.HOST,v.HOST+"\n"+v.HOST)):
                log.write_text(bad);f.manifest()
                with self.assertRaises(RuntimeError):v.binding(f.out,"123","a"*40)
            log.write_text(raw)
    def test_stall_wrong_direction_infinite_and_false_marker(self):
        v=self.v
        initial=dict(percent=100,samples=3,seconds=.7,epoch=1.)
        def row(i,p,value):return dict(attempt=i,position=p,percent=value,samples=3,seconds=.7,epoch=i+1.)
        for steps in ([row(1,.5,100)],[row(1,.5,81),row(2,.5+1/36,80)],
            [row(1,.5,78),row(2,.5+4/36,79),row(3,.5+7/36,80),row(4,.75,81)],
            [row(1,.5,81)]*5,[row(1,.5,81),row(2,.5,82)],[row(1,.5,82),row(2,.6,82)]):
            with self.assertRaises(RuntimeError):v.replay(initial,steps)
        f=self.receipt((81,82));log=f.out/"run.log";raw=log.read_text()
        for transform in (lambda s:s.replace(" 81 3 0.7 "," 81 1 0.7 "),lambda s:s.replace(" 81 3 0.7 "," 81 3 0.1 "),
                          lambda s:s.replace(" 81 3 0.7 "," 100 3 0.7 "),lambda s:s.replace(" 82 3 0.7 "," 81 3 0.7 "),
                          lambda s:s.replace("D09 a06-brightness-82 ","D09 a06-brightness-missing "),
                          lambda s:s.replace("A06_SLIDER_FEEDBACK_STEP 2 ","A06_SLIDER_FEEDBACK_STEP 9 ")):
            bad=transform(raw);self.assertNotEqual(bad,raw);log.write_text(bad)
            with self.assertRaises(RuntimeError):v.binding(f.out)
        log.write_text(raw)
        # Actual old full original gate rejects non-increasing decoded rows
        # and separately a duplicate in the synthetic raw encoded sample table.
        pts=f.out/"pts.txt";original_pts=pts.read_text()
        pts.write_text(original_pts.replace("02-import 1 0.25","02-import 1 0.0"))
        with self.assertRaises(RuntimeError):v.binding(f.out)
        pts.write_text(original_pts)
        values=[i/4 for i in range(178*4+1)];values[2]=values[1]
        self.t.make_fixture(f.out/"02-import.mp4",values,v.old.gate.PIXELS)
        f.refresh_event_digest("02-import")
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):v.binding(f.out)
    def test_exact_fixture_and_runner_delta(self):
        v=self.v;old=(REPO/"ci/a06-owned-cold-native-draft/OwnedReadingAppearanceColdTests.swift").read_text()
        new=(HERE/"OwnedReadingAppearanceColdTests.swift").read_text()
        helper=(HERE/"OwnedBrightnessFeedback.swift").read_text().split("\n\n",1)[1]
        self.assertEqual(new.count(helper),1)
        restored=new.replace(helper+"\n","",1)
        start="    // Read the actual visible percent,";end="    func testRealFilesTXTSharedAppearanceCold() throws {"
        i=restored.index(start);j=restored.index(end,i);restored=restored[:i]+restored[j:]
        restored=restored.replace("        try adjustOwnedBrightness(reader, slider: a06Brightness)","        a06Brightness.adjust(toNormalizedSliderPosition: 0.5)")
        self.assertEqual(restored,old)
        self.assertIn("samples += 1",new);self.assertIn("now - since >= 0.6",new)
        self.assertIn("for _ in 0..<12",new);self.assertIn("slider.adjust(toNormalizedSliderPosition: CGFloat(position))",new)
        code="\n".join(l for l in new.splitlines() if not l.lstrip().startswith("//"))
        self.assertNotIn("UserDefaults",code);self.assertNotIn("launchArguments",code)
        runner=(HERE/"run.sh").read_text()
        a=runner.index("# One actual new pure policy host test")
        b=runner.index('python3 -I -B "$bound" 300 xcrun swiftc -O ci/phone_decode.swift',a)
        host=runner[a:b]
        self.assertIn('xcrun --sdk macosx swiftc -swift-version 5',host)
        self.assertIn('test "$(grep -xc \'A06_BRIGHTNESS_FEEDBACK_HOST_OK\' "$out/run.log")" = 1',host)
        self.assertEqual(host.count('python3 -I -B "$bound" 30 "$decoder/feedback"'),1)
        self.assertLess(b,runner.index('PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)'))
        runner=(runner[:a]+runner[b:]).replace(DIR+"/source_v3.py","ci/a06-owned-cold-native-draft/source.py").replace(DIR+"/v3.py","ci/a06-owned-cold-native-v2-draft/v2.py")
        self.assertEqual(runner,(REPO/"ci/a06-owned-cold-native-v2-draft/run.sh").read_text())
        sp.run(["bash","-n",str(HERE/"run.sh")],check=True)
    @unittest.skipUnless(shutil.which("swiftc"),"Swift compiler unavailable; pure feedback actual host pending")
    def test_pure_actual_feedback_swift(self):
        binary=Path(self.temp.name)/"feedback"
        sp.run(["swiftc",str(HERE/"OwnedBrightnessFeedback.swift"),str(HERE/"OwnedBrightnessFeedbackChecks.swift"),"-o",str(binary)],check=True,timeout=120)
        self.assertEqual(sp.check_output([str(binary)],text=True,timeout=30).splitlines(),["A06_BRIGHTNESS_FEEDBACK_HOST_OK"])
if __name__=="__main__":unittest.main()
