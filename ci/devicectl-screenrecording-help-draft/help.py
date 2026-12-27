"""Exact native Xcode leaf help only; no inventory, target, capture or product pass."""
import argparse,hashlib,json,os,platform,re,stat,subprocess as sp,types
from pathlib import Path
ACT='b405274151e4feedc1422c8e2b6cad46767952de';TREE='fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec'
OLD='ci/duo-devicectl-cap-hardened-draft/host_hardened.py'
V2='ci/exact-uuid-cleanup-v2-draft/cleanup.py';V2_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
PROBE='ci/duo-devicectl-cap-probe-draft/probe.py';PROBE_SHA='c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89'
SEAL='ci/d09/seal.py';SEAL_SHA='906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f'
VERIFY='ci/receipt/verify.py';VERIFY_SHA='3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1'
SCOPE='installed-leaf-help-only';KIND='coredevice-screenrecording-help-only-v1';FOLDER='ci/devicectl-screenrecording-help-draft'
EXPECTED=('Xcode 27.3','Build version 27C47','27.3')
COMMANDS=(('xcode',('xcodebuild','-version')),('sdk',('xcrun','--sdk','iphonesimulator','--show-sdk-version')),('recorder-leaf-help',('xcrun','devicectl','device','capture','screenrecording','--help')))
ALLOWED={'run.log':4<<20,'toolchain.txt':1024,'checks.json':4096}
D09={'01-export.mp4','02-import.mp4','run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonb(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate JSON field');d[k]=v
    return d
def obj(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def exact(repo,p,h):
    f=repo/p;b=f.read_bytes();need(f.resolve()==f and f.is_file() and f.stat().st_nlink==1 and b==git(repo,'show','HEAD:'+p)==git(repo,'show',ACT+':'+p) and sha(b)==h,'exact historical source '+p);return b
def source(repo):
    repo=Path(repo).resolve();need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE,'exact historical stage0 tree');git(repo,'merge-base','--is-ancestor',ACT,'HEAD')
    raw=exact(repo,V2,V2_SHA);exact(repo,PROBE,PROBE_SHA);exact(repo,SEAL,SEAL_SHA);exact(repo,VERIFY,VERIFY_SHA)
    need(Path(__file__).resolve()==repo/FOLDER/'help.py' and Path(__file__).read_bytes()==git(repo,'show','HEAD:'+FOLDER+'/help.py'),'exact loaded help candidate')
    m=types.ModuleType('exact_old_bounded_help_process');m.__file__=str(repo/V2);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def base():
    return dict(kind=KIND,scope=SCOPE,deviceCreated=False,bootAttempted=False,recordingAttempted=False,physicalDeviceEvidence=False,fullEvidencePass=False,productAcceptance='not-evaluated',cleanupRequired=False,stage='preflight',blocker=None)
def valid_rows(rows):
    need(type(rows) is list and len(rows)<=3,'at most exact three commands')
    for row,(label,argv) in zip(rows,COMMANDS):
        need(type(row) is dict and set(row)=={'label','argv','returncode','stdout','stderr'} and row['label']==label and row['argv']==list(argv) and type(row['returncode']) is int and -255<=row['returncode']<=255 and type(row['stdout']) is type(row['stderr']) is str and len(row['stdout'].encode())<=1<<20 and len(row['stderr'].encode())<=1<<20,'exact bounded ordered help command')
def interpretation(rows):
    valid_rows(rows)
    if len(rows)<3:return 'blocked-incomplete-help'
    x,s,h=rows
    if x['returncode']!=0 or s['returncode']!=0 or tuple(x['stdout'].strip().splitlines()+s['stdout'].strip().splitlines())!=EXPECTED:return 'blocked-toolchain'
    if h['returncode']!=0:return 'blocked-help-command-failed'
    raw=h['stdout']+'\n'+h['stderr']
    # Leaf only. Do not infer flags, capability, syntax or source from a parent
    # help listing. A different installed help layout remains review-required.
    usage=[l.strip() for l in raw.splitlines() if re.match(r'^\s*USAGE:',l)]
    return 'leaf-help-observed-review-required' if len(usage)==1 and re.match(r'^USAGE:\s+devicectl\s+device\s+capture\s+screenrecording(?:\s|$)',usage[0]) else 'help-returned-leaf-unproven'
