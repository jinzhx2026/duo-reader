"""Exact F03 index only old/new source preparation, never runs Swift."""
import argparse,hashlib,json,re,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
PRIOR='72f868968977bc55be64d1bd9c673a92572f928f';PRIOR_TREE='85cb74f41060fada64e6828f853d7e8dec7813ac'
FREEZE='884823e724411ba234260afd6239a97822f36786';TREE='5e0b257ebbf150dd719117544289867e0a13888c'
INDEX='DuoReader/PassageIndex.swift'
FORMAL='5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'
OLD='1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'
NEW='57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2'
PRIOR_PATCH='ci/f02-f03-minimal-integration-draft/minimal-integration.patch';PRIOR_SHA='cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45'
PATCH='ci/f03-position-domain-draft/position-domain.patch';PATCH_SHA='94db9af651fde9fed9b0543d81259a1d2def05101c75ddc445f837889fc4d2fc'
INPUTS={'PositionDomainCheck.swift':'6230e13ffceddf1188693fa128eaaca6c5960b700b04d37272cdb29c54eaf585','module.modulemap':'6822c400e32b349385458fd701eeb88b1fd95a0e46a46439ac7aea9ea8efaa7f','shim.h':'b052d8e561e942f97b503033ecd2eaa2b35213bdbf374983efe9e68eabdfc024'}
SOURCE_PACKAGE={'README.md':'4a099138b83a1f503f034d3266069c3303020be3413cd085684ea8d004e040ca','position-domain.patch':PATCH_SHA,'test_source.py':'b434e7271492d0e2e2c7b472e2ff40c646578c67cd947f6d84052160449a2c06'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def exact(repo,ref,source,path,h):
 a=git(repo,'show',source+':'+path);b=git(repo,'show',ref+':'+path)
 need(a==b and sha(a)==h,'exact tracked input '+path);return a
def apply(s,patch,reverse=False):
 parts=[p for p in patch.decode().split('diff --git ')[1:] if p.startswith('a/'+INDEX+' ')]
 need(len(parts)==1,'exact index patch path');s=s.decode()
 for h in re.split(r'^@@ [^\n]+\n',parts[0],flags=re.M)[1:]:
  a=''.join(l[1:] for l in h.splitlines(True) if l.startswith((' ','-')));b=''.join(l[1:] for l in h.splitlines(True) if l.startswith((' ','+')))
  if reverse:a,b=b,a
  need(s.count(a)==1,'exact hunk preimage');s=s.replace(a,b,1)
 return s.encode()
def source(repo,ref):
 repo=Path(repo).resolve()
 for r,t in ((PRIOR,PRIOR_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',r,ref)
 need(git(repo,'ls-tree','-r',FREEZE,'--','ci/f03-position-domain-draft')==git(repo,'ls-tree','-r',ref,'--','ci/f03-position-domain-draft'),'exact source package')
 for n,h in SOURCE_PACKAGE.items():exact(repo,ref,FREEZE,'ci/f03-position-domain-draft/'+n,h)
 formal=exact(repo,ref,BASE,INDEX,FORMAL);old=apply(formal,exact(repo,ref,PRIOR,PRIOR_PATCH,PRIOR_SHA))
 p=exact(repo,ref,FREEZE,PATCH,PATCH_SHA);new=apply(old,p)
 need(sha(old)==OLD and sha(new)==NEW and apply(new,p,True)==old,'exact selected source and inverse')
 need(p.count(b'diff --git ')==1 and old.count(b'import SQLite3')==new.count(b'import SQLite3')==1 and old.count(b'import Foundation')==new.count(b'import Foundation')==1,'actual standalone index')
 return old,new
def facts():return {'sourceFreeze':FREEZE,'legacy':OLD,'candidate':NEW,'fixtures':INPUTS,'scope':'full-exact-PassageIndex-only-not-CollectionPassages-or-app'}
def prepare(repo,ref,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint output')
 old,new=source(repo,ref);fixtures={}
 for n,h in INPUTS.items():
  p=HERE/n;raw=p.read_bytes();need(p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==h,'exact fixture/module source');fixtures[n]=raw
 out.mkdir(mode=0o700);module=out/'SQLite3';module.mkdir(mode=0o700)
 for n in ('module.modulemap','shim.h'):(module/n).write_bytes(fixtures[n])
 for n,b in (('legacy',old),('candidate',new)):
  folder=out/n;folder.mkdir(mode=0o700);(folder/'PassageIndex.swift').write_bytes(b);(folder/'PositionDomainCheck.swift').write_bytes(fixtures['PositionDomainCheck.swift'])
 return facts()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.repo,a.ref,a.out),sort_keys=True,separators=(',',':')))
