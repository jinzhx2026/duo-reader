"""Fixed post-build diagnostics for exact signed evidence guards; no relaxation."""
import inspect
from hashlib import sha256

BASE_SCOPE="c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6"
POST=("post-generated","post-filelists","post-inventory","post-bundles","post-plan",
      "post-thin","post-final")
ROLES=("app","share","runner","xctest")
PHASES=("arch","verify","display","entitlements","identity","claims")
REASONS=("deadline","timeout","stream","status","reap","exec","unknown")
SIG=tuple(f"sig-{p}-{r}" for p in PHASES for r in ROLES)
SIG_ERRORS=tuple(f"sig-{p}-{r}-{e}" for p in PHASES[:4] for r in ROLES for e in REASONS)
THIN_PARTS=("info","identity","read","read-unsafe","read-mode","read-changed","read-io",
            "integrity","header","fat32","fat64","magic","cpu-x86","cpu-other",
            "kind-exec","kind-bundle","kind-dylib","kind-other")
THIN=tuple(f"thin-{p}-{r}" for p in THIN_PARTS for r in ROLES)
STAGES=POST+SIG+SIG_ERRORS+THIN

def _mark_thin_read_error(owned,k,error):
    phase=None
    if type(error) is owned.OwnedError and len(error.args)==1 and type(error.args[0]) is str:
        phase={"unsafe owned file":"read-unsafe","owned executable unavailable":"read-mode",
               "owned file changed":"read-changed"}.get(error.args[0])
    elif isinstance(error,OSError):
        phase="read-io"
    if phase is not None: _postmark("thin-"+phase+"-"+k)

def _mark_macho_mismatch(k,raw,magic,cpu,kind):
    if magic!=0xfeedfacf:
        part={b"\xca\xfe\xba\xbe":"fat32",b"\xbe\xba\xfe\xca":"fat32",
              b"\xca\xfe\xba\xbf":"fat64",b"\xbf\xba\xfe\xca":"fat64"}.get(raw[:4],"magic")
    elif cpu!=0x0100000c:
        part="cpu-x86" if cpu==0x01000007 else "cpu-other"
    elif kind!=(8 if k=="xctest" else 2):
        part={2:"kind-exec",6:"kind-dylib",8:"kind-bundle"}.get(kind,"kind-other")
    else:
        return
    _postmark("thin-"+part+"-"+k)

def _replace(source, pairs):
    for anchor,new in pairs:
        if source.count(anchor)!=1: raise ValueError("exact post-stage anchor")
        source=source.replace(anchor,new,1)
    return source

def _prior_with_post_markers(prior, derived):
    import inspect
    from hashlib import sha256
    inv=inspect.getsource(prior.artifacts)
    verify=inspect.getsource(prior.validate_artifacts)
    need(sha256(inv.encode()).hexdigest()=="0e3f67029ac5aaf67d3b07568def61d8e9c5fa136320f74801c75f8508cda025",
         "exact artifact inventory scope")
    need(sha256(verify.encode()).hexdigest()=="fb7abb9157bfecd8d805aab1f6f85d2536a67c2b0b525c1b4216e79cc34f7cba",
         "exact artifact validator scope")
    first=" bins={}\n"
    second=" obj=plistlib.loads(unpayload(out['plan']))\n"
    need(inv.count(first)==1 and verify.count(second)==1,"exact artifact step anchors")
    inv=inv.replace(first,' _postmark("post-bundles")\n'+first,1)
    verify=verify.replace(second,' _postmark("post-plan")\n'+second,1)
    n=dict(prior.artifacts.__globals__);n["_postmark"]=_postmark
    exec(compile(verify+"\n"+inv,"<post-artifacts>","exec"),n)
    return n["artifacts"](derived)

