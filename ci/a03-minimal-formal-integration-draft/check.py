"""A03 exact formal-baseline five-path reversible candidate; never writes product."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,tempfile,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='023f2264b37a28e51e83250f1f50b46a5205f905bd049f38a90632acced12b01'
PATCH='a03-minimal-five-path.patch'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='26a01e2faa2836e9228d44a634b0fdc85d7fb3b9'
PRODUCTS={'DuoReader/ContinuousReader.swift','DuoReader/LeafReveal.swift','DuoReader/PaperTools.swift','DuoReader/ReaderLayout.swift','DuoReader/ReaderScreen.swift'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120,umask=0o022)
def regular(path):
 s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and path.resolve()==path,'unsafe regular source')
 return path.read_bytes()
def read_manifest(package=HERE):
 raw=regular(package/'manifest.json');need(sha(raw)==MANIFEST_SHA,'exact candidate manifest')
 m=json.loads(raw);need(m['version']=='A03-MINIMAL-FORMAL-INTEGRATION-1' and m['formalBase']==BASE and m['actualActivation']==ACT and m['sourceOnly'] is True and m['formalMerge'] is False and m['newNativeExecution'] is False and m['actualFoldBranchAccepted'] is False,'exact source-only boundary')
 need(set(m['pre'])==set(m['post'])==PRODUCTS,'exact five product paths')
 patch=regular(package/PATCH);need(len(patch)==m['patchBytes'] and sha(patch)==m['patchSHA'],'exact candidate patch')
 return m,patch
def disk_hashes(root,paths):
 return {n:sha(regular(root/n)) for n in paths}
def check(repo,ref,package=HERE):
 repo=Path(repo).resolve();package=Path(package).resolve();m,patch=read_manifest(package)
 need(re.fullmatch('[a-f0-9]{40}',ref) is not None and git(repo,'rev-parse',ref).decode().strip()==ref,'exact checkout ref')
 for commit,tree in ((BASE,m['formalTree']),(ACT,m['actualActivationTree'])):
  need(git(repo,'rev-parse',commit+'^{tree}').decode().strip()==tree,'exact formal/actual historical tree')
  git(repo,'merge-base','--is-ancestor',commit,ref)
 need(git(repo,'ls-tree',ref,'--',*m['formalScope'])==git(repo,'ls-tree',BASE,'--',*m['formalScope']),'formal product scope drift')
 need(not git(repo,'status','--porcelain','--untracked-files=all','--',*m['formalScope']),'dirty formal product scope')
 for n,h in m['actualPins'].items():
  raw=git(repo,'show',ACT+':'+n);need(sha(raw)==h and sha(git(repo,'show',ref+':'+n))==h and sha(regular(repo/n))==h,'exact actual supported source drift '+n)
 with tempfile.TemporaryDirectory(prefix='a03-five-path-audit-') as t:
  root=Path(t)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(repo),str(root)],check=True)
  git(root,'checkout','-q','--detach',BASE)
  need(disk_hashes(root,PRODUCTS)==m['pre'],'formal five preimages')
  need(not git(root,'status','--porcelain','--untracked-files=all'),'dirty isolated checkout')
  # Recreate exact actual three ordered product patches, excluding fixture.
  for n in m['patchOrder']:
   p=repo/n;git(root,'apply','--check','--whitespace=error',str(p));git(root,'apply','--whitespace=error',str(p))
  need(disk_hashes(root,PRODUCTS)==m['post'],'exact actual five postimages')
  need(set(git(root,'diff','--no-ext-diff','--name-only',BASE).decode().splitlines())==PRODUCTS,'exact five product scope')
  canonical=git(root,'diff','--binary','--no-ext-diff',BASE,'--',*sorted(PRODUCTS))
  need(canonical==patch,'exact integrated patch not manually reconstructed')
  # Three path-only is insufficient: PaperMargin initializer has the
  # availableWidth argument in actual fixed/continuous callers. Four paths
  # could compile but leave the separately edited actual StudyStage state
  # out of the tested five-source combination and cannot inherit its proof.
  fixed=(root/'DuoReader/ReaderScreen.swift').read_text();flow=(root/'DuoReader/ContinuousReader.swift').read_text();margin=(root/'DuoReader/PaperTools.swift').read_text()
  need('availableWidth: region.width' in fixed and 'availableWidth: region.width' in flow and 'var availableWidth: CGFloat = 88' in margin,'actual required PaperMargin API')
  oldmargin=git(root,'show',BASE+':DuoReader/PaperTools.swift').decode();oldlayout=git(root,'show',BASE+':DuoReader/ReaderLayout.swift').decode()
  need('var availableWidth: CGFloat' not in oldmargin and 'struct PaperToolRegion' not in oldlayout,'formal three-path prerequisite absent')
  need(m['pre']['DuoReader/LeafReveal.swift']!=m['post']['DuoReader/LeafReveal.swift'] and 'physicalPaneOnTrailing(second:' in (root/'DuoReader/LeafReveal.swift').read_text(),'exact actual five-file RTL comparison alignment preserved')
  # Reuse exact original simulator-only fixture and generated XCTest in
  # isolated scratch only; no change to its source/selector/assertions.
  fixture=repo/'ci/a03-geometry-native-draft/fixture.patch';window=root/'DuoReader/HingeBookWindow.swift'
  need(sha(regular(window))==m['actualFixtureOnlyHingeBookWindowPre'],'formal fixture-excluded source')
  git(root,'apply','--check','--whitespace=error',str(fixture));git(root,'apply','--whitespace=error',str(fixture))
  need(sha(regular(window))==m['actualFixtureOnlyHingeBookWindowPost'],'exact disposable original fixture')
  source=repo/'ci/a03-geometry-host-draft/capture.py';spec=importlib.util.spec_from_file_location('a03_exact_capture_source',source);capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
  generated=capture.generate((repo/'ci/a03-geometry-native-draft/A03GeometryTests.swift').read_text()).encode()
  need(sha(generated)==m['actualGeneratedTestSHA'] and capture.CASES['phone']==m['actualCase'],'exact historical generated test and selector')
  git(root,'apply','--reverse','--check',str(fixture));git(root,'apply','--reverse',str(fixture))
  need(sha(regular(window))==m['actualFixtureOnlyHingeBookWindowPre'],'test-only fixture restored')
  for n in reversed(m['patchOrder']):
   p=repo/n;git(root,'apply','--reverse','--check',str(p));git(root,'apply','--reverse',str(p))
  need(not git(root,'status','--porcelain','--untracked-files=all'),'ordered exact full reversal')
  candidate=package/PATCH;git(root,'apply','--check','--whitespace=error',str(candidate));git(root,'apply','--whitespace=error',str(candidate))
  need(disk_hashes(root,PRODUCTS)==m['post'] and set(git(root,'diff','--name-only',BASE).decode().splitlines())==PRODUCTS,'exact combined apply')
  git(root,'apply','--reverse','--check',str(candidate));git(root,'apply','--reverse',str(candidate))
  need(disk_hashes(root,PRODUCTS)==m['pre'] and not git(root,'status','--porcelain','--untracked-files=all'),'exact combined rollback')
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);a=p.parse_args();m=check(a.repo,a.ref)
 print('A03_MINIMAL_FORMAL_FIVE_PATH_SOURCE_ONLY_OK',m['patchSHA'])
