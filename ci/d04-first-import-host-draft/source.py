"""Versioned D04 passive process-evidence overlay and exact reusable authority."""
import hashlib
from pathlib import Path
import runpy
import subprocess as sp
import sys
import types

FREEZE="7f18c34201f51caf5198a91e5f4cafb17e3b810b"
TREE="12ece5209cd4ab8ee5bd92df9c60f5eee6dbecf1"
DIR="ci/d04-first-import-native-draft"
PREP=DIR+"/prepare.py"
CONTRACT=DIR+"/contract.py"
FS="ci/f04-real-late-host-draft/owned_fs.py"
NATIVE="ci/f04-real-late-host-draft/native.py"
PROBE="ci/duo-owned-pid-observation-v3-draft/ProcessProbe.c"
PINS={PREP:"fa5625e29597c011a639c884fbfd5c8c70c8f8d4dd2da51ab16cd9b2af76b713",
      CONTRACT:"97b7f4670a79be7a64db0ed27e18d8ebca5dd6852f4dccde83aa835753435509",
      FS:"ad7b730e89f1bd5807de2ee2f7d4147149f4ed7ca7b971b9928aed631b25ba11",
      NATIVE:"4114f7d29517127fd510455d5604de39423757b0ed5e017b3780529fb1efdf53",
      PROBE:"ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0"}
LIB="DuoReader/LibraryView.swift";TEST="DuoReaderUITests/D04FirstImportFilesTests.swift"
OLD_MAP="b3227fd8899629178b2c0d1e01a654d697885ee9a21bd8135cfebd3ead96c6d3"
POST_MAP="a0be8fc2acfc3c25532953a0bcb092ab894db8c700b1f5d05b0d6f883cb4860f"
POST={LIB:"7c03e0f1ff523fc5c12a61a4b99cfa4f7b9d881aaf5f94afbab55404946c093d",TEST:"736bc6ec88a99353f017500ac7f0d25d4e4c014cbdde580363a3be7efbda3129","Donor/Courier.swift":"377bb1487774db2312ef49ab3468a3292543cd06f9fbc448cfc97357daab41a9"}
NATIVE_POST="939705b4bb980d0dca97b9a544f304062fdcc0c7d88d3755e276b58ee57bf5e7"
PROBE_POST="336bc4fd2f0899d25e72964e5bd3f8456b735539c2adec58cb2cbb44a5b8ea19"
APP="com.jin.duoreader";RUNNER=APP+".uitests.xctrunner";DONOR="com.jin.orbitcourier"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,p):
    repo=Path(repo).resolve();f=repo/p;raw=f.read_bytes()
    need(f.resolve()==f and f.stat().st_nlink==1 and sha(raw)==PINS[p] and raw==git(repo,"show",FREEZE+":"+p)==git(repo,"show","HEAD:"+p),"exact frozen host source "+p)
    return raw
def once(raw,old,new):
    need(raw.count(old)==1,"exact passive source anchor");return raw.replace(old,new,1)
def trace_v2(raw):
    raw=once(raw,b'["export","select"].contains(event) && file == "OrbitHarbor.txt"',b'(["export","select"].contains(event) && file == "OrbitHarbor.txt") || (event == "inventory" && file == "-")')
    return once(raw,b'"schema":"D04-FIRST-FILES-1"',b'"schema":"D04-FIRST-FILES-2"')
def render(repo):
    repo=Path(repo).resolve();need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact host source freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD");exact(repo,PREP)
    p=runpy.run_path(str(repo/PREP),run_name="d04_host_v2_route")
    rows,donor=p["render"](repo)
    need(p["mapsha"]({n:sha(v) for n,v in rows.items()})==OLD_MAP,"exact prior diagnostic37")
    lib=trace_v2(rows[LIB])
    anchor=b'                personalSearch = ""\n                personalOpen = true\n'
    added=b'''                #if DEBUG && targetEnvironment(simulator)
                D04OrphanFilesTrace.record("inventory", "-", "-")
                #endif
'''
    lib=once(lib,anchor,added+anchor)
    test=once(rows[TEST],
      b'"token":token, "nonce":nonce, "epoch":String(Date().timeIntervalSince1970)],',
      b'"token":token, "nonce":nonce, "epoch":String(Date().timeIntervalSince1970),\n                "schema":"D04-FIRST-REQUEST-2", "runnerPID":String(ProcessInfo.processInfo.processIdentifier),\n                "runnerBundle":Bundle.main.bundleIdentifier ?? "-"],')
    result=dict(rows);result.update({LIB:lib,TEST:test})
    donors=dict(donor);donors["Donor/Courier.swift"]=trace_v2(donor["Donor/Courier.swift"])
    need(len(result)==37 and p["mapsha"]({n:sha(v) for n,v in result.items()})==POST_MAP,"exact versioned diagnostic map")
    need({n:sha(v) for n,v in {LIB:lib,TEST:test,"Donor/Courier.swift":donors["Donor/Courier.swift"]}.items()}==POST,"exact versioned diagnostic source")
    return result,donors
