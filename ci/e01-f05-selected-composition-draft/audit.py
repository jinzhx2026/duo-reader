"""Exact dormant E01/E06/A08 imported note source composition; host overlap explicit."""
import argparse,hashlib,json,os,subprocess as sp,sys,types,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ANCHOR='60a78fd057e581282b1fa5d05db4896483c56ecf'
REFS={ANCHOR:'f3a35e141f9923ca64266bda2604694751940e84','501711fd4e7cc3e5faba47dd95eec545b6d0fa96':'a0110d536dc0d1f0996a8d90fbde86f366c18302','33f9bff5b77ac5cd9db761cfde4c9de8b4317582':'5960506dbd51f582f677b69c308256ce2191443b'}
OLD='ci/f05-e07-selected-composition-draft';NOTE='ci/e01-imported-note-integrity-draft'
PINS={OLD+'/audit.py':'09b060355554540ecbfb205634f4c7016a85e1e379826bdf3a2e9663c0ee64be',OLD+'/manifest.json':'0060007e32c68b12f017f51c4bf9f8345ff3c8d6b9df90dcb924b14fbe04f490',NOTE+'/check.py':'af3f79ad9b8d8dd9e65b2dab4f5661d8171491ea058fb23c532bf5825d692408'}
SHELF='DuoReader/PersonalShelf.swift';RECORD='DuoReader/ReadingRecord.swift';EDITOR='DuoReader/ReadingNote.swift';SCREEN='DuoReader/ReaderScreen.swift';CHAPTER='DuoReader/ChapterSnapshotProvenance.swift';STAR='DuoReader/StarAtlas.swift';KNOW='DuoReader/KnowledgeMap.swift';ROUTE='DuoReader/AtlasTopicSourceRoute.swift';B12='DuoReaderUITests/DraftTests.swift'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,p):
 q=repo/p;raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+p)==git(repo,'show',ANCHOR+':'+p) and (p not in PINS or sha(raw)==PINS[p]),'exact input '+p);return raw
def module(repo,ref,p,name):
 m=types.ModuleType(name);m.__file__=str(repo/p);exec(compile(exact(repo,ref,p),m.__file__,'exec'),m.__dict__);return m
