"""Distinct synthetic Apple-host hot query benchmark, exact selected36 vs cold-count slice."""
import argparse,hashlib,json,os,platform,re,statistics,subprocess as sp,sys,tempfile,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCOPE='ci/combined36-f02-f03-e06-d06-compile-draft/scope.py';SCOPE_SHA='576bb41ec44f6401ca701b114164a4331505b8f24e7c4baa2730e279bad05220'
PARSER='ci/f02-f03-host-fixture-draft/SyntheticImportedBook.swift';PARSER_SHA='9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb'
BENCH_SHA='78a6cf85f58df57206c4508854e28e53716f7bda5435556c7bdcbc17ee7122fb'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542'
LEGACY={'DuoReader/CollectionPassages.swift':'37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68','DuoReader/PassageIndex.swift':'8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d'}
SELECTED={'DuoReader/CollectionPassages.swift':'b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174','DuoReader/PassageIndex.swift':'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'}
VARIANTS=('legacy','selected');PAIRS=3
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and git(repo,'show','HEAD:'+n)==raw,'exact tracked source '+n);return raw
def module(repo,n,h):
 m=types.ModuleType('selected_cap_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,h),m.__file__,'exec'),m.__dict__);return m
def source(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(Path.cwd().resolve()==repo and not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source root')
 m=module(repo,SCOPE,SCOPE_SHA);actual,merged=m.assembly(repo)
 hashes=lambda x:{n:sha(b) for n,b in x.items()}
 need(len(actual)==len(merged)==36 and sha(canonical(hashes(actual)))==OLD_MAP and sha(canonical(hashes(merged)))==NEW_MAP,'exact actual/selected map')
 patches,*_=m.source_inputs(repo);legacy=m.pair({n:actual[n] for n in LEGACY},patches[2]);selected={n:merged[n] for n in SELECTED}
 need(hashes(legacy)==LEGACY and hashes(selected)==SELECTED,'exact benchmark worker/index slices')
 parser=exact(repo,PARSER,PARSER_SHA);bench=(HERE/'Benchmark.swift').read_bytes();need(sha(bench)==BENCH_SHA,'exact workload bytes')
 out.mkdir(mode=0o700)
 for v,rows in (('legacy',legacy),('selected',selected)):
  d=out/v;d.mkdir(mode=0o700)
  for n,b in rows.items():(d/Path(n).name).write_bytes(b)
  (d/'SyntheticImportedBook.swift').write_bytes(parser);(d/'Benchmark.swift').write_bytes(bench)
 return dict(actual36=OLD_MAP,selected36=NEW_MAP,legacy=LEGACY,selected=SELECTED,parserSHA256=PARSER_SHA,benchmarkSHA256=BENCH_SHA)
def expected(v):
 need(v in VARIANTS,'variant');count=100 if v=='selected' else 0
 return {**{'healthy-'+s:[100,0] for s in ('long','short')},**{'invalid-'+s:[count,1] for s in ('long','short')},**{'selected-'+s:[count,0] for s in ('long','short')},'excluded-only':[0,1]}
def validate(r,v):
 need(type(r) is dict and set(r)=={'version','variant','pid','books','rows','bytes','results','nanos'} and r['version']=='F03-SELECTED-CAP-HOST-1' and r['variant']==v and type(r['pid']) is int and r['pid']>0,'actual report identity')
 need(all(type(r[n]) is int and r[n]==a for n,a in [('books',169),('rows',21632),('bytes',2757745)]) and canonical(r['results'])==canonical(expected(v)),'actual workload and results')
 need(type(r['nanos']) is dict and set(r['nanos'])==set(expected(v)) and all(type(xs) is list and len(xs)==5 and all(type(x) is int and 0<x<=120_000_000_000 for x in xs) for xs in r['nanos'].values()),'five actual positive samples per query')
 return r
def summarize(pairs):
 need(type(pairs) is list and len(pairs)==PAIRS,'all pairs required');seen=set()
 for i,p in enumerate(pairs):
  order=list(VARIANTS if i%2==0 else VARIANTS[::-1]);need(p['order']==order and set(p['reports'])==set(VARIANTS),'exact alternating variant order')
  for v in order:
   r=validate(p['reports'][v],v);need(r['pid'] not in seen,'fresh process identity');seen.add(r['pid'])
 out={}
 for n in expected('legacy'):
  a=[statistics.median(p['reports']['legacy']['nanos'][n]) for p in pairs]
  b=[statistics.median(p['reports']['selected']['nanos'][n]) for p in pairs]
  row=dict(legacyMedianNanos=statistics.median(a),selectedMedianNanos=statistics.median(b))
  if expected('legacy')[n]==expected('selected')[n]:row.update(comparison='same-result-synthetic-hot-search',pairedMedianRatio=statistics.median([y/x for x,y in zip(a,b)]))
  else:row.update(comparison='wrong-legacy-result-no-speedup-ratio')
  out[n]=row
 return out
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def actual(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(platform.system()=='Darwin' and platform.machine()=='arm64' and not out.exists() and not out.is_relative_to(repo),'actual Apple host and fresh disjoint output only')
 run=module(repo,COLLECT,COLLECT_SHA);deadline=time.monotonic()+1800
 def command(args,seconds):
  remaining=deadline-time.monotonic();need(remaining>0,'bounded benchmark deadline');p=run.bounded_run(args,timeout=min(seconds,remaining),check=False,capture_output=True,text=True);need(p.returncode==0,'actual benchmark command failed');return run.decode(p.stdout).strip()
 need(command(['xcodebuild','-version'],30)=='Xcode 27.3\nBuild version 27C47','exact Apple toolchain')
 with tempfile.TemporaryDirectory(prefix='f03-selected-cap-') as t:
  root=Path(t).resolve();info=source(repo,root/'src');bins={};digests={}
  for v in VARIANTS:
   d=root/'src'/v;binary=root/(v+'-bench');command(['xcrun','--sdk','macosx','swiftc','-swift-version','5','-O','-parse-as-library',*[str(d/n) for n in ('CollectionPassages.swift','PassageIndex.swift','SyntheticImportedBook.swift','Benchmark.swift')],'-lsqlite3','-o',str(binary)],300)
   need(binary.is_file() and binary.resolve()==binary and binary.stat().st_nlink==1 and 0<binary.stat().st_size<=128<<20 and command(['xcrun','lipo','-archs',str(binary)],30)=='arm64','exact actual arm64 binary');bins[v]=binary;digests[v]=sha(binary.read_bytes())
  pairs=[]
  for i in range(PAIRS):
   order=list(VARIANTS if i%2==0 else VARIANTS[::-1]);reports={}
   for v in order:
    d=root/f'{i}-{v}';d.mkdir(mode=0o700);need(sha(bins[v].read_bytes())==digests[v],'actual binary unchanged')
    raw=command([str(bins[v]),v,str(d)],240);need(len(raw)<=32<<10 and len(raw.splitlines())==1,'one bounded report')
    reports[v]=validate(json.loads(raw,object_pairs_hook=unique),v)
   pairs.append(dict(order=order,reports=reports))
  result=dict(version='F03-SELECTED-CAP-BENCHMARK-1',scope='synthetic-Apple-host-hot-query-not-device-or-OS-cold',source=info,binarySHA256=digests,pairs=pairs,medians=summarize(pairs))
  need(time.monotonic()<deadline,'bounded benchmark deadline')
  with out.open('xb') as f:f.write(canonical(result)+b'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','run'));p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.mode=='check':
  with tempfile.TemporaryDirectory() as t:print(canonical(source(a.repo,Path(t).resolve()/'source')).decode())
 else:
  need(a.out is not None,'fresh output required');os.umask(0o077)
  if a.mode=='prepare':print(canonical(source(a.repo,a.out)).decode())
  else:actual(a.repo,a.out)
