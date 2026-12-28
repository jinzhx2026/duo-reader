"""Dormant exact standalone XCTest assertion namespace admission; no app or raw."""
import argparse,hashlib,json,re,subprocess as sp,tempfile,types
from pathlib import Path
ACT='67200479f13fc18cedd5efee424b423bb02fb54e';ACT_TREE='ffc6bcc5d7cfca6249c513d5fbdcd29c5f11415b';PARENT='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a'
WORKFLOW='.github/workflows/duo-docx-formal-xctest-lines-v2.yml';WF_SHA='be4b20f3f984b155121b14a956349fd272542ea6a10669610b31dfd81cd04c7a'
SOURCE='ci/docx-formal-xctest-lines-draft/probe.py';SOURCE_REF='08901082ea9fe215801edd3a24a6b73e7101f5d1';SOURCE_TREE='fc9191c95cfb7802ee98df59498bd2d10da251b3';SOURCE_SHA='24abdd262610e1298f052161eb920f115065f241ce46a256a8113fc12318cee1'
HIST='8fe7590adc0fdedff1262916dce9e0383658c656';HIST_RUN='ci/docx-anchor-native-draft/run.sh';HIST_RUN_SHA='0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4'
OLD_SHA='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f';NEW_SHA='419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1'
ACTUAL_LINES=(13,14,15,51,60,123,177,193,196,197,198,213,214,239,242,251,254,255,261,263,272,273,288,289,298,299,300,301,309,310,312,313,314,315,323,324,362,363,364)
CALLS=('XCTAssertTrue','XCTAssertFalse','XCTAssertEqual','XCTAssertGreaterThan','XCTFail','XCTUnwrap')
COUNTS=(21,6,7,1,3,1)
PHASES=('swift-frontend','xctest-import','xcui-types','unqualified-assertions','qualified-assertions')
TIMEOUTS=(30,45,45,45,45);MAX_ERRORS=32
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def inspect(old,new):
 need(sha(old)==OLD_SHA and sha(new)==NEW_SHA,'exact public drivers')
 def calls(raw):
  rows={}
  for i,line in enumerate(raw.decode().splitlines(),1):
   names=re.findall(r'\b(XCT\w+)\(',line)
   if names:need(len(names)==1 and names[0] in CALLS,'exact known public assertion call');rows[i]=names[0]
  return rows
 a,b=calls(old),calls(new);need(a==b and tuple(a)==ACTUAL_LINES and tuple(list(a.values()).count(n) for n in CALLS)==COUNTS,'all and only exact observed missing-symbol lines are public assertion call sites')
 return a
def make(qualified):
 q='XCTest.' if qualified else ''
 return ('import XCTest\n@MainActor\nfinal class AssertionAdmission: XCTestCase {\n    func testNames() throws {\n'
  +f'        {q}XCTAssertTrue(true)\n        {q}XCTAssertFalse(false)\n        {q}XCTAssertEqual(1, 1)\n        {q}XCTAssertGreaterThan(2, 1)\n        {q}XCTFail("synthetic typecheck only")\n        _ = try {q}XCTUnwrap(Optional(1))\n'
  +'    }\n}\n').encode()
