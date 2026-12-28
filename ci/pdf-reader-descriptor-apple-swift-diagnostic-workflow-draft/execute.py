"""Dormant PDF workflow runtime; exact source-only offline mode, no App."""
import hashlib,os,platform,re,stat,sys,tempfile,time,types
from pathlib import Path
DEPTH=128;RESERVE=8;STOP=5;LIMIT=2010;HOST_CAP=1600
GIT_CAPS=(5,90,30,5,5,5,5,10,5,5)+(5,)*12+(5,)
SOURCE_GIT_COUNT=18;SOURCE_GIT_CAP=30;HOST_TOOLS=(30,30,30,30,30,30,120,20,30)
RUNNER_SHA='2deeb87b3cef9568e5081a39764adbb73173924ddecb2194bc0e886058168e57'
RUNNER_PATH='ci/pdf-reader-descriptor-apple-swift-diagnostic-draft/runner.py'
SOURCE_MARK='PDF DESCRIPTOR OUTER EXACT SOURCE ONLY OK'
FINAL_MARK='PDF DESCRIPTOR APPLE FOUNDATION ALL ASSERTIONS OK'
def need(ok):
 if not ok:raise ValueError('exact PDF outer guard')
def sha(b):return hashlib.sha256(b).hexdigest()
def emit(s):os.write(3,(s+'\n').encode('ascii'))
def load_runner(raw):
 need(sha(raw)==RUNNER_SHA)
 m=types.ModuleType('frozen_pdf_runner');exec(compile(raw,RUNNER_PATH,'exec'),m.__dict__);return m
def budget():
 need(2*SOURCE_GIT_COUNT*SOURCE_GIT_CAP+sum(HOST_TOOLS)+STOP*len(HOST_TOOLS)<HOST_CAP)
 need(sum(GIT_CAPS)+STOP*len(GIT_CAPS)+HOST_CAP+STOP<LIMIT<35*60)
def raw_commit(raw,parent,message):
 head,sep,body=raw.partition(b'\n\n')
 need(sep==b'\n\n' and [x for x in head.split(b'\n') if x.startswith(b'parent ')]==[b'parent '+parent.encode()] and body==message.encode())
def rows(raw):
 out={}
 for row in raw.split(b'\0'):
  if not row:continue
  _,path=row.split(b'\t',1);p=path.decode('utf8','strict');need(p not in out);out[p]=row.decode('utf8','strict')
 return out
RETAINED=b'PDF HOST PRIVATE SYNTHETIC WORKSPACE RETAINED\n'
VERIFIED=RETAINED+b'PDF HOST EXACT SOURCE VERIFIED\n'
def host_status(rc,stdout,stderr):
 # Literal, ordered prefixes only; never forward arbitrary raw child bytes.
 if stderr!=b'':return None
 if rc==0:return 'ALL_ASSERTIONS' if stdout==VERIFIED+b'PDF HOST ALL_ASSERTIONS\n' else None
 if rc!=1:return None
 if stdout==VERIFIED+b'PDF HOST LEGACY_NOT_REPRODUCED\n':return 'LEGACY_NOT_REPRODUCED'
 if stdout==VERIFIED+b'PDF HOST FIXTURE_BLOCKED\n':return 'FIXTURE_BLOCKED'
 for stage in ('PLATFORM','WORKSPACE'):
  if stdout==('PDF HOST '+stage+' BLOCKED\n').encode():return stage+'_BLOCKED'
 # SOURCE includes selected_developer() before XCODE stage is entered.
 for prefix in (RETAINED,VERIFIED):
  if stdout==prefix+b'PDF HOST SOURCE BLOCKED\n':return 'SOURCE_BLOCKED'
 for stage in ('XCODE','IOS_SDK','MAC_SDK','SWIFT_PATH','SWIFT_COMMAND','SWIFT_RC','SWIFT_STDERR','SWIFT_UTF8','SWIFT_VERSION_COUNT','SWIFT_TARGET_COUNT','COMPILE','ARCH','FIXTURE','FINAL_SOURCE','FINAL_TOOLCHAIN'):
  if stdout==VERIFIED+('PDF HOST '+stage+' BLOCKED\n').encode():return stage+'_BLOCKED'
 return None
