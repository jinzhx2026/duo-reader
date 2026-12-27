"""Exact actual36/D10 reversible source and disposable POSIX leaf tests; no Swift."""
import difflib,errno,hashlib,importlib.util,json,os,shutil,stat,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
PATH='DuoReader/CollectionStore.swift'
D10='ci/d10-history-boundary-draft/check.py'
D10_PATCH='ci/d10-history-boundary-draft/history-boundary.patch'
FREEZE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';TREE='8d56ac14549d661157cc9c097b18ba10463f800d'
D10_SHA='00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50'
D10_PATCH_SHA='5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168'
OLD='cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41'
D10_OLD='d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6'
OLD_BODY='''        do {
            if FileManager.default.fileExists(atPath: url(book).path) {
                try FileManager.default.removeItem(at: url(book))
            }
        } catch {
            if change({ $0.removed = prior }) { message = "未能删除本机文件，请重试。" }
            return false
        }
        try? FileManager.default.removeItem(at: book.jacketURL)
'''
NEW_BODY='''        guard Self.unlinkPurgeLeaf(url(book)) else {
            if change({ $0.removed = prior }) { message = "未能删除本机文件，请重试。" }
            return false
        }
        _ = Self.unlinkPurgeLeaf(book.jacketURL)
'''
HELPER='''    // Unlink only the selected directory entry. Never recurse into a
    // malformed directory or follow a symlink to another book's bytes.
    private static func unlinkPurgeLeaf(_ file: URL) -> Bool {
        file.withUnsafeFileSystemRepresentation { path -> Bool in
            guard let path else { return false }
            if Darwin.unlink(path) == 0 { return true }
            return errno == ENOENT
        }
    }

'''
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a,repo=REPO,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=120,umask=0o022)
def replace_once(s,a,b):assert s.count(a)==1;return s.replace(a,b,1)
def transform(old):
 t=old.decode()
 t=replace_once(t,'import CryptoKit\n','import CryptoKit\nimport Darwin\n')
 t=replace_once(t,'    func purge(_ book: OwnedVolume) -> Bool {\n',HELPER+'    func purge(_ book: OwnedVolume) -> Bool {\n')
 t=replace_once(t,OLD_BODY,NEW_BODY)
 return t.encode()
def reconstruct():
 assert git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE
 ref=git('rev-parse','HEAD').decode().strip()
 for n,h in ((D10,D10_SHA),(D10_PATCH,D10_PATCH_SHA)):
  b=(REPO/n).read_bytes()
  assert sha(b)==h and b==git('show',FREEZE+':'+n)==git('show',ref+':'+n)
 p=REPO/D10;spec=importlib.util.spec_from_file_location('exact_d10_purge_preimage',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 old,d10,plan,map36,map42=m.reconstruct(REPO,ref)
 assert sha(old)==OLD and sha(d10)==D10_OLD
 new,combined=transform(old),transform(d10)
 patch=('diff --git a/'+PATH+' b/'+PATH+'\n'+''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),'a/'+PATH,'b/'+PATH,n=3))).encode()
 hashes=dict(old=OLD,new=sha(new),d10=D10_OLD,combined=sha(combined),patch=sha(patch),
             actual36Map=m.mapsha({**map36,PATH:sha(new)}),d10Combined36Map=m.mapsha({**map36,PATH:sha(combined)}),
             d10Combined42Map=m.mapsha({**map42,PATH:sha(combined)}))
 return old,d10,new,combined,patch,hashes
def apply(root,patch,reverse=False):
 scope=git('apply','--numstat','-z','-',repo=root,input=patch)
 assert {r.split(b'\t',2)[2].decode() for r in scope.split(b'\0') if r}=={PATH}
 args=['apply','--whitespace=error',*(['--reverse'] if reverse else [])]
 git(*args,'--check','-',repo=root,input=patch);git(*args,'-',repo=root,input=patch)
 p=root/PATH
 assert stat.S_IMODE(p.stat().st_mode)==0o644 and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_file() or x.is_symlink()}=={PATH}
 return p.read_bytes()
def unlink_leaf(path):
 # Actual POSIX call on synthetic scratch. Projection of Swift errno gate only.
 try:os.unlink(path);return True
 except OSError as e:return e.errno==errno.ENOENT
