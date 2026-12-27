"""Exact two-product-path integration over unchanged formal source, no App compile."""
import difflib,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
V2='768fd688631335f88d94c93edb14aa2e116ff529';V2_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
V2_INVOKE='ci/f02-f03-host-execution-v2-draft/invoke.py';V2_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
ACTIVATION='0b9ce71593640b277b335b33a74f38ff71419ee7'
ACT_TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae'
WORKER='DuoReader/CollectionPassages.swift';INDEX='DuoReader/PassageIndex.swift'
PRE={WORKER:'766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9',INDEX:'5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'}
POST={WORKER:'b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174',INDEX:'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'}
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
SUPPORT={'DuoReader/ImportedBook.swift':'b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f','DuoReader/CollectionStore.swift':'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d','DuoReader/PassageSearchView.swift':'1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c','DuoReader/PersonalShelf.swift':'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89','DuoReader/AtlasBookDirectory.swift':'fe96957efa2f8a9d60bf0b54a40f4117357b1174b0b7c9ff7b431c523b7abefc','DuoReader/CitationReview.swift':'11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c','DuoReader/LibraryView.swift':'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1','project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82'}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a,repo=REPO,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=120,umask=0o022)
def exact(n,h,ref=BASE):
 p=REPO/n;b=p.read_bytes();assert p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h
 assert b==git('show',ref+':'+n)==git('show','HEAD:'+n);return b
