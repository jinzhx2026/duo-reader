"""Local fail-only transfer admission; preserve partial source bytes without a claim."""
import argparse,hashlib,json,os,re,stat,subprocess as sp,types
from pathlib import Path
SOURCE='ci/duo-coredevice-display-readonly-draft/diagnostic.py';SOURCE_SHA='aa66453762d28e1cb436f84c3977e4f7cb3ca9bc3ddee29d7c8aada00ffc079c'
KIND='duo-coredevice-display-readonly-outer-incomplete-v1'
CAPS={'checks.json':64<<10,'run.log':32<<20,'toolchain.txt':1024}
D09={'01-export.mp4','02-import.mp4','run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON');out[k]=v
 return out
def obj(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def source(repo,ref):
 repo=Path(repo).resolve();p=repo/SOURCE;raw=p.read_bytes()
 need(git(repo,'rev-parse','HEAD').decode().strip()==ref and p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==SOURCE_SHA and raw==git(repo,'show',ref+':'+SOURCE),'exact frozen diagnostic source')
 m=types.ModuleType('coredevice_readonly_frozen');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def read(root,n,limit,empty=False):
 p=root/n;need(p.resolve()==p and p.parent==root,'safe local member')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and a.st_mode&0o077==0 and (0 if empty else 1)<=a.st_size<=limit,'bounded private single-link member')
  raw=f.read(limit+1);b=os.fstat(f.fileno())
 c=p.lstat();stamp=lambda s:(s.st_ino,s.st_dev,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_nlink)
 need(len(raw)==a.st_size and stamp(a)==stamp(b)==stamp(c),'local member changed during read');return raw