def purge_projection(catalog,keys,a,original,jacket):
 # Model of exact existing manifest-first/rollback/key sequence, not Swift or persistence execution.
 prior=list(catalog);catalog[:]=[k for k in prior if k!=a]
 if not unlink_leaf(original):catalog[:]=prior;return False
 unlink_leaf(jacket)
 for suffix in ('','.paragraph','.pdf-v1'):keys.pop(a+suffix,None)
 return True
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.old,cls.d10,cls.new,cls.combined,cls.patch,cls.hashes=reconstruct()
 def test_exact_patch_and_both_orders_reverse(self):
  assert (HERE/'purge-leaf.patch').read_bytes()==self.patch
  self.assertEqual(json.loads((HERE/'hashes.json').read_text()),self.hashes)
  d10=(REPO/D10_PATCH).read_bytes()
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);p=root/PATH;p.parent.mkdir();p.write_bytes(self.old);p.chmod(0o644)
   self.assertEqual(apply(root,self.patch),self.new)
   self.assertEqual(apply(root,d10),self.combined)
   self.assertEqual(apply(root,d10,True),self.new)
   self.assertEqual(apply(root,self.patch,True),self.old)
   self.assertEqual(apply(root,d10),self.d10)
   self.assertEqual(apply(root,self.patch),self.combined)
   self.assertEqual(apply(root,self.patch,True),self.d10)
   self.assertEqual(apply(root,d10,True),self.old)
 def test_exact_scope_and_existing_transaction(self):
  for old,new in ((self.old,self.new),(self.d10,self.combined)):
   a,b=old.decode(),new.decode()
   self.assertEqual(b.replace(HELPER,'',1).replace('import Darwin\n','',1).replace(NEW_BODY,OLD_BODY,1),a)
   purge=b.split('    func purge(',1)[1].split('    func receive(',1)[0]
   pos=[purge.index(s) for s in ('let prior = index.bin','guard change({ $0.removed = prior.filter','guard Self.unlinkPurgeLeaf(url(book))','if change({ $0.removed = prior })','_ = Self.unlinkPurgeLeaf(book.jacketURL)','UserDefaults.standard.removeObject(forKey: book.storageKey + ".paragraph")','UserDefaults.standard.removeObject(forKey: book.storageKey + ".pdf-v1")','UserDefaults.standard.removeObject(forKey: book.storageKey)','return true')]
   self.assertEqual(pos,sorted(pos))
   self.assertNotIn('removeItem',purge);self.assertNotIn('fileExists',purge)
   self.assertIn('if Darwin.unlink(path) == 0 { return true }\n            return errno == ENOENT',b)
   self.assertIn('!index.volumes.contains(where: { $0.id == book.id })',purge)
 def test_old_directory_and_dangling_projection(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);a=root/'a.txt';a.mkdir();child=a/'other-book-sentinel.txt';child.write_bytes(b'synthetic B')
   # Foundation removeItem is recursive on a directory; this is disposable POSIX projection.
   self.assertTrue(a.exists());shutil.rmtree(a);self.assertFalse(child.exists())
   target=root/'missing-target';a.symlink_to(target);self.assertFalse(a.exists());self.assertTrue(a.is_symlink())
   # Old existence predicate skipped deletion and would report success.
   if a.exists():a.unlink()
   self.assertTrue(a.is_symlink())
 def test_actual_posix_leaf_directory_regular_missing_and_links(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);a=root/'a.txt';b=root/'b.txt';b.write_bytes(b'untouched synthetic B')
   a.mkdir();child=a/'keep-B-sentinel';child.write_bytes(b'other synthetic bytes')
   self.assertFalse(unlink_leaf(a));self.assertTrue(a.is_dir());self.assertEqual(child.read_bytes(),b'other synthetic bytes')
   child.unlink();a.rmdir()
   a.write_bytes(b'synthetic A');self.assertTrue(unlink_leaf(a));self.assertFalse(os.path.lexists(a))
   self.assertTrue(unlink_leaf(a));self.assertFalse(os.path.lexists(a))
   a.symlink_to(root/'absent');self.assertFalse(a.exists());self.assertTrue(unlink_leaf(a));self.assertFalse(os.path.lexists(a))
   a.symlink_to(b);self.assertTrue(unlink_leaf(a));self.assertFalse(os.path.lexists(a));self.assertEqual(b.read_bytes(),b'untouched synthetic B')
 def test_selected_model_rollback_keys_and_cache_leaf_scope(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);a=root/'a.txt';b=root/'b.txt';j=root/'a.jpg';b.write_bytes(b'B original')
   a.mkdir();(a/'sentinel').write_bytes(b'B child');j.mkdir();(j/'sentinel').write_bytes(b'B cache child')
   catalog=['owned.A','owned.B'];keys={k+s:k+s for k in catalog for s in ('','.paragraph','.pdf-v1')};prior=keys.copy()
   self.assertFalse(purge_projection(catalog,keys,'owned.A',a,j))
   self.assertEqual(catalog,['owned.A','owned.B']);self.assertEqual(keys,prior)
   self.assertEqual((a/'sentinel').read_bytes(),b'B child');self.assertEqual((j/'sentinel').read_bytes(),b'B cache child')
   (a/'sentinel').unlink();a.rmdir();a.write_bytes(b'A original')
   self.assertTrue(purge_projection(catalog,keys,'owned.A',a,j))
   self.assertEqual(catalog,['owned.B']);self.assertEqual(keys,{k:v for k,v in prior.items() if k.startswith('owned.B')})
   self.assertFalse(a.exists());self.assertEqual(b.read_bytes(),b'B original');self.assertEqual((j/'sentinel').read_bytes(),b'B cache child')
if __name__=='__main__':
 if sys.argv[1:]==['--emit-reviewed']:
  _,_,_,_,p,h=reconstruct();(HERE/'purge-leaf.patch').write_bytes(p);(HERE/'hashes.json').write_text(json.dumps(h,sort_keys=True,indent=2)+'\n');print(json.dumps(h,sort_keys=True))
 else:unittest.main()
