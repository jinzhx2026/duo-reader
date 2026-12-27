"""Exact current E02 ordinary phone test flag adapter, original native/receipt gates."""
import argparse,hashlib,importlib.util,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent;ROOT=CI.parent
OLD=CI/'e02-canvas-geometry-native-draft/adapter.py';OLD_SHA='a17eae73f7e138346359cc11f50a376278e534e5020aa6b98c9007c2ebf70e3f'
CHECK=CI/'e02-unscaled-phone-draft/check.py';CHECK_SHA='49a9422f25d86a386a77832710e6f3c82f386fc0f90fbaf8a262889b6f5dabe1'
FREEZE='356596a560dc4d6045cb87f089e2f480c620a7a3';TREE='812f267763b8d2dd5c30c106dbb1856f77eaad1c'
OLD_FREEZE='8a59a9a6de5abc41a5870f221651a62ad2858f88';OLD_TREE='c93ef6946496dc7911de3d456b217f498348ecff'
ACT='7cc0432a30491c6fe59aeb9cf8df387be2bfc76e';ACT_TREE='d2697b9c096d85bc2422db16e26c4bd4f766e40a'
WF='.github/workflows/duo-e02-continuous-canvas-geometry-diagnostic.yml';WF_SHA='26920451422b3aff087b6f4503bbf2fbef34fb59bc6e4993968eee7a2b5c870d'
VERSION='E02-CANVAS-ORDINARY-PHONE-1';GENERATED='38704c5cc8e8ef334c21d91757a115b5af97989aeae72205a5e360333b9fe43e';MARK='E02_ORDINARY_PHONE_NATIVE_SOURCE_OK '
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(path,h):
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and sha(path.read_bytes())==h,'exact immutable input '+path.name);return path.read_bytes()
def load(path,h,name):
 exact(path,h);spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load(OLD,OLD_SHA,'e02_exact_geometry_native');c=load(CHECK,CHECK_SHA,'e02_exact_ordinary_phone_source');a=old.a;s=old.s
ROUTE={n:c.PINS[n] for n in ('DuoReader/HingeBookWindow.swift','DuoReader/ShelfView.swift')}
def verify_freeze(ref):
 old.verify_freeze(ref)
 for r,t in ((FREEZE,TREE),(OLD_FREEZE,OLD_TREE),(ACT,ACT_TREE)):
  need(a.git('rev-parse',r+'^{tree}').decode().strip()==t,'exact historical source/actual tree');a.git('merge-base','--is-ancestor',r,ref)
 for folder,r in (('ci/e02-unscaled-phone-draft',FREEZE),('ci/e02-canvas-geometry-native-draft',OLD_FREEZE)):
  need(a.git('ls-tree','-r',ref,'--',folder)==a.git('ls-tree','-r',r,'--',folder),'exact frozen package')
 for p,h,r in ((OLD,OLD_SHA,OLD_FREEZE),(CHECK,CHECK_SHA,FREEZE),(ROOT/WF,WF_SHA,ACT)):
  n=str(p.relative_to(ROOT));need(exact(p,h)==a.git('show',r+':'+n)==a.git('show',ref+':'+n),'exact frozen input '+n)
 for n,h in (('README.md','baa726bd8345f4fd4a7deb9941a0282f113cc8438e9889c5f112da96a6edecb4'),('test_source.py','73ad196e67d96c3b226dfcafdd360a6fac9926378e93e47aebd1150587ce3bb3')):
  p=CHECK.parent/n;need(exact(p,h)==a.git('show',ref+':'+str(p.relative_to(ROOT))),'exact current source')
 for n,h in ROUTE.items():need(exact(ROOT/n,h)==a.git('show',ref+':'+n)==a.git('show',ACT+':'+n),'exact ordinary route unchanged')
def configure(host):
 old.configure(host);original=host.generate;old_hash=host.GENERATED;need(old_hash==c.GENERATED,'exact prior geometry generated identity')
 def generate(raw):
  prev=host.GENERATED;host.GENERATED=old_hash
  try:prior=original(raw)
  finally:host.GENERATED=prev
  result=c.transform(prior,generated=True);need(sha(result)==GENERATED,'exact ordinary-phone generated postimage');return result
 host.generate=generate;host.GENERATED=GENERATED
def configure_all():
 for host in (a.h,a.r.h):configure(host)
def marker():return MARK+c.POST+' '+GENERATED+' '+ROUTE['DuoReader/HingeBookWindow.swift']+' '+ROUTE['DuoReader/ShelfView.swift']
def prepare(ref):
 verify_freeze(ref);a.h.prepare(ref);print(marker(),flush=True)
def derived_shell(name):
 raw=old.derived_shell(name);before=b'ci/e02-canvas-geometry-native-draft/adapter.py';after=b'ci/e02-unscaled-phone-native-draft/adapter.py';need(raw.count(before)==1,'exact prior recorder adapter path');return raw.replace(before,after)
def engine(ref,prepared):
 m=s.engine(ref,prepared);m.VERSION=VERSION;need(m.GENERATED==GENERATED,'distinct actual ordinary generated test')
 original=m.native_binding
 def bind(root,mode):
  value=original(root,mode);lines=(Path(root)/'run.log').read_bytes().decode('utf8','strict').splitlines()
  hits=[i for i,l in enumerate(lines) if l.startswith(MARK)];exp=[i for i,l in enumerate(lines) if l.startswith('E02_CAPTURE_EXPERIMENT ')];create=[i for i,l in enumerate(lines) if l.startswith('E02_CREATED ')]
  need(len(hits)==len(exp)==len(create)==1 and lines[hits[0]]==marker() and exp[0]<hits[0]<create[0] and not any(l.startswith(('E02_CANVAS_GEOMETRY_REJECT ',old.MARK)) for l in lines),'exact ordinary phone source success marker')
  return dict(**value,geometryDiagnosticSource=old.c.POST,ordinaryPhoneSource=c.POST,ordinaryRouteSources=ROUTE)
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
  else:print('PRIVATE E02 ORDINARY PHONE RECEIPT VERIFIED',m.verify_zip(x.archive,x.zip_sha,x.cipher_sha,'phone',x.run,x.commit,x.identity,x.age))
  return
 if mode=='prepare':prepare(args[1]);return
 if mode=='build':verify_freeze(args[1]);a.build(args[1]);return
 if mode=='record-binding':verify_freeze(args[1]);a.checked_record(args[1]);return
 if mode=='gate':verify_freeze(args[1]);s.gate(args[1]);return
 h=a.h
 if mode in ('compile','decode'):need(len(args)==1,'unexpected decoder arg');h.decoder(mode);return
 if mode=='results':need(len(args)==1,'unexpected results arg');h.results();return
 need(len(args)==2 and mode in ('created','cleanup','record'),'exact native adapter command');getattr(h,mode)(args[1])
if __name__=='__main__':main()
