"""Explicit future Mac runner glue. No automatic execution on import."""
import argparse,hashlib,re,stat,subprocess,types
from pathlib import Path
PINS={'ci/archive-live-callback-v6-draft/lifecycle.py':'b6b0f92d70053392367e4a9a3a20977c52ead148a086fbc0c2d705288f2e3dd3','ci/archive-live-callback-v6-draft/structural.py':'47ad9ccb53e43a8d7efc7ad0355002afd2803afd30f53dfd665bcd65b9fb50ed'}
VERSION='D10-ARCHIVE-6';KIND='archive-live-structural';CASE='DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
FAIL_ONLY={'build.log':32<<20,'archive-partial-state.json':56<<20,'native-failure.json':64<<10,'callback-stream.ndjson':256<<10,'callback-stream.stderr':16<<10}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def load(repo,name):
    p=repo/name;need(p.resolve()==p and p.is_file(),'unsafe support');raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==PINS[name],'support drift')
    m=types.ModuleType('d10_run_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def run(repo,scratch,cipher,age,run_id,commit):
    repo,scratch,cipher,age=map(lambda p:Path(p).resolve(),(repo,scratch,cipher,age))
    need(re.fullmatch(r'[0-9]{1,20}',run_id) and re.fullmatch(r'[0-9a-f]{40}',commit),'run identity')
    need(subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()==commit,'exact run commit')
    need(scratch.is_dir() and scratch.stat().st_mode&0o077==0 and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch),'private scratch')
    need(not cipher.exists() and cipher.parent.is_dir() and cipher.parent.stat().st_mode&0o077==0 and not cipher.is_relative_to(repo) and not cipher.is_relative_to(scratch),'private transfer')
    need(age.is_file() and age.resolve()==age,'verified age executable required')
    life=load(repo,'ci/archive-live-callback-v6-draft/lifecycle.py');seal=load(repo,'ci/archive-live-callback-v6-draft/structural.py')
    need((seal.VERSION,seal.KIND,seal.CASE,seal.RECIPIENT,seal.FAIL_ONLY)==(VERSION,KIND,CASE,RECIPIENT,FAIL_ONLY),'exact v6 sender required')
    need(not set(FAIL_ONLY)&set(seal.ALLOW),'failure-only evidence in pass allowlist')
    need(all(seal.ALLOW.get(n)==2<<20 for n in ('generated-before.json','generated-after.json')) and seal.ALLOW.get('callback-stream.json')==512<<10,'mandatory v6 generated/callback audit allowlist')
    out=scratch/'native';build=scratch/'build';failed=False
    try:life.diagnostic(repo,build,out)
    except Exception as exc:
        failed=True
        if out.is_dir():
            try:seal.record_exception(repo,out,'native-lifecycle-exception',exc)
            except Exception:pass
    # No fabricated state or evidence on setup failure. If the diagnostic left
    # no private evidence directory, there is nothing legitimate to send.
    if not out.is_dir():return 2
    try:
        result=seal.seal(repo,out,cipher,run_id,commit,age=str(age),native_failed=failed)
        st=cipher.lstat()
        need(result in ('native-pass','fail') and (not failed or result=='fail')
            and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_mode&0o077==0 and st.st_size>0,'no valid v5 ciphertext')
        with cipher.open('rb') as f:need(f.read(31)==b'age-encryption.org/v1\n-> X25519','invalid v5 ciphertext')
    except Exception:
        # Status 1 is reserved for a valid encrypted fail receipt. Never
        # expose a partial or unexpected file through the workflow transfer.
        cipher.unlink(missing_ok=True);return 2
    return 0 if result=='native-pass' else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--scratch',required=True);p.add_argument('--cipher',required=True);p.add_argument('--age',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
    try:status=run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit)
    except Exception:status=2
    raise SystemExit(status)
