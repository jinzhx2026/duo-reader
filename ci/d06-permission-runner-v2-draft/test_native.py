"""Actual detached source + synthetic original/receipt full gate, no native execution."""
import importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="7d1fa7d6e941f94b96b3d48afc6b6696b7855932"
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def git(r,*a):return sp.check_output(["git","-C",str(r),*a],timeout=60)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True);git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/"ci/d06-permission-runner-v2-draft";dest.mkdir()
        for name in ("native.py","run.sh","receipt.py","seal.sh"):shutil.copyfile(HERE/name,dest/name)
        git(cls.root,"add",str(dest.relative_to(cls.root)));git(cls.root,"-c","user.name=offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic D06 native candidate")
        cls.ref=git(cls.root,"rev-parse","HEAD").decode().strip();cls.cwd=Path.cwd();os.chdir(cls.root)
        cls.n=load(dest/"native.py","d06_test_native");cls.n.prepare(cls.root,cls.ref)
    @classmethod
    def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
    def test_actual_source_and_generated_scope_filelists(self):
        n=self.n;source=(self.root/"DuoReaderUITests/D06PermissionTests.swift").read_text()
        self.assertEqual(n.sha(source.encode()),n.GENERATED)
        self.assertEqual(source.count("try signal(capture,"),4)
        self.assertIn("com.apple.springboard",source);self.assertIn('try tap(denied.firstMatch, "native location denial")',source)
        self.assertNotIn("-sourceChanges",source);self.assertNotIn("simctl",source)
        _,_,_,final,_=n.material(self.root,self.ref)
        a=n.module(self.root,"ci/modular-compile-final-audit-draft/audit.py","mock_audit")
        project=self.root/"DuoReader.xcodeproj";project.mkdir()
        (project/"project.pbxproj").write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\n")
        for p,v in a.EXPECTED.items():(self.root/p).write_bytes(plistlib.dumps(v))
        build=self.root/"build/Build";products=build/"Products/Debug-iphonesimulator"
        for p in (products/"DuoReader.app/DuoReader",products/"DuoReader.app/PlugIns/BookShare.appex/BookShare",products/"DuoReaderUITests.xctest/DuoReaderUITests"):
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"synthetic")
        for target,prefix in (("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/")):
            f=build/"Intermediates.noindex"/(target+".build")/"Objects-normal/arm64"/(target+".SwiftFileList");f.parent.mkdir(parents=True)
            f.write_text("\n".join(str((self.root/k).resolve()) for k in final if k.startswith(prefix)))
        record=n.built(self.root,self.ref);self.assertEqual(record["filelists"]["DuoReader"]["required"],29);self.assertEqual(record["filelists"]["DuoReaderUITests"]["required"],2)
        bad=build/"Intermediates.noindex/DuoReaderUITests.build/Objects-normal/arm64/DuoReaderUITests.SwiftFileList";raw=bad.read_text();bad.write_text("\n".join(x+".disabled" for x in raw.splitlines()))
        with self.assertRaises(RuntimeError):n.built(self.root,self.ref)
        bad.write_text(raw)
    def test_strict_native_binding_and_receipt_synthetic(self):
        n=self.n;d09,_,_,original=n.modules(self.root,True)
        from test_d09_original_gate import make_fixture,MAP,UDID
        I="0C482A3A-8B4D-45E7-B906-3B30B3F01A11";J="F0EA8C0E-506C-49D7-9F01-B9341CC02244"
        def row(auth="denied",phase="true",ready="true",net="online",mainland="false",country="false",checking="false",request="false",instance=I,session=2,generation=4):
            return ";".join(f"{k}={v}" for k,v in locals().copy().items())
        with tempfile.TemporaryDirectory() as t:
            proof=Path(t);toolchain="\n".join(original.TOOLCHAIN)+"\n"
            (proof/"toolchain.txt").write_text(toolchain);(proof/"displays.txt").write_text(MAP)
            def put(name,v):(proof/name).write_text(json.dumps(v))
            identity=dict(uuid=UDID.lower(),runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",experiment=n.EXPERIMENT)
            put("phone.json",dict(case=n.CASE,model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",runtime=identity["runtime"],ios="27.3",state="Booted",pixels=[1206,2622],display="1",udid=UDID))
            put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,devicesAndConfigurations=[dict(device=dict(deviceId=UDID,osVersion="27.3",platform="iOS Simulator"))]))
            put("checks.json",dict(source=n.source_binding(self.ref),strictCleanup=True,actualOSDenial=True,physicalLocationEvidence=False,staleCallbackClaim=False,providerAccessClaim=False))
            cb=dict(source_sha256=n.DECODE,toolchain_sha256=n.sha(toolchain.encode()),binary_sha256="a"*64)
            boot=dict(stage="boot-freshness",bootSteps=[dict(step=x,status="ok") for x in ("command","status","list","model","runtime","freshness")])
            plists={"Config/Reader.plist":"c"*64,"Config/Share.plist":"d"*64}
            build=dict(source=n.source_binding(self.ref),plists=plists,filelists={k:dict(required=v,matchingFileSHA256=["e"*64]) for k,v in (("DuoReader",29),("DuoReaderUITests",2))})
            lines=["D06_NATIVE_SOURCE "+json.dumps(build["source"]),"D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+json.dumps(cb),"D06_CREATED "+json.dumps(identity),"D06_GENERATED_BEFORE "+json.dumps(plists),"D06_NATIVE_BUILT "+json.dumps(build),"D06_BOOT "+json.dumps(boot),"D06_CAPTURE_CASE "+n.CASE]
            state_rows=[("before",2,"本地典藏",row(auth="notDetermined",session=1,generation=2)),("denied",5,"本地典藏",row()),("english",6,"本地典藏",row()),("reopened",12,"中国大陆",row(instance=J,session=1,generation=3,mainland="true")),("recheck",13,"中国大陆",row(instance=J,session=1,generation=4,mainland="true"))]
            mark_rows=[("permission-tap",3),("native-deny-tap",4),("first-close-tap",7),("first-close-returned",9),("second-close-tap",14),("second-close-returned",16)]
            ui=[(t,f"D06_PERMISSION_STATE {name} {t} {scope} {v}") for name,t,scope,v in state_rows]+[(t,f"D06_PERMISSION_MARK {name} {t}") for name,t in mark_rows]
            audits=[(7.1,"D06_PERMISSION_CLOSE "+row(phase="false",ready="false",net="unknown",session=3,generation=5)),(7.2,"D06-return-action-true"),(7.3,"D06-store-disappeared"),(14.1,"D06_PERMISSION_CLOSE "+row(phase="false",ready="false",net="unknown",instance=J,session=2,generation=5)),(14.2,"D06-return-action-true"),(14.3,"D06-store-disappeared")]
            raw="\n".join(f"321\t{stamp}\t{stamp}\t{label}" for stamp,label in audits).encode()
            (proof/"permission-audit.tsv").write_bytes(raw)
            events=[];pts=[]
            for name,start,end in ((n.CLIPS[0],1,10),(n.CLIPS[1],11,17)):
                lines.append(f"D06_CAPTURE_ARM {name} start {start}");lines.extend(x for stamp,x in sorted(ui) if start<stamp<end);lines.append(f"D06_CAPTURE_ARM {name} end {end}")
                movie=proof/(name+".mp4");duration=8.0 if name==n.CLIPS[0] else 5.0
                timestamps=[j/4 for j in range(int(duration*4)+1)]
                order=[round(x*600) for x in timestamps];order[1],order[2]=order[2],order[1]
                make_fixture(movie,timestamps,[1206,2622],order=order)
                phases=[("request",start+.1,dict(runner=start,display="1",codec="hevc")),("ready",start+.2,{}),("released",start+.3,{}),("result",end+.1,dict(runner=end)),("stop",end+.2,dict(alive=True,exit=0,size=movie.stat().st_size)),("original",end+.3,dict(sha256=d09.movie_digest(movie)))]
                events.extend(dict(clip=name,phase=ph,epoch=t,**fields) for ph,t,fields in phases)
                pts.extend([f"{name} {i} {v}" for i,v in enumerate(timestamps)]+[f"DECODED {name} {len(timestamps)} maxGap 0.25"])
            lines.extend(["D06_NATIVE_AUDIT_COLLECTED "+json.dumps(dict(bytes=len(raw),sha256=n.sha(raw))),"D06_CLEANUP "+json.dumps(dict(identity,report=n.CLEAN)),"D09 PREFLIGHT_DECODER_EXECUTED "+json.dumps(cb),"D06_NATIVE_FINAL "+json.dumps(build)])
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in events));(proof/"pts.txt").write_text("\n".join(pts))
            log=proof/"run.log";log.write_text("\n".join(lines)+"\n")
            b=n.binding(self.root,proof,self.ref,False)
            lines.append("D06 ORIGINAL SAMPLE GATE OK "+json.dumps(b["originals"]));lines.append("D06 ORIGINAL SPAN PLAUSIBILITY OK "+json.dumps(b["coverage"]));log.write_text("\n".join(lines)+"\n")
            self.assertEqual(n.binding(self.root,proof,self.ref,True),b)
            r=load(self.root/"ci/d06-permission-runner-v2-draft/receipt.py","d06_receipt");env=r.envelope(self.ref)
            stream=io.BytesIO();env.pack(proof,stream,"pass","phone","123",self.ref);stream.seek(0);self.assertEqual(env.check_bundle(stream,"phone","123",self.ref),"pass")
            for bad in (lines[1:],lines+[lines[-1]],[x.replace("D06_PERMISSION_MARK native-deny-tap","D06_PERMISSION_MARK fake") for x in lines],[x.replace(self.ref,"b"*64) if x.startswith("D06_NATIVE_SOURCE") else x for x in lines]):
                log.write_text("\n".join(bad)+"\n")
                with self.assertRaises(RuntimeError):n.binding(self.root,proof,self.ref,True)
            log.write_text("\n".join(lines)+"\n")
            altered=[dict(x,epoch=2.5) if x["clip"]==n.CLIPS[0] and x["phase"]=="ready" else dict(x,epoch=2.6) if x["clip"]==n.CLIPS[0] and x["phase"]=="released" else x for x in events]
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in altered))
            with self.assertRaisesRegex(RuntimeError,"outside actual ready"):n.binding(self.root,proof,self.ref,True)
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in events));(proof/"permission-audit.tsv").write_bytes(raw+b"\n")
            with self.assertRaises(RuntimeError):n.binding(self.root,proof,self.ref,True)
            (proof/"permission-audit.tsv").write_bytes(raw);(proof/"pts.txt").write_text("\n".join(pts[:-1]))
            with self.assertRaises(RuntimeError):n.binding(self.root,proof,self.ref,True)
            # Prior V1 flaw: complete exact original sample table and all
            # decoder rows but only 0.5s despite seven seconds of real-stage
            # synthetic action chronology. Rebind exact synthetic hashes.
            name=n.CLIPS[0];movie=proof/(name+".mp4")
            make_fixture(movie,[0,.25,.5],[1206,2622],order=[0,300,150])
            short=[dict(x,size=movie.stat().st_size) if x["clip"]==name and x["phase"]=="stop" else dict(x,sha256=d09.movie_digest(movie)) if x["clip"]==name and x["phase"]=="original" else x for x in events]
            (proof/"clips.jsonl").write_text("\n".join(json.dumps(x) for x in short))
            (proof/"pts.txt").write_text("\n".join([f"{name} 0 0.0",f"{name} 1 0.25",f"{name} 2 0.5",f"DECODED {name} 3 maxGap 0.25"]+[line for line in pts if line.startswith(n.CLIPS[1]+" ") or line.startswith("DECODED "+n.CLIPS[1]+" ")]))
            with self.assertRaisesRegex(RuntimeError,"original duration incompatible"):n.binding(self.root,proof,self.ref,False)
    def test_shell_and_order(self):
        run=(HERE/"run.sh").read_text();self.assertLess(run.index('"$adapter" compile'),run.index("PHONE_UDID=$("))
        self.assertLess(run.index("generated-before"),run.index("build-for-testing"))
        self.assertLess(run.index('"$adapter" built'),run.index("ab.boot_device"))
        self.assertLess(run.index('"$adapter" collect'),run.rindex('"$adapter" cleanup'))
        self.assertLess(run.rindex('"$adapter" cleanup'),run.index('"$adapter" decode'))
        for path in ("run.sh","seal.sh"):sp.run(["bash","-n",str(HERE/path)],check=True)
if __name__=="__main__":unittest.main()
