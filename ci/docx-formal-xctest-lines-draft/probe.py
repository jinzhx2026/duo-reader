"""Dormant exact standalone XCTest source-diagnostic localization, fixed public metadata only."""
import argparse,hashlib,json,os,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
ACT='4f54873f510411655525e1f1db2971ea2b2c0bad';PARENT='508edc0068e8db6e8162fa4e860a031818e2b64e';ACT_TREE='f815abdfab067dc8dbfa8066f34682245c890751';PARENT_TREE='8f8b3814859aafcf20f296df8c4d4e57000b2cc7'
WORKFLOW='.github/workflows/duo-docx-formal-xctest-layered-v1.yml';WF_SHA='4bd51ef960647c8940d6461967b4510f9d98893bd00d36ba68c0c77ee6be8f14'
SOURCE='ci/docx-formal-xctest-layered-draft/probe.py';SOURCE_REF='ce805f46507af6646e6ccf76524ef0eacd1245c8';SOURCE_TREE='214959e01b66c657033c5d0c12595de051e2bf40';SOURCE_SHA='6e70e8aab337ac113bbb1d59ba1bd600f16f5a04e3362d3f6971259140f4e063'
OLD_SHA='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f';NEW_SHA='419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1'
LINE_COUNT=368;MAX_ERRORS=128
PHASES=('swift-frontend','xctest-import','xcui-types','historical-driver','renamed-driver')
CATEGORIES=('pass','module-not-found','module-load-or-dependency','source-diagnostic','compiler-crash','timeout-owned-child-exited','owned-child-exit-unconfirmed','output-limit','command-error','unknown-diagnostic')
# Mutually exclusive public source areas, not asserted error locations.
ANCHORS=((1,2,'import'),(3,4,'class-isolation'),(5,21,'basic-xcui-helpers'),(22,62,'system-export-root'),(63,85,'semantic-query-helpers'),(86,179,'reader-picker'),(180,217,'reader-picker-selection'),(218,231,'recording-handshake-source'),(232,273,'export-import-ui'),(274,274,'synthetic-fixture-literal'),(275,306,'initial-reading-anchor'),(307,324,'shelf-reopen'),(325,365,'joint-restore'),(366,368,'terminal-handshake'))
PATTERNS=(
 ('actor-isolation',r'\b(?:main actor|actor-isolated|actor isolation|nonisolated|data race|sendable)\b'),
 ('api-availability',r'\b(?:unavailable|not available|only available|introduced in|obsoleted)\b'),
 ('module',r'\b(?:no such module|could not build .*module|failed to (?:build|load) module|missing required module|unable to find module dependency)\b'),
 ('missing-symbol',r'\b(?:cannot find .* in scope|use of unresolved identifier|cannot find type)\b'),
 ('member-not-found',r'\b(?:has no member|no member named|value of type .* has no member)\b'),
 ('inference',r'\b(?:generic parameter .* could not be inferred|cannot infer contextual base|type of expression is ambiguous|unable to infer)\b'),
 ('typecheck-complexity',r'\b(?:unable to type-check|unable to type check|reasonable time)\b'),
 ('argument',r'\b(?:incorrect argument label|missing argument|extra argument|argument passed to call|argument type)\b'),
 ('conversion',r'\b(?:cannot convert value|cannot assign value|cannot convert return expression|does not conform)\b'),
 ('ambiguous-overload',r'\b(?:ambiguous use|ambiguous reference|no exact matches|no candidate)\b'),
 ('optional-value',r'\b(?:must be unwrapped|value of optional type|optional type)\b'),
 ('inheritance',r'\b(?:cannot inherit|superclass|does not override)\b'),
 ('syntax',r'\b(?:expected expression|expected declaration|consecutive statements|unterminated|expected token)\b'),
)
FAMILIES=tuple(n for n,_ in PATTERNS)+('other-source-error',)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def body_check(old,new):
 need(sha(old)==OLD_SHA and sha(new)==NEW_SHA and len(old.splitlines())==len(new.splitlines())==LINE_COUNT,'exact 368 public test lines')
 need(old.replace(b'final class DOCXRootTests:',b'final class DOCXFormalBaselineRestoreTests:',1)==new and [i for i,(a,b) in enumerate(zip(old.splitlines(),new.splitlines()),1) if a!=b]==[4],'only exact public class line changed')
 # Check anchor boundaries against exact source, not guessed locations.
 for line,s in ((3,b'@MainActor'),(14,b'item.wait(for:'),(90,b'private func readerRoot('),(220,b'FileManager.default.urls'),(232,b'XCUIDevice.shared.orientation'),(274,b'let expected ='),(281,b'intersection(bounds)'),(296,b'swipeUp(velocity:'),(314,b'wait(for:'),(341,b'intersection(bounds)'),(364,b'XCTAssertTrue(restoredTogether')):
  need(s in old.splitlines()[line-1],'exact known public source anchor')
 need([i for a,z,_ in ANCHORS for i in range(a,z+1)]==list(range(1,LINE_COUNT+1)),'public anchor partition')
