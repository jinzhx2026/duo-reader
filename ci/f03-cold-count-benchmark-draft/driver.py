"""Exact actual36/F03 synthetic Apple host benchmark driver. No native execution by default."""
import argparse,hashlib,importlib.util,json,os,platform,re,shutil,statistics,subprocess as sp,sys,tempfile,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACT='78e94919ff2500b96f36e271248faf99b0763621';TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
RUN='ci/combined36-purge-filelist-draft/run.py';RUN_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
FREEZE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';FREEZE_TREE='8d56ac14549d661157cc9c097b18ba10463f800d'
PATCH='ci/f03-cold-count-draft/cold-count.patch';PATCH_SHA='4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2'
FIX='ci/f03-cold-count-draft/ColdCountCheck.swift';FIX_SHA='56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03';PARSER_SHA='9dafc2cfb47379d1656bac2658db4869231568629433f6c21ce33e84248a3972'
BENCH_SHA='1c439d145a06a7c1bc89d5cd80bbf15a8751d52832bfb88eb6ce2c9ec5ae8ba3'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
PRE={'DuoReader/CollectionPassages.swift':'6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0','DuoReader/PassageIndex.swift':'96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e'}
POST={'DuoReader/CollectionPassages.swift':'37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68','DuoReader/PassageIndex.swift':'8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d'}
BOOKS=169;ROWS=128;TOTAL=21632;BYTES=2757745;PAIRS=5;PHASES=('legacy','healthy','damage','damaged');VARIANTS=('baseline','candidate')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=180,umask=0o022)
def exact(repo,ref,n,h):
 p=repo/n;raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n),'exact tracked input '+n);return raw
