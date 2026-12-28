"""Local-only worker core. Not a CLI, launcher, receipt, or workflow."""
from pathlib import Path
from hashlib import sha256
import math, os, platform, shutil, stat, tempfile, time
from adapter import render
from metal_repair import render as render_metal
from post_stage import render_scope,render_builder,STAGES as POST_STAGES
from runner_fat import render_scope as render_runner_scope,render_builder as render_runner_builder,STAGES as RUNNER_STAGES

SCOPE_SHA="c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6"
OUT_SHA="3b213df7c2215ead29e61157415070926581e9dcc3ae643a9895549665267861"
ARCHIVE_SHA="4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806"
ARCHIVE_CAP=64<<20
BLOCK=b"DUO_P0_SIGNED_LOCAL_ONLY blocked unmeasured\n"
RESULT="precreate-signed-generic-build-only"
STAGES=('python-bootstrap', 'support', 'owned-source', 'workspace', 'builder-admission', 'xcode-version', 'sdk-path', 'sdk-version', 'swift-version', 'metal', 'metal-probe', 'metal-unknown', 'metal-reserve', 'metal-install', 'metal-reprobe', 'metal-compile', 'metal-link', 'generator', 'generator-extract', 'generator-archive', 'generator-layout', 'generator-binary', 'generator-version', 'generator-command', 'generator-drift', 'generator-audit', 'build', 'post-sign', 'builder-unclassified') + POST_STAGES + RUNNER_STAGES
def marker(phase):
    return ("DUO_P0_SIGNED_WORKER "+(phase if phase in STAGES else "builder-unclassified")+"=blocked\n").encode()
def family(label):
    if label=="xcode": return "xcode-version"
    if label in ("sdk-path","sdk-version","swift-version","runner-x86-display","runner-x86-entitlements"): return label
    for group, names in (
                         ("metal",("metal-probe","metal-compile","metal-link")),
                         ("generator",("unzip","version","generate")),("build",("build",))):
        if label in names: return group
    if label in {a+"-"+b for a in ("arch","verify","display","entitlements") for b in ("app","share","runner","xctest")}:
        return "sig-"+label
    return "builder-unclassified"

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
    stage="blocked"; lease=None; cleaned=False; phase="python-bootstrap"; fmt=None
    def mark(value):
        nonlocal phase
        phase=value if value in STAGES else "builder-unclassified"
    try:
        if (platform.system(),platform.machine()) != ("Darwin","arm64"): return BLOCK+marker(phase)
        if (type(origin) not in (int,float) or not math.isfinite(origin)
                or not 0<=time.monotonic()-origin<3600-480):
            return BLOCK
        mark("support")
        scope=module(render_runner_scope(render_scope(scope_bytes)),"730148e02b3f3107d4c39739900d122f35eb959af58d50bde7dbce592b3b7a93")
        scope["_postmark"]=mark
        fmt=module(outward_bytes,OUT_SHA)["report"]
        raw=render_runner_builder(render_builder(render_metal(render(builder_bytes))))
        import_marker=b"import scope as s\n"
        if raw.count(import_marker)!=1: raise ValueError("exact import marker")
        from types import SimpleNamespace
        ns={"__name__":"duo_status_exact_build","s":SimpleNamespace(**scope),"_mark":mark,"_family":family}
        exec(compile(raw.replace(import_marker,b"",1),"<pinned-builder-adapter>","exec"),ns)
        mark("workspace")
        root=Path(private_parent).resolve(strict=True); repo=Path(repo).resolve(strict=True)
        if not root.is_dir() or root.is_relative_to(repo) or repo.is_relative_to(root):
            raise ValueError("disjoint workspace")
        lease=Path(tempfile.mkdtemp(prefix="signed-status.",dir=root))
        actual=lease/"XcodeGen.zip"; pinned_archive(archive,actual)
        mark("owned-source")
        src=lease/"source"; scope["prepare"](repo,src)
        owned=lease/"build"; owned.mkdir(mode=0o700)
        mark("builder-admission")
        result=ns["run"](repo,src,owned,actual,owned/"Derived",origin=origin,
            deadline=origin+3600,signature_seconds=30,audit_reserve=300,transfer_reserve=480)
        if signed_only(result): stage="signed-build-complete"
    except Exception:
        stage="blocked"
    finally:
        if lease is not None:
            try:
                shutil.rmtree(lease)
                cleaned=not lease.exists()
            except OSError:
                cleaned=False
    if lease is not None and not cleaned: return BLOCK+marker("workspace")
    if fmt is None or lease is None: return BLOCK+marker(phase)
    elapsed=time.monotonic()-origin
    if not 0<=elapsed<=3600: return BLOCK+marker("workspace")
    return fmt(stage,int(elapsed)) + (marker(phase) if stage=="blocked" else b"")
