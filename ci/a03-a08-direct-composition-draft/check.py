"""Exact ordered formal A03 geometry + A08 direct notes action, no product merge."""
import argparse,hashlib,json,difflib,re,stat,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
MANIFEST='288fa7b7731c21247aa0932dce0e429971e47228b09ce30b75a7102de6d4cb23'
A03_PATCH='ci/a03-minimal-formal-integration-draft/a03-minimal-five-path.patch'
A08_PATCH='ci/a08-direct-entry-draft/direct-note-entry.patch'
READER='DuoReader/ReaderScreen.swift';NOTE='DuoReader/ReadingNote.swift'
PATHS={'DuoReader/ContinuousReader.swift','DuoReader/LeafReveal.swift','DuoReader/PaperTools.swift','DuoReader/ReaderLayout.swift',READER}
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
ANCHOR='    @ViewBuilder private func readingActions(_ window: ReadingWindow) -> some View {\n'
OLD='                dockItem("note.text", "笔记") { enter(.notes) }\n'
NEW=OLD.replace('enter(.notes)','enterComparisonNotes()')
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def regular(p):
 s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'exact regular source');return p.read_bytes()
def exact(repo,ref,p,digest):
 raw=regular(repo/p);need(sha(raw)==digest==sha(git(repo,'show',ref+':'+p)),'exact frozen bytes '+p);return raw
def patch(before,after):
 need(set(before)==set(after)==PATHS,'exact five source inventory')
 return ''.join('diff --git a/'+n+' b/'+n+'\n'+''.join(difflib.unified_diff(before[n].decode().splitlines(True),after[n].decode().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in sorted(before) if before[n]!=after[n]).encode()
def direct_helper(raw,pin):
 add=[x[1:] for x in raw.decode().splitlines(True) if x.startswith('+') and not x.startswith('+++')]
 cut=[i for i,x in enumerate(add) if 'dockItem(' in x];need(len(cut)==1 and add[cut[0]]==NEW,'exact original A08 action')
 helper=''.join(add[:cut[0]])
 need(sha(helper.encode())==pin and helper.startswith('    // The dedicated notes entry') and helper.endswith('    }\n\n'),'exact original A08 helper')
 return helper
def rebase(a03,helper):
 need(a03.count(ANCHOR)==a03.count(OLD)==1 and helper not in a03,'exact A03 comparison context')
 result=a03.replace(ANCHOR,helper+ANCHOR).replace(OLD,NEW)
 need(result.count(helper)==result.count(NEW)==1 and result.replace(helper,'').replace(NEW,OLD)==a03,'exact single action inverse')
 return result
def hashes(root):return {n:sha(regular(root/n)) for n in PATHS}
def paths(root,p):return {x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',str(p)).split(b'\0') if x}
def apply(root,p,reverse=False):
 flag=['--reverse'] if reverse else []
 git(root,'apply',*flag,'--check','--whitespace=error',str(p));git(root,'apply',*flag,'--whitespace=error',str(p))
def check(repo,ref):
 repo=Path(repo).resolve();raw=regular(HERE/'manifest.json');need(sha(raw)==MANIFEST,'exact composition manifest');m=json.loads(raw)
 need(m['version']=='A03-A08-DIRECT-FORMAL-COMPOSITION-1' and m['sourceOnly'] is True and all(m[k] is False for k in ('actualCombinedCompile','actualCombinedUI','formalMerge','staleGuardIncluded','e04Included')) and m['a03FoldUnexecuted'] is True,'explicit scope')
 need(set(m['pre'])==set(m['a03Post'])==set(m['post'])==PATHS,'exact five paths')
 need(re.fullmatch('[0-9a-f]{40}',ref) and git(repo,'rev-parse',ref).decode().strip()==ref,'exact source ref')
 for r,t in ((m['formalBase'],m['formalTree']),(m['a03Freeze'],m['a03Tree']),(m['a08Freeze'],m['a08Tree'])):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact official prior tree');git(repo,'merge-base','--is-ancestor',r,ref)
 need(git(repo,'ls-tree',ref,'--',*SCOPE)==git(repo,'ls-tree',m['formalBase'],'--',*SCOPE),'formal product unchanged')
 a03=exact(repo,ref,A03_PATCH,m['a03PatchSHA']);need(a03==git(repo,'show',m['a03Freeze']+':'+A03_PATCH),'exact A03 patch')
 a08=exact(repo,ref,A08_PATCH,m['a08PatchSHA']);need(a08==git(repo,'show',m['a08Freeze']+':'+A08_PATCH),'exact A08 direct patch')
 helper=direct_helper(a08,m['a08HelperSHA'])
 direct=regular(HERE/'a08-rebased-after-a03.patch');full=regular(HERE/'formal-five-path-composition.patch')
 need(sha(direct)==m['directRebaseSHA'] and sha(full)==m['compositionSHA'],'exact distinct source patches')
 note=git(repo,'show',m['formalBase']+':'+NOTE);need(sha(note)==m['readingNoteSHA']==sha(git(repo,'show',ref+':'+NOTE))==sha(regular(repo/NOTE)),'ReadingNote / E04 excluded')
 with tempfile.TemporaryDirectory(prefix='a03-a08-formal-') as d:
  t=Path(d).resolve();root=t/'src';(root/'DuoReader').mkdir(parents=True)
  before={n:git(repo,'show',m['formalBase']+':'+n) for n in PATHS}
  for n,b in before.items():(root/n).write_bytes(b)
  (root/NOTE).write_bytes(note);need(hashes(root)==m['pre'],'exact formal five preimages')
  p03=t/'a03.patch';p03.write_bytes(a03);need(paths(root,p03)==PATHS,'exact A03 five paths');apply(root,p03)
  need(hashes(root)==m['a03Post'],'exact A03 five postimages')
  mid={n:regular(root/n) for n in PATHS};p08=t/'a08-original.patch';p08.write_bytes(a08)
  need(sp.run(['git','-C',str(root),'apply','--check','--whitespace=error',str(p08)],capture_output=True).returncode!=0,'actual original direct patch requires narrow ordered rebase')
  want={**mid,READER:rebase(mid[READER].decode(),helper).encode()}
  need({n:sha(v) for n,v in want.items()}==m['post'],'exact narrow ordered postimages')
  need(direct==patch(mid,want) and full==patch(before,want),'deterministic canonical exact composition bytes')
  pd=t/'direct.patch';pd.write_bytes(direct);need(paths(root,pd)=={READER},'only A08 action path')
  apply(root,pd);need(hashes(root)==m['post'] and regular(root/NOTE)==note,'exact combined product; ReadingNote untouched')
  apply(root,pd,True);need(hashes(root)==m['a03Post'],'direct inverse restores actual A03 candidate')
  apply(root,p03,True);need(hashes(root)==m['pre'],'A03 inverse restores formal product')
  p=t/'full.patch';p.write_bytes(full);need(paths(root,p)==PATHS,'exact full five scope');apply(root,p)
  need(hashes(root)==m['post'] and regular(root/NOTE)==note,'full patch matches ordered composite')
  apply(root,p,True);need(hashes(root)==m['pre'] and regular(root/NOTE)==note,'full inverse restores all formal source')
  need({str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}==PATHS|{NOTE},'exact no added product files')
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);x=p.parse_args();r=check(x.repo,x.ref);print('A03_A08_DIRECT_FORMAL_COMPOSITION_SOURCE_ONLY_OK',r['compositionSHA'])