def source(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source')
 ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',c,ref)
 patch=exact(repo,ref,PATCH,PATCH_SHA);f=exact(repo,ref,FIX,FIX_SHA)
 need(patch==git(repo,'show',FREEZE+':'+PATCH) and f==git(repo,'show',FREEZE+':'+FIX),'exact frozen F03 source')
 parser=f.split(b'@main',1)[0];need(len(parser)==770 and sha(parser)==PARSER_SHA,'exact prior synthetic parser prefix')
 bench=(HERE/'Benchmark.swift').read_bytes();need(sha(bench)==BENCH_SHA,'exact benchmark test source')
 out.mkdir(mode=0o700)
 with tempfile.TemporaryDirectory(prefix='f03-actual36-') as t:
  clone=Path(t)/'clone';git(repo,'clone','--shared','--no-checkout',str(repo),str(clone));git(clone,'checkout','--detach',ACT)
  p=clone/RUN;need(sha(p.read_bytes())==RUN_SHA,'actual compiler runner')
  cwd=Path.cwd();paths=sys.path[:]
  try:
   os.chdir(clone);spec=importlib.util.spec_from_file_location('f03_actual36',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);a=m.load(clone,ACT);_,final=a[5].reconstruct(clone,ACT)
  finally:os.chdir(cwd);sys.path[:]=paths
  hashes={n:sha(b) for n,b in final.items()};need(len(hashes)==36 and sha(canon(hashes))==MAP and {n:hashes[n] for n in PRE}==PRE,'exact actual36 two paths')
  need(not git(clone,'status','--porcelain'),'actual clone changed')
  scratch=Path(t)/'patch';scratch.mkdir();pf=Path(t)/'cold.patch';pf.write_bytes(patch)
  for n in PRE:
   p=scratch/n;p.parent.mkdir(exist_ok=True);p.write_bytes(final[n]);p.chmod(0o644)
  names={q.split(b'\t',2)[2].decode() for q in git(scratch,'apply','--numstat','-z',str(pf)).split(b'\0') if q};need(names==set(PRE),'exact two path patch')
  git(scratch,'apply','--check','--whitespace=error',str(pf));git(scratch,'apply','--whitespace=error',str(pf));after={n:(scratch/n).read_bytes() for n in PRE};need({n:sha(v) for n,v in after.items()}==POST,'exact candidate source')
  git(scratch,'apply','--reverse',str(pf));need(all((scratch/n).read_bytes()==final[n] for n in PRE),'exact patch reversal');git(scratch,'apply',str(pf));need(all((scratch/n).read_bytes()==after[n] for n in PRE),'exact reapplication')
  for variant,src in (('baseline',final),('candidate',after)):
   folder=out/variant;folder.mkdir(mode=0o700)
   for n in PRE:(folder/Path(n).name).write_bytes(src[n])
   (folder/'SyntheticImportedBook.swift').write_bytes(parser);(folder/'Benchmark.swift').write_bytes(bench)
 return dict(baseline=PRE,candidate=POST,parserSHA256=PARSER_SHA,benchmarkSHA256=BENCH_SHA,actualMap=MAP)
def compile_args(folder,binary):
 return ['xcrun','--sdk','macosx','swiftc','-swift-version','5','-O','-parse-as-library',str(folder/'CollectionPassages.swift'),str(folder/'PassageIndex.swift'),str(folder/'SyntheticImportedBook.swift'),str(folder/'Benchmark.swift'),'-lsqlite3','-o',str(binary)]
def paragraph(n,i):
 marker='雾灯 OrbitLanternAcrossTheReef' if (n,i)==(168,117) else ('雾尾 OrbitLanternTailWitnessUnique' if (n,i)==(168,127) else '波光')
 return f'航行手记第{n}册第{i}段。{marker}。渡船绕过岛屿，海鸟在码头边低飞。The tide turns near the northern pier.'
def corpus():
 data={}
 for n in range(BOOKS):
  raw='\n'.join(paragraph(n,i) for i in range(ROWS)).encode();d=sha(raw);need(d+'.txt' not in data,'duplicate corpus digest');data[d+'.txt']=raw
 need(len(data)==BOOKS and sum(map(len,data.values()))==BYTES,'exact corpus byte count');return data
def fingerprints(root,want):
 need(root.is_dir() and root.resolve()==root,'unsafe synthetic root')
 expected=set(want)|{'PassageCache'};need({p.name for p in root.iterdir()}==expected,'unexpected synthetic root inventory')
 folder=root/'PassageCache';need(folder.is_dir() and folder.resolve()==folder and {p.name for p in folder.iterdir()}=={'index.sqlite'},'database not closed or unexpected wal/shm/journal')
 result={}
 for n in sorted(want):
  p=root/n;need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.read_bytes()==want[n],'synthetic original bytes changed');result[n]=dict(bytes=len(want[n]),sha256=sha(want[n]))
 db=folder/'index.sqlite';need(db.is_file() and db.resolve()==db and db.stat().st_nlink==1 and 0<db.stat().st_size<=64<<20,'unsafe synthetic database')
 data=db.read_bytes();result['PassageCache/index.sqlite']=dict(bytes=len(data),sha256=sha(data));return result
