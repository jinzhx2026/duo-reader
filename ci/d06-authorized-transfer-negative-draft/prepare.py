"""Exact selected36 candidate-only async download fixture; no actual provider."""
import argparse,hashlib,importlib.util,json,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACT='79523b11180041ffaadcdb7b52a444a700226812';TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7'
WORKFLOW='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';WORKFLOW_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
DOC='38556b6b1240dc225e1bee7a3f69cba8a87c1e51';DOC_TREE='ccab4f2d012dda7a0a0a55c9b800f4e9fdf0e815'
NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='2ba5a189f6e8a13ebe915d7a4be1aab574f7332e4ff1c774d4381fd12695ea73'
SCOPE='ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py';SCOPE_SHA='05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08'
HOST='ci/d06-current-authorization-host-draft/invoke.py';HOST_FREEZE='6dfa3c8dd33702323d0022964471707db919ddb4';HOST_TREE='4d7a86b1443cb32b28f22226a09e633dcedd3c2f';HOST_SHA='f84f03ab91976dbff7dbc322e1122c9adc8a6f43fea5d88b029f6002df39d86b'
SOURCE='ci/d06-current-authorization-draft/test_source.py';SOURCE_FREEZE='fdafc078fed6e1336721f932617e8aae893d29aa';SOURCE_SHA='0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa'
FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f';POLICY='f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d';STORE='cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41'
ADAPTER='448f11235f2eb772caadbf996ed9f309dbe555ad0c3914117d987ecdedcb7de0'
TEMPLATE='ae0f39d7c9f655607b7ee4ff31e70776f97a9b159df3da2c26b54037d3fc0ece';GENERATED={'RegionHarness.swift': '448f11235f2eb772caadbf996ed9f309dbe555ad0c3914117d987ecdedcb7de0', 'IncomingAdmissionKey.swift': 'e20e61afc7e405a2019c1092ba41d739001aa75331dd6b1912effbd9962d90c0', 'TransferChecks.swift': '4aade50199ba21cdc9274dfe6a338094140c825069054c482d7216b1b9c1bb3b'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h,ref):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact tracked input '+n);return raw
def mod(repo,n,h,ref):
 raw=exact(repo,n,h,ref);m=types.ModuleType('d06_transfer_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def render(repo):
 repo=Path(repo).resolve()
 for r,t in ((ACT,TREE),(DOC,DOC_TREE),(HOST_FREEZE,HOST_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact historical source provenance');git(repo,'merge-base','--is-ancestor',r,'HEAD')
 exact(repo,WORKFLOW,WORKFLOW_SHA,ACT);doc=git(repo,'show',DOC+':'+NOTE)
 need(sha(doc)==NOTE_SHA and b'52099995241' in doc and ACT.encode() in doc and b'actualAppCompile=true, actualNativeTest=false' in doc,'exact actual selected36 compile-only provenance')
 scope=mod(repo,SCOPE,SCOPE_SHA,ACT);rows=scope.source_rows(repo);need(len(rows)==131 and scope.sha(scope.canon(scope.hashes(rows)))==FULL,'exact actually compiled selected36 full map')
 current=rows['DuoReader/SourcePolicy.swift'];store=rows['DuoReader/CollectionStore.swift'];need(sha(current)==POLICY and sha(store)==STORE,'exact current candidate and actual unchanged store')
 prior=mod(repo,HOST,HOST_SHA,HOST_FREEZE);source=mod(repo,SOURCE,SOURCE_SHA,SOURCE_FREEZE)
 adapted=prior.extracted(current,'candidate',source);need(sha(adapted)==ADAPTER,'exact existing actual candidate adapter bytes, no prior host invocation')
 text=current.decode();start='// Queue identity denotes one actual directory entry.';end='// A download admission belongs to the observed source session'
 need(text.count(start)==text.count(end)==1,'exact actual directory key region')
 incoming=('import Foundation\nimport Darwin\n\n'+text[text.index(start):text.index(end)]).encode()
 text=store.decode();start='    func download(_ source: BookSource, eligibility: @escaping @MainActor () -> SourceDownloadEligibility) {';end='    nonisolated private static func fetch('
 need(text.count(start)==text.count(end)==1,'exact async method boundaries')
 method=text[text.index(start):text.index(end)].rstrip()+'\n'
 need(method.count('eligibility().notice')==6 and 'Self.fetch(source, to: staged)' in method and 'FileManager.default.moveItem(at: staged, to: target)' in method and 'enqueue(target, source: source, admittedKey: key)' in method,'exact actual async gates')
 template=(HERE/'TransferChecks.swift.in').read_bytes();need(sha(template)==TEMPLATE and template.count(b'__EXACT_DOWNLOAD__')==1,'exact synthetic fixture template')
 result={'RegionHarness.swift':adapted,'IncomingAdmissionKey.swift':incoming,'TransferChecks.swift':template.replace(b'__EXACT_DOWNLOAD__',method.encode())}
 need({n:sha(x) for n,x in result.items()}==GENERATED,'exact generated source inventory')
 return result
def stage(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint directory')
 rows=render(repo);out.mkdir(mode=0o700)
 for n,raw in rows.items():
  with (out/n).open('xb') as f:f.write(raw)
 return {n:sha(v) for n,v in rows.items()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(stage(a.repo,a.out),sort_keys=True))
