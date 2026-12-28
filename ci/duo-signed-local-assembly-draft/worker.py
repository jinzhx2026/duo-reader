"""Local-only worker core. Not a CLI, launcher, receipt, or workflow."""
from pathlib import Path
from hashlib import sha256
import math, os, platform, shutil, stat, tempfile, time
from adapter import render

SCOPE_SHA="c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6"
OUT_SHA="3b213df7c2215ead29e61157415070926581e9dcc3ae643a9895549665267861"
ARCHIVE_SHA="4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806"
ARCHIVE_CAP=64<<20
BLOCK=b"DUO_P0_SIGNED_LOCAL_ONLY blocked unmeasured\n"
RESULT="precreate-signed-generic-build-only"

def pinned_archive(supplied, dest, *, expected=ARCHIVE_SHA, cap=ARCHIVE_CAP):
    """Copy a bounded regular local input, never trust path/id or reported hash."""
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
    with os.fdopen(os.open(supplied,flags),"rb") as inp:
        before=os.fstat(inp.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or not 0<before.st_size<=cap:
            raise ValueError("archive scope")
        with dest.open("xb") as out:
            digest=sha256(); left=before.st_size
            while left:
                chunk=inp.read(min(left,65536))
                if not chunk: raise ValueError("short archive")
                out.write(chunk); digest.update(chunk); left-=len(chunk)
            after=os.fstat(inp.fileno())
            if (inp.read(1) or (before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_nlink)
                    != (after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_nlink)
                    or digest.hexdigest()!=expected):
                raise ValueError("archive mismatch")

def module(raw,pin):
    if sha256(raw).hexdigest()!=pin: raise ValueError("exact support bytes")
    ns={"__name__":"duo_status_exact"}
    exec(compile(raw,"<pinned-support>","exec"),ns)
    return ns

def signed_only(result):
    return (type(result) is dict and result.get("scope")==RESULT and
            all(result.get(k) is False for k in ("deviceCreated","appInstalled","nativeTest")))

def work(repo, private_parent, archive, builder_bytes, scope_bytes, outward_bytes, origin):
    """Call only inside separately admitted isolated worker (no inherited pipes).
    No publishing. Exact source preparation builds two-paper-file overlay.
    Needs pre-admitted hard external deadline; Python cannot bound local I/O.
    """
    stage="blocked"; lease=None; cleaned=False
    try:
        if (platform.system(),platform.machine()) != ("Darwin","arm64"): return BLOCK
        if (type(origin) not in (int,float) or not math.isfinite(origin)
                or not 0<=time.monotonic()-origin<3600-480):
            return BLOCK
        scope=module(scope_bytes,SCOPE_SHA)
        fmt=module(outward_bytes,OUT_SHA)["report"]
        raw=render(builder_bytes)
        mark=b"import scope as s\n"
        if raw.count(mark)!=1: return BLOCK
        from types import SimpleNamespace
        ns={"__name__":"duo_status_exact_build","s":SimpleNamespace(**scope)}
        exec(compile(raw.replace(mark,b"",1),"<pinned-builder-adapter>","exec"),ns)
        root=Path(private_parent).resolve(strict=True); repo=Path(repo).resolve(strict=True)
        if not root.is_dir() or root.is_relative_to(repo) or repo.is_relative_to(root):
            return BLOCK
        lease=Path(tempfile.mkdtemp(prefix="signed-status.",dir=root))
        actual=lease/"XcodeGen.zip"; pinned_archive(archive,actual)
        src=lease/"source"; scope["prepare"](repo,src)
        owned=lease/"build"; owned.mkdir(mode=0o700)
        result=ns["run"](repo,src,owned,actual,owned/"Derived",origin=origin,
            deadline=origin+3600,signature_seconds=30,audit_reserve=300,transfer_reserve=480)
        if signed_only(result): stage="signed-build-complete"
    except Exception:
        return BLOCK
    finally:
        if lease is not None:
            try:
                shutil.rmtree(lease)
                cleaned=not lease.exists()
            except OSError:
                cleaned=False
    elapsed=time.monotonic()-origin
    if not cleaned or not 0<=elapsed<=3600: return BLOCK
    return fmt(stage,int(elapsed))
