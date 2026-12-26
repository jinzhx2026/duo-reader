"""Exact source-only integration; no CLI, repo edits, or native invocation."""
import sys,types
from pathlib import Path
import state_evidence as evidence
HOST=evidence.HOST_PATH
LIFECYCLE="ci/knowledge-two-files-lifecycle-draft/lifecycle.py"
PREP="ci/knowledge-two-files-lifecycle-draft/prepare_build.py"
ORIGINAL="ci/knowledge-two-files-original-draft/gate.py"
PINS={HOST:evidence.HOST_SHA,LIFECYCLE:"ad9d7eb9df479987d7584d57fe740894fa56b46bf37ddd59b23b805423da8722",
      PREP:"4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7",
      ORIGINAL:"1cd44cd216be0b354cd114c84e83bcd000e4c7f45667b0e15908e94049fb9be9"}
def source(repo,name):
    raw=evidence.read(repo,repo/name,2<<20)
    evidence.need(evidence.sha(raw)==PINS[name],"integration source drift "+name)
    return raw
def once(raw,a,b):
    evidence.need(raw.count(a)==1,"exact composition anchor drift")
    return raw.replace(a,b,1)
def render_host(repo):
    raw=source(repo,HOST).decode()
    old='        self.state.validate(stage,self.native.callbacks(),again,self.native.since,t)\n        self.state.commit(stage,snapshot,plan,record,t)'
    new='''        callbacks=self.native.callbacks()
        verified_plan,verified_record=self.state.validate(stage,callbacks,again,self.native.since,t)
        need(verified_plan==plan and verified_record==record,"checkpoint evidence revalidation drift")
        need(hasattr(self,"evidence"),"private checkpoint evidence required")
        self.evidence.before_ack(stage,request,again,callbacks)
        need(self.inspect(stage)==request,"request changed during private evidence capture")
        need(self.native.snapshot(stage)==again and self.native.callbacks()==callbacks,"native evidence changed before actual ACK")
        self.state.commit(stage,snapshot,plan,record,t)'''
    raw=once(raw,old,new)
    old='        self.nonces.add(nonce.upper()); self.prior[stage]=(raw,nonce)'
    raw=once(raw,old,old+'\n        self.evidence.after_ack(stage,request,ack)')
    output=raw.encode()
    evidence.need(evidence.sha(output)==evidence.INTEGRATION["hostDiagnosticSHA256"],"host postimage drift")
    return output
def render_lifecycle(repo):
    raw=source(repo,LIFECYCLE).decode()
    raw=once(raw,'    host=prep.module(repo,"ci/knowledge-two-files-host-draft/host.py")','    host=compile_evidence_host(repo)')
    old='        result=guarded.run(timeout=300)'
    raw=once(raw,old,'        guarded.evidence=StateEvidenceSink(out,native,guarded.state)\n'+old+'\n        guarded.evidence.finish()')
    output=raw.encode()
    evidence.need(evidence.sha(output)==evidence.INTEGRATION["lifecycleDiagnosticSHA256"],"lifecycle postimage drift")
    return output
def load(raw,path,name,**bindings):
    mod=types.ModuleType(name);mod.__file__=str(path);mod.__dict__.update(bindings)
    exec(compile(raw,mod.__file__,"exec"),mod.__dict__)
    return mod
def compile_evidence_host(repo):
    repo=Path(repo).resolve()
    return load(render_host(repo),repo/HOST,"k2_evidence_host")
def compile_evidence_lifecycle(repo):
    """Future explicitly reviewed native call only. This does not run anything."""
    repo=Path(repo).resolve()
    prep=load(source(repo,PREP),repo/PREP,"prepare_build")
    previous=sys.modules.get("prepare_build");sys.modules["prepare_build"]=prep
    try:return load(render_lifecycle(repo),repo/LIFECYCLE,"k2_evidence_lifecycle",
                    compile_evidence_host=compile_evidence_host,StateEvidenceSink=evidence.EvidenceSink)
    finally:
        if previous is None:sys.modules.pop("prepare_build",None)
        else:sys.modules["prepare_build"]=previous
def original_identity(gate,out):
    names={"source-manifest.json":2<<20,"binary-pins.json":4<<20,"phone.json":4<<20,"summary.json":4<<20,
           "cleanup.json":4<<20,"displays.txt":256<<10,"events.jsonl":256<<10,"record.log":4<<20,
           "xctest.log":32<<20,"pts.txt":64<<20,"decoder.json":4<<20}
    return {name:evidence.info(gate.safe(out,name,limit)) for name,limit in names.items()} | {"original":gate.movie_identity(out)}
def evaluate_with_state(repo,out,*,commit,expected_udid,original_gate_path=None):
    repo=Path(repo).resolve();out=Path(out).resolve()
    if original_gate_path is None:
        raw=source(repo,ORIGINAL);path=repo/ORIGINAL
    else:
        # Explicit isolated source path only to accommodate current dormant
        # handoff before repository draft is persisted; exact pin mandatory.
        path=Path(original_gate_path).resolve();raw=evidence.read(path.parent,path,2<<20)
        evidence.need(evidence.sha(raw)==PINS[ORIGINAL],"original evaluator drift")
    gate=load(raw,path,"k2_original_gate")
    before=original_identity(gate,out)
    result=gate.evaluate(repo,out,commit=commit,expected_udid=expected_udid)
    phone,summary=gate.identity(out,expected_udid)
    rows,stages,_=gate.events(out,phone)
    gate.xctest_log(out,phone,summary,rows,stages)
    replay=evidence.replay(repo,out,phone,rows,stages)
    # Same original evaluator + exact read-only state contract replay; no
    # optical claim or authenticated receipt. Reject mutation across replay.
    evidence.need(original_identity(gate,out)==before,"original evidence changed across state replay")
    result=dict(result)
    result["stateSnapshotReplay"]=replay
    return result