def run(config,runner_raw,*,offline=False):
 phase='ENTRY';work=None;complete=False
 try:
  budget();m=load_runner(runner_raw)
  if not offline:
   need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted')
   need(config['url']=='https://github.com/jinzhx2026/duo-reader.git' and config['depth']==DEPTH)
  else:need(config['url'].startswith('file://') and 1<=config['depth']<=DEPTH)
  head=os.environ['GITHUB_SHA'];need(re.fullmatch('[a-f0-9]{40}',head) is not None)
  import pwd
  user=pwd.getpwuid(os.geteuid()).pw_name
  need(re.fullmatch('[A-Za-z_][A-Za-z0-9_.-]{0,63}',user) is not None and os.environ.get('USER')==os.environ.get('LOGNAME')==user)
  need(os.environ.get('DEVELOPER_DIR')==m.DEVELOPER and not os.environ.get('RUNNER_DEBUG'))
  need(not any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN','GITHUB_ENV','GITHUB_OUTPUT','GITHUB_STEP_SUMMARY')))
  temp=Path(os.environ['RUNNER_TEMP']).resolve(strict=True);need(temp.is_dir())
  work=Path(tempfile.mkdtemp(prefix='pdf-descriptor-outer-',dir=temp)).resolve();need(stat.S_IMODE(work.stat().st_mode)==0o700)
  repo=work/'repo';repo.mkdir(mode=0o700);env=m.environment(work,user)
  deadline=time.monotonic()+LIMIT
  caps=list(GIT_CAPS[:-1])+[HOST_CAP,GIT_CAPS[-1]]
  def command(args,cap,cwd=repo,childenv=env):
   need(caps and caps[0]==cap and deadline-time.monotonic()>=sum(caps)+STOP*len(caps))
   caps.pop(0);r=m.command(args,cap,cwd,childenv);need(time.monotonic()<=deadline);return r
  def git(*a,cap):
   r=command(['/usr/bin/git','--no-replace-objects',*a],cap)
   need(r.returncode==0);return r.stdout
  phase='CHECKOUT'
  git('init','-q',cap=5)
  git('-c','credential.helper=','fetch','-q','--no-tags','--depth='+str(config['depth']),config['url'],head,cap=90)
  git('-c','core.hooksPath=/dev/null','checkout','-q','--detach','FETCH_HEAD',cap=30)
  phase='SCOPE'
  need(git('rev-parse','HEAD',cap=5)==head.encode()+b'\n')
  raw_commit(git('cat-file','commit','HEAD',cap=5),config['parent'],config['message'])
  need(git('show','-s','--format=%B','HEAD',cap=5)==config['message'].encode()+b'\n')
  need(git('diff','--no-renames','--name-status',config['parent'],'HEAD','--',cap=5)==('A\t'+config['workflow']+'\n').encode())
  actual=rows(git('ls-tree','-r','-t','-z','HEAD',cap=10));need(actual[config['workflow']].startswith('100644 blob '))
  need(all(actual.get(p)==row for p,row in config['trees'].items()))
  need(git('rev-parse','--is-shallow-repository',cap=5)==b'true\n')
  need(not git('status','--porcelain','--untracked-files=all',cap=5))
  phase='ANCESTRY'
  need(len(config['counts'])==6)
  for ref,count in config['counts'].items():
   need(type(count) is int and 0<count and count+RESERVE<config['depth'])
   git('merge-base','--is-ancestor',ref,'HEAD',cap=5)
   need(git('rev-list','--count',ref+'..HEAD',cap=5)==str(count).encode()+b'\n')
  def verify_inputs():
   need(all(sha(m.read_regular(repo/p))==h for p,h in config['pins'].items()))
   need(m.read_regular(repo/RUNNER_PATH)==runner_raw)
  phase='SOURCE';verify_inputs()
  if offline:
   need(caps[0]==HOST_CAP and deadline-time.monotonic()>=sum(caps)+STOP*len(caps))
   caps.pop(0);m.source(repo,env);emit(SOURCE_MARK)
  else:
   phase='HOST'
   childenv={**env,'GITHUB_SHA':head,'GITHUB_ACTIONS':'true','RUNNER_ENVIRONMENT':'github-hosted','RUNNER_TEMP':str(work)}
   r=command([sys.executable,'-I','-B',str(repo/RUNNER_PATH),str(repo)],HOST_CAP,work,childenv)
   result=host_status(r.returncode,r.stdout,r.stderr)
   if result=='LEGACY_NOT_REPRODUCED':
    emit('PDF DESCRIPTOR APPLE LEGACY SECOND READ NOT REPRODUCED')
    raise ValueError('legacy rejection')
   if result is not None and result!='ALL_ASSERTIONS':
    emit('PDF DESCRIPTOR APPLE HOST '+result)
   need(result=='ALL_ASSERTIONS')
  phase='FINAL';verify_inputs();need(not git('status','--porcelain','--untracked-files=all',cap=5) and not caps and time.monotonic()<=deadline)
  if not offline:emit(FINAL_MARK)
  complete=True;return
 except BaseException:
  emit('PDF DESCRIPTOR OUTER '+phase+' BLOCKED');raise SystemExit(1)
 finally:
  emit('PDF DESCRIPTOR OUTER SCRATCH RETAINED' if work is not None else 'PDF DESCRIPTOR OUTER SCRATCH NOT CREATED')
  if not complete:emit('PDF DESCRIPTOR OUTER NO POSITIVE RESULT')
