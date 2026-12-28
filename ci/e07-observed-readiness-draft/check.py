"""Exact E07 observed availability candidate source-only, no model/native."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
DIR='ci/e07-observed-readiness-draft'
OLD='ci/e07-prompt-admission-draft/check.py'
OLD_SHA='9fe05705af47ff6559d60b3d97488b7d8e84a0d44046a307e4bc262d3e484519'
MANIFEST_SHA='f6e6357a27cf0b8a7fa612358ed1853fe98f3af10588cdeb85a954c2104712fa'
PRODUCT='DuoReader/LocalInsightRequest.swift';CARD='DuoReader/AtlasCard.swift'
P_INSERT='''    var availabilityTicket: Ticket? { pending ?? presentation?.ticket }
    // A readiness loss observed by the card discards only its captured
    // answer/ticket. Recovery is not another user request, and an old
    // observation cannot clear a newer explicit request.
    mutating func observeAvailability(_ available: Bool, for observed: Ticket?) {
        guard !available, let observed, availabilityTicket == observed else { return }
        invalidate()
    }
'''
C_INSERT='''
        // React only to readiness changes observed in this view update.
        // This is not a continuous model-availability monitor.
        .onChange(of: blocked == nil) { _, available in
            request.observeAvailability(available, for: observedAvailabilityTicket)
        }'''
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,ref,p,h):
 q=root/p;row=git(root,'ls-tree','-z',ref,'--',p)
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row) is not None and q.resolve()==q and q.is_file() and stat.S_ISREG(q.lstat().st_mode) and q.stat().st_nlink==1,'unsafe exact source '+p)
 raw=q.read_bytes();need(sha(raw)==sha(git(root,'show',ref+':'+p))==h,'exact source drift '+p);return raw
def once(s,a,b):
 need(s.count(a)==1,'exact insertion anchor');return s.replace(a,b,1)
def load(root,ref):
 root=Path(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) and git(root,'rev-parse',ref).decode().strip()==ref,'exact ref')
 m=json.loads(exact(root,ref,DIR+'/manifest.json',MANIFEST_SHA));need(m['version']=='E07-OBSERVED-READINESS-1','exact source case')
 freeze=m['sourceFreeze'];need(git(root,'rev-parse',freeze+'^{tree}').decode().strip()==m['sourceTree'],'exact freeze tree');git(root,'merge-base','--is-ancestor',freeze,ref)
 exact(root,ref,OLD,OLD_SHA);need(sha(git(root,'show',freeze+':'+OLD))==OLD_SHA,'exact previous checker')
 spec=importlib.util.spec_from_file_location('e07_frozen_prompt_admission',root/OLD);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 old,initial,before,_=prior.load(root,ref)
 need(len(initial)==len(before)==36 and old['newMap']==m['oldMap'] and {n:sha(b) for n,b in before.items()}==m['oldMap'] and mapsha(m['oldMap'])==m['oldMapSHA'],'exact prior prompt admission candidate')
 paths={PRODUCT,CARD};need(set(m['pre'])==set(m['post'])==paths and all(sha(before[n])==m['pre'][n] for n in paths),'exact two preimages')
 raw=exact(root,ref,DIR+'/observed-readiness.patch',m['patchSHA']);final=dict(before)
 with tempfile.TemporaryDirectory(prefix='e07-observed-readiness-') as td:
  tree=Path(td)/'tree';tree.mkdir()
  for n in paths:
   p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(before[n]);p.chmod(0o644)
  patch=Path(td)/'patch';patch.write_bytes(raw)
  rows=git(tree,'apply','--numstat','-z',str(patch)).split(b'\0')
  need({x.split(b'\t',2)[2].decode() for x in rows if x}==paths,'exact two source paths')
  git(tree,'apply','--check','--whitespace=error',str(patch));git(tree,'apply','--whitespace=error',str(patch))
  for n in paths:
   p=tree/n;need(p.stat().st_mode&0o777==0o644 and sha(p.read_bytes())==m['post'][n],'exact postimage');final[n]=p.read_bytes()
  need({str(p.relative_to(tree)) for p in tree.rglob('*') if p.is_file() or p.is_symlink()}==paths,'exact source scope')
  git(tree,'apply','--reverse','--check',str(patch));git(tree,'apply','--reverse',str(patch))
  need(all((tree/n).read_bytes()==before[n] for n in paths),'exact reversal')
 anchor='    mutating func invalidate() { pending = nil; presentation = nil }'
 need(final[PRODUCT].decode()==once(before[PRODUCT].decode(),anchor,P_INSERT+anchor),'only observed-ticket invalidation')
 anchor='        let scheduled = request.pending\n'
 card=once(before[CARD].decode(),anchor,anchor+'        let observedAvailabilityTicket = request.availabilityTicket\n')
 anchor='        .onChange(of: consent) { _, _ in request.invalidate() }'
 need(final[CARD].decode()==once(card,anchor,anchor+C_INSERT),'only captured observation wiring')
 need({n:sha(v) for n,v in final.items()}==m['newMap']=={**m['oldMap'],**m['post']} and mapsha(m['newMap'])==m['newMapSHA'],'exact same36 source map')
 fixture=exact(root,ref,DIR+'/ObservedReadinessTests.swift',m['fixtureSHA'])
 return m,initial,final,fixture
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);a=p.parse_args()
 m,_,_,fixture=load(a.repo,a.ref);print('E07_OBSERVED_READINESS_SOURCE_ONLY_OK',m['newMapSHA'],sha(fixture))
