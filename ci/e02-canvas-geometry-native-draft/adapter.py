"""Exact E02 diagnostic test source, existing real runner and distinct receipt."""
import argparse,hashlib,importlib.util,os,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent;ROOT=CI.parent
SPAN=CI/'e02-generated-span-draft/span.py';CHECK=CI/'e02-canvas-geometry-diagnostic-draft/check.py'
PINS={SPAN:'bdcdce5ea0b0b3cf3789e7b4371915dba0aad4c0a2d4677baac7bdebb41faa07',CHECK:'81d77b88c8d5523ef1bd97021823bd9df3ad77f5fae34aa0ecb7e9ad8597ce16'}
FREEZE='51402ba9db0aee96154cad867ec62606c0ecdbbe';TREE='e2b0c41c37cbffbdb64dd3b6c00f365c8a80ad8e'
VERSION='E02-CANVAS-GEOMETRY-1';GENERATED='3d3eba1ed153f80ec7ee2c2efc10b1ac53efb3203b218c466c7524bded7b4dfe'
MARK='E02_GEOMETRY_DIAGNOSTIC_SOURCE_OK '
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(path):
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'exact regular input')
 raw=path.read_bytes();need(sha(raw)==PINS[path],'exact immutable support');return raw
def load(path,name):
 exact(path);s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
s=load(SPAN,'e02_exact_original_span');c=load(CHECK,'e02_exact_geometry_patch');a=s.a
def verify_freeze(ref):
 a.h.verify_source_freeze(ref)
 need(a.git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact geometry freeze tree')
 a.git('merge-base','--is-ancestor',FREEZE,ref)
 path='ci/e02-canvas-geometry-diagnostic-draft'
 need(a.git('ls-tree','-r',ref,'--',path)==a.git('ls-tree','-r',FREEZE,'--',path),'exact geometry source package')
 for p,h in PINS.items():need(sha(a.git('show',ref+':'+str(p.relative_to(ROOT))))==h,'exact current pinned adapter input')
 for n in ('check.py','geometry-diagnostic.patch','test_check.py','README.md'):
  p=CI/'e02-canvas-geometry-diagnostic-draft'/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==a.git('show',ref+':'+str(p.relative_to(ROOT))),'exact current frozen diagnostic source')
def derive(raw,old_generated):
 patched=c.transform(raw,c.regular(c.HERE/'geometry-diagnostic.patch'))
 start=b'        guard Set(fields.keys)';new_start=b'        // Snapshot actual';end=b'        let heading ='
 need(raw.count(start)==old_generated.count(start)==patched.count(new_start)==1 and raw.count(end)==old_generated.count(end)==patched.count(end)==1,'exact diagnostic region')
 old_region=raw.split(start,1)[1].split(end,1)[0];old_region=start+old_region
 new_region=new_start+patched.split(new_start,1)[1].split(end,1)[0]
 need(old_generated.count(old_region)==1,'exact old generated guard')
 result=old_generated.replace(old_region,new_region)
 need(result[:result.index(new_start)]==old_generated[:old_generated.index(start)] and result.split(end,1)[1]==old_generated.split(end,1)[1],'only actual test guard region changed')
 return result
def configure(host):
 original=host.generate;old_hash=host.GENERATED
 need(old_hash=='cd4f84e7dcab05bcb89632a56000de230a806b9f3a98b02a57697d28c5bc6605','exact prior generated source')
 def generate(raw):
  # Existing generator must authenticate all original arm edits first.
  previous=host.GENERATED;host.GENERATED=old_hash
  try:prior=original(raw)
  finally:host.GENERATED=previous
  result=derive(raw,prior);need(sha(result)==GENERATED,'exact geometry generated postimage');return result
 host.generate=generate;host.GENERATED=GENERATED
def marker():return MARK+c.POST+' '+GENERATED
def configure_all():
 for h in (a.h,a.r.h):configure(h)
def prepare(ref):
 verify_freeze(ref);a.h.prepare(ref);print(marker(),flush=True)
def derived_shell(name):
 raw=s.derived_shell(name);old=b'ci/e02-generated-span-draft/span.py';new=b'ci/e02-canvas-geometry-native-draft/adapter.py';need(raw.count(old)==1,'exact shell adapter path');return raw.replace(old,new)
def engine(ref,prepared):
 m=s.engine(ref,prepared);m.VERSION=VERSION
 need(m.GENERATED==GENERATED,'distinct generated receipt identity')
 original=m.native_binding
 def bind(root,mode):
  value=original(root,mode);lines=(Path(root)/'run.log').read_bytes().decode('utf8','strict').splitlines()
  hits=[i for i,l in enumerate(lines) if l.startswith(MARK)]
  exp=[i for i,l in enumerate(lines) if l.startswith('E02_CAPTURE_EXPERIMENT ')]
  create=[i for i,l in enumerate(lines) if l.startswith('E02_CREATED ')]
  need(len(hits)==len(exp)==len(create)==1 and lines[hits[0]]==marker() and exp[0]<hits[0]<create[0] and not any(l.startswith('E02_CANVAS_GEOMETRY_REJECT ') for l in lines),'exact geometry source success marker')
  return dict(**value,geometryDiagnosticSource=c.POST)
 m.native_binding=bind;return m
def main():
 args=sys.argv[1:];mode=args[0]
 if mode=='shell':sys.stdout.buffer.write(derived_shell(args[1]));return
 configure_all()
 if mode in ('pack','verify'):
  p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--commit',required=True)
  if mode=='pack':p.add_argument('--proof',type=Path,default=a.OUT);p.add_argument('--result',choices=('pass','fail'),required=True)
  else:p.add_argument('archive');p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--identity',required=True);p.add_argument('--age',default='age')
  x=p.parse_args(args[1:]);verify_freeze(x.commit);m=engine(x.commit,mode=='pack')
  if mode=='pack':need(os.environ.get('GITHUB_RUN_ID')==x.run and os.environ.get('GITHUB_SHA')==x.commit and a.git('rev-parse','HEAD').decode().strip()==x.commit,'actual sender identity');m.pack(x.proof,sys.stdout.buffer,x.result,'phone',x.run,x.commit)
  else:print('PRIVATE E02 GEOMETRY RECEIPT VERIFIED',m.verify_zip(x.archive,x.zip_sha,x.cipher_sha,'phone',x.run,x.commit,x.identity,x.age))
  return
 if mode=='prepare':prepare(args[1]);return
 if mode=='build':a.build(args[1]);return
 if mode=='record-binding':a.checked_record(args[1]);return
 if mode=='gate':s.gate(args[1]);return
 h=a.h
 if mode in ('compile','decode'):need(len(args)==1,'unexpected decoder arg');h.decoder(mode);return
 if mode=='results':need(len(args)==1,'unexpected results arg');h.results();return
 need(len(args)==2 and mode in ('created','cleanup','record'),'exact native adapter command');getattr(h,mode)(args[1])
if __name__=='__main__':main()
