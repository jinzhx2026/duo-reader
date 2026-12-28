"""E02 exact post-build Swift input list adjunct. Read-only, no build or Metal claim."""
import hashlib, os, stat
from pathlib import Path

LIMIT=2<<20
TARGETS=("DuoReader","BookShare")
def need(ok):
    if not ok: raise ValueError("E02 exact postbuild Swift list")
def physical_regular(path,limit=LIMIT):
    p=Path(path)
    need(p.is_absolute() and p==p.resolve(strict=True))
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit)
        raw=f.read(limit+1);b=os.fstat(f.fileno());c=p.lstat()
        identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
        need(len(raw)==a.st_size and identity(a)==identity(b)==identity(c))
        return raw
def rows(raw):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT and b"\0" not in raw)
    rs=[r for r in raw.replace(b"\r\n",b"\n").split(b"\n") if r]
    need(rs and len(rs)==len(set(rs)) and all(r.startswith(b"/") and b"\r" not in r for r in rs))
    return set(rs)
def verify(root,derived,wanted):
    root=Path(root);derived=Path(derived)
    need(root.is_absolute() and root==root.resolve(strict=True))
    need(derived.is_absolute() and derived==derived.resolve(strict=True) and root!=derived)
    inter=derived/"Build/Intermediates.noindex"
    need(inter.is_dir() and inter==inter.resolve(strict=True))
    result={}
    for target in TARGETS:
        # Exactly one target-specific list, and exactly arm64. No union or alternate
        # arch/config selection. An unexpected actual generated list must fail closed.
        matches=list(inter.glob(f"**/{target}.build/**/{target}.SwiftFileList"))
        need(len(matches)==1)
        f=matches[0]
        need(f.parent.name=="arm64" and f.parent.parent.name=="Objects-normal" and f.parent.parent.parent.name==target+".build")
        expected={os.fsencode(root/n) for n in wanted[target]}
        raw=physical_regular(f)
        actual=rows(raw)
        need(len(expected)==len(wanted[target]) and actual==expected)
        for n in wanted[target]:
            # read/check only identity here; caller must repeat exact prebuild.source
            # bytes against the pinned variant and compare generated graph.
            physical_regular(root/n,16<<20)
        result[target]=(len(actual),hashlib.sha256(raw).hexdigest())
    need(not list(inter.glob("**/DuoReaderUITests.build/**/*.SwiftFileList")))
    return result
