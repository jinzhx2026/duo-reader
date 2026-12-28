"""Inert E06 host branch: only macOS SDK canonical identity, no invocation."""
from pathlib import Path
from hashlib import sha256
import inspect
OLD='bcd484e74a8f7ce879b507f8494ad13d284944b037d21ba90a9db37f4a4ab452'
ANCHOR="need(v.sdk_valid(sdk,developer) and Path(sdk).resolve()==Path(sdk) and Path(sdk).is_dir(),'exact macOS SDK')"
def official_sdk_identity(v,sdk,developer):
    if not (v.developer_valid(developer) and v.sdk_valid(sdk,developer)):
        return False
    try:
        dev=Path(developer)
        if dev.resolve(strict=True)!=dev or not dev.is_dir():
            return False
        parent=dev/"Platforms/MacOSX.platform/Developer/SDKs"
        if parent.resolve(strict=True)!=parent:
            return False
        candidate=Path(sdk); official=parent/"MacOSX.sdk"
        if candidate!=parent/"MacOSX27.3.sdk":
            return False
        physical=official.resolve(strict=True)
        if (physical.parent!=parent or physical.name not in ("MacOSX.sdk","MacOSX27.3.sdk")
                or not physical.is_dir() or candidate.resolve(strict=True)!=physical):
            return False
        for p in (candidate,official):
            if p.is_symlink():
                link=p.readlink()
                if link not in (Path(physical.name),physical):
                    return False
                link=p.parent/link if not link.is_absolute() else link
                if link.is_symlink():
                    return False
        return True
    except (OSError,RuntimeError,ValueError):
        return False
def derive(raw):
    if sha256(raw).hexdigest()!=OLD:
        raise ValueError("exact retained host required")
    s=raw.decode()
    entry="def execute(root,ref,work,start):"
    if s.count(entry)!=1 or s.count(ANCHOR)!=1:
        raise ValueError("exact SDK anchor")
    return s.replace(ANCHOR,"need(official_sdk_identity(v,sdk,developer),'exact canonical macOS SDK')").replace(entry,inspect.getsource(official_sdk_identity)+"\n"+entry).encode()
