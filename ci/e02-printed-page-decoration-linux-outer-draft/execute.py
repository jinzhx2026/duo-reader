"""Bounded retained direct-child Linux source/Swift runner; no group signal."""
import hashlib,math,os,platform,re,selectors,shutil,stat,subprocess as sp,sys,tempfile,time
from pathlib import Path
MAX_STREAM=2<<20
HELPER_STAGE_SHA='d54037e77bed88c012979b3c81d288604a4daa5ba6f13b1250c154d377b2d517'
HELPER_STAGE_NAME='PrintedPageDecoration.swift'
FIXTURE_STAGE_NAME='PrintedPageDecorationChecks.swift'
SOURCE_MARK='E02 PRINTED PAGE DECORATION SOURCE OK'
FINAL_MARK='E02_PRINTED_PAGE_DECORATION_SOURCE_SCOPE_OK'
# Full nominal fetch/source/version/compile/run caps; each direct-child
# command also prospectively reserves five seconds for an uncertain timeout.
CAPS=(5,90,30,5,5,5,5,10,5,5,5,5,45,5,15,90,30,5)
STOP=5;LIMIT=470
def need(ok,msg='guard'):
    if not ok:raise ValueError(msg)
def emit(s):os.write(3,(s+'\n').encode('ascii'))
def stop_direct(p):
    # No group signal or descendant-cleanup claim. Direct child is unreaped
    # and freshly observed twice; uncertainty, exited/ESRCH or no API blocks.
    try:
        flags=os.WEXITED|os.WNOHANG|os.WNOWAIT
        def live():
            x=os.waitid(os.P_PID,p.pid,flags)
            return x is None or x.si_pid==0
        if type(p.pid) is int and p.pid>0 and live():
            if os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid and live():
                try:p.kill()
                except ProcessLookupError:pass
    except (AttributeError,OSError,ValueError,TypeError,NotImplementedError):pass
    # Only the known direct child is reaped, within the old five-second reserve.
    # Never claim descendants gone; caller always blocks rather than progressing.
    try:p.wait(timeout=5)
    except (sp.TimeoutExpired,OSError):pass
def bounded(argv,seconds,cwd,env):
    end=time.monotonic()+seconds
    p=sp.Popen(argv,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True,cwd=cwd,env=env)
    try:
        streams={p.stdout.fileno():bytearray(),p.stderr.fileno():bytearray()}
        with selectors.DefaultSelector() as sel:
            for fd in streams:sel.register(fd,selectors.EVENT_READ)
            while sel.get_map():
                left=end-time.monotonic();need(left>0,'direct child time bound')
                for k,_ in sel.select(left):
                    chunk=os.read(k.fd,min(65536,MAX_STREAM+1-len(streams[k.fd])))
                    if not chunk:sel.unregister(k.fd);continue
                    streams[k.fd].extend(chunk);need(len(streams[k.fd])<=MAX_STREAM,'direct child output bound')
        left=end-time.monotonic();need(left>0,'direct child completion bound')
        rc=p.wait(timeout=left);need(time.monotonic()<=end,'late direct child')
        return sp.CompletedProcess(argv,rc,bytes(streams[p.stdout.fileno()]),bytes(streams[p.stderr.fileno()]))
    except BaseException:
        if p.returncode is None:stop_direct(p)
        raise
    finally:p.stdout.close();p.stderr.close()
def raw_commit(raw,parent,message):
    head,sep,body=raw.partition(b'\n\n')
    need(sep==b'\n\n' and [x for x in head.split(b'\n') if x.startswith(b'parent ')]==[b'parent '+parent.encode()] and body==message.encode(),'exact raw direct commit message')
def stable(p):
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and p.resolve()==p and 0<st.st_size<=MAX_STREAM,'exact regular input')
    raw=p.read_bytes();end=p.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns),'stable input')
    return hashlib.sha256(raw).hexdigest()
