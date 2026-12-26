"""Exact combined35 source and synthetic strict evidence/admission regressions."""
import importlib.util,io,json,os,plistlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="b749cbf91eeeaddb86730a9c446d1c3dae4d20ff"
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","--shared","--no-checkout",str(REPO),str(cls.root)],check=True,stdout=sp.DEVNULL)
        def git(*a):return sp.check_output(["git","-C",str(cls.root),*a])
        git("checkout","--detach",BASE)
        dest=cls.root/"ci/a07-progress-native-v2-draft";dest.mkdir()
        for n in ("a07.py","run.sh","receipt.py","seal.sh"):
            (dest/n).write_bytes((HERE/n).read_bytes())
        git("add","ci/a07-progress-native-v2-draft");git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic A07 source")
        cls.ref=git("rev-parse","HEAD").decode().strip();cls.cwd=Path.cwd();os.chdir(cls.root)
        cls.a=load(dest/"a07.py","a07_test_module")
        cls.a.prepare(cls.root,cls.ref)
    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.cwd);cls.tmp.cleanup()
    def test_exact_normal_ui_and_compiled_source_proxy(self):
        a=self.a;source=(self.root/a.TEST).read_text()
        self.assertEqual(a.sha(source.encode()),a.GENERATED)
        self.assertIn('app.buttons["volume-2"]',source);self.assertIn('device.orientation = .landscapeLeft',source)
        self.assertIn('app.terminate()',source);self.assertIn('atlas(2)',source)
        self.assertNotIn("UserDefaults",source);self.assertNotIn("-folioLab",source)
        self.assertEqual(source.count("try signal(capture,"),4)
        # Synthetic generated Xcode project metadata and binary/list outputs:
        # this tests exact source/proxy/paths only, never actual Swift compile.
        audit=a.load(self.root,"ci/modular-compile-final-audit-draft/audit.py","mock_audit")
        project=self.root/"DuoReader.xcodeproj";project.mkdir()
        (project/"project.pbxproj").write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
        for p,expected in audit.EXPECTED.items():(self.root/p).write_bytes(plistlib.dumps(expected))
        _,_,_,_,final=a.material(self.root,self.ref);final[str(a.TEST)]=(self.root/a.TEST).read_bytes()
        build=self.root/"build/Build";products=build/"Products/Debug-iphonesimulator"
        for p in (products/"DuoReader.app/DuoReader",products/"DuoReader.app/PlugIns/BookShare.appex/BookShare",products/"DuoReaderUITests.xctest/DuoReaderUITests"):
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"synthetic")
        for target,prefix in (("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/")):
            f=build/"Intermediates.noindex"/(target+".build")/"Objects-normal/arm64"/(target+".SwiftFileList");f.parent.mkdir(parents=True)
            f.write_text("\n".join(str((self.root/n).resolve()) for n in final if n.startswith(prefix)))
        plists,filelists=a.verify_built(self.root,self.ref)
        self.assertEqual(filelists["DuoReader"]["required"],34);self.assertEqual(filelists["DuoReaderUITests"]["required"],2)
        bad=build/"Intermediates.noindex/DuoReaderUITests.build/Objects-normal/arm64/DuoReaderUITests.SwiftFileList";old=bad.read_text();bad.write_text("\n".join(x+".disabled" for x in old.splitlines()))
        with self.assertRaises(RuntimeError):a.verify_built(self.root,self.ref)
        bad.write_text(old)
    def test_strict_original_binding_and_distinct_receipt(self):
        a=self.a;d09,_,_,original=a.modules(self.root)
        from test_d09_original_gate import make_fixture,MAP,UDID
        with tempfile.TemporaryDirectory() as tmp:
            proof=Path(tmp);toolchain="\n".join(original.TOOLCHAIN)+"\n"
            (proof/"toolchain.txt").write_text(toolchain);(proof/"displays.txt").write_text(MAP)
            def put(n,v): (proof/n).write_text(json.dumps(v))
            identity=dict(uuid=UDID.lower(),runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",experiment=a.EXPERIMENT)
            put("phone.json",dict(case=a.CASE,model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",runtime=identity["runtime"],ios="27.3",state="Booted",pixels=[1206,2622],display="1",udid=UDID))
            put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,devicesAndConfigurations=[dict(device=dict(deviceId=UDID,osVersion="27.3",platform="iOS Simulator"))]))
            put("checks.json",dict(experiment=a.EXPERIMENT,case=a.CASE,sourceMap=a.FINAL_MAP,generatedTest=a.GENERATED,strictCleanup=True,normalPhoneUI=True))
            cb=dict(source_sha256=a.SOURCE_SHA,toolchain_sha256=a.sha(toolchain.encode()),binary_sha256="a"*64)
            boot=dict(stage="boot-freshness",bootSteps=[dict(step=x,status="ok") for x in ("command","status","list","model","runtime","freshness")])
            report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
            plists={"Config/Reader.plist":"c"*64,"Config/Share.plist":"d"*64}
            lists={k:dict(required=v,matchingFileSHA256=["e"*64]) for k,v in (("DuoReader",34),("DuoReaderUITests",2))}
            lines=["A07_CAPTURE_EXPERIMENT "+a.EXPERIMENT+" "+a.GENERATED+" "+a.FINAL_MAP,"D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+json.dumps(cb),"A07_CREATED "+json.dumps(identity),"A07_COMPILED_SOURCE_BOUND "+a.FINAL_MAP+" "+a.GENERATED,"A07_COMPILED_PLISTS "+json.dumps(plists,sort_keys=True),"A07_COMPILED_FILELISTS "+json.dumps(lists,sort_keys=True),"A07_BOOT "+json.dumps(boot),"A07_CAPTURE_CASE "+a.CASE]
            events=[];pts=[]
            for i,name in enumerate(a.CLIPS):
                movie=proof/(name+".mp4");duration=14.0 if i==0 else 11.0
                timestamps=[j/4 for j in range(int(duration*4)+1)];order=[round(x*600) for x in timestamps];order[1],order[2]=order[2],order[1]
                make_fixture(movie,timestamps,[1206,2622],order=order)
                start=100+i*50;end=start+20
                lines.append(f"A07_CAPTURE_ARM {name} start {start}")
                for j,stage in enumerate(a.STAGE_CLIPS[i]):lines.append(f"A07_STAGE {stage} {start+.5+j*3}")
                lines.append(f"A07_CAPTURE_ARM {name} end {end}")
                phases=[("request",start+.1,dict(runner=start,display="1",codec="hevc")),("ready",start+.2,{}),("released",start+.3,{}),("result",end+.1,dict(runner=end)),("stop",end+.2,dict(alive=True,exit=0,size=movie.stat().st_size)),("original",end+.3,dict(sha256=d09.movie_digest(movie)))]
                events.extend(dict(clip=name,phase=phase,epoch=t,**fields) for phase,t,fields in phases)
                pts.extend([f"{name} {j} {v}" for j,v in enumerate(timestamps)]+[f"DECODED {name} {len(timestamps)} maxGap 0.25"])
            lines.extend(["D09 PREFLIGHT_DECODER_EXECUTED "+json.dumps(cb),"A07_CLEANUP "+json.dumps(dict(identity,report=report)),"A07_FINAL_SOURCE_BOUND "+a.FINAL_MAP+" "+a.GENERATED+" "+json.dumps(plists,sort_keys=True),"A07_FINAL_FILELISTS "+json.dumps(lists,sort_keys=True)])
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in events))
            (proof/"pts.txt").write_text("\n".join(pts))
            log=proof/"run.log";log.write_text("\n".join(lines)+"\n")
            binding=a.binding(self.root,proof,False);lines.append("A07 ORIGINAL SAMPLE GATE OK "+json.dumps(binding["originals"]));lines.append("A07 ORIGINAL SPAN PLAUSIBILITY OK "+json.dumps(binding["coverage"]))
            log.write_text("\n".join(lines)+"\n")
            self.assertEqual(a.binding(self.root,proof,True),binding)
            r=load(self.root/"ci/a07-progress-native-v2-draft/receipt.py","a07_receipt")
            env=r.envelope();stream=io.BytesIO();env.pack(proof,stream,"pass","phone","123",self.ref);stream.seek(0)
            self.assertEqual(env.check_bundle(stream,"phone","123",self.ref),"pass")
            for bad in (lines[1:],lines+[lines[-1]],[x.replace("A07_STAGE landscape-cancel","A07_STAGE fake") for x in lines],[x.replace(a.FINAL_MAP,"b"*64) if x.startswith("A07_COMPILED_SOURCE_BOUND") else x for x in lines],[x.replace("e"*64,"b"*64) if x.startswith("A07_FINAL_FILELISTS") else x for x in lines]):
                log.write_text("\n".join(bad)+"\n")
                with self.assertRaises(RuntimeError):a.binding(self.root,proof,True)
            log.write_text("\n".join(lines)+"\n")
            altered=[dict(x,epoch=101.0) if x["clip"]==a.CLIPS[0] and x["phase"]=="ready" else dict(x,epoch=101.1) if x["clip"]==a.CLIPS[0] and x["phase"]=="released" else x for x in events]
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in altered))
            with self.assertRaisesRegex(RuntimeError,"before actual recorder ready"):a.binding(self.root,proof,True)
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in events));(proof/"pts.txt").write_text("\n".join(pts[:-1]))
            with self.assertRaises(RuntimeError):a.binding(self.root,proof,True)
            # Same old complete-gate counterexample: actual long UI chronology,
            # but exact and complete synthetic 0.5s original timing table.
            name=a.CLIPS[0];movie=proof/(name+".mp4");make_fixture(movie,[0,.25,.5],[1206,2622],order=[0,300,150])
            short=[dict(x,size=movie.stat().st_size) if x["clip"]==name and x["phase"]=="stop" else dict(x,sha256=d09.movie_digest(movie)) if x["clip"]==name and x["phase"]=="original" else x for x in events]
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in short))
            (proof/"pts.txt").write_text("\n".join([f"{name} 0 0.0",f"{name} 1 0.25",f"{name} 2 0.5",f"DECODED {name} 3 maxGap 0.25"]+[line for line in pts if line.startswith(a.CLIPS[1]+" ") or line.startswith("DECODED "+a.CLIPS[1]+" ")]))
            with self.assertRaisesRegex(RuntimeError,"original duration incompatible"):a.binding(self.root,proof,False)
    def test_shell_and_order(self):
        run=(HERE/"run.sh").read_text()
        self.assertLess(run.index('prepare "$ref"'),run.index("PHONE_UDID=$("))
        self.assertLess(run.index('"$adapter" compile'),run.index("PHONE_UDID=$("))
        self.assertLess(run.index("verify-built"),run.index("ab.boot_device"))
        self.assertLess(run.rindex('"$adapter" cleanup'),run.index('"$adapter" gate'))
        for p in ("run.sh","seal.sh"):sp.run(["bash","-n",str(HERE/p)],check=True)
if __name__=="__main__":unittest.main()
