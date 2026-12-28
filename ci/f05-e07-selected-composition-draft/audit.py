"""Source-only E05/F05 sibling route on exact prior F03/E07 selected36."""
import argparse,hashlib,json,os,subprocess as sp,sys,types,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ANCHOR='c4bd3cedcb1415eb394066edd71bcbba2d9ba100'
REFS={'c4bd3cedcb1415eb394066edd71bcbba2d9ba100':'cf265d51c9e6b14e0b5bb2902e3b4674b8830e68','8d4fbd5538de5c252f12abf76f68f97fdd93daac':'b448cedb2475d81cf4ac03c6d7e6cbdcfb2df24f','35f00c397971bb9333ddaac4f35d5c1afbcabdbf':'01a2e973bfb38ad47f3f4c96f5b9899db83787ca','cf3206349d34e259220dfa3bb4ac1e086d347f37':'e61215d78d92afebf598718eccf4c262669ae2e3'}
P='ci/f03-e07-selected-composition-draft';E='ci/e05-f05-composition-draft';F='ci/f05-sibling-title-draft'
STAR='DuoReader/StarAtlas.swift';KNOW='DuoReader/KnowledgeMap.swift';HELPER='DuoReader/AtlasTopicSourceRoute.swift';CARD='DuoReader/AtlasCard.swift';LOCAL='DuoReader/LocalInsightRequest.swift';INDEX='DuoReader/PassageIndex.swift';B12='DuoReaderUITests/DraftTests.swift'
PINS={P+'/audit.py':'604fa7b910da793e8aa8fc4a102c1835bbbd19f43ad0681442e13bddc19ec084',P+'/manifest.json':'34c2d3c1b446d257b5647501da129a26a222dc45c4c50b8478ec6892b4e77c34',E+'/check.py':'4f9dda175175c54696247116498197f315baae0877fc1afb1def40d17216526a',F+'/check.py':'c81df7a6a4c529e18c79ab1d4adadf4f7ef43fc7a6c6498e123f83ef368658e1'}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def digest(rows):return sha(json.dumps(hashes(rows),sort_keys=True,separators=(',',':')).encode())
def exact(repo,ref,p):
 q=repo/p;raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+p)==git(repo,'show',ANCHOR+':'+p) and (p not in PINS or sha(raw)==PINS[p]),'exact source '+p);return raw
def module(repo,ref,p,name):
 m=types.ModuleType(name);m.__file__=str(repo/p);exec(compile(exact(repo,ref,p),m.__file__,'exec'),m.__dict__);return m