def derive_native(raw):
    need(sha(raw)==PINS[NATIVE],"exact prior native adapter")
    for old,new in (
      (b"DONORS=tuple('com.jin.f04late.'+x for x in 'abc')",b"DONORS=('com.jin.orbitcourier',)"),
      (b"CASE='DuoReaderUITests/F04LateEndpointTests/testRealFilesLateCitationEndpoint'",b"CASE='D04-FIRST-IMPORT-2'"),
      (b"self.name='DuoF04Late-'+str(uuid.uuid4())",b"self.name='DuoD04First-'+str(uuid.uuid4())"),
      (b" def observe(self,pid,deadline):",b" def observe(self,pid,deadline,bundle=BUNDLE):\n  need(bundle in (BUNDLE,RUNNER,*DONORS),'exact callback bundle')"),
      (b"self.probe_bytes();exe=self.paths[(BUNDLE,'app')]",b"self.probe_bytes();exe=self.paths[(bundle,'app')]"),
      (b"  for b in (BUNDLE,RUNNER):\n   for kind in ('app','data'):",b"  for b in (BUNDLE,RUNNER,*DONORS):\n   for kind in ('app','data'):")):
        raw=once(raw,old,new)
    old=b"""  need(not self.issued and row(inventory(deadline),self.name) is None,'fresh single lease')
  self.issued=True
  u=command(['xcrun','simctl','create',self.name,TYPE,RUNTIME],deadline,90)
  need(uid(u).upper()==u,'actual canonical create UUID');self.udid=u
  self.created_epoch=time.time()
  need(row(inventory(deadline),self.name,u) is not None,'actual created lease confirmation')
  return u
"""
    new=b"""  before=inventory(deadline)
  ids=[uid(r.get('udid')).upper() for _,r in before]
  need(not self.issued and len(ids)==len(set(ids)) and row(before,self.name) is None,'fresh full inventory')
  self.issued=True
  u=command(['xcrun','simctl','create',self.name,TYPE,RUNTIME],deadline,90)
  need(uid(u).upper()==u and u not in ids,'actual new canonical create UUID');self.udid=u
  after=inventory(deadline);newids=[uid(r.get('udid')).upper() for _,r in after]
  created=row(after,self.name,u)
  need(len(newids)==len(set(newids)) and set(newids)==set(ids)|{u} and created is not None and created.get('state')=='Shutdown' and created.get('isAvailable') is True,'actual sole newly added lease')
  self.created_epoch=time.time()
  return u
"""
    raw=once(raw,old,new)
    raw=once(raw,b"  r=row(inventory(deadline),self.name,self.udid)\n  if r is None:",
      b"  need(self.udid is not None,'unknown create outcome; no guessed cleanup')\n  r=row(inventory(deadline),self.name,self.udid)\n  if r is None:")
    raw=once(raw,b"raw[:4]==b'\\xcf\\xfa\\xed\\xfe'",b"raw[:8]==b'\\xcf\\xfa\\xed\\xfe\\x0c\\x00\\x00\\x01'")
    need(sha(raw)==NATIVE_POST,"exact D04 authority postimage");return raw
def derive_probe(raw):
    need(sha(raw)==PINS[PROBE],"exact prior redacting probe")
    old=b'''    const char *expected=argv[2], *suffix="/DuoBootCapabilityProbe.app/DuoBootCapabilityProbe";
    size_t n=strlen(expected), k=strlen(suffix);
    if(expected[0]!='/'||n<=k||n>=PROC_PIDPATHINFO_MAXSIZE||strcmp(expected+n-k,suffix)||strchr(expected,'\\n')||strchr(expected,'\\r')) return 2;
'''
    new=b'''    const char *expected=argv[2];
    const char *suffixes[]={"/DuoReader.app/DuoReader","/OrbitCourier.app/OrbitCourier","/DuoReaderUITests-Runner.app/DuoReaderUITests-Runner"};
    size_t n=strlen(expected); int matched=0;
    for(size_t i=0;i<sizeof(suffixes)/sizeof(suffixes[0]);i++) {
        size_t k=strlen(suffixes[i]);
        if(n>k && strcmp(expected+n-k,suffixes[i])==0) matched++;
    }
    if(expected[0]!='/'||n>=PROC_PIDPATHINFO_MAXSIZE||matched!=1||strchr(expected,'\\n')||strchr(expected,'\\r')) return 2;
'''
    out=once(raw,old,new);need(sha(out)==PROBE_POST,"exact D04 three-bundle probe postimage");return out
def load_module(raw,path,name):
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),"exec"),m.__dict__);return m
import functools
@functools.lru_cache(maxsize=4)
def support(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact support freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    fs=load_module(exact(repo,FS),repo/FS,"d04_owned_fs")
    prior=sys.modules.get("owned_fs");sys.modules["owned_fs"]=fs
    try:n=load_module(derive_native(exact(repo,NATIVE)),repo/NATIVE,"d04_owned_native")
    finally:
        if prior is None:sys.modules.pop("owned_fs",None)
        else:sys.modules["owned_fs"]=prior
    c=load_module(exact(repo,CONTRACT),repo/CONTRACT,"d04_first_contract")
    return n,fs,c
def probe_source(repo):return derive_probe(exact(repo,PROBE))

def probe_compile_args(source_path,out_path):
    source_path,out_path=Path(source_path),Path(out_path)
    need(source_path.is_absolute() and out_path.is_absolute() and source_path.parent==out_path.parent
         and source_path.name=="D04FirstProcessProbe.c" and out_path.name=="d04-first-process-probe","exact private probe build paths")
    return ["xcrun","--sdk","macosx","clang","-std=c11","-Wall","-Wextra","-Werror","-O2",str(source_path),"-o",str(out_path)]
