"""Actual exact source overlay, real strict SwiftFileList parser and synthetic evidence rejection."""
import copy,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import runner as r
import receipt
REPO=Path(sys.argv.pop(1)).resolve();UI_HANDOFF=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
def load(path):
    spec=importlib.util.spec_from_file_location("offline_"+path.stem,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_native_shell_and_span_negative(self):
        sp.run(["bash","-n",str(HERE/"run.sh")],check=True)
        sp.run(["bash","-n",str(HERE/"seal.sh")],check=True)
        seal=(HERE/"seal.sh").read_text();self.assertIn("set -euo pipefail",seal);self.assertIn("bound.py 900 bash -c",seal);self.assertIn("os.link",seal)
        text=(HERE/"run.sh").read_text()
        self.assertLess(text.index("decoder-compile"),text.index("record_phone_layout.py create"))
        self.assertLess(text.index("cleanup --ref",text.index("uid=$PHONE_UDID")),text.index("decoder-decode"))
        self.assertEqual(text.count("test-results tests"),1)
        replay=load(UI_HANDOFF/"replay.py")
        log=[]
        for i,(kind,stage) in enumerate(replay.SEQ):
            n=110+i if i<3 else 130+i
            log.append(kind+" "+(json.dumps(dict(stage=stage,epoch=n)) if kind=="E01_GEOMETRY" else stage+" "+str(n)))
        events=[]
        for clip,t,end in (("01-export",100,115),("02-import",125,165)):
            for phase in ("request","ready","released","result","stop","original"):
                events.append(dict(clip=clip,phase=phase,epoch=t+(0 if phase=="request" else 1 if phase=="ready" else 2 if phase=="released" else end-t+1),runner=end if phase=="result" else t))
        decoded={"01-export":[0.,13.],"02-import":[0.,38.]};summary={"startTime":90,"finishTime":170}
        self.assertEqual(r.structural_span(replay,"\n".join(log),events,decoded,summary)["02-import"]["duration"],38.)
        for change in (lambda a:a.update({"02-import":[0.,5.]}),lambda a:a.update({"01-export":[2.,15.]})):
            bad=copy.deepcopy(decoded);change(bad)
            with self.assertRaises(RuntimeError):r.structural_span(replay,"\n".join(log),events,bad,summary)
        bad=copy.deepcopy(events);bad[9]["runner"]=132
        with self.assertRaises(RuntimeError):r.structural_span(replay,"\n".join(log),bad,decoded,summary)
    def test_exact_source_donor_filelist_and_failure_transport(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=120)
            git("checkout","-q","--detach",r.SOURCE_FREEZE)
            source=root/r.UI_DIR
            if not source.exists():
                source.mkdir()
                for p in UI_HANDOFF.iterdir():
                    if p.is_file():shutil.copy(p,source/p.name)
            folder=root/r.DIR;folder.mkdir()
            for p in HERE.iterdir():
                if p.is_file():shutil.copy(p,folder/p.name)
            git("add",r.UI_DIR,r.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic dormant E01 native runner")
            ref=git("rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(folder/"runner.py")]
            m=json.loads(sp.check_output([*cmd,"prepare","--ref",ref],cwd=root,timeout=240))
            self.assertEqual(r.mapsha(m["map37"]),r.MAP)
            self.assertEqual(r.sha((root/r.RECORDER_FILE).read_bytes()),r.RECORDER_SHA)
            self.assertEqual(r.sha((root/r.DECODER_FILE).read_bytes()),r.DECODER_SHA)
            donor=Path(td)/"donor"
            sp.run([*cmd,"donor","--ref",ref,"--donor",str(donor)],cwd=root,check=True,timeout=120)
            self.assertEqual(r.sha((donor/"Courier.swift").read_bytes()),r.DONOR_SHA)
            out=root/r.OUT;out.mkdir(mode=0o700);(out/"source-manifest.json").write_bytes(r.canonical(m))
            # Genuine strict record parser on synthetic compiler-list files.
            f=load(root/r.FILELIST);inter=root/"build/Build/Intermediates.noindex"
            for target,prefix in f.TARGETS:
                p=inter/(target+".build/Objects-normal/arm64/Sources.SwiftFileList");p.parent.mkdir(parents=True)
                p.write_bytes(b"\n".join(sorted(f.expected(root,set(m["map37"]),prefix)))+b"\n")
            strict=f.verify(root,set(m["map37"]),inter)
            self.assertEqual({k:v["required"] for k,v in strict.items()},{"DuoReader":35,"DuoReaderUITests":2})
            sys.path.insert(0,str(root/"ci/modular-compile-gate-draft"))
            audit=load(root/r.AUDIT)
            for n,h in r.PLISTS.items():
                p=root/n;p.write_bytes(plistlib.dumps(audit.EXPECTED[n],sort_keys=True));self.assertEqual(r.sha(p.read_bytes()),h)
            project=root/"DuoReader.xcodeproj";project.mkdir()
            (project/"project.pbxproj").write_text('INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = "Config/Share.plist"; E01ImportedAnnotationUITests.swift')
            os.chdir(root)
            try:g=r.generated(root,ref)
            finally:os.chdir(HERE)
            self.assertEqual(g["plists"],r.PLISTS)
            b=dict(version="E01-BUILD-1",case=r.CASE,sourceSHA256=r.sha(r.canonical(m)),generated=g,binaries={k:"a"*64 for k in r.BUNDLES},planSHA256="b"*64,swiftFileLists=strict,checkoutPath=str(root))
            raw_lists={"app.SwiftFileList":(inter/"DuoReader.build/Objects-normal/arm64/Sources.SwiftFileList").read_bytes(),
                       "ui.SwiftFileList":(inter/"DuoReaderUITests.build/Objects-normal/arm64/Sources.SwiftFileList").read_bytes()}
            self.assertTrue(r.validate_build(m,b,g,f,raw_lists))
            bad_lists=dict(raw_lists);bad_lists["ui.SwiftFileList"]=bad_lists["ui.SwiftFileList"].replace(b"E01ImportedAnnotationUITests.swift",b"E01ImportedAnnotationUITests.swift.spoof")
            with self.assertRaises(RuntimeError):r.validate_build(m,b,g,f,bad_lists)
            wrong=copy.deepcopy(b);wrong["swiftFileLists"]["DuoReaderUITests"]["required"]=1
            with self.assertRaises(RuntimeError):r.validate_build(m,wrong,g)
            p=inter/"DuoReaderUITests.build/Objects-normal/arm64/Sources.SwiftFileList";original=p.read_bytes();p.write_bytes(original.replace(b"E01ImportedAnnotationUITests.swift",b"E01ImportedAnnotationUITests.swift.spoof"))
            with self.assertRaises(RuntimeError):f.verify(root,set(m["map37"]),inter)
            p.write_bytes(original)
            # Existing exact tar transport under distinct version. No private key.
            transport,runner=receipt.transport(root,ref,None)
            proof=Path(td)/"proof";proof.mkdir(mode=0o700);(proof/"run.log").write_text("synthetic failure only")
            bundle=io.BytesIO();transport.pack(proof,bundle,"fail",receipt.MODE,"123",ref);bundle.seek(0)
            self.assertEqual(transport.check_bundle(bundle,receipt.MODE,"123",ref),"fail")
            bundle.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(bundle,receipt.MODE,"124",ref)
            with self.assertRaises(ValueError):transport.pack(proof,io.BytesIO(),"pass",receipt.MODE,"123",ref)
if __name__=="__main__":unittest.main()