def stage_payloads(config,repo):
    helper=(repo/config['helper']).read_bytes()
    fixture=(repo/config['fixture']).read_bytes()
    need(hashlib.sha256(helper).hexdigest()==config['pins'][config['helper']] and hashlib.sha256(fixture).hexdigest()==config['pins'][config['fixture']],'exact original helper and fixture')
    # Swift imports are file-scoped. The candidate is an exact source
    # fragment inserted into a Foundation-importing product source.
    staged=b'import Foundation\n'+helper
    need(config['helper_stage_sha']==HELPER_STAGE_SHA and hashlib.sha256(staged).hexdigest()==HELPER_STAGE_SHA,'exact Foundation-prefixed helper')
    return {HELPER_STAGE_NAME:(staged,HELPER_STAGE_SHA),FIXTURE_STAGE_NAME:(fixture,config['pins'][config['fixture']])}
def compile_argv(swift,stage,binary):
    return [swift,'-module-cache-path',str(stage/'module-cache'),'-parse-as-library',HELPER_STAGE_NAME,FIXTURE_STAGE_NAME,'-o',str(binary)]
def rows(raw):
    out={}
    for line in raw.split(b'\0'):
        if not line:continue
        _,path=line.split(b'\t',1);p=path.decode();need(p not in out,'unique tree entry');out[p]=line.decode()
    return out
def host_admit():
    need(platform.system()=='Linux' and platform.machine()=='x86_64','hosted Linux x86_64')
    raw=Path('/etc/os-release').read_text()
    need(re.search(r'(?m)^ID=ubuntu$',raw) and re.search(r'(?m)^VERSION_ID="?24\.04"?$',raw),'Ubuntu 24.04')
    need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted','GitHub hosted identity')