def paired_order(i):need(type(i) is int and 0<=i<PAIRS,'invalid pair');return VARIANTS if i%2==0 else VARIANTS[::-1]
def validate(r,variant,phase):
 need(type(r) is dict and set(r)=={'version','pid','variant','phase','books','originalRows','bytes','parses','targetParses','otherParses','facts','repaired','tailHits','unavailable','nanos'},'exact report schema')
 need((r['version'],r['variant'],r['phase'])==('F03-HOST-COLD-COUNT-BENCH-1',variant,phase) and type(r['pid']) is int and r['pid']>0,'actual process/phase identity')
 for k,n in (('books',BOOKS),('originalRows',TOTAL),('bytes',BYTES)):need(type(r[k]) is int and r[k]==n,'actual corpus count')
 candidate=variant=='candidate';damaged=phase=='damage' or (phase=='damaged' and not candidate)
 wanted=BOOKS if phase=='seed' or (phase=='legacy' and candidate) else (1 if phase=='damaged' and candidate else 0)
 for k,n in (('parses',wanted),('targetParses',1 if wanted else 0),('otherParses',wanted-(1 if wanted else 0))):need(type(r[k]) is int and r[k]==n,'actual parser counts')
 facts=dict(rows=TOTAL-int(damaged),books=BOOKS,targetRows=ROWS-int(damaged),countTable=candidate,witnesses=BOOKS if candidate else 0,witnessRows=TOTAL if candidate else 0)
 need(canon(r['facts'])==canon(facts),'actual derived/witness facts')
 repaired=not damaged;tail=-1 if phase=='damage' else int(repaired);unavailable=-1 if phase=='damage' else 0
 need(r['repaired'] is repaired and type(r['tailHits']) is int and r['tailHits']==tail and type(r['unavailable']) is int and r['unavailable']==unavailable,'actual result correctness or untimed damage sentinel')
 keys={'reconcile','hotReconcile','hotHit','hotLongMiss'} if phase=='healthy' else ({'reconcile'} if phase in ('legacy','damaged') else set())
 need(type(r['nanos']) is dict and set(r['nanos'])==keys and all(type(x) is int and 0<x<=120_000_000_000 for x in r['nanos'].values()),'exact positive measured durations')
 return r
def medians(pairs):
 need(type(pairs) is list and len(pairs)==PAIRS,'all five complete pairs required')
 pids=set()
 for i,p in enumerate(pairs):
  need(p['pair']==i and tuple(p['order'])==paired_order(i) and p['closedCopiesIdentical'] is True,'paired execution/copy order and closed byte identity')
  seed_digest=p['seedFingerprintSHA256'];need(type(seed_digest) is str and re.fullmatch(r'[a-f0-9]{64}',seed_digest) and p['copyFingerprintSHA256']=={v:seed_digest for v in VARIANTS} and p['executionOrder']==[dict(phase=k,variants=list(paired_order(i))) for k in PHASES],'exact paired copy fingerprints and execution order')
  need(set(p['reports'])==set(VARIANTS) and all(set(p['reports'][v])==set(PHASES) for v in VARIANTS),'complete phase inventory')
  for v,phase,raw in [('baseline','seed',p['seed'])]+[(v,phase,p['reports'][v][phase]) for v in VARIANTS for phase in PHASES]:
   r=validate(raw,v,phase);need(r['pid'] not in pids,'fresh process PID repeated');pids.add(r['pid'])
 out={}
 for phase in ('legacy','healthy','damaged'):
  keys=pairs[0]['reports']['baseline'][phase]['nanos']
  out[phase]={}
  for metric in keys:
   a=[p['reports']['baseline'][phase]['nanos'][metric] for p in pairs];z=[p['reports']['candidate'][phase]['nanos'][metric] for p in pairs]
   row=dict(baselineMedianNanos=statistics.median(a),candidateMedianNanos=statistics.median(z))
   if phase=='damaged':row['comparison']='baseline-wrong-result-not-performance-win'
   else:row.update(pairedMedianDeltaNanos=statistics.median([y-x for x,y in zip(a,z)]),pairedMedianRatio=statistics.median([y/x for x,y in zip(a,z)]),comparison='same-result-synthetic-host-only')
   out[phase][metric]=row
 return out
