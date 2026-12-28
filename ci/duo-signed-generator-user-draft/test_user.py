from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase,main
from unittest.mock import patch
from builtins import exec as builtin_exec
import platform,sys,time

HERE=Path(__file__).resolve().parent
if (HERE/"assembly").is_dir():
    PKG=HERE/"assembly"
    FIXTURES=HERE.parent/"duo-metal-missing-only-review"/"exact"
    exact=lambda path:(FIXTURES/Path(path).name).read_bytes()
else:
    PKG=HERE
    REPO=HERE.parents[1]
    exact=lambda path:(REPO/path).read_bytes()
sys.path.insert(0,str(PKG))
import worker
from assemble import run,SUPPORT
from launcher import launch,BLOCK
from worker import marker
from adapter import render
from metal_repair import render as render_diagnostic
STAGES=("generator-extract","generator-archive","generator-layout","generator-binary",
        "generator-version","generator-command","generator-drift","generator-audit")

class Tests(TestCase):
 def test_exact_scope_and_launch(self):
    raw=exact(next(iter(SUPPORT)))
    canonical=render(raw)
    transformed=render_diagnostic(canonical)
    for phase in STAGES:
        self.assertEqual(transformed.count(('"' + phase + '"').encode()),1)
    g={"s":SimpleNamespace(need=lambda ok,msg:self.assertTrue(ok,msg))}
    before,after=dict(g),dict(g)
    for ns,src in ((before,canonical),(after,transformed)):
        exec(compile(src.replace(b"\nimport scope as s\n",b"\n",1),"<exact-test>", "exec"),ns)
    temp=Path("/review")
    self.assertEqual(before["commands"](temp,temp,temp,temp,30),after["commands"](temp,temp,temp,temp,30))
    self.assertEqual(after["commands"](temp,temp,temp,temp,30)[-1][1],1200)
    if platform.system()!="Darwin":
        with TemporaryDirectory() as d:
            d=Path(d).resolve();repo=d/"repo";private=d/"private";private.mkdir(mode=0o700)
            for path in SUPPORT:
                dest=repo/path;dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(exact(path))
            self.assertEqual(run(PKG,repo,private,d/"nonexistent",time.monotonic()),
                             (BLOCK+marker("python-bootstrap"),True))
            self.assertEqual(list(private.iterdir()),[])

 def test_new_status_only_when_blocked(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve()
        good=b"DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 2m\n"
        samples=[(BLOCK+marker(x),BLOCK+marker(x)) for x in STAGES]
        samples+= [(good,good),(good+marker(STAGES[0]),BLOCK),
                   (BLOCK+b"DUO_P0_SIGNED_WORKER /private=blocked\n",BLOCK),
                   (BLOCK+marker(STAGES[-1])+b"\x00",BLOCK)]
        for raw,want in samples:
            payload=("import sys;sys.stdout.buffer.write("+repr(raw)+")").encode()
            self.assertEqual(launch(root,payload,sha256(payload).hexdigest(),time.monotonic()+4),(want,True))

 def test_exact_user_env_while_other_commands_and_cleanup_unchanged(self):
    for phase in (*STAGES,"synthetic-user-fix"):
      with self.subTest(phase=phase), TemporaryDirectory() as d:
        d=Path(d).resolve(); repo=d/"repo"; private=d/"private"; repo.mkdir(); private.mkdir(mode=0o700)
        dev=d/"synthetic-developer"; sdk=dev/"Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator.sdk";sdk.mkdir(parents=True)
        events=[]; archive_checks=[]; clocks=[]; generation_env=[]; base_env={"PATH":"/usr/bin:/bin","HOME":str(private),"TMPDIR":str(private),"LANG":"en_US.UTF-8","DEVELOPER_DIR":str(dev)}
        module=worker.module
        def mod(raw,pin):
            ns=module(raw,pin)
            if pin==worker.SCOPE_SHA:
                def audit(repo,root,m):
                    events.append("audit")
                    raise ValueError("simulated generated plist rejection")
                ns.update(prepare=lambda r,p:p.mkdir(mode=0o700),
                          modules=lambda r:(None,SimpleNamespace(BUNDLES={k:(k,k,k) for k in ("app","share","runner","xctest")}),None,None,tools),
                          source=lambda r:(None,{}),source_guard=lambda r,p,m:None,generated=audit)
            return ns
        def child(argv,cwd,env,**kw):
            if argv[1:]==["generate","--spec","project.yml"]:
                generation_env.append(dict(env))
                self.assertEqual(env,{**base_env,"USER":"duo_build"})
                self.assertTrue("LOGNAME" not in env)
                self.assertEqual(kw["timeout"],90)
            else:
                self.assertEqual(env,base_env)
            if argv[-1]=="--show-sdk-path": return str(sdk).encode(),b""
            if argv[-1]=="--show-sdk-version": return b"27.3",b""
            if "swiftc" in argv:return b"Apple Swift version 6.3\nTarget: arm64-apple-macosx26.0",b""
            if argv[-1]=="-version": return b"Xcode 27.3\nBuild version 27C47",b""
            if "-c" in argv or "metallib" in argv:
                events.append("compile" if "-c" in argv else "link")
                Path(argv[-1]).write_bytes(b"synthetic")
                return b"",b""
            if argv[0]=="/usr/bin/ditto":
                events.append("extract")
                if phase=="generator-extract":raise OSError("synthetic")
                dist=Path(argv[-1])/"xcodegen"
                exe=dist/"bin"/"xcodegen"; exe.parent.mkdir(parents=True)
                presets=dist/"share/xcodegen/SettingPresets/Platforms/iOS.yml"
                if phase!="generator-layout":
                    presets.parent.mkdir(parents=True)
                    presets.write_bytes(b"test-layout-only")
                if phase!="generator-binary":exe.write_bytes(b"synthetic-executable")
                return b"",b""
            if argv[-1]=="--version":
                events.append("version")
                return (b"not the admitted version" if phase=="generator-version" else b"Version: 2.46.0"),b""
            if argv[1:]==["generate","--spec","project.yml"]:
                events.append("generate")
                if phase=="generator-command": raise OSError("synthetic")
                if phase=="generator-drift": Path(argv[0]).write_bytes(b"mutated")
                return b"",b""
            raise AssertionError(argv)
        tools=SimpleNamespace(_work=lambda p:p,_env=lambda p:base_env,
                              regular=lambda p,c,**k:p.read_bytes(),_run=child)
        def hook(code,ns):
            builtin_exec(code,ns)
            if code.co_filename!="<pinned-builder-adapter>":return
            orig=ns["Clock"]
            class Clock(orig):
                def __init__(self,origin,deadline,*a,**kw):
                    clocks.append((deadline==origin+3600,kw["audit_reserve"],kw["transfer_reserve"]))
                    super().__init__(origin,deadline,*a,**kw)
            def archive(*args):
                archive_checks.append(True)
                if phase=="generator-archive" and len(archive_checks)==2:return "changed"
                return ns["XCODEGEN_SHA"]
            ns.update(Clock=Clock,DEV=dev,sha_archive=archive,
                      _metal_status=lambda *a:(0,b"Apple metal version 27.3",b""))
        with patch("worker.platform.system",return_value="Darwin"), patch("worker.platform.machine",return_value="arm64"), patch("worker.module",side_effect=mod), patch("worker.exec",side_effect=hook,create=True), patch("worker.pinned_archive",side_effect=lambda a,b:b.write_bytes(b"synthetic")), patch.dict("os.environ", {"USER":"unspecified-host-user","LOGNAME":"unspecified-host-login"}):
            result=worker.work(repo,private,d/"archive",*(exact(path) for path in SUPPORT),time.monotonic())
        expected="generator-audit" if phase=="synthetic-user-fix" else phase
        self.assertEqual(result,b"DUO_P0_SIGNED_LOCAL_ONLY blocked 0m\n"+marker(expected))
        self.assertEqual(clocks,[(True,300,480)])
        self.assertEqual(events[:3],["compile","link","extract"])
        self.assertEqual("audit" in events,phase in {"generator-audit","synthetic-user-fix"})
        self.assertEqual(bool(generation_env),"generate" in events)
        self.assertFalse("USER" in base_env)
        self.assertEqual(list(private.iterdir()),[])

if __name__=="__main__": main()
