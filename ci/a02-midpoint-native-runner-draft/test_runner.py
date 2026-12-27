"""Actual exact source overlay, real strict SwiftFileList parser and synthetic evidence rejection."""
import copy,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import runner as r
import receipt
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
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
        sys.path.insert(0,str(REPO/r.UI_DIR))
        import replay
        # Load only fixture definitions from pinned test without its unittest CLI.
        spec=importlib.util.spec_from_file_location("fixture_midpoint",REPO/r.UI_DIR/"test_midpoint.py");fixture=importlib.util.module_from_spec(spec)
        args=sys.argv[:];sys.argv.insert(1,str(REPO))
        try:spec.loader.exec_module(fixture)
        finally:sys.argv[:]=args
        rows,snap,log,ack=fixture.synthetic()
        with tempfile.TemporaryDirectory() as td:
            proof=Path(td).resolve();ref=r.SOURCE_FREEZE
            for row in rows:
                stage=row["stage"];payload=r.encode_state(row,snap[stage],ack if stage=="midpoint" else None)
                (proof/("state-"+stage+".json")).write_bytes(payload)
            out,state,hashes=r.verify_state(REPO,ref,proof,fixture.PHONE,log)
            self.assertTrue(state["coldSeenSuppression"]);self.assertFalse(state["legacyDismissalBeforeColdGesture"])
            self.assertEqual(len(hashes),5)
            bad=copy.deepcopy(rows[2]);raw=copy.deepcopy(snap["stopped"]);raw["prefs"]=fixture.plist(True,True)
            bad["prefsBytes"]=len(raw["prefs"]);bad["prefsSHA256"]=r.sha(raw["prefs"])
            path=proof/"state-stopped.json";original=path.read_bytes();path.write_bytes(r.encode_state(bad,raw))
            with self.assertRaises(ValueError):r.verify_state(REPO,ref,proof,fixture.PHONE,log)
            path.write_bytes(original)
            events=[]
            for clip,t,end in ((r.CLIPS[0],100,104.6),(r.CLIPS[1],105,120.3)):
                for phase,epoch in (("request",t+.3),("ready",t+.45),("released",t+.6),("result",end+.4),("stop",end+1.2),("original",end+1.3)):
                    events.append(dict(clip=clip,phase=phase,epoch=epoch,runner=end if phase=="result" else t))
            decoded={r.CLIPS[0]:[0.,4.2],r.CLIPS[1]:[0.,15.]};summary={"startTime":90,"finishTime":130}
            self.assertEqual(r.structural_span(replay,log,events,decoded,summary,rows)[r.CLIPS[1]]["duration"],15.)
            bad=copy.deepcopy(decoded);bad[r.CLIPS[1]]=[0.,5.]
            with self.assertRaises(RuntimeError):r.structural_span(replay,log,events,bad,summary,rows)
            bad=copy.deepcopy(events);bad[9]["runner"]=118
            with self.assertRaises(RuntimeError):r.structural_span(replay,log,bad,decoded,summary,rows)
    def test_recorder_host_interception(self):
        sys.path.insert(0,str(REPO/r.UI_DIR))
        spec=importlib.util.spec_from_file_location("fixture_hooks",REPO/r.UI_DIR/"test_midpoint.py");fixture=importlib.util.module_from_spec(spec)
        args=sys.argv[:];sys.argv.insert(1,str(REPO))
        try:spec.loader.exec_module(fixture)
        finally:sys.argv[:]=args
        rows,snap,log,ack=fixture.synthetic()
        uid=fixture.PHONE;seen=[];test=SimpleNamespace(poll=lambda:None)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();out=root/r.OUT;out.mkdir()
            paths={n:root/n for n in (r.CLIPS[0]+".start",r.CLIPS[0]+".midpoint",r.CLIPS[0]+".end",r.CLIPS[1]+".start",r.CLIPS[1]+".cold-suppressed",r.CLIPS[1]+".end")}
            for p in paths.values():p.touch()
            def wait(t,folder,pattern,since):
                if pattern.startswith("*/"):pattern=pattern.split("/")[-1]
                seen.append(("wait",pattern));return paths[pattern]
            def capture(dev,phone,stage,path,prior):
                self.assertEqual(dev,root);self.assertEqual(phone,uid);seen.append(("capture",stage))
                idx=r.STAGES.index(stage);self.assertEqual(prior,rows[idx-1] if idx else None)
                return rows[idx],snap[stage]
            def midpoint(dev,phone,path,prior,alive):
                self.assertEqual(path,paths[r.CLIPS[0]+".midpoint"]);self.assertEqual(prior,rows[0]);self.assertTrue(alive())
                seen.append(("structured-ack","midpoint"));return rows[1],snap["midpoint"],ack
            recorder=SimpleNamespace(wait_for=wait,ack=lambda p:seen.append(("generic-ack",p.name)),event=lambda *a,**k:None)
            def clip(name,io,screen,t,start):
                seen.append(("recording-start",name))
                end=recorder.wait_for(t,root,name+".end",0)
                seen.append(("recording-end",name));recorder.ack(end)
            def main():
                phone.confirm();phone.wait_for(test,root,"*/Documents/phone-layout-*/01-categories.start",0)
                for n in phone.NAMES:phone.clip(n,None,None,test,paths[n+".start"])
            phone=SimpleNamespace(wait_for=wait,confirm=lambda:dict(name="PhoneLayout",udid=uid,dataPath=str(root)),clip=clip,main=main)
            adapter=SimpleNamespace(capture=capture,watch_midpoint=midpoint)
            build=dict(built=True);(out/"build-pins.json").write_bytes(r.canonical(build))
            prior_args=sys.argv[:]
            try:
                with patch.object(r,"build_artifacts",return_value=(build,root/"native.xctestrun",{})),patch.object(r,"native_modules",return_value=(None,phone,recorder,None)),patch.object(r,"pin"),patch.object(r,"module",return_value=adapter),patch.dict(os.environ,{"PHONE_UDID":uid}):
                    r.record(root,r.SOURCE_FREEZE)
            finally:sys.argv[:]=prior_args
            self.assertEqual([a for a in seen if a[0] in ("capture","structured-ack")],[("capture","initial"),("structured-ack","midpoint"),("capture","stopped"),("capture","cold"),("capture","final")])
            self.assertNotIn(("generic-ack",r.CLIPS[0]+".midpoint"),seen)
            self.assertLess(seen.index(("recording-start",r.CLIPS[0])),seen.index(("structured-ack","midpoint")))
            self.assertLess(seen.index(("capture","stopped")),seen.index(("recording-end",r.CLIPS[0])))
            self.assertLess(seen.index(("capture","cold")),seen.index(("generic-ack",r.CLIPS[1]+".cold-suppressed")))
            self.assertLess(seen.index(("capture","final")),seen.index(("recording-end",r.CLIPS[1])))
            for stage in r.STAGES:
                row,raw,value=r.decode_state((out/("state-"+stage+".json")).read_bytes(),stage)
                self.assertEqual(raw,snap[stage]);self.assertEqual(value,ack if stage=="midpoint" else None)
    def test_exact_source_filelist_and_failure_transport(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=120)
            git("checkout","-q","--detach",r.SOURCE_FREEZE)
            source=root/r.UI_DIR
            self.assertTrue(source.is_dir())
            folder=root/r.DIR;folder.mkdir()
            for p in HERE.iterdir():
                if p.is_file():shutil.copy(p,folder/p.name)
            git("add",r.UI_DIR,r.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic dormant A02 midpoint native runner")
            ref=git("rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(folder/"runner.py")]
            m=json.loads(sp.check_output([*cmd,"prepare","--ref",ref],cwd=root,timeout=240))
            self.assertEqual(r.mapsha(m["map37"]),r.MAP)
            self.assertEqual(r.sha((root/r.RECORDER_FILE).read_bytes()),r.RECORDER_SHA)
            self.assertEqual(r.sha((root/r.DECODER_FILE).read_bytes()),r.DECODER_SHA)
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
            (project/"project.pbxproj").write_text('INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = "Config/Share.plist"; A02MidpointHintUITests.swift')
            os.chdir(root)
            try:g=r.generated(root,ref)
            finally:os.chdir(HERE)
            self.assertEqual(g["plists"],r.PLISTS)
            b=dict(version="A02MID-BUILD-1",case=r.CASE,sourceSHA256=r.sha(r.canonical(m)),generated=g,binaries={k:"a"*64 for k in r.BUNDLES},planSHA256="b"*64,swiftFileLists=strict,checkoutPath=str(root))
            raw_lists={"app.SwiftFileList":(inter/"DuoReader.build/Objects-normal/arm64/Sources.SwiftFileList").read_bytes(),
                       "ui.SwiftFileList":(inter/"DuoReaderUITests.build/Objects-normal/arm64/Sources.SwiftFileList").read_bytes()}
            self.assertTrue(r.validate_build(m,b,g,f,raw_lists))
            bad_lists=dict(raw_lists);bad_lists["ui.SwiftFileList"]=bad_lists["ui.SwiftFileList"].replace(b"A02MidpointHintUITests.swift",b"A02MidpointHintUITests.swift.spoof")
            with self.assertRaises(RuntimeError):r.validate_build(m,b,g,f,bad_lists)
            wrong=copy.deepcopy(b);wrong["swiftFileLists"]["DuoReaderUITests"]["required"]=1
            with self.assertRaises(RuntimeError):r.validate_build(m,wrong,g)
            p=inter/"DuoReaderUITests.build/Objects-normal/arm64/Sources.SwiftFileList";original=p.read_bytes();p.write_bytes(original.replace(b"A02MidpointHintUITests.swift",b"A02MidpointHintUITests.swift.spoof"))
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