def actual_run(repo,out):
 repo=Path(repo).resolve();out=Path(out).resolve();need(platform.system()=='Darwin' and platform.machine()=='arm64','Apple Silicon macOS only; no Linux timing')
 need(not out.exists() and not out.is_relative_to(repo),'fresh disjoint result')
 start=time.monotonic();deadline=start+1800
 ref=git(repo,'rev-parse','HEAD').decode().strip();raw=exact(repo,ref,COLLECT,COLLECT_SHA)
 v=types.ModuleType('bounded_bench');v.__file__=str(repo/COLLECT);exec(compile(raw,v.__file__,'exec'),v.__dict__);run=v.bounded_run
 def command(args,seconds):
  remaining=deadline-time.monotonic();need(remaining>0,'total benchmark deadline');p=run(args,timeout=min(seconds,remaining),check=False,capture_output=True,text=True);need(p.returncode==0,'benchmark compiler/process failed')
  return v.decode(p.stdout).strip()
 need(command(['xcodebuild','-version'],30)=='Xcode 27.3\nBuild version 27C47','exact Apple toolchain')
 with tempfile.TemporaryDirectory(prefix='f03-cold-count-benchmark-') as t:
  root=Path(t).resolve();src=root/'source'
  source_info=json.loads(command([sys.executable,'-B',str(Path(__file__).resolve()),'prepare','--repo',str(repo),'--out',str(src)],180))
  need(source_info==dict(baseline=PRE,candidate=POST,parserSHA256=PARSER_SHA,benchmarkSHA256=BENCH_SHA,actualMap=MAP),'exact subprocess source preparation')
  bins={};binary_hashes={}
  for variant in VARIANTS:
   folder=src/variant;binary=root/(variant+'-bench')
   command(compile_args(folder,binary),300);need(binary.is_file() and binary.resolve()==binary and binary.stat().st_nlink==1 and 0<binary.stat().st_size<=128<<20,'actual compiled binary')
   need(command(['xcrun','lipo','-archs',str(binary)],30)=='arm64','actual binary architecture');bins[variant]=binary;binary_hashes[variant]=sha(binary.read_bytes())
  want=corpus();pairs=[]
  def phase(v,k,path):
   need(time.monotonic()<deadline,'total benchmark deadline')
   need(sha(bins[v].read_bytes())==binary_hashes[v],'actual binary drift')
   raw=command([str(bins[v]),k,v,str(path)],120);need(len(raw)<=32<<10 and len(raw.splitlines())==1,'one bounded actual report')
   r=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
   return validate(r,v,k)
  for n in range(PAIRS):
   pairroot=root/f'pair-{n}';pairroot.mkdir(mode=0o700);seedroot=pairroot/'seed';seedroot.mkdir(mode=0o700)
   seed=phase('baseline','seed',seedroot);closed=fingerprints(seedroot,want);order=paired_order(n);dirs={};copies={};execution=[]
   for v in order:
    need(time.monotonic()<deadline,'total benchmark deadline');dest=pairroot/v;shutil.copytree(seedroot,dest,symlinks=False);actual=fingerprints(dest,want);need(actual==closed,'closed seed copy byte identity');dirs[v]=dest;copies[v]=sha(canon(actual))
   reports={v:{} for v in VARIANTS}
   for k in PHASES:
    execution.append(dict(phase=k,variants=list(order)))
    for v in order:
     reports[v][k]=phase(v,k,dirs[v]);fingerprints(dirs[v],want)
   pairs.append(dict(pair=n,order=list(order),closedCopiesIdentical=True,seedFingerprintSHA256=sha(canon(closed)),copyFingerprintSHA256=copies,executionOrder=execution,seed=seed,reports=reports))
  metrics=medians(pairs);need(time.monotonic()<deadline,'benchmark total deadline')
  result=dict(version='F03-COLD-COUNT-BENCHMARK-1',scope='Apple-host-synthetic-process-cold-not-OS-cache-or-device',source=source_info,binarySHA256=binary_hashes,pairs=pairs,medians=metrics,elapsedSeconds=time.monotonic()-start,actualAppleSwift=True)
  with out.open('xb') as f:f.write(canon(result)+b'\n')
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate report key');d[k]=v
 return d
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','run'));p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.mode=='check':
  with tempfile.TemporaryDirectory() as t:print(canon(source(a.repo,Path(t)/'source')).decode())
 elif a.mode=='prepare':
  need(a.out is not None,'fresh source output required');os.umask(0o077);print(canon(source(a.repo,a.out)).decode())
 else:need(a.out is not None,'new result output required');os.umask(0o077);actual_run(a.repo,a.out)
