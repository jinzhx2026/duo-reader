"""Pinned inactive transform: official missing-only Metal provisioning in the build clock."""
from hashlib import sha256
import inspect

PIN_CANONICAL = "3b020b69079945aefbd18267d871185beef6c8a03dff06a89fd0484439bf1e24"
PROBE_RUN_PIN = "2b4b629e5ff848a76d6c52db8f67cdbe251d59661ba616f0d3e44ee0327b158e"
STAGES = ("metal-probe", "metal-unknown", "metal-reserve", "metal-install",
          "metal-reprobe", "metal-compile", "metal-link")
OLD = '''    a,b=call("metal-probe")
    lines=(a+b"\\n"+b).decode("utf8","strict").splitlines()
    s.need(any(re.fullmatch(r"Apple (?:metal|LLVM) version [0-9][^\\r\\n]*",l.strip(),re.I) for l in lines) and not any("missing Metal Toolchain" in l for l in lines),"exact ready Metal; no automatic install in stage")'''
NEW = '    _metal_ready(clock,owned,env,work,ledger)'
def _metal_argv(fresh=False):
    return ["/usr/bin/xcrun", *(["--no-cache"] if fresh else []),
            "--sdk","iphonesimulator","metal","--version"]

def _metal_classify(rc, out, err):
    # Exact known diagnostic from ci/duo-metal-admission-classifier-draft/classifier.py.
    missing=b"error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
    if type(rc) is not int or type(out) is not bytes or type(err) is not bytes:
        return "unknown"
    if len(out)>65536 or len(err)>65536: return "unknown"
    if 1<=rc<=255 and out==b"" and err==missing: return "missing-exact"
    if rc==0 and b"missing Metal Toolchain" not in out+b"\n"+err:
        if any(re.fullmatch(rb"Apple (?:metal|LLVM) version [0-9][^\r\n]*",l.strip(),re.I)
               for l in (out+b"\n"+err).splitlines()):
            return "ready"
    return "unknown"

def _metal_status(owned, argv, cwd, env, seconds, cutoff):
    import inspect
    from hashlib import sha256
    # Derive a status-return helper from the proven, pinned direct-child implementation.
    s.need((seconds,argv) in ((45,_metal_argv()),(35,_metal_argv(True))),"exact Metal probe only")
    old=inspect.getsource(owned._run)
    s.need(sha256(old.encode()).hexdigest()=="2b4b629e5ff848a76d6c52db8f67cdbe251d59661ba616f0d3e44ee0327b158e","exact owned runner source")
    edits=(("def _run(", "def _metal_exact_status("),
           ('need(time.monotonic()<=end and rc==0 and child.poll()==0,"direct child unsuccessful")',
            'need(time.monotonic()<=end and type(rc) is int and child.poll()==rc,"direct child status unconfirmed")'),
           ("return tuple(bytes(v) for v in buffers)", "return (rc, *(bytes(v) for v in buffers))"))
    for anchor,new in edits:
        s.need(old.count(anchor)==1,"exact direct status anchor")
        old=old.replace(anchor,new,1)
    namespace=dict(owned._run.__globals__)
    exec(compile(old,"<pinned-metal-status>","exec"),namespace)
    return namespace["_metal_exact_status"](argv,cwd,env,timeout=seconds,
            stage_deadline=cutoff,stdout_cap=65536,stderr_cap=65536)

