"""Render exact new D04 Native adapter only; old native/host/collector untouched."""
import hashlib
from pathlib import Path
import subprocess as sp
import types

FREEZE="404f3c100048277c13895688d52ef8769a92f189"
TREE="d44d8af26d8a56b780465169338241e8631399e8"
OLD_SOURCE="ci/d04-first-import-host-draft/source.py"
OLD_SOURCE_SHA="1f1f7e4ee7c37d3e6735e43f088f90613a07be84c0a2fb4b5f0325883b2c7841"
OLD_POST="939705b4bb980d0dca97b9a544f304062fdcc0c7d88d3755e276b58ee57bf5e7"
COLLECTOR_SHA="2ac7cb02399c02d87f7aa9532074de89b57a23ee0f7386c77d9ff1ada074ccf2"
POST="4a99bdf1445a016ead444d415e093b09395a2f7a4f3ce49592d958a44e50b773"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):
    return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def render(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact source freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    p=repo/OLD_SOURCE;raw=p.read_bytes()
    need(p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==OLD_SOURCE_SHA and raw==git(repo,"show",FREEZE+":"+OLD_SOURCE)==git(repo,"show","HEAD:"+OLD_SOURCE),"exact prior D04 source")
    c=Path(__file__).resolve().parent/"collector.py"
    need(c.is_file() and c.resolve()==c and c.stat().st_nlink==1 and sha(c.read_bytes())==COLLECTOR_SHA,"exact owned command collector")
    m=types.ModuleType("d04_old_native_source");m.__file__=str(p);exec(compile(raw,str(p),"exec"),m.__dict__)
    old=m.derive_native(m.exact(repo,m.NATIVE));need(sha(old)==OLD_POST,"exact prior native postimage")
    start=old.index(b"def remaining(deadline,maximum):")
    stop=old.index(b"def inventory(deadline):",start)
    # Future lifecycle must load exact collector as this private module;
    # no mutation of existing cached source.support or other shared callers.
    out=old[:start]+b"from d04_first_owned_command import command\n"+old[stop:]
    need(sha(out)==POST,"exact new D04 native postimage")
    return out
