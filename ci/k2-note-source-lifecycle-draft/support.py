"""Load exact frozen prior infrastructure; no native action at import."""
import hashlib,subprocess as sp,sys,types
from pathlib import Path
SRC='ci/k2-note-source-native-draft';REF='c8877e3076dea7746d17181b2850ea3c42a17a18';TREE='6d433af22d242356bb4146f2db32184dc152a72b'
PRIOR='ci/f02-f03-files-migration-native-draft';PREF='c65d541c4560e00668638d7ecf0400fb477ee9b2';PTREE='6a124852f76ad6f5be7002e2c74d3f12402c10f9'
PINS={'build.py':'a4e0a62559a7d925654c860536e7af6793df8f3f109c6ab6802cfd29a7228c84','bridge.py':'1a38764de67c8ad70b96013f34e9c8f881bfd9863a3cc7c451a5f1f613bf494d','lifecycle.py':'0bec9dbd9311e511bfcbf659928430e0eccf88d224f2369d19bf004bed3cfc47','replay.py':'1d79ebe47a62db1ce2595e32c381cdb2cf60aa14e45c167234ebf0f836de3852'}
FIX={'README.md':'075cad0d46fe6d02b3a627e96b7abff6140ed8a0023180add8f3ff708fa1eb1f','NoteRoute.swift.in':'8fa1b9330a06853fd9c94c49968621409bf9092146c5fba971604adedb63ae4c','contract.py':'d2f12d5417968736fd4e0a40f21a54013e291588b16978bd0df32e6ab6f3059a','prepare.py':'2b7d5fe797a29e671274fc17107fa948d4ce18c02907a9b9c656e38b48c44ee7','test_source.py':'be00f01df24a7612b448f454b73a1d41b9e801bb4905a21659a392c0f18d90bc'}
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';DONOR='com.jin.k2note.txtcourier'
CASE='DuoReaderUITests/K2NoteSourceTests/testMountedNoteOriginalInvalidRestore'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,path,pin,ref):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and raw==git(repo,'show',ref+':'+path)==git(repo,'show','HEAD:'+path),'exact frozen source '+path);return raw
def load(repo,folder,n,pin,ref,aliases=None):
 raw=exact(repo,folder+'/'+n,pin,ref);m=types.ModuleType('k2note_'+folder.rsplit('/',1)[-1]+'_'+n[:-3]);m.__file__=str(repo/folder/n)
 saved={k:sys.modules.get(k) for k in aliases or {}}
 try:
  sys.modules.update(aliases or {});exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  for k,v in saved.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return m
def modules(repo):
 repo=Path(repo).resolve()
 for ref,tree,folder in ((REF,TREE,SRC),(PREF,PTREE,PRIOR)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact frozen tree');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
  need(git(repo,'ls-tree','-r','HEAD','--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact unchanged source package')
 for n,h in FIX.items():exact(repo,SRC+'/'+n,h,REF)
 pre=load(repo,SRC,'prepare.py',FIX['prepare.py'],REF);contract=load(repo,SRC,'contract.py',FIX['contract.py'],REF)
 b=load(repo,PRIOR,'build.py',PINS['build.py'],PREF)
 h=load(repo,PRIOR,'bridge.py',PINS['bridge.py'],PREF,{'build':b})
 life=load(repo,PRIOR,'lifecycle.py',PINS['lifecycle.py'],PREF,{'build':b,'bridge':h})
 r=load(repo,PRIOR,'replay.py',PINS['replay.py'],PREF,{'build':b,'bridge':h,'lifecycle':life})
 oldpre,oldcontract,scope,v,metal,fl,audit,collector,host=b.modules(repo)
 return pre,contract,b,h,life,r,scope,v,metal,fl,audit,collector,host
def source(repo,mods):
 pre,_,_,_,_,_,scope,*_=mods
 formal=scope.source_rows(repo);rows=pre.render(repo)
 product={n:v for n,v in rows.items() if not n.startswith('Donor/')};donor={n.removeprefix('Donor/'):v for n,v in rows.items() if n.startswith('Donor/')}
 need(set(product)=={'DuoReader/StarAtlas.swift','DuoReader/PersonalShelf.swift','DuoReaderUITests/K2NoteSourceTests.swift'} and set(donor)=={'Courier.swift','project.yml'},'exact one K2 product patch and passive observer/test')
 return {**formal,**product},donor
def facts(repo,mods):
 product,donor=source(repo,mods);return dict(app={n:sha(v) for n,v in product.items()},donor={n:sha(v) for n,v in donor.items()})
def stage(repo,root,mods):
 repo,root=Path(repo).resolve(),Path(root).resolve();need(not root.exists() and not root.is_relative_to(repo) and not repo.is_relative_to(root),'fresh isolated build directory')
 product,donor=source(repo,mods)
 for name,rows in (('app',product),('donor',donor)):
  for n,raw in rows.items():
   p=root/name/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
 m=facts(repo,mods);mods[6].source_guard(root/'app',m['app']);donor_guard(root,m,mods[6]);return m
def donor_guard(root,m,scope):
 f=root/'donor';need({p.name for p in f.iterdir() if p.is_file() or p.is_symlink()}==set(m['donor']),'exact donor source inventory')
 need(all(sha(scope.regular(f/n))==h for n,h in m['donor'].items()),'exact donor source bytes')
