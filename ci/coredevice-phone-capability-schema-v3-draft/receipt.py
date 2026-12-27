"""Distinct fail-only streaming receipt with exact original retention and state replay."""
import os,re,tempfile,types
from pathlib import Path
import diagnostic as d
FILES=('README.md','diagnostic.py','receipt.py','pack_worker.py','run.py','test_capability.py')
def scope(repo,commit):
 repo=Path(repo).resolve();d.need(d.git(repo,'rev-parse','HEAD').decode().strip()==commit and re.fullmatch('[a-f0-9]{40}',commit),'exact checked-out commit')
 d.need(set(d.git(repo,'ls-tree','-r','--name-only',commit,'--',d.FOLDER).decode().splitlines())=={d.FOLDER+'/'+n for n in FILES},'exact new package inventory')
 for n in FILES:
  p=repo/d.FOLDER/n;d.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==d.git(repo,'show',commit+':'+d.FOLDER+'/'+n),'exact tracked package bytes')
 d.need(Path(__file__).resolve()==repo/d.FOLDER/'receipt.py' and Path(d.__file__).resolve()==repo/d.FOLDER/'diagnostic.py','exact loaded source')
 return d.source(repo,commit)
def configure(repo,commit):
 repo=Path(repo).resolve();scope(repo,commit);r=types.ModuleType('phone_capability_base');r.__file__=str(repo/d.BASE_RECEIPT);exec(compile(d.exact(repo,d.BASE_RECEIPT,d.BASE_RECEIPT_SHA),r.__file__,'exec'),r.__dict__)
 r.VERSION=d.VERSION;r.KIND=d.KIND;r.CASE=d.CASE;r.STEM=d.STEM;r.FOLDER=d.FOLDER;r.STATE={};r.STATE_PATHS={};r.PASS={};r.FAIL={**d.CAPS,'failure.json':4096};r.target=lambda repo,commit:scope(repo,commit);r.boot_policy=lambda repo,commit:scope(repo,commit);old_pack,old_check=r.pack,r.check
 def validate_manifest(m,report):
  d.need(m['result']=='fail' and {'run.log','checks.json','failure.json'}<=set(m['files']) and m['files']['checks.json'] and report['capabilityPass'] is False and report['productAcceptance']=='not-evaluated','mandatory fail-only diagnostic')
  orig=report['original'];d.need(type(orig) is dict and set(orig)=={'status','reason','raw','table'},'exact retention report')
  if orig['status']=='retained':d.need(orig['reason'] is None and d.ORIGINAL in m['files'] and orig['raw']==m['files'][d.ORIGINAL],'exact retained original')
  else:d.need(orig['status']=='unavailable' and orig['raw'] is None and orig['table'] is None and d.ORIGINAL not in m['files'],'no omitted declared retained original')
 def pack(out,stream,run,commit,*,report=None,reason=None):
  d.need(report is None and reason=='lifecycle-incomplete','capability receipt intentionally fail')
  out=Path(out).resolve();d.need({p.name for p in out.iterdir()}<=set(r.FAIL),'exact output inventory')
  x=r.obj(r.disk(out,'checks.json',d.CAPS['checks.json']));d.need(x['capabilityPass'] is False and x['productAcceptance']=='not-evaluated','no capability/product pass')
  m=old_pack(out,stream,run,commit,reason=reason);validate_manifest(m,x);return m
 def check(stream,run,commit,*,output=None):
  d.need(output is not None,'private replay output required');m,report=old_check(stream,run,commit,output=output);d.need(report is None,'no positive structural report')
  x=r.obj(r.disk(output,'checks.json',d.CAPS['checks.json']));validate_manifest(m,x);return m,report
 def replay(repo,stream,run,commit):
  scope(repo,commit)
  with tempfile.TemporaryDirectory(prefix='phone-capability-private-replay-') as tmp:
   out=Path(tmp).resolve();m,_=check(stream,run,commit,output=out);return d.replay(repo,commit,out)
 r.pack=pack;r.check=check;r.replay=replay;return r