def meta(b):return dict(bytes=len(b),sha256=sha(b))
def put(root,n,b,existing_empty=False):
 need(0<len(b)<=CAPS[n],'bounded fallback member')
 flags=os.O_WRONLY|os.O_NOFOLLOW|os.O_NONBLOCK|(os.O_TRUNC if existing_empty else os.O_CREAT|os.O_EXCL)
 if existing_empty:need(read(root,n,CAPS[n],True)==b'','only fill an actually empty partial member')
 fd=os.open(root/n,flags,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
def root_at(root,create=False):
 p=Path(root).absolute()
 need(p.parent.resolve()==p.parent and not p.is_symlink(),'canonical private diagnostic root')
 if create and not p.exists():p.mkdir(mode=0o700)
 s=p.lstat();need(p.resolve()==p and stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0,'private diagnostic directory');return p
def fallback(host_exit,reason,contents):
 return dict(kind=KIND,hostExit=host_exit,reason=reason,originalMembers={k:meta(v) for k,v in contents.items()},cleanupConfirmed=None,deviceCreated=None,recordingAttempted=False,physicalDeviceEvidence=False,nativeHingeVerified=False,mappingObserved=False,capabilityPass=False,productEvidence=False)
def prepare(repo,ref,root,host_exit):
 need(type(host_exit) is int and 0<=host_exit<=255,'actual process exit status')
 root=root_at(root,True);need({p.name for p in root.iterdir()}<=set(CAPS),'unexpected partial diagnostic member')
 contents={p.name:read(root,p.name,CAPS[p.name],True) for p in root.iterdir()}
 m=source(repo,ref);reason=None
 if host_exit!=2:reason='host-exit-not-2'
 elif not contents.get('checks.json') or not contents.get('run.log'):reason='missing-source-proof'
 else:
  try:
   report=obj(contents['checks.json']);rows=[obj(x) for x in contents['run.log'].splitlines()]
   need(rows and rows[-1]=={'coredeviceDisplay':report},'actual source report/log')
   m.replay(m.modules(repo,ref),report,rows[:-1],contents.get('toolchain.txt'))
  except Exception:reason='source-replay-rejected'
 if reason is None:
  need(all(contents.values()),'nonempty source evidence')
  return 'source-diagnostic-replayed'
 # Keep every nonempty source byte. Only an explicit final outer row is
 # appended to the log, and a missing/empty checks member gets a distinct
 # fallback object; never overwrite a nonempty source report.
 f=fallback(host_exit,reason,contents);prior=contents.get('run.log',b'');sep=b'\n' if prior and not prior.endswith(b'\n') else b''
 suffix=sep+canon({'outerInterrupted':f})+b'\n'
 need(len(prior)+len(suffix)<=CAPS['run.log'],'bounded retained partial ledger')
 if 'run.log' in contents:
  need(read(root,'run.log',CAPS['run.log'],True)==prior,'exact raw log before append')
  fd=os.open(root/'run.log',os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'ab') as h:h.write(suffix);h.flush();os.fsync(h.fileno())
  need(read(root,'run.log',CAPS['run.log'])==prior+suffix,'exact partial prefix retained')
 else:put(root,'run.log',suffix)
 if not contents.get('checks.json'):put(root,'checks.json',canon(f),existing_empty='checks.json' in contents)
 if 'toolchain.txt' in contents and not contents['toolchain.txt']:
  need(read(root,'toolchain.txt',CAPS['toolchain.txt'],True)==b'','only absent empty optional toolchain');(root/'toolchain.txt').unlink()
 return 'outer-incomplete-no-capability-proof'
def authenticated(root,run,commit):
 root=root_at(root);need(re.fullmatch('[0-9]{1,20}',run) and re.fullmatch('[a-f0-9]{40}',commit),'exact authenticated receipt identity')
 m=obj(read(root,'manifest.json',64<<10));need(type(m) is dict and set(m)=={'version','result','run','commit','files','missing'} and (m['version'],m['result'],m['run'],m['commit'])==('D09-1','fail',run,commit),'exact failed D09 receipt')
 files=m['files'];need(type(files) is dict and {'checks.json','run.log'}<=set(files)<=set(CAPS) and type(m['missing']) is list and len(m['missing'])==len(set(m['missing'])) and set(m['missing'])==D09-set(files) and {p.name for p in root.iterdir()}==set(files)|{'manifest.json'},'exact receipt membership')
 data={}
 for n,x in files.items():
  raw=read(root,n,CAPS[n]);need(meta(raw)==x,'authenticated exact member hash');data[n]=raw
 return root,data
def classify(repo,ref,root,run,commit):
 need(ref==commit,'exact checked-out actual commit');m=source(repo,ref);root,data=authenticated(root,run,commit)
 raw=data['run.log'];last=raw.rstrip(b'\n').split(b'\n')[-1]
 try:row=obj(last)
 except Exception:raise ValueError('invalid final diagnostic record')
 if type(row) is not dict or set(row)!={'outerInterrupted'}:return m.classify(repo,ref,root,run,commit)
 f=row['outerInterrupted'];keys=set(fallback(2,'missing-source-proof',{}))
 need(type(f) is dict and set(f)==keys and f['kind']==KIND and type(f['hostExit']) is int and 0<=f['hostExit']<=255 and f['reason'] in ('host-exit-not-2','missing-source-proof','source-replay-rejected'),'exact outer incomplete scope')
 need((f['hostExit']!=2)==(f['reason']=='host-exit-not-2'),'actual host exit classification')
 expected=fallback(f['hostExit'],f['reason'],{})
 for k,v in expected.items():
  if k!='originalMembers':need(f[k]==v and type(f[k]) is type(v),'no capability or cleanup claim from partial host')
 original=f['originalMembers'];need(type(original) is dict and set(original)<=set(CAPS),'bounded source partial member inventory')
 for k,v in original.items():need(type(v) is dict and set(v)=={'bytes','sha256'} and type(v['bytes']) is int and 0<=v['bytes']<=CAPS[k] and type(v['sha256']) is str and re.fullmatch('[a-f0-9]{64}',v['sha256']),'bounded source partial hash')
 prefix=raw[:original.get('run.log',{'bytes':0})['bytes']]
 if 'run.log' in original:need(meta(prefix)==original['run.log'],'exact original source log prefix')
 sep=b'\n' if prefix and not prefix.endswith(b'\n') else b''
 need(raw==prefix+sep+canon(row)+b'\n','only appended exact fallback record')
 check=original.get('checks.json')
 if check and check['bytes']:need(meta(data['checks.json'])==check,'exact original source report preserved')
 else:
  if check:need(check==meta(b''),'actual empty source report')
  need(data['checks.json']==canon(f),'distinct fallback checks only if absent')
 tool=original.get('toolchain.txt')
 if tool and tool['bytes']:need('toolchain.txt' in data and meta(data['toolchain.txt'])==tool,'original toolchain bytes')
 else:need('toolchain.txt' not in data and (tool is None or tool==meta(b'')),'absent empty optional toolchain')
 return dict(classification='outer-incomplete-no-capability-proof',hostExit=f['hostExit'],reason=f['reason'],strictCleanup=False,mappingObserved=False,capabilityPass=False,productEvidence=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077)
 if a.mode=='prepare':print(prepare(a.repo,a.ref,a.out,a.host_exit))
 else:print(canon(classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
