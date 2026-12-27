"""Exact four selected product postimages over actual36, isolated full compile scope."""
import argparse,hashlib,json,os,re,subprocess as sp,sys,types
from pathlib import Path
FOLDER='ci/combined36-f02-f03-e06-d06-compile-draft'
PREVIOUS='ci/f02-f03-minimal-app-compile-v2-draft'
ROOT=Path(__file__).resolve().parents[2]
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
OLD_RUN='ci/combined36-purge-filelist-draft/run.py';OLD_RUN_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
OLD_SCOPE=PREVIOUS+'/scope.py';OLD_SCOPE_SHA='45e4cff3ffc1910035430fa915436092059aa1de1117aab963483328ccee6a0a'
HOST='ci/f02-f03-host-execution-v2-draft/invoke.py';HOST_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
E='ci/e06-chapter-exact-identity-draft/ChapterSuggestions.swift'
D='ci/d06-current-authorization-draft/authorization-projection.patch'
D_SHA='819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631'
COMPOSITE='ci/f02-f03-minimal-integration-draft/minimal-integration.patch';COMPOSITE_SHA='cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45'
MANIFEST='ci/e07-citation-character-boundary-draft/manifest.json';MANIFEST_SHA='fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0'
WORKER='DuoReader/CollectionPassages.swift';INDEX='DuoReader/PassageIndex.swift';CHAPTER='DuoReader/ChapterSuggestions.swift';POLICY='DuoReader/SourcePolicy.swift'
PRE={WORKER:'6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0',INDEX:'96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e',CHAPTER:'6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715',POLICY:'e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae'}
POST={WORKER:'b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174',INDEX:'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a',CHAPTER:'c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054',POLICY:'f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'}
LEGACY={WORKER:'37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68',INDEX:'8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d'}
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
NEW_MAP='7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542'
OLD_FULL='b0f17324b5c71dc1151764cf070f6a038559bbeb252288b21c896f708ca93708'
NEW_FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f'
COUNTS={'DuoReader':82,'BookShare':2,'DuoReaderUITests':16}
SUPPORT={'DuoReader/ImportedBook.swift':'160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03','DuoReader/CollectionStore.swift':'cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41','DuoReader/LibraryView.swift':'dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc','DuoReader/PersonalShelf.swift':'088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059'}
PLISTS={'Config/Reader.plist':'eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4','Config/Share.plist':'d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2'}
FREEZES={
 ACTUAL:'6d0a2ebc1246d6cae466db487b587b5fe17bb7c0',
 '72f868968977bc55be64d1bd9c673a92572f928f':'85cb74f41060fada64e6828f853d7e8dec7813ac',
 '5cc7b57286f74135ba33aef0ff781da502c9c5c3':'966b6848b4309bafc808a0318039529df475ab1d',
 'fdafc078fed6e1336721f932617e8aae893d29aa':'72cc7da65006e3f11b05d238b624172be4426e32',
 'd7b583f56f7e54321ae425dd9cf407f32ec5c1bb':'af6bd66ad26a24da60773d915b56f9740bc0003f',
 '07633a7727c959952d7b7ff09bd3235ea3782c51':'a25df57282e5cd63f427d17f96f1632e5a8b8407',
 '592a42b1e43df7a76d8719ca80c83fb01a46afed':'15765318c43ee7e649f429164eea6f748da28b3a',
 'c772bcd29ba929da001e7472467cc6948d40ad64':'9c82387ee53d9298df6f5ad48a98994a0674c4ef',
}
ACTIVATIONS={
 '07633a7727c959952d7b7ff09bd3235ea3782c51':('.github/workflows/duo-f02-f03-minimal-app-compile-v2.yml','b99a0b4e54c3fae2e438d2b1c87c4d63500914818b76e11b196a2990b53bd707'),
 '592a42b1e43df7a76d8719ca80c83fb01a46afed':('.github/workflows/duo-e06-chapter-exact-identity-host-v1.yml','0767d3696ad91d6cd2d96118a6bbcfc3f80beb73b02d7ecaa76f00629a3c0cb1'),
 'c772bcd29ba929da001e7472467cc6948d40ad64':('.github/workflows/duo-d06-extracted-current-authorization-host-v1.yml','8ec325fdff0f41f28dcf286b4e24b6e9308715b35af17ca07cdd9432946c71f9'),
}
PACKAGES={'ci/f02-f03-minimal-integration-draft':'72f868968977bc55be64d1bd9c673a92572f928f','ci/e06-chapter-exact-identity-draft':'5cc7b57286f74135ba33aef0ff781da502c9c5c3','ci/d06-current-authorization-draft':'fdafc078fed6e1336721f932617e8aae893d29aa',PREVIOUS:'d7b583f56f7e54321ae425dd9cf407f32ec5c1bb'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=120,umask=0o022)
def exact(repo,n,h,ref='HEAD'):
 p=repo/n;raw=p.read_bytes()
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact input '+n);return raw
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def previous(repo):return module(exact(repo,OLD_SCOPE,OLD_SCOPE_SHA),repo/OLD_SCOPE,'aggregate_prior_scope')
def verify_freezes(repo):
 repo=Path(repo).resolve()
 for ref,tree in FREEZES.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source/actual activation tree');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 for folder,ref in PACKAGES.items():
  need(git(repo,'ls-tree','-r','HEAD','--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact prior source package '+folder)
 for ref,(path,h) in ACTIVATIONS.items():
  exact(repo,path,h,ref);need(git(repo,'diff-tree','--no-commit-id','--name-status','-r',ref).decode().strip()=='A\t'+path,'exact workflow-only actual activation')
 need(exact(repo,OLD_RUN,OLD_RUN_SHA,ACTUAL),'exact historical runner')
def hashes(rows):return {p:sha(b) for p,b in rows.items()}
def patch_paths(p):
 return re.findall(r'(?m)^--- a/([^\n]+)\n\+\+\+ b/\1\n',p.decode())
def apply(raw,p,n,reverse=False):
 seg=re.search(r'^--- a/'+re.escape(n)+r'\n\+\+\+ b/'+re.escape(n)+r'\n(.*?)(?=^diff --git |^--- a/|\Z)',p.decode(),re.M|re.S)
 if seg is None:return raw
 chunks=re.split(r'^@@ [^\n]+\n',seg[1],flags=re.M)[1:];need(chunks,'exact patch hunks')
 if reverse:chunks=chunks[::-1]
 for chunk in chunks:
  old=''.join(x[1:] for x in chunk.splitlines(keepends=True) if x.startswith((' ','-'))).encode()
  new=''.join(x[1:] for x in chunk.splitlines(keepends=True) if x.startswith((' ','+'))).encode()
  a,b=(new,old) if reverse else (old,new);need(raw.count(a)==1,'exact unambiguous source hunk '+n);raw=raw.replace(a,b,1)
 return raw
def pair(rows,p,reverse=False):
 paths=patch_paths(p);need(set(paths)<=set(rows) and len(paths)==len(set(paths)) and paths,'only exact supplied paths')
 return {n:apply(b,p,n,reverse) for n,b in rows.items()}
def source_inputs(repo):
 host=module(exact(repo,HOST,HOST_SHA),repo/HOST,'aggregate_f02_host_source')
 need(host.ACTUAL=={n:PRE[n] for n in (WORKER,INDEX)} and host.LEGACY==LEGACY and host.COMBINED=={n:POST[n] for n in (WORKER,INDEX)},'exact historical F02 source stages')
 patches=[exact(repo,p,h,ref) for ref,p,h in host.PATCHES]
 need([set(patch_paths(p)) for p in patches]==[{WORKER,INDEX},{WORKER,INDEX},{WORKER,INDEX},{WORKER},{WORKER,INDEX}],'strict predecessor patch scope')
 chapter=exact(repo,E,POST[CHAPTER]);policy=exact(repo,D,D_SHA);composite=exact(repo,COMPOSITE,COMPOSITE_SHA)
 return patches,chapter,policy,composite
def compose(selected,patches,chapter,policy,composite):
 need(hashes(selected)==PRE and len(patches)==5 and sha(chapter)==POST[CHAPTER] and sha(policy)==D_SHA and sha(composite)==COMPOSITE_SHA,'exact selected preimages and sources')
 old={n:selected[n] for n in (WORKER,INDEX)}
 # Formal composite is specifically NOT a patch on the actual36 bytes.
 for n,b in old.items():
  try:apply(b,composite,n)
  except ValueError:pass
  else:raise ValueError('formal composite unexpectedly accepted on actual36')
 legacy=pair(old,patches[2]);need(hashes(legacy)==LEGACY,'exact cold-count predecessor')
 final=None
 for order in ((3,4),(4,3)):
  rows=legacy.copy()
  for j in order:rows=pair(rows,patches[j])
  need(hashes(rows)=={n:POST[n] for n in old} and (final is None or rows==final),'exact same two-path composition');final=rows.copy()
  for j in order[::-1]:rows=pair(rows,patches[j],True)
  need(rows==legacy and pair(rows,patches[2],True)==old,'exact reverse to actual36')
 # E06 exact equality/hash insertion only, the original presentation remains outside product.
 a=chapter.index(b'\n\n        // Archive path, chapter ID');z=chapter.index(b'\n    }',a)
 need(chapter[:a]+chapter[z:]==selected[CHAPTER],'exact reversible E06 identity insertion')
 need(patch_paths(policy)==[POLICY],'exact D06 single source path')
 d=apply(selected[POLICY],policy,POLICY);need(sha(d)==POST[POLICY] and apply(d,policy,POLICY,True)==selected[POLICY],'exact reversible D06 authorization patch')
 out={**final,CHAPTER:chapter,POLICY:d};need(hashes(out)==POST,'exact four postimages')
 return out
def support_contract(rows):
 need(all(sha(rows[n])==h for n,h in SUPPORT.items()),'unchanged aggregate support bytes')
 parser=rows['DuoReader/ImportedBook.swift'].decode();store=rows['DuoReader/CollectionStore.swift'].decode();worker=rows[WORKER].decode();index=rows[INDEX].decode()
 need('static func openSnapshot(_ bytes: Data, named url: URL) throws -> ImportedBook' in parser and 'Archive(data: snapshot, accessMode: .read)' in parser and worker.count('ImportedBook.openSnapshot(bytes, named: source.file).paragraphs')==2 and 'ImportedBook.open(source.file)' not in worker,'existing same-byte actual parser interface')
 need(all(x in store for x in ('passageWorker.search(phrase, root: root, sources: sources)','passageWorker.original(match, source: source)','passageWorker.reconcile(root: root, books: next, force: force)')) and 'books: Set<String>? = nil' in index,'current aggregate caller contracts')
def assembly(repo):
 repo=Path(repo).resolve();verify_freezes(repo);ref=git(repo,'rev-parse','HEAD').decode().strip()
 old=module(exact(repo,OLD_RUN,OLD_RUN_SHA,ACTUAL),repo/OLD_RUN,'aggregate_actual36')
 cwd=Path.cwd()
 try:
  os.chdir(repo);_,_,_,_,_,overlay,_,oldmap,_,_,_=old.load(repo,ref)
  initial,actual=overlay.reconstruct(repo,ref)
 finally:os.chdir(cwd)
 need(len(actual)==len(initial)==36 and hashes(actual)==oldmap and sha(canon(oldmap))==OLD_MAP,'exact reconstructed prior36 bytes')
 manifest=json.loads(exact(repo,MANIFEST,MANIFEST_SHA));need(manifest['oldMap']==oldmap,'exact prior manifest')
 out=compose({n:actual[n] for n in PRE},*source_inputs(repo));merged={**actual,**out}
 need(set(merged)==set(actual) and {n for n in merged if merged[n]!=actual[n]}==set(PRE) and sha(canon(hashes(merged)))==NEW_MAP,'exact unchanged36 scope plus four postimages')
 support_contract(merged)
 return actual,merged
def source_rows(repo):
 repo=Path(repo).resolve();actual,merged=assembly(repo);formal=previous(repo).source_rows(repo)
 need(len(formal)==122 and len({**formal,**actual})==131,'exact old complete product inventory')
 need(sha(canon(hashes({**formal,**actual})))==OLD_FULL,'exact prior complete source map')
 rows={**formal,**merged};need(sha(canon(hashes(rows)))==NEW_FULL and len(rows)==131,'exact complete selected aggregate map')
 return rows
def expected_map(repo):return hashes(source_rows(repo))
def summary(m):
 need(len(m)==131 and sha(canon(m))==NEW_FULL and {n:m[n] for n in POST}==POST,'exact full selected source map')
 targets=previous(ROOT).targets(m);need({n:len(xs) for n,xs in targets.items()}==COUNTS,'exact complete target inventories')
 return dict(sourceMapSHA256=NEW_FULL,sourceFiles=131,changed=POST,actual36Map=OLD_MAP,selected36Map=NEW_MAP,targetSources={n:dict(count=len(xs),pathsSHA256=sha(canon(xs))) for n,xs in targets.items()})
def inputs(repo):verify_freezes(repo);return previous(Path(repo).resolve()).inputs(repo)
def prepare(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint aggregate source')
 rows=source_rows(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 m=hashes(rows);source_guard(out,m);return summary(m)
# Exactly retained successful minimal App compiler/receiver validators.
old=previous(ROOT)
for name in ('regular','unique','source_guard','targets','payload','unpayload','filelists','validate_lists','artifacts','validate_artifacts','FORMAL','GEN','TARGETS','PLAN','BUNDLES','DEBUG','PRODUCT','APP','RUNNER','PLUGIN','SHARE'):
 globals()[name]=getattr(old,name)
def validate_generated(data,audit):
 old.validate_generated(data,audit)
 need({n:sha(unpayload(v)) for n,v in data['plists'].items()}==PLISTS,'exact historical generated plist bytes')
def generated(root,audit):
 result=old.generated(root,audit);validate_generated(result,audit);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();os.umask(0o077);print(canon(prepare(a.repo,a.out)).decode())
