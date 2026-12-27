"""B02 distinct private original receipt via exact A03 normal bounded transport."""
import argparse,hashlib,json,os,struct,subprocess as sp,sys,tarfile,tempfile,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
FOLDER='ci/b02-native-receipt-draft'
TRANSPORT='ci/a03-normal-receipt-draft/receipt.py';TRANSPORT_SHA='8063fe0ac09474c1f4dbcee149c5dbfe9f797c776b482fd1f6d391e4ef102421'
SETUP='ci/a03-normal-receipt-draft/setup.py';SETUP_SHA='91f43f2e30fe2d049e0ba6731fead28bee0002b8c7e1c19cab75817e86b15c3f'
ZIP='ci/receipt/verify.py';ZIP_SHA='3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1'
VERSION='B02-CANOPY-1';KIND='actual-decoder-failure-static-poster-entry-original-structural'
CASE='DuoReaderUITests/B02RealCanopyFailureUITests/testNormalLaunchRealCanopyFailure'
STEM='01-b02-canopy'
RUNNER='ci/b02-real-canopy-native-runner-draft'
FREEZE='be0161db64e0b1efbc0907c83bc0b2c9b644fc83';TREE='99a73f64b82b8117b4acaa7caf086768a115af5f'
RUNNER_PINS={'README.md': '10c266a9a9f68b74b49fead0f44cced9f5076a95f0ccd5d30e5bdb2466254ba4', 'lifecycle.py': '2e99127e2ebb1d7488d728af3ce6e69c70c2cb26169f03bc20caf4253d3a1a57', 'test_runner.py': '3e1e83fc3bc1b2e34b0728e581ac7ab77d4177fef7e8dea9eee59bc4de78ed68'}
SOURCE='ci/b02-real-canopy-failure-draft';SOURCE_FREEZE='bb26af69f7f53bdfa35d9466b4a5927585afd72f';SOURCE_TREE='3204dc78a0853af9bc4f113009e8b717e556d378'
# Flat exact allowlist. Priority diagnostics before original. The 500/512MiB
# limits and strict canonical archive are the existing reviewed transport.
PASS={'setup.json':8<<20,'toolchain.json':4096,'runtime-inventory.json':1<<20,'type-inventory.json':1<<20,
 'lifecycle.json':1<<20,'cleanup.json':4096,'pre-inventory.json':1<<20,'created-inventory.json':1<<20,
 'boot-inventory.json':1<<20,'fresh-apps.txt':1<<20,'phone.json':4096,'displays.txt':64<<10,
 'displays-final.txt':64<<10,'build-evidence.json':8<<20,'binary-pins.json':4096,'build.log':32<<20,
 'built-genesis.bin':64,'installed-genesis.bin':64,'installed-before.json':4096,'installed-gate.json':4096,'installed-final.json':4096,
 'accept.json':4096,'finish.json':4096,'launch.json':4096,'gate.json':4096,'gate.ack.json':4096,
 'audit-before.tsv':2<<20,'audit-gate.tsv':2<<20,'audit-final.tsv':2<<20,'canopy-rest.png':24<<20,'tap.json':4096,'end.json':4096,
 'record.log':1<<20,'xctest.log':32<<20,'native-summary.json':2<<20,'native-tests.json':2<<20,
 'decoder-build.json':4096,'decoder-execution.json':4096,'decoder.json':4096,'pts.txt':64<<20,'sample-check.json':1<<20,STEM+'.mp4':480<<20}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,pin):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+path) and sha(raw)==pin,'exact private receipt dependency '+path);return raw
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def validate_source(repo,commit):
 need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact receipt checkout')
 for r,t,k in ((SOURCE_FREEZE,SOURCE_TREE,SOURCE),(FREEZE,TREE,RUNNER)):
  git(repo,'merge-base','--is-ancestor',r,commit)
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t and git(repo,'ls-tree','-r',r,'--',k)==git(repo,'ls-tree','-r',commit,'--',k),'exact immutable native package '+k)
 for p,h in RUNNER_PINS.items():need(exact(repo,commit,RUNNER+'/'+p,h)==git(repo,'show',FREEZE+':'+RUNNER+'/'+p),'exact native runner file')
 for n in ('receipt.py','observation.py','pack_worker.py','run.py'):
  path=FOLDER+'/'+n;p=repo/path
  need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==git(repo,'show',commit+':'+path),'exact receipt package file')
 need(Path(__file__).read_bytes()==(repo/FOLDER/'receipt.py').read_bytes(),'exact invoking receipt bytes')
def load_observation(repo,commit):
 path=FOLDER+'/observation.py';p=repo/path;raw=p.read_bytes()
 need(p.resolve()==p and raw==git(repo,'show',commit+':'+path),'exact receipt observation source')
 return module(raw,p,'b02_receipt_observation')
def sender(repo,commit):
 validate_source(repo,commit)
 # Lifecycle source loads local dependencies from its exact source tree.
 # The native runner replay is read-only; no actual simulator/build command.
 path=RUNNER+'/lifecycle.py';p=repo/path;raw=exact(repo,commit,path,RUNNER_PINS['lifecycle.py'])
 oldpath=list(sys.path)
 try:
  sys.path.insert(0,str(p.parent));m=module(raw,p,'b02_receipt_native_replay')
  need(m.CASE==CASE and m.STEM==STEM and set(m.CAPS)==set(PASS)-{'setup.json'} and all(PASS[n]<=cap for n,cap in m.CAPS.items()),'exact runner receipt inventory')
  m.modules(repo,commit);return m
 finally:sys.path[:]=oldpath
