"""Exact V4 native33 plus seven passive picker lifecycle writes, no behavior change."""
import argparse,hashlib,json,stat,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
CI=Path(__file__).resolve().parents[1]
DIR='ci/a06-owned-cold-native-v4-picker-diagnostic-draft'
BASE='ci/a06-owned-cold-native-v4-draft'
FREEZE='7db59178f6ee96f2ef3ad4aa970a75d671dcc18e';FREEZE_TREE='c84b3d69ca3acaec09e7c2f5ea93b786f988baef'
FAILED='fb6a140b7594d174ec3cb3e9e06ef728061c34ab';FAILED_TREE='1bd5a6c6b46211920d628d78a0cb5e7cfd95100f'
FAILED_WORKFLOW='.github/workflows/duo-a06-owned-real-files-cold-v4.yml';FAILED_SHA='717e10a3824fbd84bb0e33570e7c82001e96f8cecfffa80b5dad6907a06e1f1d'
PATCH='picker-diagnostic.patch';PATCH_SHA='90eae34d65e23498be7b82c255e10049ccdc5c0301d52dcaf094110528b5fdac'
EXPERIMENT='a06-owned-real-files-cold-v4-picker-diagnostic'
FINAL_MAP='830e804ae730afa37f9b132e863ff01d27c248b6664f10526bada5a159b35ff1'
LIBRARY='DuoReader/LibraryView.swift';SHELF='DuoReader/PersonalShelf.swift'
PRE={LIBRARY:'2bb68ed82de15224030befbb5daf42572911803870c3a58b88ef2a98bd7134f4',SHELF:'da54d9d6b769085184f26d85a66ee1632983049f44c6351f7f18b13d0ad1f385'}
POST={LIBRARY:'830bea89164714e577c9b14adfa3ff1f2c083e67d1feda1f7f1633736f087ee6',SHELF:'7f806ac539a71cf969627d9e424afdbd82d5403b9d03ba4c4f1381eb2b8bb3ba'}
PINS={
 'OwnedReadingAppearanceColdTests.swift':'bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10',
 'README.md':'234d1d0d8c40f7102ae670b5f74ac31ec958e57b30b601162c692d915407a113',
 'run.sh':'cac6e6fc7189366358243050a511c584473a3d090dcb3feb2fcaf496326bccf4',
 'source_v4.py':'21bec6b2ff311ec1d722b2d4466c54d53859dee31da2ecabc7ac13e09fe55c8b',
 'v4.py':'198d1fd8d66018da97614fe69355ae4e921f96aa3aa6fe9cb133de7150b08a5b',
 'test_v4.py':'aa3cd101926619d5dd58de4c9c1e33460a0b9d226c78c96f6f7d1c08cc1303c4'
}
def need(x,msg):
 if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(o):return sha(json.dumps(o,sort_keys=True,separators=(',',':')).encode())
def exact(p,h):
 need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'exact regular source')
 b=p.read_bytes();need(sha(b)==h,'exact V4 source input '+p.name);return b
# Import only pinned immutable source module before reconstruct.
for n,h in PINS.items():exact(CI.parent/BASE/n,h)
sys.path.insert(0,str(CI.parent/BASE))
import source_v4 as src4
NEW={**src4.NEW,**POST}
need(len(NEW)==33 and mapsha(NEW)==FINAL_MAP and all(src4.NEW[n]==h for n,h in PRE.items()),'exact prior V4 diagnostic33 map')
def once(s,a,b):
 need(s.count(a)==1,'unique diagnostic insertion anchor');return s.replace(a,b,1)
def marker(name,indent):
 return ' '*indent+'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-a06-'+name+'"), options: .atomic)'
def observe(final):
 need(all(sha(final[n])==h for n,h in PRE.items()),'exact V4 prepared observer preimages')
 l=final[LIBRARY].decode();s=final[SHELF].decode()
 for a,n,i in (('        .sheet(isPresented: $personalOpen, onDismiss: {','shelf-onDismiss',12),('            }, data: $shelfData, requestLocal: {','request-entered',16),('                guard personalOpen, !importAfterShelf, !localPickerOpen else { return }','request-accepted',16)):
  l=once(l,a,a+'\n'+marker(n,i))
 a='''                try? Data((wasObserved ? "duplicate" : (matched ? "single-match" : "other")).utf8).write(to: durable, options: .atomic)
            }
        }
        .onChange(of: bookstoreOpen)'''
 b='''                try? Data((wasObserved ? "duplicate" : (matched ? "single-match" : "other")).utf8).write(to: durable, options: .atomic)
            }
            .onAppear {
'''+marker('picker-representable-onAppear',16)+'''
            }
            .onDisappear {
'''+marker('picker-representable-onDisappear',16)+'''
            }
        }
        .onChange(of: bookstoreOpen)'''
 l=once(l,a,b)
 for a,n in (('        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {','delegate-cancel'),('        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {','delegate-pick')):
  s=once(s,a,a+'\n'+marker(n,12))
 return {LIBRARY:l.encode(),SHELF:s.encode()}
