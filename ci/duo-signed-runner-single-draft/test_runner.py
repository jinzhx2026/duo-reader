from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from hashlib import sha256
import importlib.util,plistlib,struct,sys,time,platform

HERE=Path(__file__).resolve().parent
if (HERE/"assembly").is_dir():
    PKG=HERE/"assembly"
    external=HERE.parent/"duo-thin-stage"/"exact"
    def file_for(path):
        return external/("prior.py" if "minimal-app-compile-v2" in path else Path(path).name)
else:
    PKG=HERE
    REPO=HERE.parents[1]
    def file_for(path):return REPO/path
def exact(path):return file_for(path).read_bytes()
sys.path.insert(0,str(PKG))
from assemble import run,SUPPORT
from adapter import render
from metal_repair import render as render_metal
from post_stage import render_scope as thin_scope,render_builder as thin_builder
from runner_fat import render_scope,render_builder,STAGES
from launcher import launch,BLOCK
from worker import marker,family
PRIOR="ci/f02-f03-minimal-app-compile-v2-draft/scope.py"
OWNED="ci/duo-cover-decoder-owned-draft/owned.py"
ARM,X86=0x0100000c,0x01000007
def header(cpu=ARM,sub=0,kind=2,ncmd=1,szcmd=8):
    return struct.pack("<8I",0xfeedfacf,cpu,sub,kind,ncmd,szcmd,0,0)+bytes(32)
def fat():
    out=bytearray(8320)
    out[:8]=struct.pack(">2I",0xcafebabe,2)
    out[8:28]=struct.pack(">5I",ARM,0,4096,64,12)
    out[28:48]=struct.pack(">5I",X86,3,8192,64,12)
    out[4096:4160]=header()
    out[8192:8256]=header(cpu=X86,sub=3)
    return out
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,file_for(path))
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def scope(events):
    ns={"_postmark":events.append}
    exec(compile(render_scope(thin_scope(exact(list(SUPPORT)[1]))),"<reviewed-runner-scope>","exec"),ns)
    return ns
def builder():
    raw=exact(next(iter(SUPPORT)))
    after=render_builder(thin_builder(render_metal(render(raw))))
    ns={"s":type("S",(),{"need":lambda self,x,m: x or (_ for _ in ()).throw(ValueError(m))})()}
    exec(compile(after.replace(b"\nimport scope as s\n",b"\n",1),"<reviewed-runner-builder>","exec"),ns)
    return ns

