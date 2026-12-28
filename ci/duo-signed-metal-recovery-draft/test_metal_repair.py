from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase,main
from unittest.mock import patch
import subprocess,sys,time
import metal_repair as repair

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
import adapter as canonical_adapter
def pinned(name,path,digest):
    import importlib.util
    source=REPO/path
    assert sha256(source.read_bytes()).hexdigest()==digest
    spec=importlib.util.spec_from_file_location(name,source)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module
owned=pinned("owned","ci/duo-cover-decoder-owned-draft/owned.py",
             "285b9d6bb77c27f95bb8534f1c904a5a0a216a7ed0629d2ae5b03b412dec6b36")
classifier=pinned("classifier","ci/duo-metal-admission-classifier-draft/classifier.py",
                  "331ef70548b3011946689f5467262216a24dabd9f993770cae98c054bbc1d20b")
MISSING=(7,b"",classifier.MISSING)
READY=(0,b"Apple metal version 27.3\n",b"")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def scope():
    return SimpleNamespace(need=require,sha=lambda b:sha256(b).hexdigest())
def namespace():
    raw=(REPO/"ci/duo-cover-signed-build-draft/build.py").read_bytes()
    b=canonical_adapter.render(raw)
    t=repair.render(b)
    assert b'\nimport scope as s\n' in t
    n={"s":scope()}
    exec(compile(t.replace(b'\nimport scope as s\n',b'\n',1),"<canonical-metal-review>","exec"),n)
    return n,b,t

class Test(TestCase):
 def test_frozen_builder_scope(self):
    ns,canonical,built=namespace()
    self.assertIn(b'Build version 27C47',built)
    self.assertIn(b'b"27.3"',built)
    self.assertIn(b"exact simulator SDK",built)
    base={"s":scope()}
    exec(compile(canonical.replace(b"\nimport scope as s\n",b"\n",1),"<canonical-baseline>","exec"),base)
    p=Path("/owned")
    self.assertEqual(ns["commands"](p,p,p,p,30),base["commands"](p,p,p,p,30))
    with self.assertRaises(ValueError): repair.render(canonical+b"\n")

 def test_exact_status_helper_real_direct_process(self):
    ns,_,_=namespace()
    class Child(subprocess.Popen):
        script="import os;os.write(2,"+repr(classifier.MISSING)+");raise SystemExit(7)"
        hits=0
        def __init__(self,argv,**kw):
            type(self).hits+=1
            if argv not in (ns["_metal_argv"](),ns["_metal_argv"](True)):
                raise AssertionError("wrong admitted testing argv")
            super().__init__([sys.executable,"-I","-B","-c",self.script],**kw)
    actual_sp=SimpleNamespace(Popen=Child,DEVNULL=subprocess.DEVNULL,
                              PIPE=subprocess.PIPE,TimeoutExpired=subprocess.TimeoutExpired)
    with TemporaryDirectory() as tmp,patch.object(owned,"sp",actual_sp):
        call=ns["_metal_status"]
        env={}
        deadline=time.monotonic()+45
        self.assertEqual(call(owned,ns["_metal_argv"](True),Path(tmp),env,35,deadline),MISSING)
        with self.assertRaises(ValueError): call(owned,["/usr/bin/uname"],Path(tmp),env,35,deadline)
        with self.assertRaises(Exception): call(owned,ns["_metal_argv"](),Path(tmp),env,45,time.monotonic()+1)
        self.assertEqual(Child.hits,1)
        Child.script="import os;os.write(1,b'a'*65537)"
        with self.assertRaises(Exception): call(owned,ns["_metal_argv"](True),Path(tmp),env,35,deadline)
        self.assertEqual(Child.hits,2)

 def test_real_clock_arithmetic_and_install_boundary(self):
    for scenario,end,first,second,raise_probe,want in [
        ("ready",3600,READY,READY,False,["metal-probe"]),
        ("missing",3600,MISSING,READY,False,["metal-probe","metal-reserve","metal-install","metal-reprobe"]),
        ("insufficient",3599.9,MISSING,READY,False,["metal-probe","metal-reserve"]),
        ("unrecognized",3600,(7,b"banner",classifier.MISSING),READY,False,["metal-probe","metal-unknown"]),
        ("probe-exception",3600,MISSING,READY,True,["metal-probe"]),
        ("still-missing",3600,MISSING,MISSING,False,["metal-probe","metal-reserve","metal-install","metal-reprobe"]),
        ("negative-rc",3600,(-9,b"",classifier.MISSING),READY,False,["metal-probe","metal-unknown"]),
        ("mixed-error-on-0",3600,(0,READY[1],classifier.MISSING),READY,False,["metal-probe","metal-unknown"]),
    ]:
      with self.subTest(scenario=scenario):
        ns,_,_=namespace(); now=[0]; events=[]; launches=[]; ledger=[]
        ns.update(time=SimpleNamespace(monotonic=lambda:now[0]),_mark=events.append)
        path=Path("/owned")
        bundles=SimpleNamespace(BUNDLES={k:(k,k,k) for k in ("app","share","runner","xctest")})
        plan=ns["commands"](path,path,path,path,30)+ns["audit_commands"](bundles,path,30)
        c=ns["Clock"](0,end,plan,audit_reserve=300,transfer_reserve=480)
        self.assertEqual(sum(row[1]+2 for row in plan)+780,2979)
        self.assertEqual(sum(row[1]+2 for row in plan[5:])+780,2804)
        for label,*_ in plan[:4]:
            c.next(label,now[0])
        now[0]=200
        def probe(o,argv,cwd,env,seconds,cutoff):
            launches.append(("probe", argv, seconds,cutoff))
            if raise_probe: raise OSError("unproved, masked")
            if seconds==45: now[0]=277;return first
            self.assertEqual(argv,ns["_metal_argv"](True))
            self.assertEqual(cutoff,end-2804)
            now[0]+=37
            return second
        def install(argv,cwd,env,**kw):
            launches.append(("install", argv,kw))
            self.assertEqual(argv,[str(ns["DEV"]/"usr/bin/xcodebuild"),"-downloadComponent","metalToolchain"])
            self.assertEqual(kw["timeout"],480)
            self.assertEqual(kw["stage_deadline"],end-2804-37)
            now[0]+=482
            return b"fixed local test",b""
        ns["_metal_status"]=probe
        args=(c,SimpleNamespace(_run=install),{"DEVELOPER_DIR":str(ns["DEV"])},path,ledger)
        if scenario in ("ready","missing"): ns["_metal_ready"](*args)
        else:
            with self.assertRaises((OSError,ValueError)): ns["_metal_ready"](*args)
        self.assertEqual(events,want)
        self.assertEqual(sum(x[0]=="install" for x in launches),int(scenario in ("missing","still-missing")))

if __name__=="__main__": main()
