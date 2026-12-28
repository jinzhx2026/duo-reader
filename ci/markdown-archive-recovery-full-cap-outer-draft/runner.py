"""Embedded fixed-command retained Markdown outer; CONFIG is literal renderer input."""
import hashlib,math,os,pathlib,platform,re,selectors,stat,subprocess as sp,sys,tempfile,time,types
from pathlib import Path
LIMIT=1<<20
REAP=5
OUTER=1320
INNER=600
PRE_LOCAL=10
SOURCE_WRAPPER=75
HOST_WRAPPER=365
STATUS=10
def need(ok):
    if not ok:raise ValueError('fixed guard')
def stop_direct(p):
    # Same direct-only discipline: never signal a process group or descendants.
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
    try:p.wait(timeout=REAP)
    except (sp.TimeoutExpired,OSError):pass
def bounded(args,cap,cwd,env):
    end=time.monotonic()+cap
    p=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True,cwd=cwd,env=env)
    try:
        streams={p.stdout.fileno():bytearray(),p.stderr.fileno():bytearray()}
        with selectors.DefaultSelector() as sel:
            for fd in streams:sel.register(fd,selectors.EVENT_READ)
            while sel.get_map():
                left=end-time.monotonic();need(left>0)
                for k,_ in sel.select(left):
                    chunk=os.read(k.fd,min(65536,LIMIT+1-len(streams[k.fd])))
                    if not chunk:sel.unregister(k.fd);continue
                    streams[k.fd].extend(chunk);need(len(streams[k.fd])<=LIMIT)
        left=end-time.monotonic();need(left>0)
        rc=p.wait(timeout=left);need(time.monotonic()<=end)
        return rc,bytes(streams[p.stdout.fileno()]),bytes(streams[p.stderr.fileno()])
    except BaseException:
        if p.returncode is None:stop_direct(p)
        raise
    finally:p.stdout.close();p.stderr.close()
def admit(deadline,caps,reserve=0):
    remaining=deadline-time.monotonic()
    need(math.isfinite(remaining) and sum(caps)+REAP+reserve<=remaining)
    return caps[0]
def checked_file(root,p,h):
    f=root/p;s=f.lstat()
    need(f.resolve()==f and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=LIMIT)
    raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==h);return raw
RECONSTRUCT=r'''
import hashlib,stat,sys,types
from pathlib import Path
def need(x):
    if not x:raise ValueError('fixed guard')
repo=Path(sys.argv[1]);target=Path(sys.argv[2]);pins=__import__('json').loads(sys.argv[3])
def get(p):
    q=repo/p;st=q.lstat();need(q.resolve()==q and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=1048576)
    b=q.read_bytes();need(hashlib.sha256(b).hexdigest()==pins[p]);return b
old=get('ci/markdown-archive-recovery-retained-host-draft/execute.py')
fixed=types.ModuleType('fixed');exec(compile(get('ci/markdown-archive-recovery-retained-diagnostic-draft/derive.py'),'fixed.py','exec'),fixed.__dict__)
pre=fixed.derive(old)
new=types.ModuleType('new');exec(compile(get('ci/markdown-archive-recovery-full-cap-draft/derive.py'),'new.py','exec'),new.__dict__)
out=new.transform(pre,get('ci/markdown-archive-recovery-full-cap-draft/admission.py'))
need(hashlib.sha256(out).hexdigest()=='7a61e5a3a6f965fa708d9384ddd0189512590a45bc2cf385d6adae3830ba7b31')
# Also verify all declared source/fixture/text pins; no nested Git/child.
for path in pins:get(path)
with target.open('xb') as f:f.write(out)
'''
STATIC=b'MARKDOWN RETAINED EXACT SOURCE VERIFIED'
SUCCESS=b'MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED'
GENERIC=b'MARKDOWN RETAINED BLOCKED'
SOURCE_PHASES={b'ENTRY',b'EXTRACT',b'EXACT_SOURCE',b'HOST_ENTRY'}
HOST_PHASES={b'ENTRY',b'PLATFORM',b'SOURCE_ENTRY',b'WORKSPACE',b'XCODE_VERSION',b'DEVELOPER_PATH',b'SDK_PATH',b'SDK_VERSION',b'SWIFT_VERSION',b'COMPILE',b'BINARY',b'ARCH',b'SOURCE_BEFORE_FIXTURE',b'FIXTURE',b'SOURCE_AFTER_FIXTURE',b'FINAL_DEADLINE'}
REASONS={b'RESERVE',b'BOUNDED_COMMAND',b'COMMAND_RESULT',b'CHECK'}
def marker_lines(which,rc,out,err):
    expected=STATIC if which=='SOURCE' else SUCCESS
    if rc==0:
        need(out==expected+b'\n' and err==b'')
        return [expected.decode()]
    # Never relay raw stderr/stdout. Permit only fixed diagnostic categories
    # from the exact derived runner, in its actual failure output order.
    ls=out.splitlines()
    if which=='SOURCE' and ls and ls[0]==STATIC:ls=ls[1:]
    need(len(ls)==2 and ls[-1]==GENERIC)
    prefix=b'MARKDOWN RETAINED '+which.encode()+b' '
    need(ls[0].startswith(prefix))
    fields=ls[0][len(prefix):].split(b' ')
    need(len(fields)==3 and fields[0] in (SOURCE_PHASES if which=='SOURCE' else HOST_PHASES) and fields[1] in REASONS and fields[2]==b'BLOCKED')
    result=[ls[0].decode(),GENERIC.decode()]
    if which=='SOURCE' and out.startswith(STATIC+b'\n'):result.insert(0,STATIC.decode())
    return result
