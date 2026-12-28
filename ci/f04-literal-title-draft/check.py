"""Exact F04 title-only candidate; source/synthetic host only."""
import argparse,hashlib,subprocess as sp,tempfile,types
from pathlib import Path
DIR='ci/f04-literal-title-draft';OLD='ci/f04-selected37-source-draft/scope.py';OLD_SHA='4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3'
FREEZE='f558061531d313fc4d68609f8481af46d045246b';TREE='ef7ec9e056a950d3ef2fc667c936f489d4457d5b'
C='DuoReader/CitationReview.swift';A='DuoReader/AtlasPresentation.swift';D='DuoReader/CitationDecision.swift'
PRE={C:'b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5',A:'f387a4f765a05ed9ceda508af4ee8bce2ddfaf33183e6a3f2688608b4c494dbb'}
POST={C:'ec1366ee4ffe701fdd8bddfedfd577178a88c0198334c78f42c0e17513753fdf',A:'156c35aea520dd860e776335f24689485ddecd4ef66506ee5af00f6f4f184567'}
PATCH='a926c631ea3626cb586fb11fdbf1f6a78aa2f09c70c092009e11d15441e95f9f';FIXTURE='LiteralTitleTests.swift';FIXTURE_SHA='3a5d1c8dd8350edfa7cbc72b0eabee10e4f688f3ce706674d15ec9fe4f93705e'
HOST={'CitationIdentity.swift':'9000fd1ff349bf206ed5d3189be069d758f4af751f82dcffbda64ef295e29eb9','CitationDecision.swift':'da667b04d8ae415db663f0d3754b86828cfa95e5c3d2d9e865c18f4889afc2a3','AtlasDisplayAction.swift':'147d5468e1ce1b9ac1a351c5ff126569d9eac2c04e55e293a2b37a7d9bec337b'}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,n,h):
 p=root/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(root,'show','HEAD:'+n),'exact tracked source '+n);return raw
def load(root):
 root=Path(root).resolve();need(Path.cwd().resolve()==root and git(root,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact official baseline');git(root,'merge-base','--is-ancestor',FREEZE,'HEAD')
 raw=exact(root,OLD,OLD_SHA);need(raw==git(root,'show',FREEZE+':'+OLD),'exact frozen predecessor')
 m=types.ModuleType('f04_selected37');m.__file__=str(root/OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 before,report=m.source(root);need(len(before)==131 and m.mapsha(before)==report['fullMap']=='6cee49270fef2c90bdc1e8f815a74064987a0cf00d7ad4e9c85f066ddf38dca9','exact selected37')
 need({n:sha(before[n]) for n in PRE}==PRE and sha(before[D])=='6fd059294b00efd81b91eec284b3109e99372fbb02a55ac1326d1563e4a709b9','exact preimages')
 patch=exact(root,DIR+'/literal-title.patch',PATCH);after=dict(before)
 with tempfile.TemporaryDirectory() as td:
  top=Path(td);tree=top/'tree';tree.mkdir()
  for n in PRE:
   p=tree/n;p.parent.mkdir(exist_ok=True);p.write_bytes(before[n]);p.chmod(0o644)
  pf=top/'patch';pf.write_bytes(patch)
  need({x.split(b'\t',2)[2].decode() for x in git(tree,'apply','--numstat','-z',str(pf)).split(b'\0') if x}==set(PRE),'exact two path scope')
  git(tree,'apply','--check','--whitespace=error',str(pf));git(tree,'apply','--whitespace=error',str(pf))
  for n,h in POST.items():
   p=tree/n;need(sha(p.read_bytes())==h and p.stat().st_mode&0o777==0o644,'exact postimage');after[n]=p.read_bytes()
  git(tree,'apply','--reverse','--check',str(pf));git(tree,'apply','--reverse',str(pf));need(all((tree/n).read_bytes()==before[n] for n in PRE),'exact reversal')
  git(tree,'apply','--whitespace=error',str(pf));need(all((tree/n).read_bytes()==after[n] for n in PRE),'exact reapplication')
 need({n for n in before if before[n]!=after[n]}==set(PRE),'only two changed paths')
 c=after[C].decode();old=before[C].decode()
 a='        let work = Task.detached';z='        let result = await withTaskCancellationHandler'
 need(c.split(a,1)[1].split(z,1)[0]==old.split(a,1)[1].split(z,1)[0],'actual late worker unchanged')
 need('lhs.title.utf8.elementsEqual(rhs.title.utf8)' in c and 'hasher.combine(Data(title.utf8))' in c and 'currentVolumes == volumes' in c and 'zip(currentVolumes, volumes).allSatisfy' in c,'exact title guards')
 need(after[A].decode()==before[A].decode().replace('passage.book == citation.title','passage.book.utf8.elementsEqual(citation.title.utf8)'),'only literal projection title')
 host={'CitationIdentity.swift':(c.split('    struct Snapshot {',1)[0]+'}\n').encode(),'CitationDecision.swift':before[D].decode().split('extension CollectionStore {',1)[0].encode(),'AtlasDisplayAction.swift':after[A].decode().split('// A projection of the atlas index.',1)[0].encode()}
 need({n:sha(b) for n,b in host.items()}==HOST,'exact extracted identity-only source closure')
 fixture=exact(root,DIR+'/'+FIXTURE,FIXTURE_SHA);return after,host,fixture,m.mapsha(after)
def swift_host(root,swiftc):
 _,host,fixture,_=load(root)
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);files=[]
  for n,b in {**host,FIXTURE:fixture}.items():
   q=p/n;q.write_bytes(b);files.append(str(q))
  exe=p/'probe';sp.run([swiftc,'-swift-version','5','-parse-as-library',*files,'-o',str(exe)],check=True,timeout=90)
  result=sp.check_output([str(exe)],timeout=20).decode().strip();need(result=='F04_LITERAL_TITLE_IDENTITY_ONLY_OK','exact real Swift marker');print(result)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--swiftc');a=p.parse_args()
 if a.swiftc:swift_host(a.repo,a.swiftc)
 else:print('F04_LITERAL_TITLE_SOURCE_ONLY_OK',load(a.repo)[3])
