"""Dormant K2 immutable full callback prefix revision; no native on import."""
import hashlib,subprocess as sp,types,sys
from pathlib import Path
BASE='6edafba310c68da5f1fc8882a52af853862f2935'
OLD='ci/knowledge-two-files-structural-receipt-draft/receipt.py'
OLD_SHA='e37bf4ed76e53e6e054f775d883eb9c98edb8948ba498c368707fd76b6b629d3'
DIR='ci/knowledge-two-files-callback-prefix-v2-draft'
STATE='ci/knowledge-two-files-state-evidence-draft/state_evidence.py'
HOST_POST='69a2e377465e395053eee32034b34400c3f4b0a93f6e34766caa83618a465b4e';STATE_POST='8342f93acc117cdb7918fd0e684cae1701e971f9eea13e201f974736b9bfed50'
VERSION='K2-STRUCTURAL-2';SCHEMA='K2-STATE-3'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def old_receipt(repo):
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and sha(raw)==OLD_SHA,'exact K2 v1 receipt drift')
 m=types.ModuleType('k2_v1_receipt_private');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def once(raw,a,b):
 need(raw.count(a)==1,'exact K2 prefix revision anchor');return raw.replace(a,b)
def host_source(raw):
 text=raw.decode()
 text=once(text,'self.expected=[]; self.step=0; self.last_request=None','self.expected=[]; self.callback_rows=(); self.step=0; self.last_request=None')
 text=once(text,'    def validate(self, stage, callbacks, snapshot, since, requested):','''    @staticmethod
    def callback_bytes(callbacks):
        # Canonical complete rows, including exact timestamp representation.
        return tuple(json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False).encode() for r in callbacks)
    def validate(self, stage, callbacks, snapshot, since, requested):''')
 text=once(text,'        check_events(callbacks,plan,since,requested)','''        check_events(callbacks,plan,since,requested)
        observed=self.callback_bytes(callbacks)
        need(observed[:len(self.callback_rows)]==self.callback_rows,"previous ACKed callback rows changed")''')
 text=once(text,'    def commit(self, stage, snapshot, plan, record, requested=None):\n        need(STAGES[self.step]==stage,"state drift")','''    def commit(self, stage, snapshot, plan, record, requested=None, *, callbacks):
        need(STAGES[self.step]==stage and plan==self.callback_plan(stage),"state drift")
        observed=self.callback_bytes(callbacks)
        need(len(observed)==len(plan) and observed[:len(self.callback_rows)]==self.callback_rows,"previous ACKed callback rows changed at commit")
        need(all((r["bundle"],r["event"],r["file"],r["digest"])==p for r,p in zip(callbacks,plan)),"callback commit identity drift")''')
 text=once(text,'        self.expected=plan; self.step+=1','        self.expected=plan; self.callback_rows=observed; self.step+=1')
 text=once(text,'        self.state.commit(stage,snapshot,plan,record,t)','        self.state.commit(stage,snapshot,plan,record,t,callbacks=callbacks)')
 return text.encode()
def state_source(raw):
 return once(raw.decode(),'        state.commit(stage,snapshot,plan,record,req)','        state.commit(stage,snapshot,plan,record,req,callbacks=meta["callbacks"])').encode()
def bound(repo):
 repo=Path(repo).resolve();commit=git(repo,'rev-parse','HEAD').decode().strip();git(repo,'merge-base','--is-ancestor',BASE,commit)
 rev=old_receipt(repo).modules(repo,commit);old_state,comp,life=rev.bound(repo)
 host=host_source(comp.render_host(repo));state_raw=state_source(rev.source(repo,STATE))
 need(sha(host)==HOST_POST and sha(state_raw)==STATE_POST,'exact corrected postimage drift')
 state=comp.load(state_raw,repo/STATE,'k2_prefix_state')
 identity=dict(old_state.integration_identity(),schema=SCHEMA,callbackPrefixRevisionSHA256=sha(Path(__file__).read_bytes()),hostDiagnosticSHA256=HOST_POST,stateReplayDiagnosticSHA256=STATE_POST)
 state.integration_identity=lambda:dict(identity)
 def corrected_host(r):
  need(Path(r).resolve()==repo,'wrong corrected host repo')
  return comp.load(host,repo/comp.HOST,'k2_prefix_host')
 # The same corrected actual host class is used for live ACK and independent replay.
 state.load_host=corrected_host;comp.evidence=state;comp.compile_evidence_host=corrected_host
 return rev,state,comp,life,corrected_host
def compile_lifecycle(repo):
 repo=Path(repo).resolve();rev,state,comp,life,host=bound(repo)
 prep=comp.load(comp.source(repo,comp.PREP),repo/comp.PREP,'prepare_build')
 old=sys.modules.get('prepare_build');sys.modules['prepare_build']=prep
 try:return comp.load(life,repo/comp.LIFECYCLE,'k2_prefix_lifecycle',compile_evidence_host=host,StateEvidenceSink=state.EvidenceSink,generated=rev.generated)
 finally:
  if old is None:sys.modules.pop('prepare_build',None)
  else:sys.modules['prepare_build']=old
def inventory_binding(repo):
 rev,state,comp,life,host=bound(repo)
 return state,comp,life
def evaluate(repo,out,*,commit,expected_udid):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact corrected source commit')
 rev,state,comp,life,host=bound(repo)
 gate=comp.load(comp.source(repo,comp.ORIGINAL),repo/comp.ORIGINAL,'k2_prefix_original_gate')
 phone,summary=gate.identity(out,expected_udid);rows,_,_=gate.events(out,phone);a=rev.generated.replay(repo,out,rows);before=comp.original_identity(gate,out)
 result=comp.evaluate_with_state(repo,out,commit=commit,expected_udid=expected_udid)
 need(comp.original_identity(gate,out)==before and rev.generated.replay(repo,out,rows)==a,'generated/original evidence changed')
 return dict(result,generatedPlistAudit=a)
