from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from hashlib import sha256
import importlib.util,plistlib,struct,sys,time,platform
HERE=Path(__file__).resolve().parent
if (HERE/"assembly").is_dir():
    PKG=HERE/"assembly"
    def exact(path):
        own=HERE/"exact"/Path(path).name
        if "f02-f03-minimal-app-compile-v2-draft" in path: own=HERE/"exact/prior.py"
        return (own if own.is_file() else HERE.parent/"duo-metal-missing-only-review/exact"/Path(path).name).read_bytes()
    def file_for(path):
        if "f02-f03-minimal-app-compile-v2-draft" in path:return HERE/"exact/prior.py"
        return HERE.parent/"duo-metal-missing-only-review/exact"/Path(path).name
else:
    PKG=HERE
    REPO=HERE.parents[1]
    def exact(path): return (REPO/path).read_bytes()
    def file_for(path): return REPO/path

sys.path.insert(0,str(PKG))
from assemble import run,SUPPORT
from adapter import render
from metal_repair import render as render_metal
from post_stage import render_scope,render_builder,STAGES,SIG,SIG_ERRORS
from launcher import launch,BLOCK
from worker import marker,family
PRIOR="ci/f02-f03-minimal-app-compile-v2-draft/scope.py"
OWNED="ci/duo-cover-decoder-owned-draft/owned.py"

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,file_for(path))
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
    return obj

