"""Dormant explicit K2 Mac sender; 0 structural-only encrypted, 2 no transfer."""
import argparse,hashlib,os,platform,stat,subprocess as sp,sys,tarfile,types,uuid
from pathlib import Path
DIR='ci/knowledge-two-files-native-wrapper-v3-draft'
# Exact public Darwin arm64 v1.3.1 release archive.
AGE_ARCHIVE_SHA='01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b'
# Load siblings by exact caller-pinned module paths, no ambient import.
def sibling(name):
    p=Path(__file__).resolve().with_name(name+'.py');raw=p.read_bytes();m=types.ModuleType('k2_native_'+name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
outer=sibling('outer');worker=sibling('pack_worker')

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def verified_age(age,archive):
    archive=Path(archive).resolve();age=Path(age).resolve();raw=outer.safe(archive,32<<20)
    need(hashlib.sha256(raw).hexdigest()==AGE_ARCHIVE_SHA,'exact Darwin age archive hash')
    import io
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        members=[m for m in t.getmembers() if m.name=='age/age'];need(len(members)==1 and members[0].isreg() and 0<members[0].size<=32<<20,'exact age executable member')
        f=t.extractfile(members[0]);need(f is not None,'age release member missing');expected=f.read(32<<20)
    need(outer.safe(age,32<<20)==expected and stat.S_IMODE(age.stat().st_mode)&0o100,'age binary differs from pinned archive')
    need(sp.check_output([str(age),'--version'],text=True,timeout=30).strip()=='v1.3.1','age tool version')
    return age

def actual_device(out,r):
    phone=r.obj(outer.safe(out/'phone.json',4<<20,0o600));u=phone['udid'];need(type(u) is str and str(uuid.UUID(u)).upper()==u and phone.get('case')==r.CASE,'actual dedicated K2 phone identity')
    cleanup=r.obj(outer.safe(out/'cleanup.json',4<<20,0o600));need(type(cleanup) is dict and set(cleanup)=={'cleanupConfirmed','created','udid'} and cleanup['cleanupConfirmed'] is True and cleanup['created'] is True and cleanup['udid']==u,'actual UUID cleanup not confirmed')
    return u

def run(repo,scratch,folder,transfer,age,archive,run_id,commit,cancel):
    repo,scratch,folder,transfer=map(lambda x:Path(x).resolve(),(repo,scratch,folder,transfer))
    for p in (scratch,folder,transfer):outer.private(p)
    roots=(repo,scratch,folder,transfer);need(len(set(roots))==4 and all(not a.is_relative_to(b) for a in roots for b in roots if a!=b),'disjoint private sender roots')
    need(Path.cwd().resolve()==repo,'exact sender cwd');outer.ident(run_id,commit)
    # Provider-level cap is separate. This does not terminate in-progress
    # native recording or shorten the original lifecycle/decoder waits.
    need(platform.system()=='Darwin' and platform.machine()=='arm64','actual Apple Silicon Mac required')
    age=verified_age(age,archive)
    outer.before_decode(folder,run_id,commit,cancel)
    adapter=worker.load(repo,commit);r,version=adapter.load(repo,commit)
    need(r.VERSION==outer.RECEIPT_VERSION and version.SCHEMA==outer.STATE_SCHEMA,'corrected K2 source identity')
    rev,state,comp,life_source,host=version.bound(repo)
    worker_path=repo/DIR/'pack_worker.py';worker_sha=outer.sha(outer.safe(worker_path,256<<10))
    need(not any(os.path.lexists(p) for p in (scratch/'native',scratch/'build',transfer/'object.age',transfer/'private.pending.age',folder/'prepared.json',folder/'transfer.json')),'fresh actual native/transfer outputs required')
    old=os.umask(0o077);sealed=False
    try:
        cancel.check();life=version.compile_lifecycle(repo);out=scratch/'native';build=scratch/'build'
        life.diagnostic(repo,build,out)
        cancel.check();u=actual_device(out,r)
        outer.before_decode(folder,run_id,commit,cancel)
        gate=comp.load(comp.source(repo,comp.ORIGINAL),repo/comp.ORIGINAL,'k2_native_exact_original_decoder')
        outer.before_decode(folder,run_id,commit,cancel);gate.decode_original(repo,out)
        cancel.check()
        # No standalone strict gate before pack: exact receipt pack checks
        # strict original + revised generated/state exactly once itself.
        need(outer.sha(outer.safe(worker_path,256<<10))==worker_sha,'pack worker changed during native')
        worker.load(repo,commit);age=verified_age(age,archive);cancel.check()
        left=[sys.executable,'-I','-B',str(worker_path),'--repo',str(repo),'--out',str(out),'--run',run_id,'--commit',commit,'--udid',u]
        cipher=outer.seal(folder,transfer,run_id,commit,u,left,age,cancel);sealed=True
        cancel.check();return cipher
    except BaseException:
        if sealed:
            for p in (transfer/'object.age',folder/'prepared.json',folder/'transfer.json'):
                try:p.unlink()
                except FileNotFoundError:pass
        if cancel.requested:outer.cancel_marker(folder,run_id,commit)
        raise
    finally:os.umask(old)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('repo','scratch','folder','transfer','age','archive'):p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();cancel=outer.Cancel();cancel.install()
    digest=None
    try:
        digest=run(a.repo,a.scratch,a.folder,a.transfer,a.age,a.archive,a.run,a.commit,cancel)
        cancel.check();print('K2 STRUCTURAL COVERAGE SEALED '+digest,flush=True);cancel.check()
    except BaseException:
        if digest is not None:
            for path in (a.transfer/'object.age',a.folder/'prepared.json',a.folder/'transfer.json'):
                try:path.unlink()
                except FileNotFoundError:pass
        # No public raw error, no failure receipt, never label partial as pass.
        if cancel.requested and a.folder.is_dir():outer.cancel_marker(a.folder.resolve(),a.run,a.commit)
        raise SystemExit(2)
