"""Exact V4 native33 and real precision feedback proof regressions; synthetic, not a native rerun."""
import contextlib,hashlib,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
DIR="ci/a06-owned-cold-native-v4-draft"
BASE="b086349f3e96e3dce4c37b755276005bcc203709"
FILES={"README.md","OwnedReadingAppearanceColdTests.swift","source_v4.py","v4.py","run.sh","test_v4.py"}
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
            cls.git("add",DIR);cls.git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic V4 source")
        cls.ref=cls.git("rev-parse","HEAD").decode().strip()
        sys.path[:0]=[str(cls.dest),str(cls.root/"ci")]
        import v4,test_d09_original_gate as synthetic
        cls.v=v4;cls.t=synthetic
    @classmethod
    def git(cls,*args):return sp.check_output(["git","-C",str(cls.root),*args],timeout=90)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_exact_reconstruct_and_strict_generated_filelist(self):
        v=self.v;root=self.root;cwd=Path.cwd()
        try:
            os.chdir(root)
            sp.run([sys.executable,"-I","-B",str(self.dest/"source_v4.py"),"prepare","--ref",self.ref],check=True,timeout=180)
            _,_,first,_,initial,final,capture=v.src4.reconstruct(root,self.ref,True)
            self.assertEqual(len(final),33);self.assertEqual(v.src4.mapsha({n:sha(b) for n,b in final.items()}),v.src4.FINAL_MAP)
            self.assertEqual(sha((root/v.src4.legacy.TEST_PATH).read_bytes()),v.src4.FIXTURE)
            for n,b in capture.items():self.assertEqual((root/n).read_bytes(),b)
            self.assertEqual(sha(final[v.src4.PRODUCT]),v.src4.POST)
            self.assertEqual({n for n,h in v.src4.NEW.items() if h!=v.src4.src3.NEW[n]},{v.src4.PRODUCT,v.src4.legacy.TEST_PATH})
            host=Path(self.temp.name)/"precision.swift"
            _,g,_,_,_,_,_=v.src4.reconstruct(root,self.ref,True)
            v.src4.host_source(root,self.ref,final,g,host)
            self.assertEqual(sha(host.read_bytes()),v.src4.HOST_SHA)
            p=root/"DuoReader.xcodeproj";p.mkdir();(p/"project.pbxproj").write_text('INFOPLIST_FILE = "Config/Reader.plist";\nINFOPLIST_FILE = "Config/Share.plist";\n')
            for name,value in first.audit.EXPECTED.items():(root/name).write_bytes(plistlib.dumps(value))
            proof=root/"citation-proof";proof.mkdir()
            prior=v.src4.verify_generated(root,self.ref);(proof/"a06-generated.json").write_text(json.dumps(prior))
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
            path=root/v.src4.legacy.TEST_PATH;original=path.read_bytes();path.write_bytes(original+b"\n")
            with self.assertRaises(RuntimeError):v.old.build_report(root,self.ref)
            path.write_bytes(original)
        finally:
            os.chdir(cwd);self.git("reset","--hard",self.ref);self.git("clean","-fd","--","DuoReader","DuoReaderUITests","Config","DuoReader.xcodeproj","citation-proof","build")
    def receipt(self,coarse=80):
        v=self.v;t=self.t;v.configure();f=t.NativeOriginalGateTest();f.setUp();self.addCleanup(f.doCleanups);f.fixture(v.old.CASE);out=f.out
        rows=["A06_SOURCE_PREPARED "+v.src4.EXPERIMENT+" "+v.src4.FIXTURE,v.HOST_SOURCE,v.HOST,"A06_CREATED_UUID "+t.UDID,"A06_GENERATED_SCOPE audit-before"]
        plists={p:"a"*64 for p in ("Config/Reader.plist","Config/Share.plist")}
        for p,h in plists.items():rows.extend(["GENERATED_PLIST "+p+" "+h]*2)
        rows.append("A06_GENERATED_SCOPE audit-after")
        report=dict(plists=plists,filelists={p:dict(required=i,matchingFileSHA256=["b"*64]) for p,i in (("DuoReader",31),("DuoReaderUITests",2))})
        rows.extend(["A06_V2_COMPILED "+v.canonical(report),"A06_COLD no-reader-process"])
        storage=dict(archive_bytes=True,archive_single=True,catalog=True,no_pending=True,durable_single_callback=True);appearance=dict(points=22,paper="薄荷",brightness=82)
        for i,k in enumerate(v.old.MARKS):
            epoch=103+i*3 if i<2 else 153+(i-2)*5+(10 if i>v.old.MARKS.index("a06-brightness-adjust") else 0)
            rows.append(f"D09 {k} {epoch}")
            if k=="a06-brightness-adjust":
                rows.append(f"A06_PRECISION_START 100 3 0.7 {epoch+0.8}")
                rows.append(f"A06_PRECISION_SLIDER 0.5 {epoch+1.0} {coarse} 3 0.7 {epoch+1.8}")
                prev=coarse
                for idx in range(1,(2 if coarse==82 else abs(82-coarse))+1):
                    increase=not (coarse==82 and idx==1) and prev<82
                    control=v.INCREASE if increase else v.DECREASE
                    prev+=1 if increase else -1
                    rows.append(f"A06_PRECISION_STEP {idx} {control} {epoch+2.0+(idx-1)*.9} {prev} 3 0.7 {epoch+2.8+(idx-1)*.9}")
            if k in ("a06-before-restart","a06-reader-terminated","a06-cold-settings-verified"):
                stage,pids={"a06-before-restart":("first",[100]),"a06-reader-terminated":("stopped",[]),"a06-cold-settings-verified":("reopened",[101])}[k]
                rows.append("A06_CHECKPOINT "+stage+" "+json.dumps(dict(storage=storage,appearance=appearance,pids=pids)))
        rows.extend(["A06_FINAL "+json.dumps(dict(storage=storage,appearance=appearance)),"A06_CLEANUP "+json.dumps(dict(steps=dict(shutdown="ok",delete="ok",cleanupVerify="ok"),observations=dict(cleanupVerify="absent"),shutdownConfirmed=True,deleteConfirmed=True,shutdownStateObserved=False,cleanupAbsenceConfirmed=True,cleanupConfirmed=True)),"A06_V2_FINAL "+v.canonical(report)])
        f.put("run.log","\n".join(rows)+"\n");f.put("checks.json",dict(callback=True,byte_match=True,catalog=True,lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True)))
        events=[json.loads(x) for x in (out/"clips.jsonl").read_text().splitlines()];pts=[]
        for name,endspan in (("01-export",8),("02-import",188)):
            movie=out/(name+".mp4");values=[i/4 for i in range(endspan*4+1)]
            t.make_fixture(movie,values,v.old.gate.PIXELS);pts.extend([f"{name} {i} {x}" for i,x in enumerate(values)]+[f"DECODED {name} {len(values)} maxGap 0.25"])
            for row in events:
                if row["clip"]!=name:continue
                start,end=(100,110) if name=="01-export" else (150,340)
                row["epoch"]={"request":start,"ready":start+1,"released":start+2,"result":end,"stop":end+1,"original":end+2}[row["phase"]]
                if row["phase"]=="request":row["runner"]=start-.1
                if row["phase"]=="result":row["runner"]=end-.1
                if row["phase"]=="stop":row["size"]=movie.stat().st_size
                if row["phase"]=="original":row["sha256"]=v.d09.movie_digest(movie)
        f.put("clips.jsonl","\n".join(json.dumps(x) for x in events));f.put("pts.txt","\n".join(pts));return f
    def test_full_precision_manifest_and_strict_old_gates(self):
        v=self.v
        for coarse in (80,87,82):
            f=self.receipt(coarse)
            with contextlib.redirect_stdout(io.StringIO()) as out:v.validate(f.out)
            log=f.out/"run.log";log.write_text(log.read_text()+out.getvalue());f.manifest()
            old,span,trace=v.binding(f.out,"123","a"*40)
            self.assertEqual(old["mode"],"manifest-bound-replay")
            self.assertEqual(span["02-import"]["decodedSpan"],188)
            self.assertEqual(trace["slider"]["percent"],coarse)
            self.assertEqual(trace["steps"][-1]["percent"],82)
            self.assertEqual(len(trace["steps"]),2 if coarse==82 else abs(82-coarse))
            raw=log.read_text()
            for bad in (raw.replace(v.TRACE,"A06 WRONG "),raw.replace(v.src4.EXPERIMENT,"a06-owned-real-files-cold-v3"),raw.replace(v.MARKER,"A06_REAL_FILES_COLD_APPEARANCE_V3_PASS"),raw.replace(v.HOST,"A06_HOST_MISSING"),raw.replace(v.HOST,v.HOST+"\n"+v.HOST),raw.replace(v.HOST_SOURCE,"A06_WRONG_EXTRACT")):
                log.write_text(bad);f.manifest()
                with self.assertRaises(RuntimeError):v.binding(f.out,"123","a"*40)
            log.write_text(raw)
    def test_every_exact_bound_and_tap_negatives(self):
        v=self.v
        for coarse in range(64,100):
            initial=dict(percent=100);slider=dict(percent=coarse,position=.5);steps=[];prev=coarse
            for i in range(1,(2 if coarse==82 else abs(82-coarse))+1):
                inc=not (coarse==82 and i==1) and prev<82
                prev+=1 if inc else -1
                steps.append(dict(attempt=i,control=v.INCREASE if inc else v.DECREASE,percent=prev))
            v.replay(initial,slider,steps)
            for bad in (steps[:-1],steps+[steps[-1]],[{**steps[0],"percent":steps[0]["percent"]+2},*steps[1:]],[{**steps[0],"attempt":2},*steps[1:]],[{**steps[0],"control":"slider"},*steps[1:]]):
                with self.assertRaises(RuntimeError):v.replay(initial,slider,bad)
        for slider in (dict(percent=100,position=.5),dict(percent=80,position=.6),dict(percent=63,position=.5)):
            with self.assertRaises(RuntimeError):v.replay(dict(percent=100),slider,[])
        f=self.receipt(80);log=f.out/"run.log";raw=log.read_text()
        for bad in (raw.replace("A06_PRECISION_STEP 1 desk-brightness-increase","A06_PRECISION_STEP 1 desk-brightness-decrease"),
                    raw.replace(" 81 3 0.7 "," 82 3 0.7 "),raw.replace(" 81 3 0.7 "," 81 1 0.7 "),
                    raw.replace(" 81 3 0.7 "," 81 3 0.1 "),raw.replace("A06_PRECISION_STEP 2 ","A06_PRECISION_STEP 9 "),
                    raw.replace("D09 a06-brightness-82 ","D09 a06-brightness-missing "),
                    raw.replace("A06_PRECISION_SLIDER 0.5 ","A06_PRECISION_SLIDER 0.6 "),
                    raw+"A06_SLIDER_FEEDBACK_START 100 3 0.7 123\n"):
            self.assertNotEqual(bad,raw);log.write_text(bad)
            with self.assertRaises(RuntimeError):v.binding(f.out)
        log.write_text(raw)
        pts=f.out/"pts.txt";original_pts=pts.read_text()
        pts.write_text(original_pts.replace("02-import 1 0.25","02-import 1 0.0"))
        with self.assertRaises(RuntimeError):v.binding(f.out)
        pts.write_text(original_pts)
        values=[i/4 for i in range(188*4+1)];values[2]=values[1]
        self.t.make_fixture(f.out/"02-import.mp4",values,v.old.gate.PIXELS);f.refresh_event_digest("02-import")
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):v.binding(f.out)
    def test_exact_fixture_and_runner_delta(self):
        old=(REPO/"ci/a06-owned-cold-native-v3-draft/OwnedReadingAppearanceColdTests.swift").read_text()
        new=(HERE/"OwnedReadingAppearanceColdTests.swift").read_text()
        i=old.index("/// Actual visible paper-brightness feedback.");j=old.index("@MainActor",i)
        old=old[:i]+old[j:]
        start="    private func adjustOwnedBrightness(";end="    func testRealFilesTXTSharedAppearanceCold() throws {"
        a=old.index(start);b=old.index(end,a);i=new.index("    // One normal slider movement first,");j=new.index(end,i)
        self.assertEqual(new[:i]+new[j:],old[:a]+old[b:])
        self.assertEqual(new.count("slider.adjust(toNormalizedSliderPosition: 0.5)"),1)
        self.assertIn("button.tap()",new);self.assertIn("XCTAssertEqual(query.count, 1",new);self.assertIn("XCTAssertEqual(observed.percent, previous + (increase ? 1 : -1)",new)
        self.assertIn("samples += 1",new);self.assertIn("now - since >= 0.6",new);self.assertIn("for _ in 0..<12",new)
        code="\n".join(l for l in new.splitlines() if not l.lstrip().startswith("//"))
        self.assertNotIn("UserDefaults",code);self.assertNotIn("launchArguments",code)
        runner=(HERE/"run.sh").read_text();a=runner.index("# Exact new product precision helper");b=runner.index('python3 -I -B "$bound" 300 xcrun swiftc -O ci/phone_decode.swift',a)
        host=runner[a:b]
        self.assertIn("host-source --ref",host);self.assertIn('xcrun --sdk macosx swiftc -swift-version 5',host)
        self.assertIn("A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK",host)
        self.assertEqual(host.count('python3 -I -B "$bound" 30 "$decoder/precision"'),1)
        self.assertLess(b,runner.index('PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)'))
        runner=(runner[:a]+runner[b:]).replace(DIR+"/source_v4.py","ci/a06-owned-cold-native-draft/source.py").replace(DIR+"/v4.py","ci/a06-owned-cold-native-v2-draft/v2.py")
        self.assertEqual(runner,(REPO/"ci/a06-owned-cold-native-v2-draft/run.sh").read_text())
        sp.run(["bash","-n",str(HERE/"run.sh")],check=True)
if __name__=="__main__":unittest.main()