class Tests(TestCase):
 def test_fat_parser_well_formed_and_negative_types(self):
    e=[];check=scope(e)["_runner_fat32_exact"]
    self.assertEqual(check(bytes(fat())),("arm64","x86_64"))
    r=fat();r[8:28],r[28:48]=r[28:48],r[8:28]
    self.assertEqual(check(bytes(r)),("arm64","x86_64"))
    for name,mutate,expected in [
       ("duplicate",lambda x:struct.pack_into(">II",x,28,ARM,0),"table-cpu-duplicate"),
       ("unknown-cpu",lambda x:struct.pack_into(">I",x,28,0x01234567),"table-cpu-other"),
       ("unknown-subtype",lambda x:struct.pack_into(">I",x,32,8),"table-subtype-x86haswell"),
       ("too-many",lambda x:struct.pack_into(">I",x,4,3),"table-count-other"),
       ("unaligned",lambda x:struct.pack_into(">I",x,36,8191),"table-align-offset"),
       ("beyond",lambda x:struct.pack_into(">I",x,36,0xffffffff),"table-offset"),
       ("one with malformed load command",lambda x:struct.pack_into(">I",x,4,1),"single-arm64-platform-shape"),
       ("zero",lambda x:struct.pack_into(">I",x,4,0),"table-count-zero"),
       ("short-table",lambda x:x.__delitem__(slice(45,None)),"table-shape"),
       ("size",lambda x:struct.pack_into(">I",x,40,31),"table-size"),
       ("exponent",lambda x:struct.pack_into(">I",x,44,29),"table-align-exponent"),
       ("arm64e",lambda x:struct.pack_into(">I",x,12,2),"table-subtype-arm64e"),
       ("arm64v8",lambda x:struct.pack_into(">I",x,12,1),"table-subtype-arm64v8"),
       ("flags",lambda x:struct.pack_into(">I",x,12,0x80000002),"table-subtype-flags"),
       ("other-sub",lambda x:struct.pack_into(">I",x,12,42),"table-subtype-other"),
       ("overlap",lambda x:struct.pack_into(">I",x,36,4096),"overlap"),
       ("wrong-macho-kind",lambda x:struct.pack_into("<I",x,8192+12,8),"slice"),
       ("mismatched-cpu",lambda x:struct.pack_into("<I",x,8192+4,ARM),"slice"),
       ("empty-load-commands",lambda x:struct.pack_into("<I",x,8192+16,0),"slice"),
       ("out-of-bounds-load-commands",lambda x:struct.pack_into("<I",x,8192+20,64),"slice"),
       ("nonzero-padding",lambda x:x.__setitem__(5000,1),"padding"),
       ("swapped-magic",lambda x:x.__setitem__(slice(0,4),b"\xbe\xba\xfe\xca"),"table-shape"),
    ]:
      with self.subTest(name=name):
        r=fat();mutate(r)
        with self.assertRaises(ValueError):check(bytes(r))
        self.assertEqual(e[-1],"runner-fat-"+expected)
 def test_single_slice_observer_always_rejects(self):
    e=[];check=scope(e)["_runner_fat32_exact"]
    def one(cpu=ARM,sub=0,kind=2,commands=None,ncmd=1):
        if commands is None: commands=struct.pack("<6I",0x32,24,7,0,0,0)
        x=bytearray(4256)
        struct.pack_into(">2I5I",x,0,0xcafebabe,1,cpu,sub,4096,128,12)
        struct.pack_into("<8I",x,4096,0xfeedfacf,cpu,sub,kind,ncmd,len(commands),0,0)
        x[4128:4128+len(commands)]=commands
        return x
    sim=struct.pack("<6I",0x32,24,7,0,0,0)
    variants=[(one(),"arm64-iossim"),(one(ARM,1),"arm64v8"),(one(ARM,2),"arm64e"),
              (one(ARM,0x80000002),"subtype-flags"),(one(ARM,42),"subtype-other"),
              (one(X86,3),"x86-all"),(one(X86,8),"x86haswell"),(one(1,2),"cpu-other"),
              (one(ARM,0,8),"header"),(one()[:27],"shape"),
              (one(commands=struct.pack("<6I",0x32,24,2,0,0,0)),"arm64-platform-other"),
              (one(commands=struct.pack("<2I",1,8)),"arm64-platform-none"),
              (one(commands=struct.pack("<3I",1,12,0)),"arm64-platform-shape"),
              (one(commands=struct.pack("<6I",0x32,24,7,0,0,1)),"arm64-platform-shape"),
              (one(commands=sim+sim,ncmd=2),"arm64-platform-shape"),
              (one(commands=sim+sim,ncmd=1),"arm64-platform-shape")]
    x=one();struct.pack_into(">I",x,16,0xffffffff);variants.append((x,"bounds"))
    x=one();struct.pack_into(">I",x,24,31);variants.append((x,"align"))
    x=one();struct.pack_into("<I",x,4096+8,2);variants.append((x,"header"))
    for x,want in variants:
      with self.subTest(want=want):
        with self.assertRaises(ValueError):check(bytes(x))
        self.assertEqual(e[-1],"runner-fat-single-"+want)
        e.clear()
        with self.assertRaises(ValueError):check(bytes(x),False)
        self.assertEqual(e,[])
 def test_table_diagnostic_never_changes_decision(self):
    import random
    rng=random.Random(52253755357)
    e=[];check=scope(e)["_runner_fat32_exact"]
    src=HERE.parent/"duo-runner-fat-stage"/"assembly"/"runner_fat.py" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-runner-fat-draft/runner_fat.py"
    sp=importlib.util.spec_from_file_location("original_runner_fat",src)
    orig=importlib.util.module_from_spec(sp);sp.loader.exec_module(orig)
    orig.need=lambda x,m: x or (_ for _ in ()).throw(ValueError(m))
    orig._postmark=lambda _unused:None
    def result(fn,b):
        try:return fn(b,False)
        except ValueError:return None
    r=fat()
    cases=[bytes(r[:n]) for n in range(0,50)]+[bytes(r)]
    for _ in range(150):
      x=r[:]
      for k in range(rng.randrange(5)):
        struct.pack_into(">I",x,rng.choice(range(4,48,4)),rng.choice((0,1,2,3,8,12,28,29,31,4095,4096,8192,0xffffffff,rng.getrandbits(32))))
      cases.append(bytes(x))
    for b in cases:self.assertEqual(result(check,b),result(orig._runner_fat32_exact,b))
    self.assertEqual(e,[])
 def test_true_scope_role_isolation_and_claims(self):
    e=[];ns=scope(e);prior=module("review_prior",PRIOR);owned=module("review_owned",OWNED)
    ns["load"]=lambda repo,p:prior if p.endswith("scope.py") else owned
    with TemporaryDirectory() as td:
      root=Path(td).resolve();(root/prior.PRODUCT).mkdir(parents=True)
      plan={"TestConfigurations":[{"IsEnabled":True,"TestTargets":[{
         "TestHostPath":str(root/prior.RUNNER),"UITargetAppPath":str(root/prior.APP),"TestBundlePath":str(root/prior.PLUGIN)}]}]}
      (root/prior.PLAN).write_bytes(plistlib.dumps(plan))
      for role,(path,bid,exe) in prior.BUNDLES.items():
          b=root/path;b.mkdir(parents=True,exist_ok=True)
          (b/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":bid,"CFBundleExecutable":exe}))
          binary=b/exe;binary.write_bytes(header(kind=8 if role=="xctest" else 2));binary.chmod(0o755)
      self.assertEqual(ns["artifacts"](root,root)["runnerArchs"],("arm64",))
      runner=root/prior.RUNNER/"DuoReaderUITests-Runner"
      runner.write_bytes(fat())
      proof=ns["artifacts"](root,root)
      self.assertEqual(proof["runnerArchs"],("arm64","x86_64"))
      self.assertEqual(proof["binaries"]["runner"]["binarySHA256"],sha256(fat()).hexdigest())
      e.clear();self.assertEqual(ns["artifacts"](root,root,diagnose=False),proof);self.assertEqual(e,[])
      for role in ("app","share","xctest"):
          path,_,exe=prior.BUNDLES[role]
          p=root/path/exe;before=p.read_bytes();p.write_bytes(fat())
          with self.assertRaises(ValueError):ns["artifacts"](root,root)
          self.assertEqual(e[-1],"thin-fat32-"+role);p.write_bytes(before)
    bid="com.jin.duoreader.uitests.xctrunner"
    status=("Identifier="+bid+"\nSignature=adhoc\nTeamIdentifier=not set\n").encode()
    self.assertEqual(ns["signature"]("runner",bid,status,b"",x86_runner=True)["claims"],{})
    with self.assertRaises(ValueError):ns["signature"]("runner",bid,status,plistlib.dumps({ns["GROUP"]:["group.com.jin.duoreader"]}),x86_runner=True)
    self.assertEqual(e[-1],"runner-x86-claims")
    with self.assertRaises(ValueError):ns["signature"]("app",bid,status,b"",x86_runner=True)
 def test_exact_lipo_and_signature_plan_and_time(self):
    n=builder();f=n["_expected_lipo"];p=Path("/review");prior=module("review_prior",PRIOR)
    for output in (b"x86_64 arm64\n",b"arm64 x86_64\n"):
        self.assertTrue(f("runner",("arm64","x86_64"),output))
        for other in ("app","share","xctest"):self.assertFalse(f(other,("arm64","x86_64"),output))
    for output in (b"arm64",b"arm64 x86_64 arm64",b"arm64 i386",b"arm64e x86_64",b"arm64\nx86_64"):
        self.assertFalse(f("runner",("arm64","x86_64"),output))
    self.assertTrue(f("runner",("arm64",),b"arm64\n"))
    cmd=n["audit_commands"](prior,p,30)
    self.assertEqual([a[0] for a in cmd[-2:]],["runner-x86-display","runner-x86-entitlements"])
    self.assertTrue(all(a[1]==30 and ["--architecture","x86_64"]==a[2][-3:-1] for a in cmd[-2:]))
    plans=n["commands"](p,p,p,p,30)+cmd
    self.assertEqual(sum(row[1]+2 for row in plans)+300+480,3043)
    self.assertEqual(sum(row[1]+2 for row in plans[5:])+300+480+482+37,3387)
    for label,_,argv,_ in cmd:
        if label=="verify-runner":self.assertEqual(argv[1:4],["--verify","--strict","--all-architectures"])
        elif label.startswith("verify-"):self.assertEqual(argv[1:3],["--verify","--strict"]);self.assertNotIn("--all-architectures",argv)
        if label in {"display-runner","entitlements-runner"}:self.assertEqual(argv[-3:-1],["--architecture","arm64"])
    c=n["Clock"](0,3600,plans,audit_reserve=300,transfer_reserve=480)
    for row in plans:c.next(row[0],0)
    c.finish(3120)
    self.assertEqual(family("runner-x86-entitlements"),"runner-x86-entitlements")
 def test_exact_scope_binding_and_isolated_worker_prebuild(self):
    import importlib.util
    from unittest.mock import patch
    import assemble as ass
    from worker import module as verify_module
    oldhash="5595fd679f64c096a610732db4599c4963ad6512302b8343ef2a6bdb4868d56d"
    newhash="730148e02b3f3107d4c39739900d122f35eb959af58d50bde7dbce592b3b7a93"
    official=exact(list(SUPPORT)[1]);self.assertEqual(sha256(official).hexdigest(),SUPPORT[list(SUPPORT)[1]])
    original=HERE.parent/"duo-runner-table-bind"/"assembly"/"runner_fat.py" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-runner-table-bind-draft/runner_fat.py"
    sp=importlib.util.spec_from_file_location("original_scope_runner",original)
    prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
    rendered_old=prev.render_scope(thin_scope(official))
    rendered_new=render_scope(thin_scope(official))
    verify_module(rendered_old,oldhash)
    verify_module(rendered_new,newhash)
    with self.assertRaisesRegex(ValueError,"exact support bytes"):verify_module(rendered_new,oldhash)
    with self.assertRaisesRegex(ValueError,"exact support bytes"):verify_module(rendered_old,newhash)
    def isolated_on_fixture_host(root,source,source_sha,end):
        self.assertEqual(sha256(source).hexdigest(),source_sha)
        needle=b"line=w.work("
        self.assertEqual(source.count(needle),1)
        # Only the test payload emulates the platform; its archive is deliberately
        # missing so real, isolated worker must reach workspace and stop prebuild.
        fixture=source.replace(needle,b"w.platform=types.SimpleNamespace(system=lambda:'Darwin',machine=lambda:'arm64')\n"+needle,1)
        return launch(root,fixture,sha256(fixture).hexdigest(),min(end,time.monotonic()+15))
    with TemporaryDirectory() as d:
        r=Path(d).resolve();repo=r/"repo";private=r/"private";private.mkdir(mode=0o700)
        for path in SUPPORT:
            o=repo/path;o.parent.mkdir(parents=True,exist_ok=True);o.write_bytes(exact(path))
        old_pkg=HERE.parent/"duo-runner-table-bind"/"assembly" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-runner-table-bind-draft"
        old_pins=dict(ass.PACKAGE,**{'worker.py': '6497624084c4a1ad7f8e70993958f07fca8d64c6848430d118c7b5977f1aac17', 'runner_fat.py': 'f87185b527e044d516dd7e298be082d799100bda36cdb301a0734e391bb370e2', 'launcher.py': 'b7e79d07c043bed7bf334fe9b924d36e1d21436ac4174a3b803564dcfae7f65b'})
        for pkg,pins,prefix,expect in ((old_pkg,old_pins,b"DUO_P0_SIGNED_LOCAL_ONLY blocked 0m\n","workspace"),
                (PKG,ass.PACKAGE,b"DUO_P0_SIGNED_LOCAL_ONLY blocked 0m\n","workspace")):
            with patch.object(ass,"launch",isolated_on_fixture_host),patch.object(ass,"PACKAGE",pins):
                self.assertEqual(ass.run(pkg,repo,private,r/"missing.zip",time.monotonic()),(prefix+marker(expect),True))
            self.assertEqual(list(private.iterdir()),[])
 def test_isolated_scope_and_exact_output(self):
    if platform.system()=="Darwin":self.skipTest("no Apple")
    with TemporaryDirectory() as d:
        r=Path(d).resolve();repo=r/"repo";private=r/"private";private.mkdir(mode=0o700)
        for path in SUPPORT:
            o=repo/path;o.parent.mkdir(parents=True,exist_ok=True);o.write_bytes(exact(path))
        self.assertEqual(run(PKG,repo,private,r/"unused",time.monotonic()),(BLOCK+marker("python-bootstrap"),True))
        self.assertEqual(list(private.iterdir()),[])
        for p in (*STAGES,"runner-fat-/private"):
            output=BLOCK+("DUO_P0_SIGNED_WORKER "+p+"=blocked\n").encode()
            want=output if p in STAGES else BLOCK
            source=("import sys;sys.stdout.buffer.write("+repr(output)+")").encode()
            self.assertEqual(launch(private,source,sha256(source).hexdigest(),time.monotonic()+4),(want,True))
if __name__=="__main__":main()
