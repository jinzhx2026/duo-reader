"""Static isolated command admission inputs. This module never executes codesign."""
from dataclasses import dataclass

SYSTEM_CODESIGN = "/usr/bin/codesign"
TOOL_CAP = 64<<20
CODESIGN_SECONDS = 30
CODESIGN_STREAM_CAP = 1<<20

@dataclass(frozen=True)
class CodesignInputs:
    argv: tuple
    cwd: str
    tool: tuple
    app_paths: tuple
    app_shape: tuple
    permitted_seconds: int = CODESIGN_SECONDS
    per_stream_cap: int = CODESIGN_STREAM_CAP
    direct_reap_seconds: int = 2
    executed_producer_bound: bool = False
    signature_verified: bool = False
    execution_authorized: bool = False

def stable_tool(parent,name,required_uid,end,cap):
    """No-follow same-fd/path digest; tests may separately exercise this primitive."""
    need(type(name) is str and len(segments(name))==1 and type(required_uid) is int
         and type(cap) is int and 0<cap<=TOOL_CAP,"codesign-tool-parameters")
    fd=os.open(name,OPEN,dir_fd=parent)
    try:
        st=os.fstat(fd);mode=stat.S_IMODE(st.st_mode)
        need(stat.S_ISREG(st.st_mode) and st.st_uid==required_uid
             and not mode&0o022 and mode&0o100 and 0<st.st_size<=cap,"codesign-tool-owner-mode")
        h=hashlib.sha256();seen=0
        while seen<=st.st_size:
            tick(end);b=os.read(fd,min(1<<18,st.st_size-seen+1))
            if not b:break
            seen+=len(b);h.update(b)
        need(seen==st.st_size and filekey(st)==filekey(os.fstat(fd))==
             filekey(os.stat(name,dir_fd=parent,follow_symlinks=False)),"codesign-tool-drift")
        return filekey(st),h.hexdigest()
    finally:os.close(fd)

def system_codesign_identity(end):
    """Pin the canonical root-owned system path, not a PATH lookup or an Xcode substitute."""
    parent=Path("/usr/bin")
    need(parent.resolve(strict=True)==parent,"codesign-tool-parent")
    fd=os.open(parent,DIR)
    try:
        st=os.fstat(fd)
        need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not stat.S_IMODE(st.st_mode)&0o022
             and dirkey(st)==dirkey(parent.stat(follow_symlinks=False)),"codesign-tool-parent")
        proof=stable_tool(fd,"codesign",0,end,TOOL_CAP)
        need(dirkey(st)==dirkey(os.fstat(fd))==dirkey(parent.stat(follow_symlinks=False)),"codesign-tool-parent-drift")
        return proof
    finally:os.close(fd)

def identity_main_app(lease,end):
    """Same physical bundle and two role files; all paths fixed and private."""
    tick(end)
    with rootfd(lease,True) as r:
        with parents(r,("build",)) as w:
            owned_dir(os.fstat(w),True)
            with parents(w,("Derived",)+MAIN_BUNDLE) as b:
                identity=[dirkey(os.fstat(b))]
                for n in ("Info.plist",MAIN_EXE):
                    fd=os.open(n,OPEN,dir_fd=b)
                    try:
                        st=os.fstat(fd)
                        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
                             and st.st_nlink==1 and not stat.S_IMODE(st.st_mode)&0o022
                             and filekey(st)==filekey(os.stat(n,dir_fd=b,follow_symlinks=False)),"codesign-app-identity")
                        identity.append(filekey(st))
                    finally:os.close(fd)
                return tuple(identity)

def codesign_app_command(lease,end):
    """Build candidate command facts only. No spawn and no signed/producer receipt."""
    lease=Path(lease)
    before=identity_main_app(lease,end)
    app=app_shape_input(lease,end)
    after=identity_main_app(lease,end)
    need(before==after,"codesign-app-identity-drift")
    need(app.get("scope")=="app-structural-input-only" and not app["signatureVerified"]
         and not app["executedProducerBound"],"codesign-app-input-scope")
    tool=system_codesign_identity(end)
    derived=lease/"build"/"Derived"
    bundle=derived.joinpath(*MAIN_BUNDLE)
    return CodesignInputs((SYSTEM_CODESIGN,"--verify","--strict",str(bundle)),str(derived),tool,before,app["shape"])

def recheck_codesign_inputs(lease,before,end):
    """Compare candidate pre/post input identities. Equality is not an exit status."""
    need(type(before) is CodesignInputs and before.executed_producer_bound is False
         and before.signature_verified is False and before.execution_authorized is False,"codesign-unbound-input")
    need(codesign_app_command(lease,end)==before,"codesign-input-drift")
    return "UNBOUND"
