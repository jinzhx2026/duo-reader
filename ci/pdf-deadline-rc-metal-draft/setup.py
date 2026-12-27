"""Dormant PDF dual exact RC/Metal/runtime setup only; no native execution."""
import hashlib,json,os,subprocess as sp,types
from pathlib import Path
COMPILER='ci/compile_inner_ticks.py'
METAL='ci/duo-pose-metal-toolchain-draft/run.py'
V5='ci/duo-pose-metal-prefix-v5-draft/run.py'
RUNTIME='ci/duo-pose-runtime-install-draft/run.py'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py'
PINS={
 COMPILER:'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
 METAL:'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 V5:'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 RUNTIME:'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 COLLECT:'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def exact(repo,p):
 q=repo/p;raw=q.read_bytes()
 need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==PINS[p],'exact setup source')
 return raw
def load(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def inputs(repo):
 repo=Path(repo).resolve()
 raw={p:exact(repo,p) for p in PINS}
 v5=load(raw[V5],repo/V5,'pdf_metal_v5')
 metal=load(v5.derive(raw[METAL]),repo/METAL,'pdf_metal_exact')
 runtime=load(raw[RUNTIME],repo/RUNTIME,'pdf_runtime_exact')
 c=load(raw[COMPILER],repo/COMPILER,'pdf_compiler_exact')
 b=load(raw[COLLECT],repo/COLLECT,'pdf_bounded')
 return c,metal,runtime,b
def toolchain(c,metal,b,run):
 def command(args,seconds,allow=False):
  p=run(args,timeout=seconds,check=False,capture_output=True,text=True)
  need(type(p.returncode) is int,'actual exit')
  if not allow:need(p.returncode==0,'toolchain command failed')
  return p
 def old_run(*args,read=False,data=None,optional=False):
  need(data is None and '-downloadComponent' not in args and '-downloadPlatform' not in args,'unexpected old invocation')
  p=command(list(args),120,optional)
  return b.decode(p.stdout).strip() if read else p.returncode==0
 c.run=old_run
 c.xcode()
 def state(p):return metal.metal_status(p.returncode,b.decode(p.stdout),b.decode(p.stderr))
 x=state(command(metal.PROBE,45,True))
 if x=='missing':
  command(metal.INSTALL,540)
  need(state(command(metal.PROBE,45,True))=='ready','Metal postprobe not ready')
 else:need(x=='ready','unknown Metal probe')
 # Exact previous minimal compile/link bytes, no old generic fallback.
 Path('../probe.metal').write_text('#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n')
 command(['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator','../probe.metal','-o','../probe.air'],60)
 command(['xcrun','--sdk','iphonesimulator','metallib','../probe.air','-o','../probe.metallib'],60)
 need(Path('../probe.metallib').stat().st_size>0,'empty Metal link')
 c.generator_fetch();c.generator_install()
def runtime_gate(runtime,b,run):
 def command(label,args,seconds):
  p=run(args,timeout=seconds,check=False,capture_output=True,text=True)
  need(type(p.returncode) is int and p.returncode==0,'runtime command failed')
  return b.decode(p.stdout)
 def inventory(label,args,seconds):
  # Preserve old 75s per query, 540s install; exact known inventory only.
  return json.loads(command(label,args,75),object_pairs_hook=b.pairs,parse_constant=b.reject_constant)
 report={}
 runtime.ensure_runtime(command,inventory,report)
 need(report.get('runtimeReady') is True,'runtime not ready')
def main(mode):
 c,m,r,b=inputs(Path.cwd())
 need(os.environ.get('DEVELOPER_DIR')=='/Applications/Xcode_27.3.app/Contents/Developer','exact developer directory selection')
 if mode=='toolchain':toolchain(c,m,b,b.bounded_run)
 elif mode=='runtime':runtime_gate(r,b,b.bounded_run)
 else:raise ValueError('invalid mode')
if __name__=='__main__':
 import sys
 need(len(sys.argv)==2,'exact setup phase');main(sys.argv[1])