def preflight(repo):
 repo=Path(repo).resolve()
 for ref in (ACT,PARENT,SOURCE_REF,HIST):git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact actual V2 one-workflow activation')
 raw=git(repo,'show',ACT+':'+WORKFLOW);need(sha(raw)==WF_SHA and raw==git(repo,'show','HEAD:'+WORKFLOW),'exact actual V2 workflow unchanged')
 # Recorded actual hosted native route uses the same 27.3 deployment override;
 # therefore no arbitrary lower target or changed search paths.
 hist=git(repo,'show',HIST+':'+HIST_RUN);need(sha(hist)==HIST_RUN_SHA and b'IPHONEOS_DEPLOYMENT_TARGET=27.3' in hist and b'xcodebuild build-for-testing' in hist,'exact prior hosted project build context')
 p=repo/SOURCE;src=p.read_bytes()
 need(git(repo,'rev-parse',SOURCE_REF+'^{tree}').decode().strip()==SOURCE_TREE and p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(src)==SOURCE_SHA and src==git(repo,'show',SOURCE_REF+':'+SOURCE)==git(repo,'show','HEAD:'+SOURCE),'exact prior line source')
 lines=types.ModuleType('exact_docx_assertion_source');lines.__file__=str(p);exec(compile(src,str(p),'exec'),lines.__dict__)
 old,sources,runner=lines.preflight(repo);inspect(sources[3],sources[4])
 need(old.PHASES[:3]==PHASES[:3] and old.TIMEOUTS[:3]==TIMEOUTS[:3] and old.FLAGS==['xcrun','--sdk','iphonesimulator','swiftc','-swift-version','5','-target','arm64-apple-ios27.3-simulator'],'exact same-host minimum/flags')
 return lines,old,tuple(sources[:3])+(make(False),make(True)),runner
def summarize(lines,result,path,body):
 need(body in (make(False),make(True)) and type(result.returncode) is int and type(result.stdout) is type(result.stderr) is bytes and max(len(result.stdout),len(result.stderr))<=1<<20,'exact bounded public microprobe')
 pattern=re.compile(r'^'+re.escape(str(path))+r':([0-9]{1,3}):([0-9]{1,6}): error: (.*)$')
 foreign_pattern=re.compile(r'^(?:[^\r\n]*:\d+:\d+: )?error: ')
 groups={};context=foreign=total=0
 for raw in (result.stdout,result.stderr):
  for row in raw.decode('utf8','replace').splitlines():
   hit=pattern.fullmatch(row)
   if hit:
    line,col=map(int,hit.group(1,2));need(1<=line<=12 and col>=1,'valid exact microprobe line')
    if 5<=line<=10:
     name=CALLS[line-5];family=lines.family(hit.group(3));key=(name,family);groups[key]=groups.get(key,0)+1;total+=1
    else:context+=1
   elif foreign_pattern.match(row):foreign+=1
   need(total+context+foreign<=MAX_ERRORS,'bounded error header count')
 return dict(assertionSiteErrors=total,contextErrors=context,externalErrorHeaders=foreign,sites=[dict(publicCall=n,family=f,count=groups[(n,f)]) for n in CALLS for f in lines.FAMILIES if (n,f) in groups])
def validate_summary(lines,s):
 need(type(s) is dict and set(s)=={'assertionSiteErrors','contextErrors','externalErrorHeaders','sites'},'fixed summary shape')
 counts=[s[n] for n in ('assertionSiteErrors','contextErrors','externalErrorHeaders')]
 need(all(type(n) is int and n>=0 for n in counts) and sum(counts)<=MAX_ERRORS,'fixed count bound')
 rows=s['sites'];need(type(rows) is list and len(rows)<=MAX_ERRORS,'bounded fixed sites')
 keys=[];total=0
 for x in rows:
  need(type(x) is dict and set(x)=={'publicCall','family','count'} and x['publicCall'] in CALLS and x['family'] in lines.FAMILIES and type(x['count']) is int and x['count']>0,'only public call/fixed family')
  key=(x['publicCall'],x['family']);need(key not in keys,'unique site/family');keys.append(key);total+=x['count']
 need(total==counts[0] and keys==[(n,f) for n in CALLS for f in lines.FAMILIES if (n,f) in keys],'consistent fixed count/order')
 return s
