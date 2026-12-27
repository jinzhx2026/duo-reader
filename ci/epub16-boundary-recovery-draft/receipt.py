"""Distinct exact boundary successor derived from pinned prior encrypted transport."""
import io,json,os,re,stat,tarfile,tempfile
from pathlib import Path
import capture as c
VERSION='EPUB16-BOUNDARY-TARGET-1';KIND='epub16-boundary-original-structural';RET='failure-original-retention.json'
def configure(repo,commit):
    r=c.module(repo,c.OLD_RECEIPT,c.OLD_RECEIPT_SHA);r.ids('0',commit);r.need(r.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact source commit');r.target(repo,commit);r.boot_policy(repo,commit)
    for n in ('capture.py','receipt.py','pack_worker.py','run.py'):r.exact(repo,c.FOLDER+'/'+n)
    r.need(Path(c.__file__).resolve()==repo/c.FOLDER/'capture.py' and Path(__file__).resolve()==repo/c.FOLDER/'receipt.py','exact loaded boundary support')
    old_eval,old_pack,old_check=r.evaluate,r.pack,r.check
    r.VERSION=VERSION;r.KIND=KIND;r.FOLDER=c.FOLDER;r.PASS={**r.PASS,c.AUDIT:c.AUDIT_LIMIT,c.PRE:c.PNG_LIMIT,c.POST:c.PNG_LIMIT};r.FAIL={**r.PASS,'failure.json':4096,RET:4096}
    def evaluate(repo,out,commit):
        report=old_eval(repo,out,commit);c.verify(repo,out);return report
    def pack(out,stream,run,commit,*,report=None,reason=None):
        if report is not None:return old_pack(out,stream,run,commit,report=report,reason=reason)
        out=Path(out).resolve();detail=retention(r,out);r.save_exclusive(out/RET,r.canonical(detail))
        m=old_pack(out,stream,run,commit,report=report,reason=reason);validate_retention(r,m,detail);return m
    def check(stream,run,commit,*,output=None):
        start=stream.tell();m,report=old_check(stream,run,commit,output=output)
        if m['result']=='fail':
            stream.seek(start)
            with tarfile.open(fileobj=stream,mode='r:') as t:
                entry=t.getmember(RET);f=t.extractfile(entry);raw=f.read(4097);detail=r.obj(raw);r.need(r.canonical(detail)==raw,'canonical retention');validate_retention(r,m,detail)
                # Validate actual event binding independently if the journal is present.
                raw_event=None
                if 'clips.jsonl' in m['files']:raw_event=t.extractfile('clips.jsonl').read(r.FAIL['clips.jsonl']+1)
                if detail['status']=='retained':r.need(detail['eventBinding']==binding(r,raw_event,detail['raw']),'retention raw event binding')
        return m,report
    r.evaluate=evaluate;r.pack=pack;r.check=check
    return r

def binding(r,raw,desc):
    if raw is None:return 'partial-unbound'
    try:
        rows=[r.obj(x) for x in raw.splitlines()];r.need([x['phase'] for x in rows]==['request','ready','released','result','stop','original'] and all(x['clip']==c.STEM for x in rows),'complete original events');stop,original=rows[-2:];r.need(stop['alive'] is True and type(stop['exit']) is int and stop['exit']==0 and type(stop['size']) is int and stop['size']==desc['bytes'] and original['sha256']==desc['sha256'],'original identity');return 'stop-hash-bound'
    except (ValueError,KeyError,TypeError,AttributeError):return 'partial-unbound'
def retention(r,out):
    name=c.STEM+'.mp4';p=out/name;detail=dict(version=VERSION,status='unavailable',reason='absent',raw=None,eventBinding='not-applicable')
    if not os.path.lexists(p):return detail
    try:
        s=p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or p.resolve()!=p or s.st_uid!=os.geteuid():detail['reason']='unsafe';return detail
        if not 0<s.st_size<=r.FAIL[name]:detail['reason']='size-limit';return detail
        if s.st_mode&0o077:detail['reason']='non-private';return detail
        desc=r.stream_file(out,name,r.FAIL[name]);raw=None
        try:raw=r.disk(out,'clips.jsonl',r.FAIL['clips.jsonl'])
        except (ValueError,OSError):pass
        return dict(version=VERSION,status='retained',reason=None,raw=desc,eventBinding=binding(r,raw,desc))
    except (ValueError,OSError):detail['reason']='unstable-or-unreadable';return detail

def validate_retention(r,m,d):
    n=c.STEM+'.mp4';r.need(type(d) is dict and set(d)=={'version','status','reason','raw','eventBinding'} and d['version']==VERSION and RET in m['files'] and m['result']=='fail','exact red retention schema')
    if d['status']=='retained':r.need(d['reason'] is None and d['eventBinding'] in ('stop-hash-bound','partial-unbound') and d['raw']==m['files'].get(n) and n in m['files'],'failure original retention incomplete')
    else:r.need(d['status']=='unavailable' and d['reason'] in ('absent','unsafe','size-limit','non-private','unstable-or-unreadable') and d['raw'] is None and d['eventBinding']=='not-applicable' and n not in m['files'],'inconsistent failure original retention')

def extract_failure_original(r,stream,run,commit,destination):
    """Only after caller authenticates ciphertext; exact red original, never acceptance."""
    start=stream.tell();m,report=r.check(stream,run,commit);name=c.STEM+'.mp4';r.need(m['result']=='fail' and report is None and name in m['files'],'authenticated red original unavailable');destination=Path(destination).resolve();r.private(destination);p=destination/name;r.need(not os.path.lexists(p),'fresh red original destination')
    stream.seek(start)
    try:
        with tarfile.open(fileobj=stream,mode='r:') as t:
            e=t.getmember(name);f=t.extractfile(e);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as out:
                while True:
                    b=f.read(1<<20)
                    if not b:break
                    out.write(b)
                out.flush();os.fsync(out.fileno())
        r.need(r.stream_file(destination,name,r.FAIL[name])==m['files'][name],'red original changed on extraction')
        return dict(result='fail',visualReview='not-evaluated',retainedOriginal=True,bytes=m['files'][name]['bytes'])
    except BaseException:p.unlink(missing_ok=True);raise