def preflight(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',SOURCE_REF+'^{tree}').decode().strip()==SOURCE_TREE,'exact prior layered source tree')
 for ref in (ACT,SOURCE_REF,PARENT):git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'rev-parse',PARENT+'^{tree}').decode().strip()==PARENT_TREE,'exact actual layered parent/tree')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact actual layered activation')
 wf=git(repo,'show',ACT+':'+WORKFLOW);need(sha(wf)==WF_SHA and wf==git(repo,'show','HEAD:'+WORKFLOW),'unchanged previous actual layered workflow')
 p=repo/SOURCE;raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==SOURCE_SHA and raw==git(repo,'show',SOURCE_REF+':'+SOURCE)==git(repo,'show','HEAD:'+SOURCE),'exact prior source')
 m=types.ModuleType('docx_exact_layered_line_adapter');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 sources,runner=m.preflight(repo);body_check(sources[3],sources[4]);need(m.TIMEOUTS==(30,45,45,75,75) and m.PHASES==PHASES and m.CATEGORIES==CATEGORIES,'unchanged exact compiler caps and categories')
 return m,sources,runner
def family(message):
 for name,pattern in PATTERNS:
  if re.search(pattern,message,re.I):return name
 return 'other-source-error'
def anchor(line):return next(label for a,z,label in ANCHORS if a<=line<=z)
def summary(result,path,body):
 need(sha(body) in (OLD_SHA,NEW_SHA) and len(body.splitlines())==LINE_COUNT,'exact public body only')
 need(type(result.returncode) is int and type(result.stdout) is type(result.stderr) is bytes and max(len(result.stdout),len(result.stderr))<=1<<20,'bounded compiler output')
 # Match exact actual generated absolute path only. Never emit path, columns,
 # message, code excerpt, arbitrary strings or tool streams.
 pattern=re.compile(r'^'+re.escape(str(path))+r':([0-9]{1,4}):([0-9]{1,6}): error: (.*)$')
 foreign_pattern=re.compile(r'^(?:[^\r\n]*:\d+:\d+: )?error: ')
 groups={};foreign=0;total=0
 for raw in (result.stdout,result.stderr):
  text=raw.decode('utf8','replace')
  for row in text.splitlines():
   hit=pattern.fullmatch(row)
   if hit:
    line,col=map(int,hit.group(1,2));need(1<=line<=LINE_COUNT and col>=1,'exact public source line range')
    name=family(hit.group(3));n,lines=groups.get(name,(0,set()));groups[name]=(n+1,lines|{line});total+=1
   elif foreign_pattern.match(row):foreign+=1
   need(total+foreign<=MAX_ERRORS,'bounded diagnostic error records')
 lines=sorted({v for _,line_set in groups.values() for v in line_set})
 return dict(sourceErrors=total,externalErrorHeaders=foreign,lines=lines,families=[dict(family=n,count=groups[n][0],lines=sorted(groups[n][1])) for n in FAMILIES if n in groups],anchors=sorted({anchor(x) for x in lines}))
