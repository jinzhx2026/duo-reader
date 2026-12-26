"""Explicit future Mac runner glue. No automatic execution on import."""
import argparse,hashlib,re,subprocess,types
from pathlib import Path
PINS={'ci/archive-live-lifecycle-draft/lifecycle.py':'9affe0f2d0c6208b9134405678aacb6ba8654eecfe7608ef8855cefb94295d9e','ci/archive-live-structural-draft/structural.py':'0c9c2fc83d1bcd7ff15a49bd7466f215cd87e34359dfcef7fbf700b31548dd2c'}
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
    life=load(repo,'ci/archive-live-lifecycle-draft/lifecycle.py');seal=load(repo,'ci/archive-live-structural-draft/structural.py')
    out=scratch/'native';build=scratch/'build';failed=False
    try:life.diagnostic(repo,build,out)
    except Exception:failed=True
    # No fabricated state or evidence on setup failure. If the diagnostic left
    # no private evidence directory, there is nothing legitimate to send.
    if not out.is_dir():return 2
    try:result=seal.seal(repo,out,cipher,run_id,commit,age=str(age),native_failed=failed)
    except Exception:return 2
    need(result in ('native-pass','fail') and cipher.is_file() and cipher.stat().st_size>0,'no valid ciphertext')
    return 0 if result=='native-pass' and not failed else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--scratch',required=True);p.add_argument('--cipher',required=True);p.add_argument('--age',required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
    raise SystemExit(run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit))