def render_scope(raw):
    if sha256(raw).hexdigest()!=BASE_SCOPE: raise ValueError("exact signed scope source")
    s=raw.decode()
    s=_replace(s,(
      ("def artifacts(repo,derived):","def artifacts(repo,derived,*,diagnose=True):"),
      ("    result=prior.artifacts(derived)",
       '    if diagnose: _postmark("post-inventory")\n'
       '    result=_prior_with_post_markers(prior,derived) if diagnose else prior.artifacts(derived)\n'
       '    if diagnose: _postmark("post-plan")'),
      ('    for k,(bundle,bid,exe) in prior.BUNDLES.items():',
       '    if diagnose: _postmark("post-thin")\n'
       '    for k,(bundle,bid,exe) in prior.BUNDLES.items():'),
      ('        q=result["binaries"][k];info=plistlib.loads(prior.unpayload(q["info"]),dict_type=UniqueDict)',
       '        if diagnose: _postmark("thin-info-"+k)\n'
       '        q=result["binaries"][k];info=plistlib.loads(prior.unpayload(q["info"]),dict_type=UniqueDict)\n'
       '        if diagnose: _postmark("thin-identity-"+k)'),
      ('        raw=owned.regular(derived/q["executable"],owned.MAX_BINARY,execute=True)',
       '        if diagnose: _postmark("thin-read-"+k)\n'
       '        try:\n'
       '            raw=owned.regular(derived/q["executable"],owned.MAX_BINARY,execute=True)\n'
       '        except Exception as error:\n'
       '            if diagnose: _mark_thin_read_error(owned,k,error)\n'
       '            raise\n'
       '        if diagnose: _postmark("thin-integrity-"+k)'),
      ('        need(len(raw)>=32,"truncated Mach-O")',
       '        if diagnose: _postmark("thin-header-"+k)\n'
       '        need(len(raw)>=32,"truncated Mach-O")'),
      ('        magic,cpu,_,kind=struct.unpack_from("<IIII",raw)',
       '        magic,cpu,_,kind=struct.unpack_from("<IIII",raw)\n'
       '        if diagnose: _mark_macho_mismatch(k,raw,magic,cpu,kind)'),
      ('    need(type(display) is bytes and 0<len(display)<=32768,"bounded codesign display")',
       '    _postmark("sig-identity-"+kind)\n'
       '    need(type(display) is bytes and 0<len(display)<=32768,"bounded codesign display")'),
      ('    need(type(entitlements) is bytes and len(entitlements)<=32768,"bounded entitlement bytes")',
       '    _postmark("sig-claims-"+kind)\n'
       '    need(type(entitlements) is bytes and len(entitlements)<=32768,"bounded entitlement bytes")'),
    ))
    return (s+"\n"+"\n".join(inspect.getsource(fn) for fn in
            (_prior_with_post_markers,_mark_thin_read_error,_mark_macho_mismatch))).encode()

def _mark_signed_command_error(owned,label,error):
    if label not in {p+"-"+k for p in ("arch","verify","display","entitlements") for k in ("app","share","runner","xctest")}:
        return
    reason="unknown"
    if type(error) is owned.OwnedError and len(error.args)==1 and type(error.args[0]) is str:
        reason={
            "insufficient command/reap reserve":"deadline",
            "direct child timeout":"timeout",
            "direct child output bound":"stream",
            "direct child unsuccessful":"status",
            "direct child reap unconfirmed":"reap",
        }.get(error.args[0],"unknown")
    elif isinstance(error,OSError):
        reason="exec"
    _mark("sig-"+label+"-"+reason)

def render_builder(rendered):
    # The caller already verified the immutable base and exact SDK/Metal/USER transforms.
    s=rendered.decode()
    s=_replace(s,(
      ('    _mark("post-sign")\n    after=s.generated(repo,root,m);s.need(before==after,"generated build drift")',
       '    _mark("post-generated"); after=s.generated(repo,root,m);s.need(before==after,"generated build drift")'),
      ('    files=s.filelists(repo,root,derived,m);art=s.artifacts(repo,derived);signed={}',
       '    _mark("post-filelists"); files=s.filelists(repo,root,derived,m)\n    art=s.artifacts(repo,derived);signed={}'),
      ('        command_env={**env,"USER":"duo_build"} if label=="generate" else env\n'
       '        a,b=owned._run(argv,cwd,command_env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)',
       '        command_env={**env,"USER":"duo_build"} if label=="generate" else env\n'
       '        try:\n'
       '            a,b=owned._run(argv,cwd,command_env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)\n'
       '        except Exception as error:\n'
       '            _mark_signed_command_error(owned,label,error); raise'),
      ('    s.need(s.artifacts(repo,derived)==art and s.generated(repo,root,m)==after and s.filelists(repo,root,derived,m)==files,"compiled artifacts changed")',
       '    _mark("post-final")\n'
       '    s.need(s.artifacts(repo,derived,diagnose=False)==art and s.generated(repo,root,m)==after and s.filelists(repo,root,derived,m)==files,"compiled artifacts changed")'),
    ))
    return (s+"\n"+inspect.getsource(_mark_signed_command_error)).encode()
