"""Read-only wrapper around exact owner timing diagnostic; not an acceptance gate."""
import hashlib,importlib.util,os,stat,types
from pathlib import Path

OWNER_SHA='8f78b4dfeade682ad32f4d73e4f18342f3db28585baab5faefa16e436d13fe70'
TABLE_SHA='85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5'
NAME='03-turn76.mp4'
def snapshot(path):
    s=os.stat(path,follow_symlinks=False)
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:
        raise OSError('unsafe original path')
    # Includes path identity as well as modification metadata; no raw bytes,
    # mutation, new decode, remux or timestamp normalization.
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink
def load_owner(repo):
    repo=Path(repo).resolve()
    p=repo/'ci/duo-paper-timing-draft/timing.py'
    if hashlib.sha256(p.read_bytes()).hexdigest()!=OWNER_SHA:
        raise ValueError('exact owner timing source required')
    spec=importlib.util.spec_from_file_location('owner_paper_timing',p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    if hashlib.sha256(Path(m.original.__file__).read_bytes()).hexdigest()!=TABLE_SHA or Path(m.original.__file__).resolve()!=repo/'ci/original_sample_table.py':
        raise ValueError('exact original timing parser required')
    return m
def inspect(owner,path,decoded,clean_stop):
    """Preserve original categories only when pathname is stable across both reads."""
    if clean_stop is not None and type(clean_stop) is not bool:
        raise ValueError('clean_stop must be an attested bool or None')
    path=Path(path)
    if path.name!=NAME:
        return 'member-not-allowed'
    try:before=snapshot(path)
    except OSError:
        return 'original-unreadable' if clean_stop is True else 'original-unreadable-stop-unconfirmed'
    changed=False
    def check():
        nonlocal changed
        try:stable=snapshot(path)==before
        except OSError:stable=False
        if not stable:
            changed=True
            raise OSError('original pathname changed')
    def guarded(invoke):
        def call(*a,**kw):
            check()
            try:return invoke(*a,**kw)
            finally:check()
        return call
    # Execute the exact owner's function code with a private module view, not
    # a monkeypatch of the shared parser. Check before/after BOTH actual calls.
    proxy=types.SimpleNamespace(read=guarded(owner.original.read),verify=guarded(owner.original.verify))
    namespace=dict(owner.inspect.__globals__,original=proxy)
    unchanged=types.FunctionType(owner.inspect.__code__,namespace,owner.inspect.__name__)
    result=unchanged(path,decoded,clean_stop)
    try:check()
    except OSError:pass
    return 'original-changed-or-unreadable' if changed else result
