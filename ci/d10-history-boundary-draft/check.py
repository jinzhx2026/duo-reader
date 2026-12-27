"""One-path D10 catalog history boundary on actual compiled36; no product writes."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
DIR=Path(__file__).resolve().parent
PATH='DuoReader/CollectionStore.swift';PLAN='DuoReader/ArchiveRecoveryPlan.swift'
OLD='cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41'
NEW='d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6'
PLAN_SHA='e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f'
PATCH_SHA='5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168'
ACT='78e94919ff2500b96f36e271248faf99b0763621';ACT_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACT_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
RECIPE='f1a3c634fd5dc1916ee4752101e70877455eb17a';RECIPE_TREE='dd2592ec4d4fc1fff1e6c806ae14bb1088786100'
RECIPE_MAP='3304e1f18cef9161511df6362efb50b56ddfdf0320ee99ab963505a006c86583'
PINS={'ci/combined36-purge-filelist-draft/run.py':'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75','ci/consolidated-42-integration-draft/manifest.json':'b7b423c3c30486bc68a96bc35efd6d3538af48a593e9cfe2d17a4b830fdf4ca6'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,**({'umask':0o022} if a and a[0]=='apply' else {}))
def exact(repo,ref,p,h):
 file=repo/p;raw=file.read_bytes()
 need(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+p) and sha(raw)==h,'exact tracked pin '+p)
 return raw
def source(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for r,t in ((ACT,ACT_TREE),(RECIPE,RECIPE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact provenance tree');git(repo,'merge-base','--is-ancestor',r,ref)
 for p,h in PINS.items():exact(repo,ref,p,h)
 # Historical compile helpers derive their gate import path from Path.cwd().
 # Scope that existing exact loader to the explicitly supplied repo, then
 # restore caller state; no external PYTHONPATH or caller cwd requirement.
 cwd=Path.cwd();prior_path=sys.path[:]
 try:
  os.chdir(repo)
  p=repo/next(iter(PINS));spec=importlib.util.spec_from_file_location('d10_baseline',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  a=m.load(repo,ref);_,final=a[5].reconstruct(repo,ref)
 finally:
  os.chdir(cwd);sys.path[:]=prior_path
 before={n:sha(b) for n,b in final.items()}
 need(len(before)==36 and mapsha(before)==ACT_MAP and before[PATH]==OLD and before[PLAN]==PLAN_SHA,'exact actual 36 bytes')
 recipe=json.loads(exact(repo,ref,list(PINS)[1],PINS[list(PINS)[1]]));rmap=recipe['finalMap']
 need(len(rmap)==42 and mapsha(rmap)==RECIPE_MAP and rmap[PATH]==OLD and rmap[PLAN]==PLAN_SHA,'same dormant 42 preimage')
 return final,before,rmap
def guard_contract(old,new,plan):
 a=old.decode();b=new.decode();p=plan.decode()
 need('liveSet.count == live.count && binSet.count == archived.count &&' in p and 'liveSet.isDisjoint(with: binSet)' in p,'actual global history contract')
 load=b[b.index('    init() {',b.index('final class CollectionStore')):b.index('    nonisolated private static func prepareJacket')]
 guard=load.index('guard ArchiveRecoveryPlan.validHistory(decoded) else');accept=load.index('index = decoded');work=load.index('let existing = index.volumes')
 need(load.index('let decoded = try JSONDecoder().decode')<guard<accept<work and 'locked = true' in load[guard:accept] and 'return' in load[guard:accept] and 'defer { arrange(); syncPassages() }' in load,'invalid decoded catalog never published/worked')
 change=b[b.index('    @discardableResult func change('):b.index('    func url(_ volume:')]
 first=change.index('guard ArchiveRecoveryPlan.validHistory(index) else');edit=change.index('edit(&next)');second=change.index('guard ArchiveRecoveryPlan.validHistory(next) else');write=change.index('try JSONEncoder().encode(next).write(to: manifest, options: .atomic)');publish=change.index('index = next');trap=change.index('Dictionary(uniqueKeysWithValues:')
 need(first<edit<second<write<publish<trap and 'locked = true' in change[first:edit] and 'return false' in change[second:write] and 'locked = true' not in change[second:write],'guard existing and edited catalog before write; preserve healthy retry')
 need('guard ArchiveRecoveryPlan.validHistory(decoded)' not in a and 'guard ArchiveRecoveryPlan.validHistory(index) else' not in a and 'guard ArchiveRecoveryPlan.validHistory(next)' not in a,'prior exact missing gates')
 # Actual archive/restore/permanent-delete and all downstream source paths unchanged.
 for text in (a,b):need(text.count('    func archive(_ ids: Set<String>) -> Bool {')==1,'exact archive scope')
 need(a[a.index('    func url(_ volume:'):]==b[b.index('    func url(_ volume:'):],'archive/recover/purge/import/graph unchanged')
 return True
def reconstruct(repo,ref):
 final,before,recipe=source(repo,ref);old=final[PATH];p=DIR/'history-boundary.patch';need(sha(p.read_bytes())==PATCH_SHA,'exact new patch')
 with tempfile.TemporaryDirectory(prefix='d10-history-boundary-') as t:
  root=Path(t);f=root/PATH;f.parent.mkdir();f.write_bytes(old);f.chmod(0o644)
  names=git(root,'apply','--numstat','-z',str(p));need(names.split(b'\t',2)[2].rstrip(b'\0').decode()==PATH and names.count(b'\0')==1,'single exact product path')
  git(root,'apply','--check','--whitespace=error',str(p));git(root,'apply','--whitespace=error',str(p));new=f.read_bytes();need(sha(new)==NEW and stat.S_IMODE(f.stat().st_mode)==0o644,'exact postimage')
  git(root,'apply','--reverse','--check',str(p));git(root,'apply','--reverse',str(p));need(f.read_bytes()==old,'reverse exact prior')
  git(root,'apply','--whitespace=error',str(p));need(f.read_bytes()==new,'reapply exact')
 guard_contract(old,new,final[PLAN]);return old,new,final[PLAN],{**before,PATH:NEW},{**recipe,PATH:NEW}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--ref',required=True);a=p.parse_args()
 _,_,_,m,r=reconstruct(a.repo,a.ref);print('D10 HISTORY BOUNDARY SOURCE ONLY OK',mapsha(m),mapsha(r))
