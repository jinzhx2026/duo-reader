"""Source-only ordered F03/E07 integration over actual compiled selected36."""
import argparse,hashlib,json,os,subprocess as sp,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
ANCHOR='0550708b9a8344acf97f0f21fa5b4c482861bf61'
PINS={
 '79523b11180041ffaadcdb7b52a444a700226812':'f3977b8ff6d90bd003c10eab9f5b573137f721b7',
 '884823e724411ba234260afd6239a97822f36786':'5e0b257ebbf150dd719117544289867e0a13888c',
 'bcbacf815816ba1cbf5b8e1776d2118e19243794':'9d001174cffa91e13d0d72a0567b8d85f7aa72c2',
 'd87b06acdc4ced6a39da429249213ecee0ff179a':'109404dd142c7eaed15d7fd7f2a39224f353cda9',
 '6172af80c4ea73003d17f61ee9c528db5e1f950e':'8620ccd0bbbd1f7953b538db4fa0cdb3587d7571',
 ANCHOR:'d5794dfa4484cfb96af970348c54c31a1042a91a'}
INDEX='DuoReader/PassageIndex.swift';WORKER='DuoReader/CollectionPassages.swift';CARD='DuoReader/AtlasCard.swift';HELPER='DuoReader/LocalInsightRequest.swift';B12='DuoReaderUITests/DraftTests.swift'
SELECTED='7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542'
FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f'
MODULES={
 'scope':('ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py','05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08'),
 'e07':('ci/e07-observed-readiness-draft/check.py','83a5622c12cd235cc2a831107df90d757e0d19ab5880322134e34ffa2b1972e1'),
 'f03':('ci/f03-position-domain-linux-draft/prepare.py','638a1c91c70c6290be8453667a112fa3f863d27738e5bdd5708bf799e3cec3ad'),
 'b12':('ci/b12-draft-selection-evidence-draft/check.py','b227b43bede6bad2a96dca3cfe2be416817ffda55e2ef4b5d178b7535f015966')}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def digest(rows):return sha(json.dumps(hashes(rows),sort_keys=True,separators=(',',':')).encode())
def exact(repo,ref,p):
 q=repo/p;raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+p)==git(repo,'show',ANCHOR+':'+p),'exact source '+p);return raw
def module(repo,ref,name):
 p,h=MODULES[name];raw=exact(repo,ref,p);need(sha(raw)==h,'exact loader '+name)
 m=types.ModuleType('composition_'+name);m.__file__=str(repo/p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def assemble(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in PINS.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact historical source tree');git(repo,'merge-base','--is-ancestor',r,ref)
 need(not git(repo,'diff','--name-status','1cede001a6f0767e31b81f4980e47b206ff31c60',ref,'--','DuoReader','Config','BookShare','Share','DuoReaderUITests','project.yml'),'formal product unchanged')
 s=module(repo,ref,'scope');e=module(repo,ref,'e07');f=module(repo,ref,'f03');b=module(repo,ref,'b12')
 actual,selected=s.assembly(repo);full=s.source_rows(repo)
 need(len(selected)==36 and len(full)==131 and digest(selected)==SELECTED and digest(full)==FULL,'exact actual compiled selected36')
 em,_,epost,_=e.load(repo,ref)
 need(set(epost)==set(actual)==set(selected),'same underlying36 paths')
 epaths={CARD,HELPER};spaths={n for n in selected if selected[n]!=actual[n]}
 need({n for n in epost if epost[n]!=actual[n]}==epaths and epaths.isdisjoint(spaths),'disjoint E07 source delta')
 need(all(selected[n]==actual[n] for n in epaths),'exact E07 prerequisite preimages')
 # The prior E07 checker explicitly pins these unchanged consent/source inputs.
 char=json.loads(exact(repo,ref,'ci/e07-citation-character-boundary-draft/manifest.json'))
 need(all(sha(actual[n])==h and selected[n]==actual[n] for n,h in char['support'].items()),'E07 referenced support unchanged')
 old,new=f.source(repo,ref)
 need(selected[INDEX]==old and sha(selected[WORKER])=='b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174','F03 exact selected predecessor and unchanged worker')
 # Verify the full E07 prerequisite patch chain forward and reverse on selected,
 # not a transfer of the E07 map with old index/authorization/chapter.
 ep=['ci/e07-citation-character-boundary-draft/citation-character-boundary.patch','ci/e07-prompt-admission-draft/prompt-admission.patch','ci/e07-observed-readiness-draft/observed-readiness.patch']
 patches=[exact(repo,ref,p) for p in ep];fp=exact(repo,ref,'ci/f03-position-domain-draft/position-domain.patch')
 need([set(s.patch_paths(p)) for p in patches]==[{HELPER},epaths,epaths] and s.patch_paths(fp)==[INDEX],'exact patch scopes')
 def chain(rows,ps,reverse=False):
  for p in ps:rows=s.pair(rows,p,reverse)
  return rows
 ffirst=chain(chain(selected,[fp]),patches);efirst=chain(chain(selected,patches),[fp])
 need(ffirst==efirst and ffirst[INDEX]==new and all(ffirst[n]==epost[n] for n in epaths),'exact same independent compositional outcomes')
 need(chain(ffirst,list(reversed(patches))+[fp],True)==selected and chain(efirst,[fp]+list(reversed(patches)),True)==selected,'exact reverse in both orders')
 paths={INDEX,CARD,HELPER};need({n for n in selected if ffirst[n]!=selected[n]}==paths,'only three selected product paths')
 merged={**full,**ffirst};need(len(merged)==131 and {n for n in full if merged[n]!=full[n]}==paths,'same complete target map scope')
 s.support_contract(ffirst)
 # B12 remains optional separate evidence/test layer, not a product change.
 bpost=b.verify(repo,ref);need(B12 not in selected and sha(full[B12])==b.PRE and sha(bpost)==b.POST,'B12 independent exact test-only pre/post')
 opt={**merged,B12:bpost};need(len(opt)==131 and {n for n in opt if opt[n]!=merged[n]}=={B12},'exact B12 optional scope')
 return dict(anchor=ANCHOR,selectedBaseSHA=SELECTED,fullBaseSHA=FULL,e07IndependentSHA=em['newMapSHA'],selectedMapSHA=digest(ffirst),fullMapSHA=digest(merged),fullB12OptionalSHA=digest(opt),paths={n:dict(before=sha(selected[n]),after=sha(ffirst[n])) for n in sorted(paths)},b12=dict(path=B12,before=b.PRE,after=b.POST),fullMap=hashes(merged),selectedMap=hashes(ffirst))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args();print(json.dumps(assemble(a.repo),indent=2,sort_keys=True))