def hosted_identity(environ):
    need(not environ.get('RUNNER_DEBUG'))
    exact={'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':'jinzhx2026/duo-reader',
           'GITHUB_REF':'refs/heads/codex/shelf-atlas-273','GITHUB_EVENT_NAME':'push',
           'GITHUB_RUN_ATTEMPT':'1','RUNNER_OS':'macOS','RUNNER_ARCH':'ARM64',
           'RUNNER_ENVIRONMENT':'github-hosted'}
    need(all(environ.get(k)==v for k,v in exact.items()))
    need(platform.system()=='Darwin' and platform.machine()=='arm64')
def child_env(environ,home,tmp):
    path=environ.get('PATH');need(isinstance(path,str) and path and all(os.path.isabs(p) for p in path.split(os.pathsep)))
    # Do not inherit Actions/GitHub credentials, output paths, or any other variables.
    return {'HOME':str(home),'PATH':path,'TMPDIR':str(tmp),'LANG':'en_US.UTF-8',
            'GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1','PYTHONDONTWRITEBYTECODE':'1'}
def runtime(config):
    start=time.monotonic();outer=start+OUTER;stage='ENTRY'
    try:
        hosted_identity(os.environ)
        sha=os.environ['GITHUB_SHA'];need(re.fullmatch(r'[a-f0-9]{40}',sha) is not None)
        os.umask(0o077)
        root=Path(os.environ['RUNNER_TEMP']).resolve(strict=True)
        work=Path(tempfile.mkdtemp(prefix='markdown-full-cap.',dir=root));repo=work/'repo';repo.mkdir(mode=0o700)
        temp=work/'tmp';temp.mkdir(mode=0o700)
        home=work/'home';home.mkdir(mode=0o700)
        env=child_env(os.environ,home,temp)
        plan=config['plan'];caps=[x[1] for x in plan]+[30]
        for i,(label,cap,args,expected) in enumerate(plan):
            stage=label;full=admit(outer,caps[i:],INNER+PRE_LOCAL);need(full==cap)
            actual_args=[sha if v=='$GITHUB_SHA' else v for v in args]
            rc,out,err=bounded(actual_args,full,repo,env)
            value=sha+'\n' if expected=='$GITHUB_SHA\n' else expected
            if expected=='@WORKFLOW_MODE':
                need(rc==0 and re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(config['path'].encode())+rb'\n',out) is not None and err==b'')
            else:need(rc==0 and out==value.encode() and err==b'')
        stage='RECONSTRUCT';admit(outer,[30],INNER+PRE_LOCAL)
        target=work/'execute.py'
        rc,out,err=bounded([sys.executable,'-I','-B','-c',RECONSTRUCT,str(repo),str(target),__import__('json').dumps(config['pins'],sort_keys=True)],30,repo,env)
        need(rc==0 and not out and not err)
        checked_file(work,'execute.py',config['derived'])
        stage='INNER_ENTRY'
        now=time.monotonic();need(outer-now>=INNER+PRE_LOCAL)
        inner=now+INNER
        def inner_cmd(label,cap,args,remaining_caps,which=None):
            nonlocal stage
            stage=label;full=admit(inner,remaining_caps);need(full==cap)
            rc,out,err=bounded(args,full,repo,env)
            if which:
                for line in marker_lines(which,rc,out,err):print(line,flush=True)
            else:need(not out and not err)
            need(rc==0 and time.monotonic()<=inner)
        c=[SOURCE_WRAPPER,STATUS,HOST_WRAPPER,STATUS]
        base=[sys.executable,'-I','-B',str(target)]
        opts=['--repo',str(repo),'--source',str(work/'source'),'--deadline',str(inner)]
        inner_cmd('SOURCE_WRAPPER',c[0],base+['source']+opts,c,'SOURCE')
        inner_cmd('SOURCE_STATUS',c[1],['git','status','--porcelain','--untracked-files=all'],c[1:])
        inner_cmd('HOST_WRAPPER',c[2],base+['host']+opts+['--work',str(work/'host')],c[2:],'HOST')
        inner_cmd('FINAL_STATUS',c[3],['git','status','--porcelain','--untracked-files=all'],c[3:])
        stage='FINAL_DEADLINE';need(time.monotonic()<=inner and time.monotonic()<=outer)
        print('MARKDOWN FULL CAP EXACT DIRECT COMMAND OBSERVATION ONLY SCRATCH RETAINED',flush=True)
    except Exception:
        print('MARKDOWN FULL CAP OUTER '+stage+' BLOCKED SCRATCH RETAINED',flush=True)
        raise SystemExit(1)
