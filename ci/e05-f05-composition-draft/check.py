"""Dormant exact source-only E05/F05 composition and new pure host proof."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/e05-f05-composition-draft';MANIFEST_SHA='cfa589dc80480aff03c48bd28e13b79d8e5cba046500ba2accf1e0392b0c3963'
PRIOR='ci/combined36-purge-filelist-draft/run.py'
E='ci/e05-scope-caption-draft';F='ci/f05-direct-topic-source-draft'
E_FREEZE='dde3f7abe621ec000d00b658308b454fcd2f3a6f';E_TREE='bd5bb5ea9261a3960ae1bdec89ac21848010ff5e'
F_FREEZE='078d29d84bf12ff9511c70002a9b97445f40bdc9';F_TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'
STAR='DuoReader/StarAtlas.swift';KNOW='DuoReader/KnowledgeMap.swift';HELPER='DuoReader/AtlasTopicSourceRoute.swift'
PRODUCT=(STAR,KNOW,HELPER);CHECK='DuoReader/AtlasTopicCheck.swift';CHECK_SHA='1bbd911e25520b68e2eeb5b11fd6515fccf06b6130897030baca7fa3247feb9d'
FIXTURE='ScopeRouteCompositionProbe.swift';MARKER='E05_F05_SCOPE_ROUTE_COMPOSITION_OK'
HOST=('DuoReader/LibraryTexts.swift','DuoReader/ReadingRecord.swift','DuoReader/ReadingWindow.swift','DuoReader/ReaderLayout.swift',KNOW,HELPER)
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def reviewed(root,ref,path,h):
 p=root/path;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'regular reviewed source '+path)
 raw=p.read_bytes();need(sha(raw)==sha(git(root,'show',ref+':'+path))==h,'exact reviewed source '+path);return raw
def hashes(rows):return {n:sha(v) for n,v in rows.items()}
def freeze(root,ref,old,tree):
 git(root,'merge-base','--is-ancestor',old,ref);need(git(root,'rev-parse',old+'^{tree}').decode().strip()==tree,'exact source freeze')
def read_tree(root,paths):
 actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}
 need(actual==set(paths),'exact temporary output path set')
 return {n:(root/n).read_bytes() for n in paths if (root/n).is_file() and (root/n).resolve()==root/n and stat.S_IMODE((root/n).stat().st_mode)==0o644}
def apply_chain(before,steps):
 """Apply every step with exact map, then reverse every step and reapply."""
 with tempfile.TemporaryDirectory(prefix='scope-route-composition-') as folder:
  top=Path(folder).resolve();root=top/'tree';root.mkdir()
  for n,raw in before.items():
   p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
  base=hashes(before);history=[base];patches=[]
  for i,(raw,scope,expected) in enumerate(steps):
   p=top/('patch-'+str(i));p.write_bytes(raw);patches.append(p)
   names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',str(p)).split(b'\0') if x}
   need(names==set(scope),'exact patch path scope')
   git(root,'apply','--check','--whitespace=error',str(p));git(root,'apply','--whitespace=error',str(p))
   need(hashes(read_tree(root,expected))==expected,'exact ordered postimages');history.append(expected)
  final=read_tree(root,history[-1])
  for i in reversed(range(len(patches))):
   p=patches[i];git(root,'apply','--reverse','--check',str(p));git(root,'apply','--reverse',str(p));need(hashes(read_tree(root,history[i]))==history[i],'exact independent patch reversal')
  need(read_tree(root,before)==before,'exact original bytes restored')
  for i,p in enumerate(patches):
   git(root,'apply','--whitespace=error',str(p));need(hashes(read_tree(root,history[i+1]))==history[i+1],'exact reapplication')
  need(read_tree(root,history[-1])==final,'exact final bytes restored')
  return final
def region(text,a,b):
 need(text.count(a)==1 and text.count(b)==1 and text.index(a)<text.index(b),'exact source region')
 return text[text.index(a):text.index(b)]
def semantics(before,after,e_only,f_only):
 old=before[STAR].decode();new=after[STAR].decode();e=e_only[STAR].decode();f=f_only[STAR].decode()
 # Removing precisely the two E05 call-site deltas from combined StarAtlas
 # returns the full independently reviewed F05 bytes, not a partial view.
 new_guard='        KnowledgeMap.offersWholeBook(sources)'
 old_guard='        guard individual, let source = sources.first else { return false }\n        return source.record.seen.count < source.text.pages.count'
 old_caption=r'\(whole ? "全书" : "已翻阅") \(graph.passages.count) 页'
 new_caption=r'\(graph.scopeCaption(sources, whole: whole))'
 need(new.count(new_guard)==new.count(new_caption)==1 and e.count(new_guard)==e.count(new_caption)==1,'exact scope call sites')
 need(new.replace(new_guard,old_guard).replace(new_caption,old_caption)==f,'E05 has no direct source chooser change')
 need(e.replace(new_guard,old_guard).replace(new_caption,old_caption)==old,'exact E05 call sites only')
 # E05 only adds the two pure scope methods; not graph or source identity.
 k=after[KNOW].decode();scope=region(k,'    // Scope text describes evidence, not completed reading.','    private static func edges(among visible:')
 need(k.replace(scope,'').encode()==before[KNOW] and after[KNOW]==e_only[KNOW] and f_only[KNOW]==before[KNOW],'exact KnowledgeMap unchanged graph construction')
 for v in ('book.paragraphIDs == nil','book.text.pages.indices.contains','visited[$0.address.book]?.contains($0.address.page) == true','guard !books.contains(where: { $0.paragraphIDs != nil })','return "全书 ','return "已翻阅 ','let candidateCaption = "阅读线索 '):
  need(v in scope,'exact truthful scope policy')
 for v in ('URLSession','Task','save(','.visit(','.annotate(','.remember(','UserDefaults'):
  need(v not in scope,'scope caption remains pure')
 # F05 callback, fresh recheck and actual quote gate are byte-identical.
 sheet1='.sheet(item: $topicSourceChoice';sheet2='.sheet(item: $editing)'
 sheet=region(new,sheet1,sheet2);need(sheet==region(f,sheet1,sheet2),'exact F05 source sheet callbacks')
 for v in ('request.resolve(address, in: graph.topics[selection], root: topicFilter)','offset = next','topicSourceRecheck = UUID()','topicSourceCheckScheduled = true','partnerIndex = nil'):
  need(v in sheet,'exact semantic source selection')
 for v in ('open(','save(','refresh(','enterGroup(','trail.','selection =','record.','UserDefaults','ReadingDestination'):
  need(v not in sheet,'F05 sheet stays read-only')
 chooser=region(new,'private struct AtlasTopicSources: View {','private struct TopicDirectory: View {')
 need(chooser==region(f,'private struct AtlasTopicSources: View {','private struct TopicDirectory: View {') and 'choose(entry.address)' in chooser and 'Text(entry.label)' in chooser,'exact source-only chooser')
 for v in ('quote','original','sourceTitle','ReadingRecord','UserDefaults','open(','save('):
  need(v not in chooser,'chooser must never quote or alter state')
 evidence=region(new,'@ViewBuilder private func topicEvidence','private func pairedSources')
 need(evidence==region(f,'@ViewBuilder private func topicEvidence','private func pairedSources') and '.id(topicSourceRecheck)' in evidence and 'checkedTopic(topic.name, [hit]) {' in evidence and evidence.index('checkedTopic(topic.name, [hit]) {')<evidence.index('Text(quote)'),'exact actual fresh quote gate')
 for a,b in (('private func refresh(all:','private var currentFocus:'),('@ViewBuilder private func checkedTopic','private var header:')):
  need(region(new,a,b)==region(old,a,b),'exact original graph refresh/quote checker')
 need(region(new,'private func pairedSources','// Only book identity')==region(f,'private func pairedSources','// Only book identity'),'exact original A08 pair path')
 need(region(new,'private func pairedSources','// Only book identity')==region(old,'private func pairedSources','private struct TopicDirectory:'),'pair path unchanged from current source')
def _load(root,ref):
 need(re.fullmatch('[a-f0-9]{40}',ref) and git(root,'rev-parse','HEAD').decode().strip()==ref,'exact source ref')
 m=json.loads(reviewed(root,ref,DIR+'/manifest.json',MANIFEST_SHA))
 need(m['version']=='E05-F05-COMPOSED38-1' and len(m['previousMap'])==36 and len(m['newMap'])==38 and set(m['newMap'])-set(m['previousMap'])=={KNOW,HELPER},'exact composition scope')
 need(mapsha(m['previousMap'])==m['previousMapSHA'] and mapsha(m['newMap'])==m['newMapSHA'],'exact source map signatures')
 need({n for n,h in m['newMap'].items() if m['previousMap'].get(n)!=h}==set(PRODUCT),'exact three changed paths')
 freeze(root,ref,m['anchor'],m['tree']);freeze(root,ref,E_FREEZE,E_TREE);freeze(root,ref,F_FREEZE,F_TREE)
 need(not git(root,'diff','--name-only',m['formal'],ref,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal source drift')
 inputs={n:reviewed(root,ref,n,h) for n,h in m['inputs'].items()}
 for n,b in inputs.items():
  if n.startswith(E+'/'):need(b==git(root,'show',E_FREEZE+':'+n),'exact independent E05 frozen input')
  if n.startswith(F+'/'):need(b==git(root,'show',F_FREEZE+':'+n),'exact independent F05 frozen input')
 e=json.loads(inputs[E+'/manifest.json']);need(e['ordered_after_combined36']['pre']==m['pre'] and e['ordered_after_combined36']['post']==m['e05Intermediate'] and e['ordered_after_combined36']['priorMapSHA256']==m['previousMapSHA'],'exact previous E05 independent manifest')
 spec=importlib.util.spec_from_file_location('composed_f05_exact',root/F/'prepare.py');fp=importlib.util.module_from_spec(spec);spec.loader.exec_module(fp)
 need(fp.STAR_PRE==m['pre'][STAR] and fp.STAR_POST==m['f05Intermediate'][STAR] and fp.HELPER_SHA==m['post'][HELPER],'exact previous independent F05 constants')
 spec=importlib.util.spec_from_file_location('composition_exact_prior36',root/PRIOR);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
 runner,c,third,prior,old,follow,manifest,prior_map,g,first,filelist=p.load(root,ref);initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
 need(prior_map==m['previousMap'] and hashes(final)==prior_map,'exact actual cue-cleared prior36')
 before={STAR:final[STAR],KNOW:reviewed(root,ref,KNOW,m['pre'][KNOW])};need(hashes(before)==m['pre'] and HELPER not in final and not git(root,'ls-tree',ref,'--',HELPER),'exact original preimages')
 ep=inputs[E+'/scope-caption.patch'];fp_raw=inputs[F+'/topic-source.patch'];both={n:h for n,h in m['post'].items() if n!=HELPER}
 e_only=apply_chain(before,[(ep,(STAR,KNOW),m['e05Intermediate'])]);f_only=apply_chain(before,[(fp_raw,(STAR,),m['f05Intermediate'])])
 need(fp.transform(before[STAR],fp_raw)==f_only[STAR],'actual previous F05 independent transform')
 ef=apply_chain(before,[(ep,(STAR,KNOW),m['e05Intermediate']),(fp_raw,(STAR,),both)])
 fe=apply_chain(before,[(fp_raw,(STAR,),m['f05Intermediate']),(ep,(STAR,KNOW),both)])
 need(ef==fe,'both original patch orders commute byte-identically')
 patch=reviewed(root,ref,DIR+'/composition.patch',m['patchSHA'])
 composed=apply_chain(before,[(patch,PRODUCT,m['post'])]);need(composed=={**ef,HELPER:inputs[F+'/AtlasTopicSourceRoute.swift']},'union patch exact reproduction of both independent deltas')
 semantics(before,composed,e_only,f_only)
 need(sha(final[CHECK])==CHECK_SHA,'exact existing imported quote checker unchanged')
 final.update(composed);need(hashes(final)==m['newMap'],'exact composed38 source map')
 host={}
 for n in HOST:
  b=final[n] if n in final else reviewed(root,ref,n,m['host'][n]);need(sha(b)==m['host'][n],'exact host closure '+n);host[n]=b
 need(set(host)==set(m['host']) and b'-> TurnPickup' in host['DuoReader/ReadingWindow.swift'] and b'struct TurnPickup {' in host['DuoReader/ReaderLayout.swift'],'actual complete ReadingWindow/ReaderLayout closure')
 fixture=reviewed(root,ref,DIR+'/'+FIXTURE,m['fixtureSHA']);return m,initial,final,host,fixture
def load(root,ref):
 root=Path(root).resolve();old=Path.cwd()
 try:os.chdir(root);return _load(root,ref)
 finally:os.chdir(old)
def prepare(root,ref,out):
 root=Path(root).resolve();out=Path(out).resolve();need(out!=root and not out.is_relative_to(root) and not os.path.lexists(out),'fresh isolated output outside checkout')
 m,initial,final,host,fixture=load(root,ref);out.mkdir(mode=0o700)
 for n in PRODUCT:
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(final[n]);p.chmod(0o644)
 report=dict(scope='E05-F05 exact composed38 source-only',changed=m['post'],finalMap=m['newMap'],mapSHA=m['newMapSHA'])
 (out/'manifest.json').write_text(json.dumps(report,sort_keys=True,separators=(',',':')));return report
def swift_host(root,ref,swiftc):
 m,initial,final,host,fixture=load(root,ref)
 with tempfile.TemporaryDirectory(prefix='scope-route-pure-host-') as folder:
  d=Path(folder);files=[]
  for n,b in {**host,FIXTURE:fixture}.items():
   p=d/Path(n).name;p.write_bytes(b);files.append(str(p))
  exe=d/'probe';sp.run([swiftc,'-swift-version','5','-parse-as-library',*files,'-o',str(exe)],check=True,timeout=180)
  result=sp.check_output([str(exe)],timeout=30).decode().strip();need(result==MARKER,'actual new composition fixture marker');return result
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--swiftc');a=p.parse_args()
 need(not(a.out and a.swiftc),'select one mode')
 if a.out:print(prepare(a.repo,a.ref,a.out)['mapSHA'])
 elif a.swiftc:print(swift_host(a.repo,a.ref,a.swiftc))
 else:print('E05_F05_COMPOSED38_SOURCE_ONLY_OK',load(a.repo,a.ref)[0]['newMapSHA'])
if __name__=='__main__':main()
