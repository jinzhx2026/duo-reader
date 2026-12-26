"""Exact Swift -filelist record membership, future compile-only adjunct."""
import hashlib,itertools,os,stat
from pathlib import Path
LIMIT=2<<20
MAX_LISTS=64
TARGETS=(("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/"))
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def regular(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(f.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=LIMIT,"unsafe SwiftFileList")
        raw=f.read(LIMIT+1);after=os.fstat(f.fileno())
        need(len(raw)==before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns and before.st_ctime_ns==after.st_ctime_ns,"changed SwiftFileList")
        return raw
def records(raw):
    # Swift frontend's -filelist consumes LLVM line_iterator records.
    # Do not trim spaces, shell-unquote, split tokens, resolve symlinks
    # or rewrite any path. Preserve actual path bytes except LF/CRLF.
    need(type(raw) is bytes and 0<len(raw)<=LIMIT and b"\0" not in raw,"invalid SwiftFileList content")
    lines=raw.replace(b"\r\n",b"\n").split(b"\n")
    need(all(b"\r" not in x for x in lines),"unsupported SwiftFileList newline")
    rows={x for x in lines if x}
    need(rows,"empty SwiftFileList")
    need(all(x.startswith(b"/") for x in rows),"unsupported SwiftFileList path syntax")
    return rows
def expected(root,changed,prefix):
    paths=[os.fsencode(str((root/n).resolve())) for n in changed if n.startswith(prefix)]
    need(paths and len(paths)==len(set(paths)) and all(n.startswith(b"/") and n.endswith(b".swift") and b"\n" not in n and b"\r" not in n for n in paths),"invalid exact prepared Swift path set")
    return set(paths)
def verify(root,changed,inter=None):
    root=Path(root).resolve()
    inter=Path(inter) if inter is not None else root.parent/"derived/Build/Intermediates.noindex"
    need(inter.is_dir() and not inter.is_symlink(),"missing build intermediates")
    report={}
    for target,prefix in TARGETS:
        wanted=expected(root,changed,prefix)
        paths=list(itertools.islice(inter.rglob(target+".build/Objects-normal/arm64/*.SwiftFileList"),MAX_LISTS+1))
        need(0<len(paths)<=MAX_LISTS,"missing or excessive SwiftFileList target "+target)
        matches=[];best=0
        for f in paths:
            raw=regular(f);actual=records(raw)
            best=max(best,len(wanted&actual))
            if wanted<=actual:matches.append(hashlib.sha256(raw).hexdigest())
        need(matches,"missing exact compiler input records "+target+" matched="+str(best)+" expected="+str(len(wanted)))
        report[target]={"required":len(wanted),"matchingFileSHA256":sorted(set(matches))}
    return report
def install(first):
    """Future process-local wrapper; old compiler is unchanged."""
    original=first.compiler
    def compile_then_verify(root,ref):
        # strict_app installs its exact overlay proxy before invoking us.
        # Recheck exact prepared source BEFORE XcodeGen adds its two plists.
        changed=first.gate.assert_prepared(root,ref)
        original(root,ref)
        report=verify(root,changed)
        import json
        # Only private compiler log; no path names or raw file content.
        print("STRICT_SWIFT_FILELIST_EXACT_RECORDS OK",json.dumps(report,sort_keys=True),flush=True)
    first.compiler=compile_then_verify