def run(lines,old,sources,runner,sdk,frameworks,root):
 need(tuple(sources[:3])==old.PROBES and tuple(sources[3:])==(make(False),make(True)),'exact minimum and public symbol probes')
 root=Path(root).resolve();need(root.is_dir() and not any(root.iterdir()),'fresh empty owned scratch')
 rows=[]
 for i,(label,seconds,source) in enumerate(zip(PHASES,TIMEOUTS,sources)):
  # Independent qualified spelling admitted only after same-host minimum
  # and unqualified pass or actual source-diagnostic; never infra retry.
  if rows and rows[-1]['category']!='pass' and not (i==4 and rows[-1]['category']=='source-diagnostic'):break
  layer=root/label;layer.mkdir(mode=0o700);cache=layer/'modcache';cache.mkdir(mode=0o700);p=layer/'Admission.swift'
  with p.open('xb') as f:f.write(source)
  argv=old.FLAGS+['-sdk',sdk,'-F',frameworks,'-module-cache-path',str(cache),'-typecheck',str(p)]
  detail=None
  try:
   result=runner(argv,timeout=seconds,check=False,capture_output=True,text=True);category=old.classify(result,p)
   if i>=3:
    try:
     x=validate_summary(lines,summarize(lines,result,p,source));need(category!='source-diagnostic' or x['assertionSiteErrors']+x['contextErrors']>0,'exact localized source diagnostic');detail=dict(status='localized',summary=x)
    except ValueError:detail=dict(status='bounded-summary-rejected')
  except sp.TimeoutExpired as exc:category='timeout-owned-child-exited' if exc.cmd==argv and exc.timeout==seconds else 'command-error'
  except Exception as exc:category='output-limit' if type(exc).__name__=='OutputLimit' else 'owned-child-exit-unconfirmed' if str(exc)=='owned inventory child exit unconfirmed' else 'command-error'
  need(category in old.CATEGORIES and p.read_bytes()==source,'exact fixed category and source')
  row=dict(phase=label,category=category)
  if detail is not None:row['localization']=detail
  rows.append(row)
 return rows
def validate(lines,old,rows):
 need(type(rows) is list and 1<=len(rows)<=len(PHASES),'bounded ordered rows')
 for i,row in enumerate(rows):
  need(type(row) is dict and set(row) in ({'phase','category'},{'phase','category','localization'}) and row['phase']==PHASES[i] and row['category'] in old.CATEGORIES,'fixed phase/category')
  if i and rows[i-1]['category']!='pass':need(i==4 and rows[i-1]['category']=='source-diagnostic','strict same-host minimum')
  if 'localization' in row:
   x=row['localization'];need(i>=3 and type(x) is dict and (set(x)=={'status'} and x['status']=='bounded-summary-rejected' or set(x)=={'status','summary'} and x['status']=='localized'),'fixed localization only for actual assertion probes')
   if x['status']=='localized':validate_summary(lines,x['summary'])
  elif i>=3:need(row['category'] in ('timeout-owned-child-exited','owned-child-exit-unconfirmed','output-limit','command-error'),'actual compiler result needs localization disposition')
 if len(rows)<len(PHASES):need(rows[-1]['category']!='pass' and not (len(rows)==4 and rows[-1]['category']=='source-diagnostic'),'complete admitted prefix')
 return len(rows)==len(PHASES) and all(x['category']=='pass' for x in rows)
def emit(lines,old,rows):
 complete=validate(lines,old,rows)
 for row in rows:
  print('DOCX ASSERTION '+json.dumps(row,sort_keys=True,separators=(',',':')))
 print('DOCX ASSERTION NO APP OR SIMULATOR')
 return 0 if complete else 2
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 try:
  lines,old,sources,runner=preflight(a.repo)
  if not a.execute:print('DOCX ASSERTION EXACT SOURCE ONLY OK')
  else:
   sdk,frameworks=old.admit(runner)
   with tempfile.TemporaryDirectory(prefix='docx-assertion-') as work:rows=run(lines,old,sources,runner,sdk,frameworks,work)
   raise SystemExit(emit(lines,old,rows))
 except Exception:print('DOCX ASSERTION PREFLIGHT OR EVIDENCE BLOCKED');raise SystemExit(1)