def put(root,n,raw):
    need(n in ALLOWED and 0<len(raw)<=ALLOWED[n],'bounded diagnostic member')
    fd=os.open(root/n,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def run(repo,out,*,execute=None,system=None,arch=None):
    repo=Path(repo).resolve();out=Path(out).absolute();need(out.parent.resolve()==out.parent and out.name=='citation-proof' and not os.path.lexists(out),'fresh dedicated diagnostic output')
    m=source(repo)
    if execute is None:
        def execute(argv):
            p=m.bounded_run(argv,timeout=20,check=False,capture_output=True,text=True)
            return p.returncode,m.decode(p.stdout),m.decode(p.stderr)
    if system is None:system=platform.system()
    if arch is None:arch=platform.machine()
    report=base();rows=[];out.mkdir(mode=0o700)
    try:
        need(system=='Darwin' and arch=='arm64','exact Apple Silicon native host')
        for label,argv in COMMANDS:
            report['stage']=label
            rc,stdout,stderr=execute(list(argv))
            row=dict(label=label,argv=list(argv),returncode=rc,stdout=stdout,stderr=stderr);valid_rows(rows+[row]);rows.append(row)
            if label=='xcode':need(rc==0 and tuple(stdout.strip().splitlines())==EXPECTED[:2],'exact installed Xcode')
            if label=='sdk':need(rc==0 and tuple(stdout.strip().splitlines())==EXPECTED[2:],'exact installed simulator SDK')
        report['stage']=interpretation(rows)
    except Exception as exc:
        report['blocker']=type(exc).__name__
        report['stage']=interpretation(rows)
    # All outcomes are diagnostic-only, and only this leaf can be invoked.
    tool=None
    if len(rows)>=2 and all(r['returncode']==0 for r in rows[:2]) and tuple(rows[0]['stdout'].strip().splitlines()+rows[1]['stdout'].strip().splitlines())==EXPECTED:
        tool=('\n'.join(EXPECTED)+'\n').encode()
    if tool is not None:put(out,'toolchain.txt',tool)
    put(out,'run.log',b''.join(jsonb(r)+b'\n' for r in rows)+jsonb({'helpHost':report})+b'\n')
    put(out,'checks.json',jsonb(report));validate(out);return report
def read(root,n,limit):
    p=root/n;need(p.resolve()==p and p.is_file(),'regular diagnostic member')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'diagnostic size/type bound');b=f.read(limit+1);z=os.fstat(f.fileno())
    def stamp(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink
    need(len(b)==a.st_size and stamp(a)==stamp(z)==stamp(p.lstat()),'diagnostic read changed');return b
def validate(root):
    root=Path(root).resolve();need(root.is_dir() and set(p.name for p in root.iterdir())<=set(ALLOWED) and {'run.log','checks.json'}<=set(p.name for p in root.iterdir()),'exact help-only evidence allowlist')
    for n in (p.name for p in root.iterdir()):read(root,n,ALLOWED[n])
def classify(root,run_id,commit):
    root=Path(root).resolve();need(re.fullmatch(r'[0-9]{1,20}',run_id) and re.fullmatch(r'[a-f0-9]{40}',commit),'exact receipt identity')
    m=obj(read(root,'manifest.json',64<<10));need(type(m) is dict and set(m)=={'version','result','run','commit','files','missing'} and (m['version'],m['result'],m['run'],m['commit'])==('D09-1','fail',run_id,commit),'exact failed diagnostic receipt')
    files=m['files'];need(type(files) is dict and {'checks.json','run.log'}<=set(files)<=set(ALLOWED) and type(m['missing']) is list and set(m['missing'])==D09-set(files) and len(m['missing'])==len(set(m['missing'])) and {p.name for p in root.iterdir()}==set(files)|{'manifest.json'},'exact diagnostic inventory')
    data={}
    for n,info in files.items():
        b=read(root,n,ALLOWED[n]);need(info=={'bytes':len(b),'sha256':sha(b)},'exact member hash');data[n]=b
    report=obj(data['checks.json']);need(type(report) is dict and set(report)==set(base()) and all(report[k]==v and type(report[k]) is type(v) for k,v in base().items() if k not in ('stage','blocker')),'exact help-only scope; reject old Stage0')
    need(report['blocker'] is None or type(report['blocker']) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,80}',report['blocker']),'bounded failure class')
    log=[obj(x) for x in data['run.log'].splitlines()];need(log and log[-1]=={'helpHost':report},'exact help report/log');rows=log[:-1]
    need(report['stage']==interpretation(rows),'independent leaf help classification')
    tool_expected=len(rows)>=2 and all(r['returncode']==0 for r in rows[:2]) and tuple(rows[0]['stdout'].strip().splitlines()+rows[1]['stdout'].strip().splitlines())==EXPECTED
    need(('toolchain.txt' in data)==tool_expected and (not tool_expected or data['toolchain.txt']==('\n'.join(EXPECTED)+'\n').encode()),'exact toolchain evidence')
    need(len(rows)==3 or report['blocker'] is not None,'partial diagnostic failure reason required');return report['stage']
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('source');a.add_argument('--repo',type=Path,required=True)
    a=sub.add_parser('run');a.add_argument('--repo',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('classify');a.add_argument('--authenticated-proof',type=Path,required=True);a.add_argument('--run',required=True);a.add_argument('--commit',required=True)
    args=p.parse_args()
    if args.mode=='source':source(args.repo);print('COREDEVICE_SCREENRECORDING_HELP_SOURCE_ONLY')
    elif args.mode=='run':
        os.umask(0o077);run(args.repo,args.out);raise SystemExit(2)
    else:print('PRIVATE COREDEVICE HELP',classify(args.authenticated_proof,args.run,args.commit))
