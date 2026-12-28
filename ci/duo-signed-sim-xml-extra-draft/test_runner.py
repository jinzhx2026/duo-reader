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
def one(cpu=ARM,sub=0,kind=2,commands=None,ncmd=1):
    if commands is None: commands=struct.pack("<6I",0x32,24,7,0,0,0)
    x=bytearray(4256)
    struct.pack_into(">2I5I",x,0,0xcafebabe,1,cpu,sub,4096,128,12)
    struct.pack_into("<8I",x,4096,0xfeedfacf,cpu,sub,kind,ncmd,len(commands),0,0)
    x[4128:4128+len(commands)]=commands
    return x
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
 def test_single_slice_only_admits_exact_owned_simulator_form(self):
    e=[];check=scope(e)["_runner_fat32_exact"]
    sim=struct.pack("<6I",0x32,24,7,0,0,0)
    self.assertEqual(check(bytes(one())),("arm64",))
    self.assertEqual(check(bytes(one()),False),("arm64",))
    variants=[(one(ARM,1),"arm64v8"),(one(ARM,2),"arm64e"),
              (one(ARM,0x80000002),"subtype-flags"),(one(ARM,42),"subtype-other"),
              (one(X86,3),"x86-all"),(one(X86,8),"x86haswell"),(one(1,2),"cpu-other"),
              (one(ARM,0,8),"header"),(one()[:27],"shape"),
              (one(commands=struct.pack("<6I",0x32,24,2,0,0,0)),"arm64-platform-other"),
              (one(commands=struct.pack("<2I",1,8)),"arm64-platform-none"),
              (one(commands=struct.pack("<3I",1,12,0)),"arm64-platform-shape"),
              (one(commands=struct.pack("<6I",0x32,24,7,0,0,1)),"arm64-platform-shape"),
              (one(commands=sim+sim,ncmd=2),"arm64-platform-shape"),
              (one(commands=sim+sim,ncmd=1),"arm64-platform-shape"),
              (one(commands=sim+struct.pack("<4I",0x25,16,0,0),ncmd=2),"arm64-platform-shape"),
              (one(commands=b"",ncmd=0),"header")]
    x=one();struct.pack_into(">I",x,16,0xffffffff);variants.append((x,"bounds"))
    x=one();struct.pack_into(">I",x,24,31);variants.append((x,"align"))
    x=one();struct.pack_into("<I",x,4096+8,2);variants.append((x,"header"))
    x=one();x[28]=1;variants.append((x,"padding"))
    x=one();x[4096+128]=1;variants.append((x,"padding"))
    x=one();struct.pack_into(">I",x,16,24);variants.append((x,"bounds"))
    x=one();struct.pack_into(">I",x,20,0);variants.append((x,"bounds"))
    for x,want in variants:
      with self.subTest(want=want):
        with self.assertRaises(ValueError):check(bytes(x))
        self.assertEqual(e[-1],"runner-fat-padding" if want=="padding" else "runner-fat-single-"+want)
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
      runner.write_bytes(one())
      self.assertEqual(ns["artifacts"](root,root)["runnerArchs"],("arm64",))
      for role in ("app","share","xctest"):
          bx=prior.BUNDLES[role];exe=root/bx[0]/bx[2];saved=exe.read_bytes()
          exe.write_bytes(one())
          with self.assertRaises(ValueError):ns["artifacts"](root,root)
          exe.write_bytes(saved)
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
 def test_app_claims_split_keeps_exact_policy(self):
    import importlib.util
    from worker import module as verify_module
    e=[];new=scope(e)["signature"]
    original=HERE.parent/"duo-runner-single-admit"/"assembly"/"runner_fat.py" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-runner-single-admit-draft/runner_fat.py"
    sp=importlib.util.spec_from_file_location("claims_scope_prior",original)
    prior=importlib.util.module_from_spec(sp);sp.loader.exec_module(prior)
    prev=verify_module(prior.render_scope(thin_scope(exact(list(SUPPORT)[1]))),"60d2709fb77e6e7e8072d268c3107b51659d56401d37ea79ed608cae317024ab")
    prev["_postmark"]=lambda _unused:None
    group="com.apple.security.application-groups"; app="com.jin.duoreader"
    good={group:["group.com.jin.duoreader"]}
    both=good|{"get-task-allow":True,"com.apple.security.get-task-allow":True}
    plist=plistlib.dumps
    duplicate=b'<?xml version="1.0"?><plist version="1.0"><dict><key>dupe</key><true/><key>dupe</key><true/></dict></plist>'
    cases=[(False,"bounds"),(b"x"*32769,"bounds"),(b"synthetic-invalid-plist","plist"),
           (duplicate,"duplicate"),(plist([]),"root"),(plist(good|{"unapproved":True}),"keys"),
           (plist(good|{"get-task-allow":False}),"values"),(plist(both),"debug-both"),
           (b"","empty"),(plist({}),"group-missing"),(plist({group:"not-a-list"}),"group-shape"),
           (plist({group:[]}),"group-shape"),(plist({group:["one","two"]}),"group-shape"),
           (plist({group:[False]}),"group-shape"),(plist({group:["not-the-required-group"]}),"group-value")]
    def result(fn,k,ent):
        ident="Identifier="+app+"\nSignature=adhoc\nTeamIdentifier=not set\n"
        try:return fn(k,app,ident.encode(),ent)
        except Exception as ex:return type(ex),ex.args
    for ent,label in cases:
       with self.subTest(label=label):
          self.assertEqual(result(new,"app",ent),result(prev["signature"],"app",ent))
          self.assertEqual(e[-1],"sig-app-claims-"+label)
          for other in ("share","runner","xctest"):
              self.assertEqual(result(new,other,ent),result(prev["signature"],other,ent))
              self.assertEqual(e[-1],"sig-claims-"+other)
    for ent in (plist(good),plist(good,fmt=plistlib.FMT_BINARY),plist(good|{"get-task-allow":True}),
                plist(good|{"com.apple.security.get-task-allow":True})):
        r=result(new,"app",ent)
        self.assertEqual(r,result(prev["signature"],"app",ent))
        self.assertIsInstance(r,dict)
 def test_sim_app_observer_never_substitutes_claims(self):
    e=[];ns=scope(e);parse=ns["_sim_app_claim_observation"]
    group="com.apple.security.application-groups"; claims={"get-task-allow":True}
    xml=plistlib.dumps({group:["group.com.jin.duoreader"]})
    text=b"__TEXT"
    def thin(x=xml,d=b"opaque",platform=7,duplicate=False):
        entries=[]
        if x is not None:entries.append((b"__entitlements",x,512))
        if d is not None:entries.append((b"__ents_der",d,1024))
        if duplicate:entries.append((b"__entitlements",x,1100))
        seg=struct.pack("<II16s4Q4I",0x19,72+80*len(entries),text,0,1536,0,1536,5,5,len(entries),0)
        for name,part,off in entries:
            seg+=struct.pack("<16s16s2Q8I",name,text,off,len(part),off,0,0,0,0,0,0,0)
        cmds=seg+struct.pack("<6I",0x32,24,platform,0,0,0)+struct.pack("<4I",0x1d,16,1536,64)
        buf=bytearray(1600)
        buf[:32+len(cmds)]=struct.pack("<8I",0xfeedfacf,ARM,0,2,3,len(cmds),0,0)+cmds
        for _,part,off in entries:buf[off:off+len(part)]=part
        return buf
    cases=[(thin(),"xml-match-der-present"),(thin(d=None),"xml-match-der-missing"),
           (thin(x=None),"xml-missing"),(thin(x=b"malformed"),"xml-malformed"),
           (thin(x=plistlib.dumps({group:["wrong"]})),"xml-mismatch"),
           (thin(x=plistlib.dumps({group:["group.com.jin.duoreader"],"extra":True})),"xml-mismatch"),
           (thin(duplicate=True),"section-shape"),(thin(platform=2),"platform"),
           (b"unrecognized","header")]
    mo=thin();struct.pack_into("<I",mo,32+72+80+48,512);cases.append((mo,"section-shape"))
    mo=thin();struct.pack_into("<I",mo,32+72+80+48,1538);cases.append((mo,"section-shape"))
    mo=thin();struct.pack_into("<I",mo,32+4,9);cases.append((mo,"command-shape"))
    mo=thin();struct.pack_into("<I",mo,32+72+48,1900);cases.append((mo,"section-shape"))
    for raw,out in cases:
        self.assertEqual(parse(bytes(raw),claims),"sim-app-claims-"+out)
        if out!="xml-mismatch":self.assertEqual(parse(bytes(raw),{}),"sim-app-empty-claims-"+out)
    for payload,suffix in [
        (["non-dictionary"],"xml-root"),
        ({},"xml-group-missing"),
        ({"synthetic-field":True},"xml-group-missing"),
        ({group:"not-list"},"xml-group-shape"),
        ({group:[False]},"xml-group-shape"),
        ({group:[]},"xml-group-empty"),
        ({group:["group.com.jin.duoreader","extra"]},"xml-group-many"),
        ({group:["other","alternative"]},"xml-group-many"),
        ({group:["wrong-single-group"]},"xml-group-value"),
        ({group:["group.com.jin.duoreader"],"synthetic-field":True},"xml-extra-other"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":True},"xml-extra-debug-true"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":False},"xml-extra-debug-false"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":1},"xml-extra-debug-type"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":0},"xml-extra-debug-type"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":"true"},"xml-extra-debug-type"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":[True]},"xml-extra-debug-type"),
        ({group:["group.com.jin.duoreader"],"com.apple.security.get-task-allow":True},"xml-extra-other"),
        ({group:["group.com.jin.duoreader"],"get-task-allow":True,"synthetic-field":True},"xml-extra-other"),
    ]:
        raw=bytes(thin(x=plistlib.dumps(payload)))
        self.assertEqual(parse(raw,{}),"sim-app-empty-claims-"+suffix)
        self.assertEqual(parse(raw,claims),"sim-app-claims-xml-mismatch")
    for bad,out in (({"get-task-allow":1},"debug-other"),({"com.apple.security.get-task-allow":True},"debug-other")):
        self.assertEqual(parse(bytes(thin()),bad),"sim-app-claims-"+out)
    ident=b"Identifier=com.jin.duoreader\nSignature=adhoc\nTeamIdentifier=not set\n"
    for c in (claims,{}):
        callback=lambda parsed:e.append(parse(bytes(thin()),parsed))
        with self.assertRaisesRegex(ValueError,"exact application group entitlement"):
            ns["signature"]("app","com.jin.duoreader",ident,plistlib.dumps(c),inspect_sim_app=callback)
        self.assertEqual(e[-1],parse(bytes(thin()),c))
    for payload,suffix in (({group:["wrong"]},"xml-group-value"),
            ({group:["group.com.jin.duoreader"],"synthetic-field":True},"xml-extra-other"),
            ({group:["group.com.jin.duoreader"],"get-task-allow":True},"xml-extra-debug-true"),
            ({group:["group.com.jin.duoreader"],"get-task-allow":False},"xml-extra-debug-false"),
            ({group:["group.com.jin.duoreader"],"get-task-allow":1},"xml-extra-debug-type")):
        def check_mismatch(parsed):
            e.append(parse(bytes(thin(x=plistlib.dumps(payload))),parsed))
        with self.assertRaisesRegex(ValueError,"exact application group entitlement"):
            ns["signature"]("app","com.jin.duoreader",ident,plistlib.dumps({}),inspect_sim_app=check_mismatch)
        self.assertEqual(e[-1],"sim-app-empty-claims-"+suffix)
    e.clear()
    with self.assertRaisesRegex(ValueError,"exact application group entitlement"):
        ns["signature"]("app","com.jin.duoreader",ident,b"",inspect_sim_app=lambda x:self.fail("empty stream is not an empty plist"))
    self.assertEqual(e[-1],"sig-app-claims-empty")
    prior=module("sim_obs_prior",PRIOR);owned=module("sim_obs_owned",OWNED)
    ns["load"]=lambda repo,p:prior if p.endswith("scope.py") else owned
    with TemporaryDirectory() as td:
      base=Path(td);bundle,_,exe=prior.BUNDLES["app"];rel=bundle+"/"+exe;file=base/rel
      file.parent.mkdir(parents=True);file.write_bytes(thin());file.chmod(0o755)
      raw=file.read_bytes();art={"binaries":{"app":{"executable":rel,"binaryBytes":len(raw),"binarySHA256":sha256(raw).hexdigest()}}}
      ns["observe_sim_app"](base,base,art,claims)
      self.assertEqual(e[-1],"sim-app-claims-xml-match-der-present")
      ns["observe_sim_app"](base,base,art,{})
      self.assertEqual(e[-1],"sim-app-empty-claims-xml-match-der-present")
      file.write_bytes(raw[:-1]+b"x")
      ns["observe_sim_app"](base,base,art,claims)
      self.assertEqual(e[-1],"sim-app-claims-source-unproven")
      ns["observe_sim_app"](base,base,art,{})
      self.assertEqual(e[-1],"sim-app-empty-claims-source-unproven")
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
    oldhash="c021893ecf099c54b2c14096ca054bd4f72f1fb6d642374acb8354a531abc27d"
    newhash="498dbab862d19443960468699fb38dea3dde9eadd83c186842431877b6db272d"
    official=exact(list(SUPPORT)[1]);self.assertEqual(sha256(official).hexdigest(),SUPPORT[list(SUPPORT)[1]])
    original=HERE.parent/"duo-sim-xml-shape-stage"/"assembly"/"runner_fat.py" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-sim-xml-shape-draft/runner_fat.py"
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
        old_pkg=HERE.parent/"duo-sim-xml-shape-stage"/"assembly" if (HERE/"assembly").is_dir() else REPO/"ci/duo-signed-sim-xml-shape-draft"
        old_pins=dict(ass.PACKAGE,**{'worker.py': 'f836fd21f6d7c0e6a6554a1b9a3cd113ed1dc0b8f20e815d0ccd5b87510c7f6c', 'runner_fat.py': '16f98277894aa67d6275a2aec7e6f64613349a5cd09d6e4af2208e4ba7edf9aa', 'launcher.py': '6963e8a134a790f81dee5bc8e8af15aecea3f77405455a2699ffb48f5df42655'})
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
