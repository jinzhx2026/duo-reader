"""Actual source preparation, mock compiler boundary, strict timeline/tree regressions."""
import importlib.util,base64,json,os,plistlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;SOURCE=Path(sys.argv.pop(1)).resolve()
spec=importlib.util.spec_from_file_location("owned_native",HERE/"native.py");n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_source_capture_audit_and_exact_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(root)],check=True)
            git(root,"checkout","-q","--detach",n.FREEZE)
            dest=root/n.DIR;dest.mkdir()
            for name in ("native.py","run.sh","run-and-seal.sh"):(dest/name).write_bytes((HERE/name).read_bytes())
            git(root,"add",n.DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","offline wrapper")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(dest/"native.py")]
            sp.run([*cmd,"pins","--ref",ref],cwd=root,check=True,timeout=180)
            sp.run([sys.executable,"-I","-B",str(root/n.SOURCE/"source.py"),"prepare","--ref",ref],cwd=root,check=True,timeout=180)
            sp.run([*cmd,"capture","--ref",ref],cwd=root,check=True,timeout=180)
            sp.run([*cmd,"donor","--ref",ref],cwd=root,check=True,timeout=180)
            for p,h in n.CAPTURE.items():self.assertEqual(n.sha((root/p).read_bytes()),h)
            saved=Path.cwd();os.chdir(root)
            try:
                initial,final=n.scope(root,ref,False);self.assertEqual(len(final),37)
                sys.path.insert(0,str(root/"ci/modular-compile-gate-draft"))
                audit=n.load(root,ref,"ci/modular-compile-final-audit-draft/audit.py","mock_audit")
                project=root/"DuoReader.xcodeproj";project.mkdir()
                (project/"project.pbxproj").write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
                for p,v in audit.EXPECTED.items():(root/p).write_bytes(plistlib.dumps(v))
                actual=n.audit(root,ref);n.audit(root,ref,actual)
                extra=root/"Config/Unexpected.plist";extra.write_text("bad")
                with self.assertRaises(RuntimeError):n.audit(root,ref,actual)
                extra.unlink()
                proof=root/n.OUT;proof.mkdir()
                (proof/"run.log").write_text("C_INTENT_NATIVE_GENERATED_BEFORE "+n.canonical(actual).decode()+"\n")
                products=root/"build/Build/Products/Debug-iphonesimulator";app=products/"DuoReader.app";runner=products/"DuoReaderUITests-Runner.app"
                donor=root/"ci/epub-d09/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app"
                for bid,path in (("com.jin.duoreader",app),("com.jin.duoreader.share",app/"PlugIns/BookShare.appex"),("com.jin.duoreader.uitests",runner/"PlugIns/DuoReaderUITests.xctest"),("com.jin.duoreader.uitests.xctrunner",runner),("com.jin.orbitcourier",donor)):
                    path.mkdir(parents=True,exist_ok=True);(path/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier=bid,CFBundleExecutable="Binary")));(path/"Binary").write_bytes(b"synthetic compiled artifact "+bid.encode())
                (donor/"PocketOrbit.epub").write_bytes((root/"ci/epub-d09/PocketOrbit.epub").read_bytes())
                (products.parent/"DuoReader-test.xctestrun").write_text("synthetic plan")
                for target in ("DuoReader","DuoReaderUITests"):
                    folder=root/"build/Build/Intermediates.noindex"/(target+".build/Objects-normal/arm64");folder.mkdir(parents=True)
                    (folder/"compile.SwiftFileList").write_text("\n".join(str(root/p) for p in final if p.startswith(target+"/"))+"\n")
                check=sp.check_output
                def mock(cmd,*a,**kw):
                    if cmd[:3]==["xcrun","lipo","-archs"]:return "arm64\n"
                    return check(cmd,*a,**kw)
                with patch.object(n.sp,"check_output",side_effect=mock):
                    value,plan=n.build_identity(root,ref);self.assertEqual(value["generated"],actual)
                    self.assertEqual({k:v["required"] for k,v in value["swiftFileLists"].items()},{k:sum(x.startswith(k+"/") for x in final) for k in ("DuoReader","DuoReaderUITests")})
                    res=donor/"PocketOrbit.epub";original_resource=res.read_bytes();res.write_bytes(b"wrong donor")
                    with self.assertRaisesRegex(RuntimeError,"exact compiled donor original resource"):n.build_identity(root,ref)
                    res.write_bytes(original_resource)
                    f=root/"build/Build/Intermediates.noindex/DuoReader.build/Objects-normal/arm64/compile.SwiftFileList"
                    old=f.read_text();f.write_text(old.replace(str(root/"DuoReader/PersonalShelf.swift"),str(root/"DuoReader/PersonalShelf.swift")+".disabled"))
                    with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):n.build_identity(root,ref)
            finally:os.chdir(saved)
    def test_metadata_gross_span_not_dense_visual(self):
        def events(name,origin):
            def row(phase,t,runner=None):
                v=dict(clip=name,phase=phase,epoch=origin+t)
                if runner is not None:v["runner"]=origin+runner
                return v
            return [row("request",1,0),row("ready",2),row("released",3),row("result",28,27),row("stop",30),row("original",31)]
        e=events(n.CLIPS[0],100)+events(n.CLIPS[1],140)
        log="D09 export 105.0\nD09 save 125.0\nD09 read 145.0\nD09 reopen 165.0\n"
        required=(("export","save"),("read","reopen"));summary={"startTime":99,"finishTime":175}
        pts={x:[0.,1.,21.,28.] for x in n.CLIPS}
        result=n.timeline(log,e,pts,summary,required);self.assertEqual(result[n.CLIPS[0]]["maxGapSeconds"],20)
        for bad in ({**pts,n.CLIPS[1]:[0.,1.,2.,4.]},{**pts,n.CLIPS[0]:[0.,30.]},{**pts,n.CLIPS[0]:[10.,38.]}):
            with self.assertRaises(RuntimeError):n.timeline(log,e,bad,summary,required)
        for bad in (log.replace("145.0","139.0"),log.replace("165.0","171.0"),log.replace("125.0","104.0"),log+log):
            with self.assertRaises(RuntimeError):n.timeline(bad,e,pts,summary,required)
    def test_exact_actual_xcresult_tree_synthetic_negative(self):
        uid="12345678-1234-1234-1234-123456789ABC";phone={"udid":uid}
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
        device=dict(deviceId=uid,deviceName="PhoneLayout",modelName="iPhone 17",architecture="arm64",osVersion="27.3",osBuildNumber="24C64",platform="iOS Simulator")
        summary=dict(result="Passed",totalTestCount=1,**counts,devicesAndConfigurations=[dict(device=device,**counts)])
        leaf=dict(nodeType="Test Case",nodeIdentifier=n.CASE.split("/",1)[1]+"()",result="Passed")
        tree={"testNodes":[{"nodeType":"Test Plan","children":[{"nodeType":"UI test bundle","name":"DuoReaderUITests","children":[leaf]}]}]}
        self.assertEqual(n.actual_test_tree(SOURCE,n.FREEZE,n.canonical(tree),summary,phone),leaf["nodeIdentifier"])
        leaf["nodeIdentifier"]="other()"
        with self.assertRaises(RuntimeError):n.actual_test_tree(SOURCE,n.FREEZE,n.canonical(tree),summary,phone)
    def test_full_original_binding_synthetic_metadata_replay(self):
        # Actual old MP4 metadata builder, not real audio/video or native proof.
        import io,tarfile
        ref=git(SOURCE,"rev-parse","HEAD").decode().strip()
        n.inputs(SOURCE,ref)
        sys.path[:0]=[str(SOURCE/"ci"),str(SOURCE/"ci/d09")]
        from test_d09_original_gate import make_fixture,MAP
        with tempfile.TemporaryDirectory() as tmp:
            proof=Path(tmp)/"proof";proof.mkdir();d09,_,_,original=n.modules(SOURCE,ref,False)
            h=n.load(SOURCE,ref,n.SOURCE+"/host.py","synthetic_owned_host")
            uid="AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA";runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
            phone=dict(case=n.CASE,model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",runtime=runtime,ios="27.3",state="Booted",pixels=[1206,2622],display="1",udid=uid)
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
            device=dict(deviceId=uid,deviceName="PhoneLayout",modelName="iPhone 17",architecture="arm64",osVersion="27.3",osBuildNumber="24C64",platform="iOS Simulator")
            summary=dict(result="Passed",totalTestCount=1,**counts,startTime=99,finishTime=255,devicesAndConfigurations=[dict(device=device,**counts)])
            checks=dict(callback=True,byte_match=True,catalog=True,lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True))
            def put(name,v):(proof/name).write_text(v if isinstance(v,str) else json.dumps(v))
            put("phone.json",phone);put("summary.json",summary);put("checks.json",checks);put("displays.txt",MAP);put("toolchain.txt","\n".join(original.TOOLCHAIN)+"\n")
            ident=dict(uuid=uid.lower(),runtime=runtime,experiment=n.EXPERIMENT)
            cleanup=dict(steps=dict(shutdown="ok",delete="ok",cleanupVerify="ok"),observations=dict(cleanupVerify="absent"),shutdownConfirmed=True,deleteConfirmed=True,shutdownStateObserved=False,cleanupAbsenceConfirmed=True,cleanupConfirmed=True)
            src=dict(experiment=n.EXPERIMENT,case=n.CASE,manifest=n.PINS[n.SOURCE+"/manifest.json"],capture=n.CAPTURE)
            bind=dict(source_sha256=n.CAPTURE["ci/phone_decode.swift"],binary_sha256="1"*64,toolchain_sha256=n.sha((proof/"toolchain.txt").read_bytes()))
            plists={p:"2"*64 for p in ("Config/Reader.plist","Config/Share.plist")}
            m=n.manifest(SOURCE,ref);required_counts={t:sum(p.startswith(t+"/") for p in m["final"]) for t in ("DuoReader","DuoReaderUITests")}
            build=dict(experiment=n.EXPERIMENT,case=n.CASE,manifest=src["manifest"],generated=plists,binaries={p:"3"*64 for p in ("com.jin.duoreader","com.jin.duoreader.share","com.jin.duoreader.uitests","com.jin.duoreader.uitests.xctrunner","com.jin.orbitcourier")},planSHA256="4"*64,swiftFileLists={"DuoReader":{"required":required_counts["DuoReader"],"matchingFileSHA256":["5"*64]},"DuoReaderUITests":{"required":required_counts["DuoReaderUITests"],"matchingFileSHA256":["6"*64]}})
            tree={"testNodes":[{"nodeType":"Test Plan","children":[{"nodeType":"UI test bundle","name":"DuoReaderUITests","children":[{"nodeType":"Test Case","nodeIdentifier":n.CASE.split("/",1)[1]+"()","result":"Passed"}]}]}]}
            marker=lambda prefix,val:prefix+" "+n.canonical(val).decode()
            boot=dict(stage="boot-freshness",bootSteps=[dict(step=k,status="ok") for k in ("command","status","list","model","runtime","freshness")])
            log=[marker("C_INTENT_NATIVE_CAPTURE_SOURCE",src),"C_INTENT_NATIVE_DONOR_SOURCE "+h.DIGEST,"D09 DECODER_PREFLIGHT_BEGIN",marker("D09 DECODER_PREFLIGHT_OK",bind),marker("C_INTENT_NATIVE_CREATED",ident),marker("C_INTENT_NATIVE_GENERATED_BEFORE",plists),marker("C_INTENT_NATIVE_BUILD_BOUND",build),marker("C_INTENT_NATIVE_BOOT",boot)]
            log.extend(["D09 export 105.0","D09 save-root 110.0","D09 save 125.0"])
            _,sentences=h.fixture(SOURCE,ref)
            import ast
            nodes=[x for x in ast.parse((SOURCE/n.SOURCE/"test_candidate.py").read_text()).body if isinstance(x,ast.FunctionDef) and x.name=="trace"]
            self.assertEqual(len(nodes),1);ns={"host":h}
            exec(compile(ast.Module(body=nodes,type_ignores=[]),"synthetic trace","exec"),ns)
            rows=ns["trace"](sentences)
            stages={p:205+i for i,p in enumerate(n.REQUIRED[1])}
            for p,t in stages.items():log.append(f"D09 {p} {t}.0")
            action_pairs=(("entry-action","c-first-listen","c-first-range-visible"),("pause-action","c-pause","c-pause-stable"),("resume-action","c-resume","c-resume-visible"),("direct-close","c-direct-close","c-original-after-close"),("entry-action","c-second-listen","c-second-range-visible"),("settings-open","c-settings","c-settings-return"),("settings-return","c-settings-return","c-original-after-settings"))
            positions=[i for i,r in enumerate(rows) if r["kind"] in h.ACTIONS]
            for i,(kind,before,after) in enumerate(action_pairs):
                begin=positions[i];end=positions[i+1] if i+1<len(positions) else len(rows)
                self.assertEqual(rows[begin]["kind"],kind)
                for j in range(begin,end):rows[j]["epoch"]=stages[before]+(j-begin+1)*.1
            raw=("\n".join(json.dumps(r) for r in rows)+"\n").encode()
            detail=h.validate_trace(raw,sentences)
            log.extend(["C_INTENT_NATIVE_BUILD_UNCHANGED "+n.sha(n.canonical(build)),marker("C_INTENT_STORAGE",h.STORAGE),"C_INTENT_TRACE "+base64.b64encode(raw).decode(),marker("C_INTENT_TRACE_CHECK",detail)])
            log.extend([marker("C_INTENT_NATIVE_NATIVE_TESTS",tree),marker("C_INTENT_NATIVE_CLEANUP",dict(ident,report=cleanup)),marker("D09 PREFLIGHT_DECODER_EXECUTED",bind)])
            def movies(short=False):
                rows=[];pts=[]
                for name,base,span in zip(n.CLIPS,(100,200),(28,4 if short else 48)):
                    movie=proof/(name+".mp4");times=[i/4 for i in range(span*4+1)];make_fixture(movie,times,[1206,2622])
                    stop=base+(30 if name==n.CLIPS[0] else 50)
                    for phase,t,extra in (("request",base+1,dict(runner=base,display="1",codec="hevc")),("ready",base+2,{}),("released",base+3,{}),("result",stop-2,dict(runner=stop-3)),("stop",stop,dict(alive=True,exit=0,size=movie.stat().st_size)),("original",stop+1,dict(sha256=d09.movie_digest(movie)))):
                        rows.append(dict(clip=name,phase=phase,epoch=t,**extra))
                    pts.extend([f"{name} {i} {t}" for i,t in enumerate(times)]+[f"DECODED {name} {len(times)} maxGap 0.25"])
                put("clips.jsonl","\n".join(json.dumps(r) for r in rows));put("pts.txt","\n".join(pts))
            put("run.log","\n".join(log)+"\n");movies()
            good=n.binding(SOURCE,ref,proof)
            self.assertEqual(good["intent"]["acceptedIntentIntervals"],3);self.assertEqual(good["original"]["mode"],"pre-seal")
            # A separately raw/decoded-consistent truncated original is rejected
            # by the additional conservative time coverage, not re-timed.
            movies(True)
            with self.assertRaisesRegex(RuntimeError,"does not necessarily bracket"):n.binding(SOURCE,ref,proof)
            movies()
            badrows=[dict(r) for r in rows];badrows[0]["epoch"]=stages["c-first-listen"]-.1
            badraw=("\n".join(json.dumps(r) for r in badrows)+"\n").encode()
            oldlog=list(log);log=[("C_INTENT_TRACE "+base64.b64encode(badraw).decode()) if x.startswith("C_INTENT_TRACE ") else marker("C_INTENT_TRACE_CHECK",h.validate_trace(badraw,sentences)) if x.startswith("C_INTENT_TRACE_CHECK ") else x for x in log]
            put("run.log","\n".join(log)+"\n")
            with self.assertRaisesRegex(RuntimeError,"outside corresponding UI action interval"):n.binding(SOURCE,ref,proof)
            log=oldlog
            log.extend([marker("D09 ORIGINAL SAMPLE GATE OK",good["original"]),marker("C_INTENT_NATIVE_ORIGINAL_TIME_COVERAGE",good["coverage"]),"C_INTENT_NATIVE_STRUCTURAL_NATIVE_ONLY_OK"])
            put("run.log","\n".join(log)+"\n")
            sealer=n.load(SOURCE,ref,"ci/d09/seal.py","synthetic_seal")
            stream=io.BytesIO();sealer.pack(proof,stream,"pass","123",ref)
            restored=Path(tmp)/"restored";restored.mkdir()
            with tarfile.open(fileobj=io.BytesIO(stream.getvalue()),mode="r:") as tar:
                for member in tar:
                    self.assertIn(member.name,set(sealer.ALLOWED)|{"manifest.json"});(restored/member.name).write_bytes(tar.extractfile(member).read())
            actual=n.binding(SOURCE,ref,restored,run="123",commit=ref)
            self.assertEqual(actual["original"]["mode"],"manifest-bound-replay")
            with self.assertRaises(RuntimeError):n.binding(SOURCE,ref,restored,run="999",commit=ref)
    def test_native_shell_fail_closed_order_and_sealer(self):
        for name in ("run.sh","run-and-seal.sh"):sp.run(["bash","-n",str(HERE/name)],check=True)
        run=(HERE/"run.sh").read_text();seal=(HERE/"run-and-seal.sh").read_text()
        self.assertIn('pins --ref "$ref" &&',run);self.assertIn('prepare --ref "$ref" &&',run)
        self.assertLess(run.index('compile --ref'),run.index('record_phone_layout.py create'))
        self.assertLess(run.index('audit-before'),run.index('build-for-testing'));self.assertLess(run.index('build-for-testing'),run.index('audit-after'))
        self.assertLess(run.index('record --ref'),run.index('"$host" --ref'));self.assertLess(run.index('test-tree --ref'),run.rindex('cleanup --ref'));self.assertLess(run.rindex('cleanup --ref'),run.index('decode --ref'))
        self.assertLess(run.index('decode --ref'),run.index('gate --ref'))
        self.assertEqual(seal.count("ci/d09/seal.py \"$result\""),1);self.assertIn("age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg",seal)
        self.assertIn('with p.open("xb")',seal);self.assertNotIn("workflow_dispatch",seal)
if __name__=="__main__":unittest.main()
