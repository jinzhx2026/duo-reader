"""Exact frozen DOCX prerequisite-only adapter; no device or UI."""
import hashlib,json,os,stat,subprocess as sp,sys,types
from pathlib import Path
PINS={
 'ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 'ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 'ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
 'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
}
RT,V5,V4,CLEAN,GEN=PINS
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def exact(repo,path):
 p=repo/path; st=p.lstat()
 need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=1<<20,'safe exact prerequisite source')
 b=p.read_bytes()
 need(hashlib.sha256(b).hexdigest()==PINS[path] and sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+path],timeout=30)==b,'frozen prerequisite source')
 return b
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve()
 raw={p:exact(repo,p) for p in PINS}
 rt=module(raw[RT],repo/RT,'docx_runtime')
 # Reuse exact V5 transform of exact V4; no novel classifier or relaxed prefix.
 v=module(raw[V5],repo/V5,'docx_v5')
 m=module(v.derive(raw[V4]),repo/V4,'docx_metal')
 c=module(raw[CLEAN],repo/CLEAN,'docx_cleanup')
 g=module(raw[GEN],repo/GEN,'docx_generator')
 return rt,m,c,g
def prereq(repo,phase,modules_=None):
 rt,m,c,g=modules_ or modules(repo)
 def call(argv,limit):
  p=c.bounded_run(argv,timeout=limit,check=False,capture_output=True,text=True)
  return p.returncode,c.decode(p.stdout),c.decode(p.stderr)
 def good(argv,limit):
  rc,out,_=call(argv,limit);need(rc==0,'bounded prerequisite command failed');return out
 def inventory():
  return rt.runtime_state(json.loads(good(rt.LIST,45),object_pairs_hook=c.pairs,parse_constant=c.reject_constant))
 if phase=='runtime':
  state=inventory()
  if state!='ready':
   need(state in ('missing','unavailable'),'unknown runtime')
   good(rt.INSTALL,540);need(inventory()=='ready','exact 27.3/24C64 runtime unready')
  return
 need(phase=='toolchain','exact prerequisite phase')
 for argv,want in [(['uname','-m'],'arm64'),(['xcodebuild','-version'],'Xcode 27.3\nBuild version 27C47'),(['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'27.3')]:
  need(good(argv,45).strip()==want,'exact native Xcode/SDK')
 state=m.metal_status(*call(m.PROBE,45))
 if state!='ready':
  need(state=='missing','unknown Metal toolchain')
  good(m.INSTALL,540);need(m.metal_status(*call(m.PROBE,45))=='ready','Metal toolchain unready')
 # Preserve old real no-cache/cached tool probes, exact compile/link program/target and output gate.
 sdk=['--sdk','iphonesimulator']
 good(['xcrun','--no-cache',*sdk,'metal','--version'],45)
 good(['xcrun',*sdk,'metal','--version'],45)
 p=Path('../probe.metal');need(not p.exists() and not p.is_symlink(),'fresh probe')
 with p.open('x') as out:out.write('#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n')
 good(['xcrun',*sdk,'metal','-c','-target','air64-apple-ios27.3-simulator','../probe.metal','-o','../probe.air'],120)
 good(['xcrun',*sdk,'metallib','../probe.air','-o','../probe.metallib'],120)
 q=Path('../probe.metallib');need(q.is_file() and not q.is_symlink() and q.stat().st_size>0,'actual Metal output')
 # Same old pinned XcodeGen distribution/hash/extract/version path and separate phases.
 g.generator_fetch();g.generator_install()
if __name__=='__main__':
 need(len(sys.argv)==2,'single phase')
 prereq(Path.cwd(),sys.argv[1])