def prepare():
 assert git('rev-parse',V2+'^{tree}').decode().strip()==V2_TREE
 git('merge-base','--is-ancestor',V2,'HEAD')
 assert git('rev-parse',ACTIVATION+'^{tree}').decode().strip()==ACT_TREE
 git('merge-base','--is-ancestor',ACTIVATION,'HEAD')
 assert git('show','-s','--format=%P',ACTIVATION).decode().strip()=='450ee51a9513b314f5f258800f0358cf60280361'
 assert git('show','-s','--format=%B',ACTIVATION).decode().strip()=='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
 assert git('diff-tree','--no-commit-id','--name-status','-r',ACTIVATION).decode().strip()=='A\t.github/workflows/duo-f02-f03-exact-host-regression-v2.yml'
 for n,h in TREES.items():
  assert git('rev-parse',BASE+':'+n).decode().strip()==h==git('rev-parse','HEAD:'+n).decode().strip()
 support={n:exact(n,h).decode() for n,h in SUPPORT.items()}
 old={n:exact(n,h) for n,h in PRE.items()}
 raw=exact(V2_INVOKE,V2_SHA,V2);p=REPO/V2_INVOKE
 spec=importlib.util.spec_from_file_location('exact_successful_host_source_preparation',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 # Only exact prior source preparation to reproduce successful product bytes.
 # Never invoke actual host binary, fixture, benchmark or workflow.
 with tempfile.TemporaryDirectory() as t:
  out=Path(t).resolve()/'source';facts=m.source(REPO,out)
  assert facts['combined']==POST
  new={n:(out/'f02'/Path(n).name).read_bytes() for n in POST}
  assert {n:sha(b) for n,b in new.items()}==POST
  assert all((out/'f03'/Path(n).name).read_bytes()==b for n,b in new.items())
 patch=''.join('diff --git a/'+n+' b/'+n+'\n'+''.join(difflib.unified_diff(old[n].decode().splitlines(True),new[n].decode().splitlines(True),'a/'+n,'b/'+n,n=3)) for n in PRE).encode()
 return old,new,support,patch
def apply(root,patch,reverse=False):
 scope=git('apply','--numstat','-z','-',repo=root,input=patch)
 assert {r.split(b'\t',2)[2].decode() for r in scope.split(b'\0') if r}==set(PRE)
 args=['apply','--whitespace=error',*(['--reverse'] if reverse else [])]
 git(*args,'--check','-',repo=root,input=patch);git(*args,'-',repo=root,input=patch)
 assert {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}==set(PRE)
 assert all(stat.S_IMODE((root/n).stat().st_mode)==0o644 for n in PRE)
 return {n:(root/n).read_bytes() for n in PRE}
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.old,cls.new,cls.support,cls.patch=prepare()
 def test_two_path_exact_reverse(self):
  self.assertEqual((HERE/'minimal-integration.patch').read_bytes(),self.patch)
  self.assertEqual(json.loads((HERE/'hashes.json').read_text()),dict(pre=PRE,post=POST,patchSHA256=sha(self.patch),formalTrees=TREES,support=SUPPORT))
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   for n,b in self.old.items():p=root/n;p.parent.mkdir(exist_ok=True);p.write_bytes(b);p.chmod(0o644)
   self.assertEqual(apply(root,self.patch),self.new);self.assertEqual(apply(root,self.patch,True),self.old);self.assertEqual(apply(root,self.patch),self.new)
 def test_real_parser_and_admission(self):
  parser=self.support['DuoReader/ImportedBook.swift'];store=self.support['DuoReader/CollectionStore.swift'];worker=self.new[WORKER].decode()
  self.assertIn('static func openSnapshot(_ bytes: Data, named url: URL) throws -> ImportedBook',parser)
  self.assertIn('try parse(url, size: bytes.count, snapshot: bytes)',parser)
  self.assertIn('Archive(data: snapshot, accessMode: .read)',parser)
  self.assertIn('let data = try snapshot ?? Data(contentsOf: url)',parser)
  self.assertIn('if ext == "docx"',parser)
  self.assertIn('ext == "txt" || ext == "epub"',worker)
  self.assertIn('item.file == item.id + ".txt" || item.file == item.id + ".epub"',store)
  self.assertEqual(worker.count('ImportedBook.openSnapshot(bytes, named: source.file).paragraphs'),2)
  self.assertNotIn('ImportedBook.open(source.file)',worker)
  self.assertIn('try await passageWorker.reconcile(root: root, books: next, force: force)',store)
  self.assertIn('try await passageWorker.search(phrase, root: root, sources: sources)',store)
  self.assertIn('try await passageWorker.original(match, source: source)',store)
  self.assertIn('passageTask?.cancel()',store)
  self.assertIn('passageSources == sources',store)
  self.assertIn('passageSources?[match.hit.book] == source',store)
  self.assertIn('exactVersion: 0.9.19',self.support['project.yml'])
  self.assertIn('- path: DuoReader',self.support['project.yml'])
 def test_unchanged_public_contract_and_retry(self):
  old,new=self.old[WORKER].decode(),self.new[WORKER].decode()
  for a,b in [('    struct Source:', '    // Process-local'),('    struct Match:', '    func search(')]:
   self.assertEqual(old.split(a,1)[1].split(b,1)[0],new.split(a,1)[1].split(b,1)[0])
  for marker in ('    func reconcile(','    func search(','    func original(','    static func database('):
   self.assertEqual(next(l for l in old.splitlines() if l.startswith(marker)),next(l for l in new.splitlines() if l.startswith(marker)))
  old,new=self.old[INDEX].decode(),self.new[INDEX].decode()
  self.assertEqual(old.split('    struct Hit:',1)[1].split('    enum Failure:',1)[0],new.split('    struct Hit:',1)[1].split('    enum Failure:',1)[0])
  self.assertIn('case invalidInput, database(String), termsMismatch',new)
  self.assertIn('func find(_ phrase: String, limit: Int = 100, books: Set<String>? = nil)',new)
  self.assertIn('func revisions() throws -> [String: String]',new)
  ui=self.support['DuoReader/PassageSearchView.swift']
  self.assertIn('store.retryPassages(); attempt += 1',ui)
  self.assertIn('有 \\(failed) 册暂时无法索引，结果可能不完整。',ui)
  self.assertIn('暂时无法读取索引。请检查文件与可用空间。',ui)
  self.assertIn('try await store.originalPassage(match)',ui)
if __name__=='__main__':
 if sys.argv[1:]==['--emit-reviewed']:
  _,_,_,p=prepare();(HERE/'minimal-integration.patch').write_bytes(p)
  (HERE/'hashes.json').write_text(json.dumps(dict(pre=PRE,post=POST,patchSHA256=sha(p),formalTrees=TREES,support=SUPPORT),sort_keys=True,indent=2)+'\n')
  print('minimal patch',sha(p))
 else:unittest.main()
