"""Distinct F04 negative v3, same V2 state/ACK and canonical manifest equality."""
import hashlib,subprocess as sp,types
from pathlib import Path
V2='ci/f04-negative-state-v2-draft/receipt_v2.py';V2_SHA='47f2c185b99cc82e56657187f8c82678791ec04528ed93cf270642f522e7e44c'
OLD='ci/f04-native-receipt-draft/receipt.py';OLD_SHA='cc3362604b3e6f71c1f0254e8573a4d1c927640a08a1e1f0aa6215d53b7d83a1'
POST='115d0e8cc674de3105c8366c1fc510ccb31c9b06cb2a8eaa7fa8f7de3d286f5b';VERSION='F04-NEGATIVE-3'
DIR='ci/f04-negative-state-v3-draft'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,name,digest,commit):
    p=repo/name;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==digest and git(repo,'show',commit+':'+name)==raw,'exact receipt source drift');return raw
def load_source(repo,commit):
    repo=Path(repo).resolve();raw=exact(repo,V2,V2_SHA,commit);v=types.ModuleType('f04_v2_exact_private');v.__file__=str(repo/V2);exec(compile(raw,v.__file__,'exec'),v.__dict__);return v
def load(repo,commit):
    repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact commit')
    p=repo/DIR/'receipt_v3.py';own=Path(__file__).resolve().read_bytes();need(p.resolve()==p and p.read_bytes()==own and git(repo,'show',commit+':'+DIR+'/receipt_v3.py')==own,'exact tracked V3')
    v=load_source(repo,commit);raw=exact(repo,OLD,OLD_SHA,commit)
    pre=b"need(p.prepare(repo,Path(d).resolve()/'source')==manifest";post=b"need(canonical(p.prepare(repo,Path(d).resolve()/'source'))==canonical(manifest)"
    need(raw.count(pre)==1,'exact canonical manifest anchor');raw=raw.replace(pre,post);need(sha(raw)==POST,'exact canonical receipt postimage')
    def corrected_old(root):
        need(Path(root).resolve()==repo and exact(repo,OLD,OLD_SHA,commit),'exact prior receipt input')
        m=types.ModuleType('f04_negative_v3_private');m.__file__=str(repo/OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
    v.old_receipt=corrected_old;v.VERSION=VERSION
    return v.load(repo,commit)
def pack(repo,out,stream,run,commit,**kw):return load(repo,commit).pack(out,stream,run,commit,**kw)
def replay(repo,stream,run,commit):return load(repo,commit).replay(repo,stream,run,commit)
