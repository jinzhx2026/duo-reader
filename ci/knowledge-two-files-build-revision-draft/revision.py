"""Dormant K2 event-only and exact generated source revision with state replay binding."""
import hashlib,sys,types
from pathlib import Path
import generated as generated
STATE='ci/knowledge-two-files-state-evidence-draft/state_evidence.py'
COMPOSE='ci/knowledge-two-files-state-evidence-draft/compose.py'
PINS={STATE:'e43efaf2ec020c9110c0b1660dd7e31f58ab437e46b6d60b31fb8739f8082651',COMPOSE:'759d42f3cd0e35e7b423a5f3fe57b3691b38e90f97354b222d509bb9b3ed1014'}
POST='71403cdfc0e681beae75eade42b83aa1ae45d61e9a3da4ed4562d9330af145cd'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def source(repo,path):
    p=repo/path;need(p.resolve()==p and p.is_file(),'unsafe exact source '+path)
    raw=p.read_bytes();need(sha(raw)==PINS[path],'exact reviewed source drift '+path);return raw

def module(raw,path,name):
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def base(repo):
    state=module(source(repo,STATE),repo/STATE,'k2_state_revision_private')
    old=sys.modules.get('state_evidence');sys.modules['state_evidence']=state
    try:comp=module(source(repo,COMPOSE),repo/COMPOSE,'k2_compose_revision_private')
    finally:
        if old is None:sys.modules.pop('state_evidence',None)
        else:sys.modules['state_evidence']=old
    return state,comp

def once(text,a,b):
    need(text.count(a)==1,'exact lifecycle revision anchor');return text.replace(a,b)

def render(repo,comp=None):
    repo=Path(repo).resolve();state,comp=base(repo) if comp is None else (None,comp)
    raw=comp.render_lifecycle(repo).decode()
    raw=once(raw,'def event(out,name,**kw):\n    row=dict(event=name,epoch=time.time(),**kw)','def event(out,event_name,**kw):\n    row=dict(event=event_name,epoch=time.time(),**kw)')
    old='''        # Xcodegen and all Xcode build output remain in the isolated build directory.
        with (out/"build.log").open("x") as log:
            for cwd,args in prep.build_commands(build,udid):
                sp.run(args,cwd=cwd,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
        prep.check_manifest(build,manifest)'''
    new='''        # Strict prepared source first; only exact generated plist additions
        # may be observed after all three XcodeGen commands and all builds.
        prep.check_manifest(build,manifest)
        before=None
        with (out/"build.log").open("x") as log:
            def generated_stage(name,prior=None):
                try:
                    value=generated.capture(repo,build,out,manifest,prep,name,prior)
                    for path in sorted(value["plists"]):
                        log.write("K2_GENERATED_PLIST "+name+" "+path+" "+value["plists"][path]["sha256"]+"\\n")
                    log.flush();return value
                except Exception as exc:
                    log.write("K2_GENERATED_SCOPE_FAIL "+name+" "+str(exc)[:1024]+"\\n");log.flush();raise
            commands=prep.build_commands(build,udid)
            prep.need(len(commands)==6 and all(args[0]=="xcodegen" for _,args in commands[:3]) and all(args[0]=="xcodebuild" for _,args in commands[3:]),"exact generated boundary")
            for index,(cwd,args) in enumerate(commands):
                sp.run(args,cwd=cwd,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
                if index==2:before=generated_stage(generated.PRE)
                if index==5:
                    prep.need(before is not None,"missing generated audit")
                    generated_stage(generated.POST,before)'''
    raw=once(raw,old,new).encode()
    return raw

def bound(repo):
    repo=Path(repo).resolve();state,comp=base(repo);raw=render(repo,comp)
    need(sha(raw)==POST,'exact revised lifecycle postimage drift')
    # Private loaded module, never mutate the original writer module. Same
    # writer/replay functions, different explicit exact revision identity.
    identity=dict(state.integration_identity(),schema='K2-STATE-2',lifecycleDiagnosticSHA256=POST,
                  revisionSHA256=sha(Path(__file__).read_bytes()),generatedAuditSHA256=sha(Path(generated.__file__).read_bytes()))
    state.integration_identity=lambda:dict(identity)
    return state,comp,raw

def compile_lifecycle(repo):
    repo=Path(repo).resolve();state,comp,raw=bound(repo)
    prep=comp.load(comp.source(repo,comp.PREP),repo/comp.PREP,'prepare_build')
    old=sys.modules.get('prepare_build');sys.modules['prepare_build']=prep
    try:return comp.load(raw,repo/comp.LIFECYCLE,'k2_build_revision_lifecycle',compile_evidence_host=comp.compile_evidence_host,StateEvidenceSink=state.EvidenceSink,generated=generated)
    finally:
        if old is None:sys.modules.pop('prepare_build',None)
        else:sys.modules['prepare_build']=old

def evaluate(repo,out,*,commit,expected_udid):
    repo=Path(repo).resolve();out=Path(out).resolve();state,comp,raw=bound(repo)
    gate=comp.load(comp.source(repo,comp.ORIGINAL),repo/comp.ORIGINAL,'k2_revision_original_gate')
    phone,summary=gate.identity(out,expected_udid);rows,_,_=gate.events(out,phone)
    before=generated.replay(repo,out,rows)
    whole=comp.original_identity(gate,out)
    original=comp.evaluate_with_state(repo,out,commit=commit,expected_udid=expected_udid)
    need(comp.original_identity(gate,out)==whole,"original evidence changed across generated replay")
    need(generated.replay(repo,out,rows)==before,'generated source evidence changed across strict sample/state replay')
    return dict(original,generatedPlistAudit=before)
