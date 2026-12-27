"""Distinct prequit target receipt; original semantic replay precedes witness."""
import json,os,stat,tarfile,types
from pathlib import Path
import subprocess as sp,hashlib,re
FOLDER='ci/epub16-prequit-receipt-draft';WITNESS='ci/epub16-prequit-witness-draft'
FREEZE='73f118fd761b1503bc6a95afa05569e48b4c9db0';TREE='14c585c2da5ce53dbdde568a75c9984f4b27818c'
PINS={'README.md':'819098c66f67fbd381143d4917d10cedb07ad8996eb2d89142f3740d656a9564','closure.py':'65f17025905abc152bbdc80d65f615ef4896473816ad8f7fa1b79cb68c1acd12','test_closure.py':'0d7f165b57be36ad59e76c47e70f4164a448c3676af8d30c80ef26606714f9b1'}
OLD='ci/epub-targeted-boot-receipt-draft/receipt.py';OLD_SHA='4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8'
VERSION='EPUB16-PREQUIT-TARGET-1';KIND='epub16-prequit-original-structural';RET='failure-original-retention.json';STEM='01-epub16-return';CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndTargetedReopen'
SOURCE_FILES=('receipt.py','pack_worker.py','run.py','test_receipt.py','README.md')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,n,pin=None):
    row=git(repo,'ls-tree','-z',ref,'--',n);need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row),'exact regular source '+n);raw=git(repo,'show',ref+':'+n);p=repo/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==raw and (pin is None or sha(raw)==pin),'exact source bytes '+n);return raw