def audit(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in REFS.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact ancestor tree');git(repo,'merge-base','--is-ancestor',r,ref)
 for d,r in ((OLD,'501711fd4e7cc3e5faba47dd95eec545b6d0fa96'),(NOTE,'33f9bff5b77ac5cd9db761cfde4c9de8b4317582')):
  need(git(repo,'ls-tree','-r',r,'--',d)==git(repo,'ls-tree','-r',ref,'--',d),'exact frozen package '+d)
 old=module(repo,ref,OLD+'/audit.py','old_f05_e07');om=old.audit(repo)
 need(om==json.loads(exact(repo,ref,OLD+'/manifest.json')),'exact prior composition manifest')
 p=old.module(repo,ref,old.P+'/audit.py','old_f03e07');scope=p.module(repo,ref,'scope');actual,selected=scope.assembly(repo);full=scope.source_rows(repo)
 ec=old.module(repo,ref,old.E+'/check.py','old_route');fc=old.module(repo,ref,old.F+'/check.py','old_sibling')
 em,_,erows,eh,ef=ec.load(repo,ref);fr,fh,ff=fc.load(repo,ref)
 # Exact F03/E07 + route independently reconstructed first, preserving old map.
 ps=[old.exact(repo,ref,n) for n in ('ci/f03-position-domain-draft/position-domain.patch','ci/e07-citation-character-boundary-draft/citation-character-boundary.patch','ci/e07-prompt-admission-draft/prompt-admission.patch','ci/e07-observed-readiness-draft/observed-readiness.patch')]
 rp=old.exact(repo,ref,old.E+'/composition.patch');gp=old.exact(repo,ref,old.F+'/same-key-title.patch')
 def previous(rows):
  for x in ps:rows=scope.pair(rows,x)
  before={n:rows[n] for n in (STAR,KNOW)}
  result=ec.apply_chain(before,[(rp,(STAR,KNOW,ROUTE),em['post']),(gp,(ROUTE,),{**em['post'],ROUTE:fc.POST})])
  return {**rows,**result}
 prev=previous(full);need(hashes(prev)==om['fullMap'],'exact prior selected full132')
 # Independently run official note checker including exact E01/E06 and A08 input chain.
 n=module(repo,ref,NOTE+'/check.py','note_integrity')
 cwd=Path.cwd()
 try:
  os.chdir(repo);npre,npost,nhost,ndigest=n.reconstruct(repo,ref)
 finally:os.chdir(cwd)
 need(ndigest==n.MAP,'exact independent E01 actual host source recipe')
 # A08 depends on earlier StarAtlas. Validate exact accepted source regions
 # (initializer, entry/focus, existing note sheet and pairing) after route.
 original=actual[STAR].decode();star=prev[STAR].decode()
 for a,b in (('init(sources:','private var individual:'),('private func refresh(all:','@ViewBuilder private func checkedTopic'),('.sheet(item: $editing)','private func refresh(all:')):
  need(ec.region(original,a,b)==ec.region(star,a,b),'unchanged A08 support region '+a)
 need(ec.region(original,'private func pairedSources','private struct TopicDirectory:')==ec.region(star,'private func pairedSources','// Only book identity'),'unchanged A08 comparison region')
 # Explicit prior support matches other than intentionally advanced StarAtlas
 # and the A08/E01 note route's own ReaderScreen/ReadingNote changes.
 direct=module(repo,ref,'ci/a08-direct-entry-draft/prepare.py','direct_a08')
 stale=module(repo,ref,'ci/a08-stale-quote-draft/check.py','stale_a08')
 e01=module(repo,ref,'ci/e01-imported-admission-draft/prepare.py','admit_e01')
 e06=module(repo,ref,'ci/e01-e06-personalshelf-integration-draft/prepare.py','shelf_e01_e06')
 for name,h in {**direct.SUPPORT,**e01.SUPPORT}.items():
  if name!=STAR:need(sha(prev[name])==h,'exact original A08/E01 support '+name)
 need(sha(actual[STAR])==direct.SUPPORT[STAR],'exact original A08 StarAtlas before reviewed route')
 # Existing five ordered patch steps, exact intermediate maps; no extra test paths.
 paths=(SHELF,RECORD,EDITOR,SCREEN);pre={x:prev[x] for x in paths}
 need(sha(pre[SHELF])==e06.PRE and sha(pre[RECORD])==n.PRE[RECORD] and sha(pre[SCREEN])==direct.PRE and sha(pre[EDITOR])==stale.PRE[EDITOR] and CHAPTER not in prev,'exact selected independent starting bytes')
 p01=exact(repo,ref,e06.P01);p06=exact(repo,ref,e06.P06);pd=exact(repo,ref,direct.PATCH);pst=exact(repo,ref,'ci/a08-stale-quote-draft/stale-note-quote.patch');pn=exact(repo,ref,NOTE+'/imported-note-integrity.patch')
 hs=hashes(pre);m1={**hs,SHELF:e06.POST01};m2={**m1,SHELF:e06.POST,CHAPTER:e06.HELPER_SHA};m3={**m2,SCREEN:direct.POST};m4={**m3,**stale.POST};m5={**m4,**n.POST}
 steps=[(p01,(SHELF,),m1),(p06,(SHELF,CHAPTER),m2),(pd,(SCREEN,),m3),(pst,(SCREEN,EDITOR),m4),(pn,(SHELF,RECORD,EDITOR),m5)]
 def notes(rows):
  source={x:rows[x] for x in paths};out=ec.apply_chain(source,steps)
  need({x:out[x] for x in n.PRE}==npost and sha(out[SCREEN])==stale.POST[SCREEN] and sha(out[CHAPTER])==e06.HELPER_SHA,'exact actual independent note postimages')
  return {**rows,**out}
 a=notes(prev);b=previous(notes(full));need(a==b,'exact independent block order equality')
 # Exact inverse patches for both block orders; temp directories private.
 def reverse(rows,groups,base):
  with tempfile.TemporaryDirectory(prefix='note-route-reverse-') as d:
   tree=Path(d)/'tree';tree.mkdir()
   affected={path for _,pscope,_ in groups for path in pscope};prior_files=affected&set(base)
   for path in affected:
    q=tree/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(rows[path]);q.chmod(0o644)
   for i,(patch,_,_) in enumerate(reversed(groups)):
    q=Path(d)/('patch'+str(i));q.write_bytes(patch)
    mask=os.umask(0o022)
    try:git(tree,'apply','--reverse','--check','--whitespace=error',str(q));git(tree,'apply','--reverse','--whitespace=error',str(q))
    finally:os.umask(mask)
   out=ec.read_tree(tree,prior_files)
   need(out=={p:base[p] for p in prior_files},'exact reverse bytes/modes/path scope')
   return {**{n:v for n,v in rows.items() if n not in affected},**out}
 # prior route includes F03/E07 patch groups, helper new only.
 priorsteps=[(x,tuple(scope.patch_paths(x)),{}) for x in ps]+[(rp,(STAR,KNOW,ROUTE),{}),(gp,(ROUTE,),{})]
 need(reverse(reverse(a,steps,prev),priorsteps,full)==full and reverse(reverse(b,priorsteps,notes(full)),steps,full)==full,'both full inverse block orders')
 delta={SHELF,RECORD,EDITOR,SCREEN,CHAPTER}
 need({x for x in a if a[x]!=prev.get(x)}==delta and len(a)==133 and set(a)-set(prev)=={CHAPTER},'only exact five note prerequisite/source paths')
 # E01 new actual host source preserved including exact helpers embedded.
 need(a[RECORD]==nhost['ReadingRecord.swift'] and stale.extract(a[SCREEN])==nhost['CuratedNoteQuote.swift'] and a[SHELF].count(nhost['ImportedNoteSource.swift'])==1 and all(a[x]==nhost[Path(x).name] for x in n.SUPPORT),'exact E01 actual host source unchanged')
 # Same existing ReadingRecord bytes except exact additive imported-only method.
 r0=prev[RECORD];r1=a[RECORD];start=b'    // Preserve source identity on a personal-only edit of an imported';end=b'    mutating func toggleBookmark()'
 i=r1.index(start);j=r1.index(end,i);need(r1[:i]+r1[j:]==r0,'all existing ReadingRecord implementation bytes unchanged')
 # F05 actual host dependency changes; retain exactly other five inputs.
 fchanges={x:dict(before=sha(raw),after=sha(a[x])) for x,raw in fh.items() if a[x]!=raw};need(set(fchanges)=={RECORD},'exact F05 host input change')
 # E01 old extracted VisibleReading admission remains literal unchanged.
 sb=a[SHELF];begin=b'// Begin visible reading\n';stop=b'// End visible reading\n'
 need(sha(b'import Foundation\n\n'+sb.split(begin,1)[1].split(stop,1)[0])==e01.EXTRACT_SHA,'exact E01 admission extract retained')
 # E06 snapshot/Source extraction must be rechecked, not old host relabel.
 ex=module(repo,ref,'ci/e06-chapter-snapshot-provenance-draft/extract_host.py','e06_exact_extract')
 erun=module(repo,ref,'ci/e06-chapter-37-compile-draft/run.py','e06_exact_run')
 with tempfile.TemporaryDirectory(prefix='new-e06-inputs-') as d:
  tree=Path(d);pins=ex.PINS.copy()
  for name in pins:
   q=tree/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(a[name])
  ex.PINS={x:sha(a[x]) for x in pins}
  try:extracted=ex.render(tree)
  finally:ex.PINS=pins
 echanges={x:dict(before=h,after=sha(extracted[x])) for x,h in erun.EXTRACTS.items() if sha(extracted[x])!=h}
 need(set(echanges)=={'ReadingRecord.swift'},'E06 exact only host dependency ReadingRecord change')
 need(all(a[x]==prev[x] for x in (old.CARD,old.LOCAL,old.INDEX)),'retain prior actual F03/E07 helper source')
 focus={x:a[x] for x in set(om['focusMap'])|{EDITOR,CHAPTER}};need(len(focus)==40,'narrow focus40')
 b12=p.module(repo,ref,'b12').verify(repo,ref);opt={**a,B12:b12};need({x for x in opt if opt[x]!=a[x]}=={B12},'B12 optional test-only')
 return dict(anchor=ANCHOR,priorFullSHA=om['newFullSHA'],priorFocusSHA=om['newFocusSHA'],independentNoteSHA=n.MAP,newFullSHA=mapsha(hashes(a)),newFocusSHA=mapsha(hashes(focus)),optionalB12FullSHA=mapsha(hashes(opt)),paths={x:dict(before=sha(prev[x]) if x in prev else None,after=sha(a[x])) for x in sorted(delta)},F05HostChanged=fchanges,E06HostChanged=echanges,E01Host=hashes(nhost),fullMap=hashes(a),focusMap=hashes(focus))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args();print(json.dumps(audit(a.repo),sort_keys=True,indent=2))
