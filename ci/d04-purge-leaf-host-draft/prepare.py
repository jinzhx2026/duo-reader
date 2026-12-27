"""Extract exact reviewed Swift helper/purge into isolated synthetic harness."""
import argparse,hashlib,json,os,re,runpy,stat,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
FREEZE='f9111e032d1734ff9175d69ae90ecb6b086a7171';TREE='058705dda895f79dec58fc388b2428ca6f88b626'
DIR='ci/d04-purge-leaf-draft'
PINS={'README.md':'d933e7d7328740f4d339a29c16e86eed2b2cf29fb8993498826535f02244fd8b','hashes.json':'d65b11cfb1cc47739f3eeceaeddd1dda6c9c9a4a79e4d1b018eda92ab72770f2','purge-leaf.patch':'a3556a9d0b707bf07cbf727803018bde075d7b2b5c84730055d5f78839055719','test_source.py':'3f35ef8aa217048407e28ee1c2625ffe7877a3d232117bbf83eb1875c28ff6ed'}
POST='9a1a747bd1221735fb979834fd43e5b08413cf274d51c97cf18adf8d99d89b2e'
COMBINED='9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba'
TEMPLATE='f97dfb3eb3d26f6bc7ae29c36f336c1a8c4a8283dd74a65e1b9a052bdd4758ec'
REGION='d24849fcfe65fe859a1f9536d5959c952e70cf711d8b3ead2a20e82046c88d89'
GENERATED='ae38e2d52f017c70cff3d432e58c4557f5a463d33ffd614b938954d638e94eda'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def regular(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'exact regular file');return p.read_bytes()
def exact(repo,n,h):
 p=repo/DIR/n;b=regular(p);need(sha(b)==h and b==git(repo,'show',FREEZE+':'+DIR+'/'+n)==git(repo,'show','HEAD:'+DIR+'/'+n),'exact frozen source '+n);return b
def extract_region(raw):
 t=raw.decode()
 start='    // Unlink only the selected directory entry. Never recurse into a\n'
 end='    func receive(_ urls: [URL]) {'
 a=t.index(start);z=t.index(end,a)
 need(t.count(start)==1 and t.count(end)==1,'unique exact anchors')
 region=t[a:z]
 need(region.count('private static func unlinkPurgeLeaf(')==1 and region.count('func purge(_ book: OwnedVolume) -> Bool {')==1,'exact helper and purge only')
 need(region.count('UserDefaults.standard.removeObject(forKey:')==3 and 'FileManager' not in region and 'Darwin.unlink' in region,'no source storage beyond explicitly substituted dependencies')
 return region.encode()
def source(repo):
 repo=Path(repo).resolve()
 need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',DIR)==git(repo,'ls-tree','-r',FREEZE,'--',DIR),'exact frozen source inventory')
 for n,h in PINS.items():exact(repo,n,h)
 # Execute only exact existing reconstruction preparation, not its tests.
 # Restore process argv and bytecode flag; caller working directory remains.
 path=repo/DIR/'test_source.py';argv=sys.argv[:];old=sys.dont_write_bytecode
 try:
  sys.argv=[str(path),str(repo)];sys.dont_write_bytecode=True
  scope=runpy.run_path(str(path),run_name='d04_purge_leaf_exact_source')
  _,_,new,combined,patch,hashes=scope['reconstruct']()
 finally:sys.argv[:]=argv;sys.dont_write_bytecode=old
 need(sha(new)==POST and sha(combined)==COMBINED and sha(patch)==PINS['purge-leaf.patch'] and json.loads(exact(repo,'hashes.json',PINS['hashes.json']))==hashes,'exact reconstructed source maps')
 a,b=extract_region(new),extract_region(combined);need(a==b,'actual36/D10 exact extracted region identity')
 template=regular(HERE/'PurgeHarness.swift.in');need(sha(template)==TEMPLATE,'exact synthetic fixture')
 marker=b'// EXACT_PURGE_REGION\n'
 need(template.count(marker)==1 and b'typealias UserDefaults = SyntheticDefaults' in template and b'Foundation.UserDefaults.standard' not in template,'exact synthetic dependency boundary')
 generated=template.replace(marker,a)
 facts=dict(actual36=POST,d10Combined=COMBINED,regionSHA256=sha(a),templateSHA256=sha(template),generatedSHA256=sha(generated),scope='exact-extracted-Swift-helper-and-purge-synthetic-index-and-key-probe')
 return facts,generated
def prepare(repo,out=None):
 facts,generated=source(repo)
 need(facts['regionSHA256']==REGION and facts['generatedSHA256']==GENERATED,'exact extraction drift')
 if out is not None:
  repo,out=Path(repo).resolve(),Path(out).resolve()
  need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint staging')
  os.umask(0o077);out.mkdir(mode=0o700)
  with (out/'PurgeHarness.swift').open('xb') as f:f.write(generated)
  need(sha(regular(out/'PurgeHarness.swift'))==GENERATED,'exact generated source')
 return facts
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 print(json.dumps(prepare(a.repo,a.out),sort_keys=True,separators=(',',':')))
