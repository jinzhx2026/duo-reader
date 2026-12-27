"""Distinct encrypted synthetic transport diagnostic, never product acceptance."""
import os,re,stat,tarfile,types
from pathlib import Path
import control as c
OLD='ci/epub-targeted-boot-receipt-draft/receipt.py';OLD_SHA='4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8';RET='original-retention.json'
FILES=('Surface.swift','TransportTests.swift','project.yml','control.py','receipt.py','pack_worker.py','run.py','test_control.py','README.md')
def scope(repo,commit):
    repo=Path(repo).resolve();c.need(re.fullmatch(r'[0-9a-f]{40}',commit) is not None and c.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact diagnostic source commit');c.need(set(c.git(repo,'ls-tree','-r','--name-only',commit,'--',c.FOLDER).decode().splitlines())=={c.FOLDER+'/'+n for n in FILES},'exact diagnostic package inventory')
    for n in FILES:p=repo/c.FOLDER/n;c.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==c.git(repo,'show',commit+':'+c.FOLDER+'/'+n),'exact tracked diagnostic file')
    c.need(Path(__file__).resolve()==repo/c.FOLDER/'receipt.py' and Path(c.__file__).resolve()==repo/c.FOLDER/'control.py','exact loaded code');c.source(repo);return repo

def configure(repo,commit):
    repo=scope(repo,commit);raw=c.exact(repo,OLD,OLD_SHA);r=types.ModuleType('transport_receipt_base');r.__file__=str(repo/OLD);exec(compile(raw,r.__file__,'exec'),r.__dict__)
    r.VERSION=c.VERSION;r.KIND=c.KIND;r.CASE=c.CASE;r.STEM=c.STEM;r.FOLDER=c.FOLDER;r.STATE={};r.STATE_PATHS={};r.PASS={'run.log':8<<20,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'summary.json':2<<20,'native-tests.json':2<<20,'pts.txt':4<<20,'boot.json':64<<10,'cleanup.json':4096,'build-pins.json':4096,'motion.jsonl':4096,'diagnostic.json':64<<10,c.AUDIT:32<<10,c.STEM+'.log':1<<20,c.STEM+'.mp4':1<<30};r.FAIL={**r.PASS,'failure.json':4096,RET:4096};old_pack,old_check=r.pack,r.check;r.target=lambda repo,commit:scope(repo,commit);r.boot_policy=lambda repo,commit:scope(repo,commit)
    def report_ok(report,source):
        c.need(type(report) is dict and set(report)=={'version','kind','scope','productAcceptance','visualReview','udid','case','original','decoder','checks','metrics','transport'} and (report['version'],report['kind'],report['scope'],report['productAcceptance'],report['visualReview'],report['case'],report['transport'])==(c.VERSION,c.KIND,c.SCOPE,'not-evaluated','pending',c.CASE,'pass'),'exact standalone diagnostic report');c.need(type(report['checks']) is dict and set(report['checks'])=={'decoderRows','strictSamples','strictSpan'} and all(v is True for v in report['checks'].values()),'all original diagnostic gates required')
    def evaluate(repo,out,commit):
        for n,limit in r.PASS.items():r.stream_file(out,n,limit)
        result=c.analyze(repo,out);report_ok(result,commit);c.need(r.obj(r.disk(out,'diagnostic.json',64<<10))==result,'live diagnostic replay mismatch');return result
    def retention(out):
        n=c.STEM+'.mp4';p=out/n;d=dict(version=c.VERSION,status='unavailable',reason='absent',raw=None)
        if not os.path.lexists(p):return d
        try:
            st=p.lstat()
            if p.resolve()!=p or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.geteuid():d['reason']='unsafe';return d
            if st.st_mode&0o077:d['reason']='non-private';return d
            if not 0<st.st_size<=r.FAIL[n]:d['reason']='size-limit';return d
            return dict(version=c.VERSION,status='retained',reason=None,raw=r.stream_file(out,n,r.FAIL[n]))
        except (ValueError,OSError):d['reason']='unstable-or-unreadable';return d
    def verify_retention(m,d):
        n=c.STEM+'.mp4';c.need(type(d) is dict and set(d)=={'version','status','reason','raw'} and d['version']==c.VERSION and RET in m['files'],'exact negative retention')
        if d['status']=='retained':c.need(d['reason'] is None and n in m['files'] and d['raw']==m['files'][n],'negative original retention incomplete')
        else:c.need(d['status']=='unavailable' and d['reason'] in ('absent','unsafe','non-private','size-limit','unstable-or-unreadable') and d['raw'] is None and n not in m['files'],'inconsistent negative retention')
    def pack(out,stream,run,commit,*,report=None,reason=None):
        if report is not None:return old_pack(out,stream,run,commit,report=report,reason=reason)
        out=Path(out).resolve();detail=retention(out);r.save_exclusive(out/RET,r.canonical(detail));m=old_pack(out,stream,run,commit,reason=reason);verify_retention(m,detail);return m
    def check(stream,run,commit,*,output=None):
        start=stream.tell();m,report=old_check(stream,run,commit,output=output)
        if m['result']=='fail':
            stream.seek(start)
            with tarfile.open(fileobj=stream,mode='r:') as t:
                c.need(RET in m['files'],'authenticated negative retention missing');raw=t.extractfile(RET).read(4097);d=r.obj(raw);c.need(r.canonical(d)==raw,'canonical negative retention');verify_retention(m,d)
        return m,report
    def replay(repo,stream,run,commit):
        import tempfile
        start=stream.tell();m,report=check(stream,run,commit);scope(repo,commit)
        if m['result']=='fail':return dict(transport='fail',productAcceptance='not-evaluated',semanticReplay='not-claimed')
        stream.seek(start)
        with tempfile.TemporaryDirectory(prefix='recorder-transport-private-replay-') as d:
            out=Path(d).resolve();c.need(check(stream,run,commit,output=out)==(m,report) and evaluate(repo,out,commit)==report,'exact diagnostic semantic replay')
        return dict(transport='pass',productAcceptance='not-evaluated',visualReview='pending',semanticReplay='verified')
    r.report_ok=report_ok;r.evaluate=evaluate;r.pack=pack;r.check=check;r.replay=replay;return r
