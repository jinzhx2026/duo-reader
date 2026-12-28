"""Exact F05 sibling title guard over independently composed38; no UI/native."""
import argparse,hashlib,importlib.util,json,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/f05-sibling-title-draft';OLD='ci/e05-f05-composition-draft/check.py';OLD_SHA='4f9dda175175c54696247116498197f315baae0877fc1afb1def40d17216526a'
FREEZE='9347fc952829bc1a414d209da03b7a67b6cb7435';TREE='13560ec1748ad806d40bc9d1061ea66d18d8e7f1'
HELPER='DuoReader/AtlasTopicSourceRoute.swift';PRE='e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2';POST='0a5e0ebfb5c8f9edd4057a8ac9d2924691f4360ce1868f59bdb8962210fa2fd9'
PATCH_SHA='a38db0494cacb9842534e3955c54fe4ffd37851583cad7de3b3741c0dd685d77';FIXTURE='SiblingTitleTests.swift';FIXTURE_SHA='1242767ce80302b60c6dd84036505542955514913624717a8ee14e83dbf64ab9'
OLD_MAP='befde8e943323664f82f98db274db8d03b45637ef175266a3ff71ba12a399717';NEW_MAP='473d5323096eb41da5c703ae63ecbf718a05decef54644dd805c1f3e8d89ce63'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,ref,n,h):
 p=root/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(root,'show',ref+':'+n),'exact tracked source '+n);return raw
def load(root,ref):
 root=Path(root).resolve();need(git(root,'rev-parse','HEAD').decode().strip()==ref and git(root,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact official source');git(root,'merge-base','--is-ancestor',FREEZE,ref)
 raw=exact(root,ref,OLD,OLD_SHA);need(raw==git(root,'show',FREEZE+':'+OLD),'exact frozen checker')
 spec=importlib.util.spec_from_file_location('f05_composition_exact',root/OLD);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 old,initial,final,host,_=m.load(root,ref)
 need(len(final)==38 and old['newMapSHA']==OLD_MAP and mapsha(m.hashes(final))==OLD_MAP and sha(final[HELPER])==PRE,'exact independent composed38')
 before=final[HELPER];patch=exact(root,ref,DIR+'/same-key-title.patch',PATCH_SHA)
 after=m.apply_chain({HELPER:before},[(patch,(HELPER,),{HELPER:POST})])[HELPER]
 a='              current.sources[offset].book.utf8.elementsEqual(choice.bookTitle.utf8) else { return nil }'
 b='''              current.sources[offset].book.utf8.elementsEqual(choice.bookTitle.utf8),
              // A refreshed sibling cannot contradict the chosen storage-key
              // identity, even if the exact selected row retained its title.
              !current.sources.contains(where: {
                  $0.address.book == address.book && !$0.book.utf8.elementsEqual(choice.bookTitle.utf8)
              }) else { return nil }'''
 need(before.decode().count(a)==1 and after.decode()==before.decode().replace(a,b,1),'only selected same-key conflict guard')
 final[HELPER]=after;host[HELPER]=after
 need(mapsha(m.hashes(final))==NEW_MAP and {n for n,h in m.hashes(final).items() if h!=old['newMap'][n]}=={HELPER},'exact scope')
 fixture=exact(root,ref,DIR+'/'+FIXTURE,FIXTURE_SHA)
 return final,host,fixture
def host(root,ref,swiftc):
 final,sources,fixture=load(root,ref)
 with tempfile.TemporaryDirectory(prefix='f05-sibling-pure-') as folder:
  d=Path(folder);files=[]
  for n,b in {**sources,FIXTURE:fixture}.items():
   p=d/Path(n).name;p.write_bytes(b);files.append(str(p))
  exe=d/'probe';sp.run([swiftc,'-swift-version','5','-parse-as-library',*files,'-o',str(exe)],check=True,timeout=180)
  result=sp.check_output([str(exe)],timeout=30).decode().strip();need(result=='F05_SAME_KEY_SIBLING_TITLE_ONLY_OK','actual Swift marker');print(result)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--swiftc');a=p.parse_args()
 if a.swiftc:host(a.repo,a.ref,a.swiftc)
 else:load(a.repo,a.ref);print('F05_SAME_KEY_SIBLING_TITLE_SOURCE_ONLY_OK',NEW_MAP)