def module(repo,n,raw,label):
    m=types.ModuleType(label);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def context(repo,commit):
    repo=Path(repo).resolve();need(re.fullmatch(r'[0-9a-f]{40}',commit) is not None and git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact receipt commit');need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'official prequit witness freeze');git(repo,'merge-base','--is-ancestor',FREEZE,commit)
    need(git(repo,'ls-tree','-z',commit,'--',WITNESS)==git(repo,'ls-tree','-z',FREEZE,'--',WITNESS),'exact witness directory freeze');need(set(git(repo,'ls-tree','-r','--name-only',commit,'--',WITNESS).decode().splitlines())=={WITNESS+'/'+n for n in PINS},'exact witness source inventory')
    for n,h in PINS.items():need(exact(repo,commit,WITNESS+'/'+n,h)==git(repo,'show',FREEZE+':'+WITNESS+'/'+n),'official frozen witness bytes')
    need(set(git(repo,'ls-tree','-r','--name-only',commit,'--',FOLDER).decode().splitlines())=={FOLDER+'/'+n for n in SOURCE_FILES},'exact prequit receipt inventory')
    for n in SOURCE_FILES:exact(repo,commit,FOLDER+'/'+n)
    need(Path(__file__).resolve()==repo/FOLDER/'receipt.py','exact loaded receipt source');return repo

def configure(repo,commit):
    repo=context(repo,commit);raw=exact(repo,commit,OLD,OLD_SHA)
    # Separate untouched old evaluator. Do not mutate its PASS, version,
    # structural, original interval, sample gate or event semantics.
    prior=module(repo,OLD,raw,'epub16_prequit_immutable_prior');r=module(repo,OLD,raw,'epub16_prequit_transport');prior.target(repo,commit);prior.boot_policy(repo,commit);r.target(repo,commit);r.boot_policy(repo,commit)
    c=module(repo,WITNESS+'/closure.py',exact(repo,commit,WITNESS+'/closure.py',PINS['closure.py']),'epub16_prequit_closure')
    need((c.STEM,c.CASE)==(STEM,CASE) and sha(c.transformed_test(repo))==c.NEW_TEST and sha(c.clip_source(repo))==c.NEW_CLIP and sha(c.shell_source(repo))==c.NEW_RUNNER,'exact witness derived sources')
    old_pack,old_check=r.pack,r.check
    supplement={c.AUDIT:32<<10,c.POST:c.LIMIT,c.REPLY:4096}
    r.VERSION=VERSION;r.KIND=KIND;r.FOLDER=FOLDER;r.PASS={**prior.PASS,**supplement};r.FAIL={**r.PASS,'failure.json':4096,RET:4096};r.closure=c
    def evaluate(repo,out,commit):
        # First exact prior gates (including original decoder/PTS/span and raw
        # sample table), not even presence/digest of supplemental raw yet.
        report=prior.evaluate(repo,out,commit)
        for n,limit in supplement.items():r.stream_file(out,n,limit)
        c.verify(repo,out)
        return dict(report,version=VERSION,kind=KIND)
    def pack(out,stream,run,commit,*,report=None,reason=None):
        if report is not None:return old_pack(out,stream,run,commit,report=report,reason=reason)
        out=Path(out).resolve();detail=retention(r,out);r.save_exclusive(out/RET,r.canonical(detail));m=old_pack(out,stream,run,commit,report=report,reason=reason);validate_retention(r,m,detail);return m
    def check(stream,run,commit,*,output=None):
        start=stream.tell();m,report=old_check(stream,run,commit,output=output)
        if m['result']=='fail':
            stream.seek(start)
            with tarfile.open(fileobj=stream,mode='r:') as t:
                need(RET in m['files'],'authenticated red retention missing');raw=t.extractfile(RET).read(4097);detail=r.obj(raw);need(r.canonical(detail)==raw,'canonical red retention');validate_retention(r,m,detail)
                if detail['status']=='retained':
                    events=t.extractfile('clips.jsonl').read(r.FAIL['clips.jsonl']+1) if 'clips.jsonl' in m['files'] else None
                    b,reason=binding(r,events,detail['raw']);need((b,reason)==(detail['eventBinding'],detail['reason']),'red retention original event binding')
        return m,report
    r.evaluate=evaluate;r.pack=pack;r.check=check
    return r

def binding(r,raw,desc):
    if raw is None:return 'partial-unbound','event-missing'
    try:rows=[r.obj(x) for x in raw.splitlines()]
    except (ValueError,TypeError):return 'partial-unbound','event-invalid'
    if not all(type(x) is dict for x in rows):return 'partial-unbound','event-invalid'
    if [x.get('phase') for x in rows]!=['request','ready','released','result','stop','original'] or any(x.get('clip')!=STEM for x in rows):return 'partial-unbound','event-incomplete'
    stop,original=rows[-2:]
    if stop.get('alive') is not True or type(stop.get('exit')) is not int or stop['exit']!=0 or type(stop.get('size')) is not int or stop['size']!=desc['bytes'] or original.get('sha256')!=desc['sha256']:return 'partial-unbound','event-stop-hash-mismatch'
    return 'stop-hash-bound',None

def retention(r,out):
    n=STEM+'.mp4';p=out/n;d=dict(version=VERSION,status='unavailable',reason='absent',raw=None,eventBinding='not-applicable')
    if not os.path.lexists(p):return d
    try:
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or p.resolve()!=p or s.st_uid!=os.geteuid():d['reason']='unsafe';return d
        if not 0<s.st_size<=r.FAIL[n]:d['reason']='size-limit';return d
        if s.st_mode&0o077:d['reason']='non-private';return d
        desc=r.stream_file(out,n,r.FAIL[n]);events=None
        try:events=r.disk(out,'clips.jsonl',r.FAIL['clips.jsonl'])
        except (ValueError,OSError):pass
        b,reason=binding(r,events,desc);return dict(version=VERSION,status='retained',reason=reason,raw=desc,eventBinding=b)
    except (ValueError,OSError):d['reason']='unstable-or-unreadable';return d

def validate_retention(r,m,d):
    n=STEM+'.mp4';need(type(d) is dict and set(d)=={'version','status','reason','raw','eventBinding'} and d['version']==VERSION and RET in m['files'] and m['result']=='fail','exact red retention schema')
    if d['status']=='retained':
        need(n in m['files'] and d['raw']==m['files'][n] and ((d['eventBinding']=='stop-hash-bound' and d['reason'] is None) or (d['eventBinding']=='partial-unbound' and d['reason'] in ('event-missing','event-invalid','event-incomplete','event-stop-hash-mismatch'))),'failure original retention incomplete')
    else:need(d['status']=='unavailable' and d['reason'] in ('absent','unsafe','size-limit','non-private','unstable-or-unreadable') and d['raw'] is None and d['eventBinding']=='not-applicable' and n not in m['files'],'inconsistent failure retention')

def extract_failure_original(r,stream,run,commit,destination):
    """Caller first authenticates ciphertext. Never a positive replay."""
    start=stream.tell();m,report=r.check(stream,run,commit);n=STEM+'.mp4';need(m['result']=='fail' and report is None and n in m['files'],'authenticated red original unavailable');destination=Path(destination).resolve();r.private(destination);p=destination/n;need(not os.path.lexists(p),'fresh red original destination');stream.seek(start)
    try:
        with tarfile.open(fileobj=stream,mode='r:') as t:
            f=t.extractfile(n);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as out:
                while True:
                    chunk=f.read(1<<20)
                    if not chunk:break
                    out.write(chunk)
                out.flush();os.fsync(out.fileno())
        need(r.stream_file(destination,n,r.FAIL[n])==m['files'][n],'red original changed on extraction');return dict(result='fail',visualReview='not-evaluated',retainedOriginal=True,bytes=m['files'][n]['bytes'])
    except BaseException:p.unlink(missing_ok=True);raise