def _metal_ready(clock, owned, env, work, ledger):
    def record(name,result):
        rc,a,b=result
        ledger.append(dict(label=name,stdoutSHA256=s.sha(a),stderrSHA256=s.sha(b),status=rc))
        return _metal_classify(rc,a,b)
    _mark("metal-probe")
    (name,secs,argv,cwd),cutoff=clock.next("metal-probe",time.monotonic())
    s.need(name=="metal-probe" and secs==45 and argv==_metal_argv() and cwd==work and
           env.get("DEVELOPER_DIR")==str(DEV),"exact Metal probe identity")
    category=record(name,_metal_status(owned,argv,cwd,env,secs,cutoff))
    if category=="ready": return
    if category!="missing-exact":
        _mark("metal-unknown")
        s.need(False,"not the exact missing Metal signature")
    _mark("metal-reserve")
    now=time.monotonic()
    clock.reserve(now)
    remaining=sum(row[1]+2 for row in clock.plan[clock.index:])+clock.audit_reserve+clock.transfer_reserve
    s.need(clock.deadline-now>=remaining+482+37,"no reserve for one full recovery")
    _mark("metal-install")
    a,b=owned._run([str(DEV/"usr/bin/xcodebuild"),"-downloadComponent","metalToolchain"],
           work,env,timeout=480,stage_deadline=clock.deadline-remaining-37,
           stdout_cap=1<<20,stderr_cap=1<<20)
    record("metal-install",(0,a,b))
    _mark("metal-reprobe")
    s.need(record("metal-reprobe",_metal_status(owned,_metal_argv(True),work,env,35,
           clock.deadline-remaining))=="ready","official Metal not ready after one attempt")
    clock.reserve(time.monotonic())

GENERATOR_EDITS=(
    ('    call("unzip");s.need(sha_archive(owned,archive)==XCODEGEN_SHA,"generator archive changed")',
     '    _mark("generator-extract"); call("unzip")\n'
     '    _mark("generator-archive"); s.need(sha_archive(owned,archive)==XCODEGEN_SHA,"generator archive changed")'),
    ('    gen=work/"xcodegen-dist/xcodegen/bin/xcodegen"\n    s.need(',
     '    _mark("generator-layout"); gen=work/"xcodegen-dist/xcodegen/bin/xcodegen"\n    s.need('),
    ('    generator_sha=s.sha(owned.regular(gen,64<<20,execute=True))',
     '    _mark("generator-binary"); generator_sha=s.sha(owned.regular(gen,64<<20,execute=True))'),
    ('    s.need(re.fullmatch(rb"(?:Version: )?2\\.46\\.0",call("version")[0].strip()),"exact generator version")',
     '    _mark("generator-version"); s.need(re.fullmatch(rb"(?:Version: )?2\\.46\\.0",call("version")[0].strip()),"exact generator version")'),
    ('    call("generate");s.need(s.sha(owned.regular(gen,64<<20,execute=True))==generator_sha,"generator executable changed")',
     '    _mark("generator-command"); call("generate")\n'
     '    _mark("generator-drift"); s.need(s.sha(owned.regular(gen,64<<20,execute=True))==generator_sha,"generator executable changed")'),
    ('    before=s.generated(repo,root,m)','    _mark("generator-audit"); before=s.generated(repo,root,m)'),
)

def render(canonical):
    """Input is the output of the exact canonical SDK adapter, not raw build.py."""
    if sha256(canonical).hexdigest()!=PIN_CANONICAL: raise ValueError("exact canonical builder")
    src=canonical.decode()
    edits=((OLD,NEW),
      ('    call("metal-compile");call("metal-link")',
       '    _mark("metal-compile"); call("metal-compile")\n    _mark("metal-link"); call("metal-link")'),
      ('        _mark(_family(label))\n','        if label not in ("metal-compile","metal-link","unzip","version","generate"): _mark(_family(label))\n'))
    # XcodeGen 2.46.0 generate requires USER for optional xcuserdata,
    # unlike its version command. Bind a single fixed synthetic project
    # leaf; do not inherit the host account or broaden other environments.
    generator_env=(
        '        a,b=owned._run(argv,cwd,env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)',
        '        command_env={**env,"USER":"duo_build"} if label=="generate" else env\n'
        '        a,b=owned._run(argv,cwd,command_env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)',
    )
    for a,b in edits+GENERATOR_EDITS+(generator_env,):
        if src.count(a)!=1: raise ValueError("exact canonical stage anchor")
        src=src.replace(a,b,1)
    return (src+"\n"+"\n".join(inspect.getsource(fn) for fn in
            (_metal_argv,_metal_classify,_metal_status,_metal_ready))).encode()