def run(config,*,source_only=False,offline=False):
    start=time.monotonic();deadline=start+LIMIT;phase='INPUTS';complete=False;work=None
    try:
        need((offline is True)==(source_only is True),'test only paired mode')
        if not offline:host_admit()
        sha=os.environ['GITHUB_SHA'];need(re.fullmatch('[a-f0-9]{40}',sha) is not None,'exact activation identity')
        temp=Path(os.environ['RUNNER_TEMP']).resolve(strict=True);need(temp.is_dir(),'runner temp')
        work=Path(tempfile.mkdtemp(prefix='e02printedpage.',dir=temp)).resolve();repo=work/'repo';repo.mkdir(mode=0o700)
        for n in ('home','tmp','swift','logs'):(work/n).mkdir(mode=0o700)
        path=os.environ['PATH'];need(path and all(Path(x).is_absolute() for x in path.split(os.pathsep)),'explicit absolute PATH')
        env={'PATH':path,'HOME':str(work/'home'),'TMPDIR':str(work/'tmp'),'LANG':'C.UTF-8','GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_SYSTEM':'/dev/null'}
        git=shutil.which('git',path=path);need(git is not None and Path(git).is_absolute(),'git executable')
        queue=list(CAPS);seq=0
        def command(label,argv,cap,cwd=repo):
            nonlocal seq
            need(queue and queue[0]==cap and math.isfinite(deadline-time.monotonic()) and deadline-time.monotonic()>=sum(queue)+STOP*len(queue),'complete prospective command budget')
            queue.pop(0);seq+=1
            result=bounded(argv,cap,cwd,env)
            for kind,raw in (('out',result.stdout),('err',result.stderr)):
                with (work/'logs'/f'{seq:02d}-{label}.{kind}').open('xb') as f:f.write(raw)
            need(result.returncode==0 and time.monotonic()<=deadline,'direct command failed')
            return result.stdout
        command('init',[git,'init','-q'],5)
        url=config['url'];need(url=='https://github.com/jinzhx2026/duo-reader.git' if not offline else url.startswith('file://'),'exact repository')
        command('fetch',[git,'-c','credential.helper=','fetch','-q','--no-tags','--depth='+str(config['depth']),url,sha],90)
        command('checkout',[git,'-c','core.hooksPath=/dev/null','checkout','-q','--detach','FETCH_HEAD'],30)
        need(command('identity',[git,'rev-parse','HEAD'],5)==sha.encode()+b'\n','exact checked out head')
        raw_commit(command('commit',[git,'cat-file','commit','HEAD'],5),config['parent'],config['message'])
        need(command('message',[git,'show','-s','--format=%B','HEAD'],5)==config['message'].encode()+b'\n','exact one-LF rendered message')
        need(command('scope',[git,'diff','--no-renames','--name-status',config['parent'],'HEAD','--'],5)==('A\t'+config['workflow']+'\n').encode(),'single activation path')
        actual=rows(command('trees',[git,'ls-tree','-r','-t','-z','HEAD'],10))
        need(actual[config['workflow']].startswith('100644 blob '),'exact workflow mode')
        need(all(actual.get(p)==row for p,row in config['trees'].items()),'exact tree pins')
        for ref,count in config['counts'].items():
            command('ancestor',[git,'merge-base','--is-ancestor',ref,'HEAD'],5)
            need(command('count',[git,'rev-list','--count',ref+'..HEAD'],5)==str(count).encode()+b'\n','exact bounded ancestry count')
        def verify_inputs():
            need(all(stable(repo/p)==h for p,h in config['pins'].items()),'exact source byte pins')
        verify_inputs()
        phase='SOURCE'
        command('source',[sys.executable,'-I','-B',str(repo/config['source_test']),str(repo),'-q'],45)
        need(command('clean',[git,'status','--porcelain','--untracked-files=all'],5)==b'','source checkout clean')
        verify_inputs();payloads=stage_payloads(config,repo);need(deadline-time.monotonic()>=sum(queue)+STOP*len(queue),'source reverified prospective budget');emit(SOURCE_MARK)
        if source_only:
            need(offline,'source test only');complete=True;return
        phase='SWIFT'
        swift=shutil.which('swiftc',path=path);need(swift is not None and Path(swift).is_absolute(),'installed Swift compiler')
        report=command('version',[swift,'--version'],15,work/'swift').decode('utf8','strict').splitlines()
        need(sum(re.fullmatch(r'Swift version [0-9][0-9A-Za-z.() +_-]*',x) is not None for x in report)==1 and any(re.fullmatch(r'Target: x86_64-unknown-linux-gnu',x) for x in report),'actual Linux Swift identity')
        emit('E02 PRINTED PAGE DECORATION SWIFT TOOLCHAIN OK')
        stage=work/'swift'
        for name,(raw,digest) in payloads.items():
            with (stage/name).open('xb') as f:f.write(raw)
            need(stable(stage/name)==digest,'exact staged source')
        binary=stage/'probe'
        command('compile',compile_argv(swift,stage,binary),90,stage)
        binary_hash=stable(binary);need(os.access(binary,os.X_OK),'exact executable')
        emit('E02 PRINTED PAGE DECORATION COMPILE OK')
        phase='RUN';out=command('run',[str(binary)],30,stage)
        need(out==FINAL_MARK.encode()+b'\n' and (work/'logs'/f'{seq:02d}-run.err').read_bytes()==b'' and stable(binary)==binary_hash,'exact single fixture result')
        verify_inputs()
        need(stage_payloads(config,repo)==payloads,'exact original and transformed payloads after run')
        for name,(_,digest) in payloads.items():
            need(stable(stage/name)==digest,'exact staged source after run')
        need(command('final-clean',[git,'status','--porcelain','--untracked-files=all'],5)==b'' and not queue and time.monotonic()<=deadline,'exact final clean bounded result')
        verify_inputs();need(time.monotonic()<=deadline,'late final source verification');emit(FINAL_MARK);complete=True
    except BaseException:
        emit('E02 PRINTED PAGE DECORATION '+phase+' BLOCKED');raise SystemExit(1)
    finally:
        emit('E02 PRINTED PAGE DECORATION SCRATCH RETAINED' if work is not None else 'E02 PRINTED PAGE DECORATION SCRATCH NOT CREATED')
        if not complete:emit('E02 PRINTED PAGE DECORATION NO POSITIVE RESULT')