def audit(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in REFS.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact history tree');git(repo,'merge-base','--is-ancestor',r,ref)
 for folder,freeze in ((P,'8d4fbd5538de5c252f12abf76f68f97fdd93daac'),(E,'cf3206349d34e259220dfa3bb4ac1e086d347f37'),(F,'35f00c397971bb9333ddaac4f35d5c1afbcabdbf')):
  need(git(repo,'ls-tree','-r',freeze,'--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact frozen package '+folder)
 prior=module(repo,ref,P+'/audit.py','prior_selected_composition');manifest=prior.assemble(repo)
 need(manifest==json.loads(exact(repo,ref,P+'/manifest.json')),'exact prior F03/E07 composition manifest')
 scope=prior.module(repo,ref,'scope');actual,selected=scope.assembly(repo);full=scope.source_rows(repo)
 original_full=full.copy();old_selected=selected.copy()
 old_selected_map=manifest['selectedBaseSHA'];need(digest(selected)==old_selected_map,'exact prior Apple selected36 source')
 psteps=[exact(repo,ref,p) for p in ('ci/f03-position-domain-draft/position-domain.patch','ci/e07-citation-character-boundary-draft/citation-character-boundary.patch','ci/e07-prompt-admission-draft/prompt-admission.patch','ci/e07-observed-readiness-draft/observed-readiness.patch')]
 def prior_chain(rows,reverse=False):
  for patch in (psteps[::-1] if reverse else psteps):rows=scope.pair(rows,patch,reverse)
  return rows
 pselected=prior_chain(selected);pfull=prior_chain(full)
 need(hashes(pselected)==manifest['selectedMap'] and hashes(pfull)==manifest['fullMap'],'exact prior new three postimages')
 ec=module(repo,ref,E+'/check.py','route_composition');fc=module(repo,ref,F+'/check.py','sibling_title')
 em,_,erows,eh,ef=ec.load(repo,ref);fr,fh,ff=fc.load(repo,ref)
 need(em['newMapSHA']==fc.OLD_MAP and digest(erows)==fc.OLD_MAP and digest(fr)==fc.NEW_MAP,'exact independent 38 routes')
 need({n for n in fr if fr[n]!=erows[n]}=={HELPER},'only sibling guard changes helper')
 # The selected F03/E07 bytes include E07's exact original prior StarAtlas,
 # because the original E07 checker spans a support hash. The merged route
 # deliberately changes this support. Check the precise caller/graph regions
 # instead of pretending the E07 checker would accept the whole new map.
 need(pfull[STAR]==actual[STAR] and sha(pfull[STAR])==em['pre'][STAR] and sha(pfull[KNOW])==em['pre'][KNOW] and HELPER not in pfull,'exact route preimages on prior full map')
 # Existing E05/F05 checker already guarantees graph construction unchanged,
 # exact original A08 pairedSources and quote checker/refresh. Recheck
 # relevant byte regions on our exact selected input, including comparison call.
 old=pfull[STAR].decode();new=fr[STAR].decode()
 for aa,zz in (('private func pairedSources','private struct TopicDirectory:'),('private func refresh(all:','private var currentFocus:'),('@ViewBuilder private func checkedTopic','private var header:')):
  oldregion=ec.region(old,aa,zz)
  zz2='// Only book identity' if aa=='private func pairedSources' else zz
  need(oldregion==ec.region(new,aa,zz2),'unchanged exact E07 caller/checked passage identity region')
 need('AtlasCard(' in old and old.count('AtlasCard(')==new.count('AtlasCard(')==1,'same sole comparison call')
 k=fr[KNOW].decode();addition=ec.region(k,'    // Scope text describes evidence, not completed reading.','    private static func edges(among visible:')
 need(k.replace(addition,'').encode()==pfull[KNOW],'only pure scope methods added; Passage/Topic text identity exact')
 # Exact host source dependencies from the actual F05 Linux test are retained,
 # including ReadingWindow/ReaderLayout, actual original KnowledgeMap and helper.
 for n,raw in fh.items():
  if n not in (KNOW,HELPER):need(pfull[n]==raw,'exact F05 host dependency '+n)
 # Unchanged non-StarAtlas E07 explicitly pinned support.
 char=json.loads(prior.exact(repo,ref,'ci/e07-citation-character-boundary-draft/manifest.json'))
 for n,h in char['support'].items():
  if n==CARD:need(sha(actual[n])==h and sha(pfull[n])==manifest['paths'][CARD]['after'],'E07 original support then exact admitted E07 card')
  elif n!=STAR:need(sha(pfull[n])==h,'unchanged E07 explicit support '+n)
 patch=exact(repo,ref,E+'/composition.patch');guard=exact(repo,ref,F+'/same-key-title.patch')
 # Prior route checker has independent patch application and exact reverse.
 # Repeat these precise route changes on the actual selected full preimages.
 def route(rows):
  before={n:rows[n] for n in (STAR,KNOW)}
  out=ec.apply_chain(before,[(patch,(STAR,KNOW,HELPER),em['post']),(guard,(HELPER,),{**em['post'],HELPER:fc.POST})])
  need(out=={n:fr[n] for n in (STAR,KNOW,HELPER)},'exact route and guard postimages')
  return {**rows,**out}
 def reverse_route(rows,base):
  need(all(rows[n]==fr[n] for n in (STAR,KNOW,HELPER)),'exact route reversal starts from frozen postimages')
  with tempfile.TemporaryDirectory(prefix='reverse-selected-route-') as folder:
   temp=Path(folder);tree=temp/'tree';tree.mkdir()
   for n in (STAR,KNOW,HELPER):
    q=tree/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(rows[n]);q.chmod(0o644)
   for i,raw in enumerate((guard,patch)):
    q=temp/('patch'+str(i));q.write_bytes(raw)
    # Git apply creates replacement source files using the active umask.
    # Normalize only this exact command in the already-private 0700 temp tree.
    prior_umask=os.umask(0o022)
    try:
     git(tree,'apply','--reverse','--check','--whitespace=error',str(q));git(tree,'apply','--reverse','--whitespace=error',str(q))
    finally:os.umask(prior_umask)
   reverted=ec.read_tree(tree,(STAR,KNOW))
   need(reverted=={n:base[n] for n in (STAR,KNOW)},'exact reverse bytes and helper removal')
   return {**{n:b for n,b in rows.items() if n!=HELPER},**reverted}
 a=route(pfull);b=prior_chain(route(full));need(a==b,'both independent block orders exact byte equality')
 need(prior_chain(reverse_route(a,pfull),True)==original_full and reverse_route(prior_chain(b,True),original_full)==original_full,'both reversals exact prior Apple base')
 paths={STAR,KNOW,HELPER};need({n for n in a if pfull.get(n)!=a[n]}==paths and len(a)==132 and set(a)-set(pfull)=={HELPER},'exact only route delta/full inventory')
 need(all(a[n]==pfull[n] for n in (CARD,LOCAL,INDEX)),'retain exact independent actual-host F03/E07 source')
 for n,raw in fh.items():need(a[n]==raw,'unchanged actual F05 Linux host source byte '+n)
 focus={n:a[n] for n in set(pselected)|{KNOW,HELPER}}
 need(len(focus)==38 and set(focus)-set(pselected)=={KNOW,HELPER},'exact source focus38')
 opt={**a,B12:prior.module(repo,ref,'b12').verify(repo,ref)}
 need({n for n in opt if opt[n]!=a[n]}=={B12},'B12 optional test only')
 return dict(anchor=ANCHOR,priorSelectedSHA=manifest['selectedMapSHA'],priorFullSHA=manifest['fullMapSHA'],independentRouteSHA=fc.NEW_MAP,newFocusSHA=digest(focus),newFullSHA=digest(a),optionalB12FullSHA=digest(opt),paths={n:dict(before=sha(pfull[n]) if n in pfull else None,after=sha(a[n])) for n in sorted(paths)},focusMap=hashes(focus),fullMap=hashes(a),actualF05Host=hashes(fh),actualF03E07Host={n:sha(a[n]) for n in (INDEX,LOCAL)},b12=manifest['b12'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args();print(json.dumps(audit(a.repo),indent=2,sort_keys=True))
