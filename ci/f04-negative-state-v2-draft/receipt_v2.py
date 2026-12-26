"""Distinct F04 negative seeded route with corrected checkpoint replay invariants."""
import hashlib,plistlib,subprocess as sp,sys,types
from pathlib import Path
DIR='ci/f04-negative-state-v2-draft';OLD='ci/f04-native-receipt-draft/receipt.py';OLD_SHA='cc3362604b3e6f71c1f0254e8573a4d1c927640a08a1e1f0aa6215d53b7d83a1'
VERSION='F04-NEGATIVE-2';BASELINE_ANCHOR=b'Optional(1)'

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def old_receipt(repo):
    p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==OLD_SHA,'exact prior F04 receipt drift')
    m=types.ModuleType('f04_old_receipt_private');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def corrected(mods):
    # Modules are freshly loaded by the exact old receipt into private slots;
    # no global mutations to earlier source/receipt or other active tasks.
    state=mods['state'];host=mods['host'];old_invariant=state.invariant;old_replay=host.replay
    def invariant(rows):
        result=old_invariant(rows)
        # Exact frozen fixture snapshot serializes String(describing: Optional
        # anchor object) after precondition integer == 1. Native representation
        # still unverified; fail closed rather than infer baseline from prefs.
        fixture=plistlib.loads(rows['fixture'])
        for digest in state.ORIGINALS:
            need(fixture['owned.'+digest+'.paragraph']==BASELINE_ANCHOR,'actual F04 baseline serialized anchor mismatch')
        return result
    def replay(h,out,identity):
        result=old_replay(h,out,identity);times=result['checkpointEpochs']
        # Prior observation timestamp is captured BEFORE writing the prior
        # ACK. The next Swift request cannot precede it. Do not compare to
        # the later post-ACK readback timestamp: legitimate request/host
        # readback race is possible. Retain all old per-stage/time/hash/ACK.
        ordered=[times[n] for n in state.STAGES]
        need(all(a[1]<=b[0] for a,b in zip(ordered,ordered[1:])),'actual F04 checkpoints overlap before prior state capture')
        return result
    state.invariant=invariant;host.replay=replay
    need(host.st is state and mods['lifecycle'].fhost is host and mods['lifecycle'].st is state,'corrected live/state module binding')
    return mods

def load(repo,commit):
    repo=Path(repo).resolve();old=old_receipt(repo);old.ids('0',commit)
    p=repo/DIR/'receipt_v2.py';own=Path(__file__).resolve().read_bytes()
    need(p.resolve()==p and p.read_bytes()==own and git(repo,'show',commit+':'+DIR+'/receipt_v2.py')==own and git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact tracked F04 V2 source')
    need(old.VERSION=='F04-NEGATIVE-1','old receipt identity drift');old.VERSION=VERSION
    original=old.modules
    def modules(root):
        need(Path(root).resolve()==repo and git(repo,'rev-parse','HEAD').decode().strip()==commit and p.read_bytes()==own,'V2 source checkout drift')
        return corrected(original(repo))
    old.modules=modules
    return old

def pack(repo,out,stream,run,commit,**kwargs):return load(repo,commit).pack(out,stream,run,commit,**kwargs)
def replay(repo,stream,run,commit):return load(repo,commit).replay(repo,stream,run,commit)
