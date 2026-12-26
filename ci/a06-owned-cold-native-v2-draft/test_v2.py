"""Offline metadata/receipt/source contract only; not physical media or Mac execution."""
import contextlib,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=tempfile.TemporaryDirectory();cls.root=Path(cls.folder.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        cls.ref=sp.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
        sp.run(["git","-C",str(cls.root),"checkout","-q","--detach",cls.ref],check=True)
        cls.dest=cls.root/"ci/a06-owned-cold-native-v2-draft"
        if cls.dest.exists():
            names={"README.md","run.sh","test_v2.py","v2.py"}
            assert {f.name for f in cls.dest.iterdir()}==names
            assert all((cls.dest/n).read_bytes()==(HERE/n).read_bytes() for n in names)
        else:shutil.copytree(HERE,cls.dest)
        sys.path[:0]=[str(cls.dest),str(cls.root/"ci")]
        import v2,test_d09_original_gate as synthetic
        cls.v=v2;cls.synthetic=synthetic
    @classmethod
    def tearDownClass(cls):cls.folder.cleanup()
    def receipt(self,long):
        v=self.v;t=self.synthetic;f=t.NativeOriginalGateTest();f.setUp();self.addCleanup(f.doCleanups);f.fixture(v.CASE);out=f.out
        rows=["A06_SOURCE_PREPARED "+v.src.EXPERIMENT+" "+v.M["fixture_sha"],"A06_CREATED_UUID "+t.UDID,"A06_GENERATED_SCOPE audit-before"]
        plists={p:"a"*64 for p in ("Config/Reader.plist","Config/Share.plist")}
        for p,h in plists.items():rows.extend(["GENERATED_PLIST "+p+" "+h]*2)
        rows.append("A06_GENERATED_SCOPE audit-after")
        report=dict(plists=plists,filelists={p:dict(required=i,matchingFileSHA256=["b"*64]) for p,i in (("DuoReader",31),("DuoReaderUITests",2))})
        rows.extend(["A06_V2_COMPILED "+v.canonical(report),"A06_COLD no-reader-process"])
        storage=dict(archive_bytes=True,archive_single=True,catalog=True,no_pending=True,durable_single_callback=True);appearance=dict(points=22,paper="薄荷",brightness=82)
        for i,k in enumerate(v.MARKS):
            epoch=103+i*3 if i<2 else 153+(i-2)*3
            rows.append(f"D09 {k} {epoch}")
            if k in ("a06-before-restart","a06-reader-terminated","a06-cold-settings-verified"):
                stage,pids={"a06-before-restart":("first",[100]),"a06-reader-terminated":("stopped",[]),"a06-cold-settings-verified":("reopened",[101])}[k]
                rows.append("A06_CHECKPOINT "+stage+" "+json.dumps(dict(storage=storage,appearance=appearance,pids=pids)))
        rows.extend(["A06_FINAL "+json.dumps(dict(storage=storage,appearance=appearance)),"A06_CLEANUP "+json.dumps(dict(steps=dict(shutdown="ok",delete="ok",cleanupVerify="ok"),observations=dict(cleanupVerify="absent"),shutdownConfirmed=True,deleteConfirmed=True,shutdownStateObserved=False,cleanupAbsenceConfirmed=True,cleanupConfirmed=True)),"A06_V2_FINAL "+v.canonical(report)])
        f.put("run.log","\n".join(rows)+"\n");f.put("checks.json",dict(callback=True,byte_match=True,catalog=True,lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True)))
        events=[json.loads(x) for x in (out/"clips.jsonl").read_text().splitlines()]
        pts=[]
        for name,endspan in (("01-export",8),("02-import",108)):
            movie=out/(name+".mp4");values=[i/4 for i in range(int(endspan*4)+1)] if long else [0,.25,.5]
            t.make_fixture(movie,values,v.gate.PIXELS)
            pts.extend([f"{name} {i} {x}" for i,x in enumerate(values)]+[f"DECODED {name} {len(values)} maxGap 0.25"])
            for row in events:
                if row["clip"]!=name:continue
                start,end=(100,110) if name=="01-export" else (150,260)
                row["epoch"]={"request":start,"ready":start+1,"released":start+2,"result":end,"stop":end+1,"original":end+2}[row["phase"]]
                if row["phase"]=="request":row["runner"]=start-.1
                if row["phase"]=="result":row["runner"]=end-.1
                if row["phase"]=="stop":row["size"]=movie.stat().st_size
                if row["phase"]=="original":row["sha256"]=v.d09.movie_digest(movie)
        f.put("clips.jsonl","\n".join(json.dumps(x) for x in events));f.put("pts.txt","\n".join(pts));return f
    def test_actual_old_full_gate_accepts_underspan_new_rejects(self):
        v=self.v;f=self.receipt(False)
        v.old.OUT=v.d09.OUT=f.out
        cwd=Path.cwd()
        try:
            os.chdir(self.root)
            with contextlib.redirect_stdout(io.StringIO()) as out:v.old.validate()
        finally:os.chdir(cwd)
        self.assertIn("A06_REAL_FILES_COLD_APPEARANCE_PASS",out.getvalue())
        with self.assertRaisesRegex(RuntimeError,"duration incompatible"):v.binding(f.out)
        print("Synthetic old full false admission reproduced; V2 rejects")
    def test_full_positive_and_manifest_bound_replay(self):
        v=self.v;f=self.receipt(True)
        with contextlib.redirect_stdout(io.StringIO()) as markers:v.validate(f.out)
        log=f.out/"run.log";log.write_text(log.read_text()+markers.getvalue())
        f.manifest()
        original,span=v.binding(f.out,"123","a"*40)
        self.assertEqual(original["mode"],"manifest-bound-replay");self.assertEqual(span["02-import"]["decodedSpan"],108)
        log.write_text(log.read_text().replace("A06 ORIGINAL SPAN PLAUSIBILITY OK ","A06 MISSING "))
        f.manifest()
        with self.assertRaisesRegex(RuntimeError,"missing/repeated"):v.binding(f.out,"123","a"*40)
    def test_marker_and_filelist_negatives(self):
        v=self.v;f=self.receipt(True);log=f.out/"run.log";raw=log.read_text()
        for bad in (raw.replace("D09 a06-second-read 240","D09 a06-second-read 999"),raw.replace('"required":31','"required":30'),raw.replace("D09 a06-second-read ","D09 a06-second-read-bad "),raw.replace("D09 a06-cold-settings-verified 255","D09 a06-cold-settings-verified 999")):
            self.assertNotEqual(raw,bad);log.write_text(bad)
            with self.assertRaises(RuntimeError):v.binding(f.out)
        # Actual shared exact parser, one target list contains a suffix impostor.
        spec=__import__("importlib.util",fromlist=["spec_from_file_location"])
        loader=spec.spec_from_file_location("filelist",self.root/"ci/strict-swift-filelist-draft/filelist.py");fmod=spec.module_from_spec(loader);loader.loader.exec_module(fmod)
        with tempfile.TemporaryDirectory() as temp:
            inter=Path(temp)
            for target,prefix in fmod.TARGETS:
                p=inter/(target+".build/Objects-normal/arm64/Files.SwiftFileList");p.parent.mkdir(parents=True);p.write_bytes(b"\n".join(sorted(fmod.expected(self.root,v.M["final"],prefix)))+b"\n")
            v.report_shape(fmod.verify(self.root,v.M["final"],inter))
            p=inter/"DuoReader.build/Objects-normal/arm64/Files.SwiftFileList";lines=p.read_bytes().splitlines();p.write_bytes(b"\n".join([lines[0]+b".disabled",*lines[1:]])+b"\n")
            with self.assertRaisesRegex(RuntimeError,"missing exact compiler input"):fmod.verify(self.root,v.M["final"],inter)
    def test_actual_source_scope_and_compiler_report_post_drift(self):
        v=self.v;root=self.root
        def git(*args):return sp.check_output(["git","-C",str(root),*args],timeout=90)
        git("add","ci/a06-owned-cold-native-v2-draft")
        if git("diff","--cached","--name-only"):
            git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic V2 test scope")
        ref=git("rev-parse","HEAD").decode().strip()
        cwd=Path.cwd()
        try:
            os.chdir(root)
            sp.run([sys.executable,"-I","-B","ci/a06-owned-cold-native-draft/source.py","prepare","--ref",ref],cwd=root,check=True,timeout=180)
            _,_,_,_,first,_=v.src.load(root,ref,prepared=True)
            project=root/"DuoReader.xcodeproj";project.mkdir()
            (project/"project.pbxproj").write_text('INFOPLIST_FILE = "Config/Reader.plist";\nINFOPLIST_FILE = "Config/Share.plist";\n')
            for name,value in first.audit.EXPECTED.items():(root/name).write_bytes(plistlib.dumps(value))
            proof=root/"citation-proof";proof.mkdir()
            prior=v.src.verify_generated(root,ref);(proof/"a06-generated.json").write_text(json.dumps(prior))
            products=root/"build/Build/Products/Debug-iphonesimulator"
            for rel in ("DuoReader.app/DuoReader","DuoReader.app/PlugIns/BookShare.appex/BookShare","DuoReaderUITests.xctest/DuoReaderUITests"):
                p=products/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"synthetic binary presence only")
            inter=root/"build/Build/Intermediates.noindex"
            for target,prefix in (("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/")):
                p=inter/(target+".build/Objects-normal/arm64/Files.SwiftFileList");p.parent.mkdir(parents=True)
                p.write_text("\n".join(sorted(str((root/n).resolve()) for n in v.M["final"] if n.startswith(prefix)))+"\n")
            result=v.build_report(root,ref)
            self.assertEqual(result["plists"],prior)
            (proof/"run.log").write_text("A06_V2_COMPILED "+v.canonical(result)+"\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:v.report_built(root,ref,final=True)
            self.assertIn("A06_V2_FINAL",out.getvalue())
            p=inter/"DuoReader.build/Objects-normal/arm64/Files.SwiftFileList"
            p.write_bytes(p.read_bytes()+b"/extra/CompilerInput.swift\n")
            with self.assertRaisesRegex(RuntimeError,"inputs changed"):v.report_built(root,ref,final=True)
        finally:
            os.chdir(cwd)
            git("reset","--hard",ref)
            git("clean","-fd","--","DuoReader","DuoReaderUITests","Config","DuoReader.xcodeproj","citation-proof","build")
    def test_runner_preserves_exact_v1_actions(self):
        old=(self.root/"ci/a06-owned-cold-native-draft/run.sh").read_text()
        new=(HERE/"run.sh").read_text()
        self.assertEqual(new.replace('\npython3 -I -B ci/a06-owned-cold-native-v2-draft/v2.py built --ref "$ref"','').replace('python3 -I -B ci/a06-owned-cold-native-v2-draft/v2.py final --ref "$ref"\npython3 -I -B ci/a06-owned-cold-native-v2-draft/v2.py validate','python3 -I -B ci/a06-owned-cold-native-draft/native.py validate "$ref"'),old)
        sp.run(["bash","-n",str(HERE/"run.sh")],check=True)
if __name__=="__main__":unittest.main()