def validate_summary(x):
 need(type(x) is dict and set(x)=={'sourceErrors','externalErrorHeaders','lines','families','anchors'},'fixed sanitized summary shape')
 a,b=x['sourceErrors'],x['externalErrorHeaders'];need(type(a) is type(b) is int and min(a,b)>=0 and a+b<=MAX_ERRORS,'bounded fixed counts')
 lines=x['lines'];need(type(lines) is list and lines==sorted(set(lines)) and all(type(i) is int and 1<=i<=LINE_COUNT for i in lines),'exact public unique lines')
 families=x['families'];need(type(families) is list and len(families)<=len(FAMILIES),'bounded family rows')
 seen=[];all_lines=set();count=0
 for row in families:
  need(type(row) is dict and set(row)=={'family','count','lines'} and row['family'] in FAMILIES and row['family'] not in seen,'fixed family')
  ns=row['lines'];n=row['count'];need(type(ns) is list and ns==sorted(set(ns)) and ns and all(type(i) is int and i in lines for i in ns) and type(n) is int and n>=len(ns),'bounded family lines/count')
  seen.append(row['family']);all_lines.update(ns);count+=n
 need(seen==[n for n in FAMILIES if n in seen] and count==a and sorted(all_lines)==lines and x['anchors']==sorted({anchor(i) for i in lines}),'cross-consistent fixed summary')
 return x
def run(m,sources,runner,sdk,frameworks,root):
 body_check(sources[3],sources[4]);observed={};old=m.classify
 def classify(result,path):
  category=old(result,path);body=path.read_bytes();digest=sha(body)
  if digest in (OLD_SHA,NEW_SHA):
   label='historical-driver' if digest==OLD_SHA else 'renamed-driver';need(label not in observed,'one observed body')
   try:
    x=validate_summary(summary(result,path,body));need(category!='source-diagnostic' or x['sourceErrors']>0,'actual source-diagnostic needs exact line')
    observed[label]=dict(status='localized',summary=x)
   except ValueError:observed[label]=dict(status='bounded-summary-rejected')
  return category
 m.classify=classify
 try:rows=m.run_layers(sources,runner,sdk,frameworks,root);complete=m.validate(rows)
 finally:m.classify=old
 if len(rows)>=4:need(all(x['category']=='pass' for x in rows[:3]),'same-host minimal prefix required')
 allowed={x['phase'] for x in rows[3:]};need(set(observed)<=allowed,'no unexecuted source body')
 for row in rows[3:]:
  if row['category'] in ('pass','source-diagnostic','module-not-found','module-load-or-dependency','compiler-crash','unknown-diagnostic'):
   need(row['phase'] in observed,'actual compiler result has localization disposition')
 return rows,observed,complete
def emit(rows,observed):
 # Revalidate everything before emitting even one marker.
 need(type(rows) is list and 1<=len(rows)<=len(PHASES) and type(observed) is dict,'exact result shape')
 for i,row in enumerate(rows):
  need(type(row) is dict and set(row)=={'phase','category'} and row['phase']==PHASES[i] and row['category'] in CATEGORIES,'fixed phase/category output')
  if i and rows[i-1]['category']!='pass':need(i==4 and rows[i-1]['category']=='source-diagnostic','exact admitted prefix')
 need(set(observed)<={row['phase'] for row in rows[3:]},'only actual public body results')
 for value in observed.values():
  need(type(value) is dict and (set(value)=={'status'} and value['status']=='bounded-summary-rejected' or set(value)=={'status','summary'} and value['status']=='localized'),'fixed localization status')
  if value['status']=='localized':validate_summary(value['summary'])
 for row in rows:
  print('DOCX LINE '+row['phase']+' '+row['category'])
  label=row['phase']
  if label in observed:
   value=observed[label]
   print('DOCX LINE '+label+' '+value['status'])
   if value['status']=='localized':print('DOCX LINE '+label+' '+json.dumps(value['summary'],sort_keys=True,separators=(',',':')))
 print('DOCX LINE NO APP OR SIMULATOR')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 try:
  m,sources,runner=preflight(a.repo)
  if not a.execute:print('DOCX LINE EXACT SOURCE ONLY OK')
  else:
   sdk,frameworks=m.admit(runner)
   with tempfile.TemporaryDirectory(prefix='docx-xctest-lines-') as work:rows,details,complete=run(m,sources,runner,sdk,frameworks,work)
   emit(rows,details);raise SystemExit(0 if complete else 2)
 except Exception:print('DOCX LINE PREFLIGHT OR EVIDENCE BLOCKED');raise SystemExit(1)
