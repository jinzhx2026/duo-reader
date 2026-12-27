"""Exact independent A05+D01 same-path composition audit; no formal integration."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
DIR='ci/d01-a05-library-integration-draft';PRODUCT='DuoReader/LibraryView.swift'
PRIOR='ci/combined36-purge-filelist-draft/run.py';PRIOR_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
A05='ci/a05-system-restore-draft';D01='ci/d01-recent-layout-draft'
MANIFEST_SHA='56df71428955ba9801c1073456ae7e4d31fb73713af3e33d02fec23b66d490c0'
PATCH='combined-library-after36.patch'
FROZEN={
 A05:{
 'Fixture.swift.in':'e5e8fe77b082adac60e3b9c926d31617eda6ce1e2ff9eaf5c28e9d73427f1e4c',
 'README.md':'75867d161597c47e5a68fb020b4e958b16b1848bb922a7efd01e3f38acbc5347',
 'check.py':'91ad44a5332a4bc80da91b080e30ba8d6a73461d2de1e8e19c0d074dd4ee35cf',
 'manifest.json':'826d5a7425b90c9fba0c73fa88d2666d4c374c1d41e8b8e93195513c9cdd9029',
 'restore.patch':'87fd70767f09677ee5ffd92e892cb2dab99aeacfdf40ec0cae6c49ecd29b0412',
 'test_check.py':'4cb7886608441c7d22a1fa3d6f02ca59d659b1b288eb633777a9653378432410'},
 D01:{
 'Fixture.swift.in':'b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d',
 'README.md':'c8f3db1c5dbb22f9d047b41fc302ee76feb29a851eed02232f10dc2a1de9414a',
 'check.py':'c595549c007ced93bd151147adb174614802675e334907902982dd0eeaef88bb',
 'manifest.json':'c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24',
 'd01-visible-fallback-after36.patch':'b6a3e14ee1bd5af49171d559ea4cbcc84370aa74fa624b897b8d8a0a6407f5a0',
 'test_check.py':'7d0f7cd8ef2a011406f22815bb4e9fc0d9cc8ecd6d636924ba9af0862d5a840a'}
}
D_OLD=b'collection.racks.count > 4 && recentBooks.count >= 3';D_NEW=b'collection.racks.count > 4 && visibleBooks.count >= 3'
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def raw_exact(p,h):
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular '+str(p))
 b=p.read_bytes();need(sha(b)==h,'exact source bytes '+p.name);return b
def tracked(root,ref,n,h):
 b=raw_exact(root/n,h);need(git(root,'show',ref+':'+n)==b,'exact committed input '+n);return b
def module(root,ref,n,h,label):
 tracked(root,ref,n,h);spec=importlib.util.spec_from_file_location(label,root/n);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def ancestry(root,ref,c,t):
 git(root,'merge-base','--is-ancestor',c,ref);need(git(root,'rev-parse',c+'^{tree}').decode().strip()==t,'exact frozen source tree')
def apply_sequence(base,steps):
 """Apply/reverse only the exact LibraryView path in disposable tree."""
 outs=[]
 with tempfile.TemporaryDirectory(prefix='library-delta-check-') as td:
  root=Path(td).resolve();tree=root/'tree';target=tree/PRODUCT;target.parent.mkdir(parents=True);target.write_bytes(base);target.chmod(0o644)
  for i,(patch,reverse) in enumerate(steps):
   path=root/f'patch-{i}';path.write_bytes(patch)
   scope={v.split(b'\t',2)[2].decode() for v in git(tree,'apply','--numstat','-z',str(path)).split(b'\0') if v}
   need(scope=={PRODUCT},'combined candidate must remain one LibraryView path')
   flags=['--reverse'] if reverse else []
   git(tree,'apply','--check','--whitespace=error',*flags,str(path));git(tree,'apply','--whitespace=error',*flags,str(path))
   need(stat.S_IMODE(target.lstat().st_mode)==0o644 and {str(p.relative_to(tree)) for p in tree.rglob('*') if p.is_file() or p.is_symlink()}=={PRODUCT},'exact one regular output')
   outs.append(target.read_bytes())
 return outs
def semantic_union(base,a05,d01,merged,a,d,m):
 # Exact replacements in disjoint function regions, no manual resolution.
 for old,new in ((a.OLD_SHOWN,a.NEW_SHOWN),(a.OLD_RESTORE,a.NEW_RESTORE),(D_OLD,D_NEW)):
  need(base.count(old)==1 and merged.count(new)==1 and old not in merged,'exact independent predicate preserved')
 need(a05==base.replace(a.OLD_SHOWN,a.NEW_SHOWN).replace(a.OLD_RESTORE,a.NEW_RESTORE),'exact independent A05 postimage')
 need(d01==base.replace(D_OLD,D_NEW),'exact independent D01 postimage')
 need(merged==a05.replace(D_OLD,D_NEW)==d01.replace(a.OLD_SHOWN,a.NEW_SHOWN).replace(a.OLD_RESTORE,a.NEW_RESTORE),'collision-free exact semantic union')
 # The D01 width branch is within the plain volume row; the A05 restores
 # native gallery visibility/console fallback only. Verify actual call
 # nesting and unchanged focus action, not a modeled UI.
 text=merged.decode()
 volume=text[text.index('    private func volumes(width: CGFloat)'):text.index('    private func console(_ viewport: BookViewport')]
 console=text[text.index('    private func console(_ viewport: BookViewport'):text.index('    private var recentBooks:')]
 focus=text[text.index('    private var focusButton:'):text.index('    private func bookstoreButton')]
 need('let multiRecent = section == nil && collection.racks.count > 4 && visibleBooks.count >= 3' in volume and 'ForEach(visibleBooks, id: \\.element.storageKey)' in volume and 'viewport' not in volume and 'browsingOnly' not in volume,'D01 remains local read-only render predicate')
 need('if browsingOnly {\n                if !viewport.systemTools {\n                focusButton.glassOrb()' in console and '\n            } else {\n                VStack(spacing: 8)' in console and console.index('volumes(width: width')>console.index('\n            } else {\n                VStack(spacing: 8)'),'actual normal-only volumes and browse-only restore route')
 need('browsingOnly.toggle()' in focus and focus.encode() in base and focus.encode() in a05 and focus.encode() in d01,'focus action unchanged across compositions')
 need(sha(merged)==m['mergedImage'],'exact one merged postimage')
def fixtures(root,ref,a,d,ma,md,baseline_d,merged,store,support,layout,m):
 asnip=a.exact_expression(baseline_d,merged,support,ma)
 atemplate=tracked(root,ref,A05+'/Fixture.swift.in',FROZEN[A05]['Fixture.swift.in']).decode()
 for k,v in asnip.items():
  key='@@'+k.upper()+'@@';need(atemplate.count(key)==1,'A05 exact fixture extraction slot');atemplate=atemplate.replace(key,v)
 need('@@' not in atemplate and sha(atemplate.encode())==m['a05FixtureSHA'] and sha(layout)==ma['layoutSHA'],'actual independent A05 extraction unchanged on merged source')
 dsnip=d.extract(merged.decode(),store.decode(),md)
 dtemplate=tracked(root,ref,D01+'/Fixture.swift.in',FROZEN[D01]['Fixture.swift.in']).decode()
 for k,v in dsnip.items():
  key='@@'+k.upper()+'@@';need(dtemplate.count(key)==1,'D01 exact fixture extraction slot');dtemplate=dtemplate.replace(key,v.rstrip('\n'))
 need('@@' not in dtemplate and sha(dtemplate.encode())==m['d01FixtureSHA'],'actual independent D01 extraction unchanged on merged source')
 return {'a05':atemplate.encode(),'d01':dtemplate.encode(),'layout':layout}
def load(root,ref):
 root=Path(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact ref')
 m=json.loads(raw_exact(HERE/'manifest.json',MANIFEST_SHA));need(m['version']=='D01-A05-LIBRARY-36-1' and m['product']==PRODUCT and len(m['oldMap'])==len(m['newMap'])==36 and set(m['oldMap'])==set(m['newMap']) and mapsha(m['oldMap'])==m['oldMapSHA'] and mapsha(m['newMap'])==m['newMapSHA'] and {k for k in m['oldMap'] if m['oldMap'][k]!=m['newMap'][k]}=={PRODUCT},'exact same36 union scope')
 ancestry(root,ref,m['anchor'],m['tree']);ancestry(root,ref,m['a05Freeze'],m['a05Tree']);ancestry(root,ref,m['d01Freeze'],m['d01Tree'])
 for folder,commit in ((A05,m['a05Freeze']),(D01,m['d01Freeze'])):
  need(git(root,'ls-tree','-r',ref,'--',folder)==git(root,'ls-tree','-r',commit,'--',folder),'exact independent frozen folder')
  need(set(git(root,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines())=={folder+'/'+n for n in FROZEN[folder]},'exact frozen input inventory')
  for n,h in FROZEN[folder].items():need(tracked(root,ref,folder+'/'+n,h)==git(root,'show',commit+':'+folder+'/'+n),'exact previously frozen source')
 prior=module(root,ref,PRIOR,PRIOR_SHA,'combined_library_prior')
 a=module(root,ref,A05+'/check.py',FROZEN[A05]['check.py'],'actual_independent_a05')
 d=module(root,ref,D01+'/check.py',FROZEN[D01]['check.py'],'actual_independent_d01')
 # Both pre-existing independent source validators must pass separately.
 ma,ia,fa,fixtureA,layout=a.load(root,ref);md,id,fd,fixtureD=d.load(root,ref)
 need(ma['oldMap']==md['previousMap']==m['oldMap'] and ma['newMapSHA']==m['a05MapSHA'] and md['newMapSHA']==m['d01MapSHA'] and ia==id and sha(fixtureA)==m['a05FixtureSHA'] and sha(fixtureD)==m['d01FixtureSHA'],'actual independent source boundaries')
 import os
 oldcwd=Path.cwd()
 try:
  os.chdir(root);_,_,_,_,_,follow,_,oldmap,_,_,_=prior.load(root,ref);initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
 finally:os.chdir(oldcwd)
 need(initial==ia==id and oldmap==m['oldMap'] and {k:sha(b) for k,b in final.items()}==m['oldMap'],'actual common36 preimage')
 base=final[PRODUCT];a05=fa[PRODUCT];d01=fd[PRODUCT]
 need(sha(a05)==m['a05Image'] and sha(d01)==m['d01Image'],'exact independent postimages')
 need(all(fa[n]==fd[n]==final[n] for n in final if n!=PRODUCT),'other35 exact across both independent candidates')
 pA=tracked(root,ref,A05+'/restore.patch',FROZEN[A05]['restore.patch']);pD=tracked(root,ref,D01+'/d01-visible-fallback-after36.patch',FROZEN[D01]['d01-visible-fallback-after36.patch']);pM=raw_exact(HERE/PATCH,m['patchSHA'])
 a_first=apply_sequence(base,[(pA,False),(pD,False),(pD,True),(pA,True)])
 d_first=apply_sequence(base,[(pD,False),(pA,False),(pA,True),(pD,True)])
 combined=apply_sequence(base,[(pM,False),(pM,True)])
 merged=combined[0];need(a_first==[a05,merged,a05,base] and d_first==[d01,merged,d01,base] and combined==[merged,base],'both forward orders and both reverse routes exact')
 semantic_union(base,a05,d01,merged,a,d,m)
 support=tracked(root,ref,ma['support'],ma['supportSHA']);fx=fixtures(root,ref,a,d,ma,md,d01,merged,final['DuoReader/CollectionStore.swift'],support,layout,m)
 need(fx['a05']==fixtureA and fx['d01']==fixtureD,'both actual fixture bytes identical')
 final[PRODUCT]=merged;need({n:sha(b) for n,b in final.items()}==m['newMap'],'exact merged same36 map')
 return m,initial,final,dict(base=base,a05=a05,d01=d01,merged=merged,fixtures=fx,modules=(a,d))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args();m,i,f,b=load(a.repo,a.ref)
 if a.out:
  out=a.out.resolve();need(not out.is_relative_to(a.repo.resolve()),'source candidate output outside repository')
  with out.open('xb') as g:g.write(b['merged'])
 print('D01_A05_LIBRARY_EXACT_COMPOSITION_SOURCE_ONLY_OK',m['newMapSHA'],m['mergedImage'],sha(b['fixtures']['a05']),sha(b['fixtures']['d01']),flush=True)
