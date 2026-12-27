"""Fail-only private synthetic motion proof, including independent red replay."""
import os,tempfile,types
from pathlib import Path
import control as c
FILES=('README.md','control.py','live_start.py','receipt.py','pack_worker.py','run.py','test_live_start.py','test_control.py')
def scope(repo,commit):
 repo=Path(repo).resolve();c.need(c.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact checkout');c.need(set(c.git(repo,'ls-tree','-r','--name-only',commit,'--',c.FOLDER).decode().splitlines())=={c.FOLDER+'/'+n for n in FILES},'exact source inventory')
 for n in FILES:
  p=repo/c.FOLDER/n;c.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==c.git(repo,'show',commit+':'+c.FOLDER+'/'+n),'exact tracked source')
 c.need(Path(__file__).resolve()==repo/c.FOLDER/'receipt.py' and Path(c.__file__).resolve()==repo/c.FOLDER/'control.py','exact loaded source');c.source(repo,commit);return repo
def configure(repo,commit):
 repo=scope(repo,commit);r=types.ModuleType('motion_receipt');r.__file__=str(repo/c.BASE);exec(compile(c.exact(repo,c.BASE,c.BASE_SHA),r.__file__,'exec'),r.__dict__)
 r.VERSION=c.VERSION;r.KIND=c.KIND;r.CASE=c.CASE;r.STEM=c.STEM;r.FOLDER=c.FOLDER;r.STATE={};r.STATE_PATHS={};r.PASS={};r.FAIL={**c.CAPS,'failure.json':4096};r.target=lambda *_:scope(repo,commit);r.boot_policy=lambda *_:scope(repo,commit);old_pack,old_check=r.pack,r.check
 def validate(m,out):
  c.need(m['result']=='fail' and {'report.json','failure.json'}<=set(m['files']),'mandatory fail-only report')
  x=r.obj(r.disk(out,'report.json',c.CAPS['report.json']));orig=x['original'];c.need(x['version']==c.VERSION and x['productAcceptance']=='not-evaluated' and x['framebufferReadiness'] is False and x['fullStaticTailEvidence'] is False,'no product/visual readiness assertion')
  if orig['status']=='retained':c.need(orig['raw']==m['files'].get(c.ORIGINAL),'exact retained private original')
  else:c.need(orig['status']=='unavailable' and orig['reason'] in ('absent','unsafe','size-limit','non-private','unstable-or-unreadable') and orig['raw'] is None and orig['table'] is None and c.ORIGINAL not in m['files'],'no omitted declared original')
  return x
 def pack(out,stream,run,commit,*,report=None,reason=None):
  c.need(report is None and reason=='lifecycle-incomplete','intentionally fail-only synthetic control')
  m=old_pack(out,stream,run,commit,reason=reason);validate(m,out);return m
 def check(stream,run,commit,*,output=None):
  c.need(output is not None,'private independent replay');m,p=old_check(stream,run,commit,output=output);c.need(p is None,'no positive product structural result');validate(m,output);return m,p
 def replay(repo,stream,run,commit):
  scope(repo,commit)
  with tempfile.TemporaryDirectory(prefix='motion-private-replay-') as x:
   out=Path(x).resolve();m,_=check(stream,run,commit,output=out);reported=validate(m,out);expected=c.evaluated(repo,commit,out)
   if expected.get('stage')=='evidence-review-incomplete' and expected['original']['status']=='unavailable' and reported['original']['status']=='unavailable':expected['original']=reported['original'] # unavailable reason is sender observation, never proof
   c.need(c.canon(reported)==c.canon(expected),'independent exact evidence replay')
   return expected
 r.pack=pack;r.check=check;r.replay=replay;return r