def patch_source(g,final,patch):
 want=observe(final)
 need(sha(patch)==PATCH_SHA and {n:sha(b) for n,b in want.items()}==POST,'exact seven-marker derived source')
 with tempfile.TemporaryDirectory(prefix='a06-picker-observer-') as t:
  work=Path(t);root=work/'tree';root.mkdir();p=work/'candidate.patch';p.write_bytes(patch)
  scope={v.split(b'\t',2)[2].decode() for v in g.git(root,'apply','--numstat','-z',str(p)).split(b'\0') if v}
  need(scope==set(POST),'exact only two already-prepared observer paths')
  for n in scope:
   f=root/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(final[n]);f.chmod(0o644)
  g.git(root,'apply','--check','--whitespace=error',str(p));g.git(root,'apply','--whitespace=error',str(p))
  need(all(g.regular(root/n)==want[n] and stat.S_IMODE((root/n).lstat().st_mode)==0o644 for n in scope),'exact combined marker bytes and mode')
  need({str(x.relative_to(root)) for x in root.rglob('*') if x.is_file() or x.is_symlink()}==scope,'exact no extra source')
  g.git(root,'apply','--reverse','--check','--whitespace=error',str(p));g.git(root,'apply','--reverse','--whitespace=error',str(p))
  need(all(g.regular(root/n)==final[n] for n in scope),'exact reversible V4 markers')
 return want
def reconstruct(root,ref,prepared=False):
 old,g,first,m,initial,final,capture=src4.reconstruct(root,ref,prepared)
 for commit,tree in ((FREEZE,FREEZE_TREE),(FAILED,FAILED_TREE)):
  g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact V4 frozen tree')
 need(sha(g.blob(root,FAILED,FAILED_WORKFLOW))==FAILED_SHA,'exact failed actual V4 activation');g.source_input(root,ref,FAILED_WORKFLOW,FAILED_SHA)
 need(g.git(root,'ls-tree','-r',ref,'--',BASE)==g.git(root,'ls-tree','-r',FREEZE,'--',BASE),'exact V4 source folder')
 for n,h in PINS.items():need(g.source_input(root,ref,BASE+'/'+n,h)==g.blob(root,FREEZE,BASE+'/'+n),'exact frozen V4 bytes')
 before=dict(final);need({n:sha(b) for n,b in before.items()}==src4.NEW,'exact prior V4 native33')
 final.update(patch_source(g,final,g.source_input(root,ref,DIR+'/'+PATCH,PATCH_SHA)))
 need({n for n,b in final.items() if before[n]!=b}==set(POST) and {n:sha(b) for n,b in final.items()}==NEW,'same native33, exact unchanged donor/XCTest/precision/capture support')
 return old,g,first,m,initial,final,capture
def prepare(root,ref):
 old,g,_,m,initial,final,capture=reconstruct(root,ref)
 class NativeOverlay:
  def reconstruct(self,rr,rf):return initial,final
 old.prepare(root,ref,NativeOverlay(),g)
 for n,b in capture.items():
  need(sha(g.regular(root/n))==m['pins'][n],'capture preimage drift');(root/n).write_bytes(b)
 print('A06_SOURCE_PREPARED',EXPERIMENT,src4.FIXTURE,flush=True)
def verify_generated(root,ref,prior_hashes=None):
 _,g,first,_,initial,final,capture=reconstruct(root,ref,True)
 for n,b in capture.items():need(g.regular(root/n)==b,'prepared capture drift')
 class Proxy:
  def __getattr__(self,k):return getattr(g,k)
  def reconstruct(self,rr,rf):return initial,final
 first.audit.gate=Proxy()
 return first.audit.verify(root,ref,prior_hashes)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','host-source','audit-before','audit-after'));p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args();root=Path.cwd()
 if a.mode=='host-source':
  need(a.out is not None,'fresh external precision fixture');_,g,_,_,_,final,_=reconstruct(root,a.ref,True);src4.host_source(root,a.ref,final,g,a.out)
 elif a.mode=='prepare':
  need(a.out is None,'one mode');prepare(root,a.ref)
 else:
  need(a.out is None,'one mode');path=root/'citation-proof/a06-generated.json';prior=json.loads(path.read_text()) if a.mode=='audit-after' else None
  result=verify_generated(root,a.ref,prior)
  if a.mode=='audit-before':
   with path.open('x') as f:json.dump(result,f,sort_keys=True)
  print('A06_GENERATED_SCOPE',a.mode,flush=True)