class Tests(TestCase):
 def test_role_and_safe_status_only(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve()
        old_ok=b"DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 2m\n"
        samples=[(BLOCK+marker(s),BLOCK+marker(s)) for s in (*STAGES[:7],*SIG[:4],SIG[-1],SIG_ERRORS[0],SIG_ERRORS[-1])]
        samples += [(old_ok,old_ok),(old_ok+marker("sig-arch-app-deadline"),BLOCK),
                    (BLOCK+b"DUO_P0_SIGNED_WORKER sig-arch-/private=blocked\n",BLOCK),
                    (BLOCK+b"DUO_P0_SIGNED_WORKER sig-verify-app-unapproved=blocked\n",BLOCK),
                    (BLOCK+marker("post-final")+b"\x00",BLOCK)]
        for output,want in samples:
            self.assertLessEqual(len(output),128)
            data=("import sys;sys.stdout.buffer.write("+repr(output)+")").encode()
            self.assertEqual(launch(root,data,sha256(data).hexdigest(),time.monotonic()+4),(want,True))
        self.assertEqual(family("entitlements-share"),"sig-entitlements-share")
        self.assertEqual(family("arch-/private"),"builder-unclassified")
 def test_exact_builder_clock_and_sign_category(self):
    raw=exact(next(iter(SUPPORT)));b=render_metal(render(raw));after=render_builder(b)
    ns,ns2={},{}
    for s,n in ((b,ns),(after,ns2)):
        exec(compile(s.replace(b"\nimport scope as s\n",b"\n",1),"<post-stage-test>","exec"),n)
    owned=module("post_owned",OWNED)
    events=[];ns2["_mark"]=events.append
    expected={
      "insufficient command/reap reserve":"deadline", "direct child timeout":"timeout",
      "direct child output bound":"stream","direct child unsuccessful":"status","direct child reap unconfirmed":"reap",
      "/untrusted/path":"unknown",
    }
    for local,category in expected.items():
        ns2["_mark_signed_command_error"](owned,"entitlements-xctest",owned.OwnedError(local))
        self.assertEqual(events[-1],"sig-entitlements-xctest-"+category)
    ns2["_mark_signed_command_error"](owned,"arch-app",OSError("untrusted path"))
    self.assertEqual(events[-1],"sig-arch-app-exec")
    before=len(events)
    ns2["_mark_signed_command_error"](owned,"generate",OSError("ignored"))
    self.assertEqual(len(events),before)
    p=Path("/scratch-untouched")
    # Actual command planning including original durations/arguments/clock shape is unchanged.
    prior=module("post_prior",PRIOR)
    ns["s"]=ns2["s"]=type("S",(),{"need":lambda self,x,y:None})()
    for fn,args in (("commands",(p,p,p,p,30)),("audit_commands",(prior,p,30))):
        self.assertEqual(ns[fn](*args),ns2[fn](*args))
 def test_real_frozen_plan_and_artifacts_semantics(self):
    p=module("post_prior",PRIOR); owned=module("post_owned",OWNED)
    # Import frozen validator sources from disk; apply only exact local markers.
    scope_path=list(SUPPORT)[1]
    ns={}
    exec(compile(render_scope(exact(scope_path)),"<diagnostic-signed-scope>","exec"),ns)
    marks=[];ns["_postmark"]=marks.append
    ns["load"]=lambda repo,name:p if name.endswith("scope.py") else owned
    with TemporaryDirectory() as td:
      root=Path(td).resolve()
      (root/p.PRODUCT).mkdir(parents=True)
      def plan(host=None):
          return {"TestConfigurations":[{"IsEnabled":True,"TestTargets":[{
             "TestHostPath":host or str(root/p.RUNNER),"UITargetAppPath":str(root/p.APP),"TestBundlePath":str(root/p.PLUGIN),
          }]}]}
      plan_p=root/p.PLAN
      with self.assertRaises(ValueError):ns["artifacts"](root,root)
      self.assertEqual(marks[-1],"post-inventory")
      plan_p.write_bytes(plistlib.dumps(plan()))
      for k,(rel,bid,exe) in p.BUNDLES.items():
          bundle=root/rel;bundle.mkdir(parents=True,exist_ok=True)
          (bundle/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":bid,"CFBundleExecutable":exe}))
          b=bundle/exe;b.write_bytes(struct.pack("<IIII",0xfeedfacf,0x0100000c,0,8 if k=="xctest" else 2)+bytes(64));b.chmod(0o755)
      marks.clear()
      verified=ns["artifacts"](root,root)
      self.assertEqual(marks,["post-inventory","post-bundles","post-plan","post-plan","post-thin"])
      marks.clear()
      self.assertEqual(ns["artifacts"](root,root,diagnose=False),verified)
      self.assertEqual(marks,[])
      plan_p.write_bytes(plistlib.dumps(plan(host=str(root/p.APP))))
      with self.assertRaises(ValueError):ns["artifacts"](root,root)
      self.assertEqual(marks[-1],"post-plan")
      plan_p.write_bytes(plistlib.dumps(plan()))
      bad=root/p.APP/"DuoReader"
      bad.write_bytes(struct.pack("<IIII",0xfeedfacf,0x01000007,0,2)+bytes(64));bad.chmod(0o755)
      with self.assertRaises(ValueError):ns["artifacts"](root,root)
      self.assertEqual(marks[-1],"post-thin")
    bid="com.jin.duoreader"
    status=b"Identifier=com.jin.duoreader\nSignature=adhoc\nTeamIdentifier=not set\n"
    with self.assertRaises(ValueError): ns["signature"]("app",bid,status+b"Identifier=other\n",b"")
    self.assertEqual(marks[-1],"sig-identity-app")
    with self.assertRaises(ValueError): ns["signature"]("app",bid,status,plistlib.dumps({"unknown":"text"}))
    self.assertEqual(marks[-1],"sig-claims-app")
    self.assertEqual(ns["signature"]("app",bid,status,plistlib.dumps({ns["GROUP"]:["group.com.jin.duoreader"]}))["claims"][ns["GROUP"]],["group.com.jin.duoreader"])
 def test_isolated_exact_no_apple_and_cleanup(self):
    if platform.system()=="Darwin":self.skipTest("offline only")
    with TemporaryDirectory() as d:
        r=Path(d).resolve();repo=r/"repo";private=r/"private";private.mkdir(mode=0o700)
        for name in SUPPORT:
            to=repo/name;to.parent.mkdir(parents=True,exist_ok=True);to.write_bytes(exact(name))
        self.assertEqual(run(PKG,repo,private,r/"unused",time.monotonic()),(BLOCK+marker("python-bootstrap"),True))
        self.assertEqual(list(private.iterdir()),[])

if __name__=="__main__":main()