def setup_module(repo,commit):
 m=module(exact(repo,commit,SETUP,SETUP_SHA),repo/SETUP,'b02_exact_native_setup')
 m.VERSION='B02-CANOPY-SETUP-1';return m
def report_ok(report,commit):
 need(type(report) is dict and set(report)=={'version','kind','case','commit','native','observation','visualReview','formalIntegration'} and (report['version'],report['kind'],report['case'],report['commit'],report['visualReview'],report['formalIntegration'])==(VERSION,KIND,CASE,commit,'pending',False),'exact B02 report identity')
 n=report['native'];o=report['observation']
 need(type(n) is dict and type(o) is dict and set(n)=={'version','commit','case','device','build','gate','final','span','strictCleanup','visual','motion','formalIntegration'} and (n['version'],n['commit'],n['case'],n['strictCleanup'],n['visual'],n['motion'],n['formalIntegration'])==(VERSION,commit,CASE,True,'static-poster-only','not-evaluated',False),'exact native original/cleanup report')
 need(set(n['build'])=={'DuoReader','BookShare','DuoReaderUITests'} and all(n['build'][k]['required']==c for k,c in (('DuoReader',82),('BookShare',2),('DuoReaderUITests',17))),'actual compiler targets')
 need(o.get('scope')=='actual-decoder-failure-static-poster-and-tap-only' and n['device'].lower()==o['device'] and n['gate']['pid']==n['final']['pid']==o['pid'] and n['gate']['snapshotSHA256']==o['poster']['snapshotSHA256'] and n['final']['auditSHA256']==o['auditSHA256'],'independent native and observation cross-binding')
def evaluate(repo,out,commit):
 repo=Path(repo).resolve();out=Path(out).resolve();t=transport(repo,commit);t.private(out)
 need(sum(t.stream_file(out,n,cap)['bytes'] for n,cap in PASS.items())<=t.MAX_TOTAL,'positive aggregate evidence')
 def raw(n):return t.disk(out,n,PASS[n])
 setup_module(repo,commit).verify(repo,commit,t.obj(raw('setup.json')))
 o=load_observation(repo,commit)
 # Native source/built resource raw bytes must match each other and the
 # actual prepared nonempty malformed fixture; never accept a missing movie.
 need(raw('built-genesis.bin')==raw('installed-genesis.bin') and sha(raw('built-genesis.bin'))==o.BAD_SHA,'actual built and installed malformed resource bytes')
 native=sender(repo,commit).evaluate(repo,commit,out)
 phone=t.obj(raw('phone.json'))
 observed=o.evaluate(repo,git,commit,raw,t.obj(raw('accept.json')),t.obj(raw('finish.json')),phone['udid'])
 result=dict(version=VERSION,kind=KIND,case=CASE,commit=commit,native=native,observation=observed,visualReview='pending',formalIntegration=False)
 report_ok(result,commit);return result
def transport(repo,commit):
 repo=Path(repo).resolve();validate_source(repo,commit)
 raw=exact(repo,commit,TRANSPORT,TRANSPORT_SHA)
 t=module(raw,repo/TRANSPORT,'b02_private_transport')
 t.VERSION=VERSION;t.KIND=KIND;t.CASE=CASE;t.STEM=STEM;t.FOLDER=FOLDER
 t.PASS=dict(PASS);t.FAIL={'failure.json':4096,**PASS};t.STATE={n:PASS[n] for n in ('audit-before.tsv','audit-gate.tsv','audit-final.tsv')}
 t.sender=sender;t.evaluate=evaluate;t.report_ok=report_ok
 need(t.RECIPIENT=='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg','exact established receipt recipient')
 return t
def seal(repo,out,cipher,run,commit,*,age,native_failed=False):
 return transport(repo,commit).seal(repo,out,cipher,run,commit,age=age,native_failed=native_failed)
def replay(repo,stream,run,commit):
 t=transport(repo,commit);r=t.replay(repo,stream,run,commit)
 if r['result']=='native-pass':r['scope']='actual-decoder-failure-static-poster-entry-original-structural'
 return r
def verify_zip(repo,archive,zip_sha,cipher_sha,run,commit,identity,age):
 t=transport(repo,commit);z=module(exact(repo,commit,ZIP,ZIP_SHA),repo/ZIP,'b02_exact_zip');z.MAX_CIPHER=t.MAX_CIPHER
 with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
  z.validate_zip(archive,zip_sha,cipher_sha,'object.age',cipher)
  p=sp.run([str(age),'--decrypt','-i',str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
  need(p.returncode==0 and 0<plain.tell()<=t.MAX_CIPHER,'authenticated plaintext bound')
  plain.seek(0);return replay(repo,plain,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path)
 for n in ('zip-sha','cipher-sha','run','commit','identity','age'):p.add_argument('--'+n,required=True)
 p.add_argument('--repo',required=True,type=Path);a=p.parse_args()
 try:
  r=verify_zip(a.repo.resolve(),a.archive,a.zip_sha,a.cipher_sha,a.run,a.commit,a.identity,a.age)
  print(json.dumps(r,sort_keys=True))
  raise SystemExit(0 if r['result']=='native-pass' else 1)
 except (ValueError,RuntimeError,OSError,TypeError,KeyError,EOFError,AttributeError,IndexError,struct.error,tarfile.TarError,zipfile.BadZipFile,sp.SubprocessError) as exc:
  print('PRIVATE B02 RECEIPT REJECTED',type(exc).__name__,file=sys.stderr);raise SystemExit(2)
