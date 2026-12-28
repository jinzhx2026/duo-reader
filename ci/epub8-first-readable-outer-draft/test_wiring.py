"""Actual local shallow preflight and direct-owned clock negatives; no Mac."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import generate as g,clock_gate as c
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths,message=g.MESSAGE):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline EPUB8','-c','user.email=offline@example.invalid','commit','-qm',message);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 def test_clock(self):
  u='00112233-4455-6677-8899-AABBCCDDEEFF';env=dict(EPUB8_CLOCK_DEADLINE='7000',PHONE_UDID=u,EPUB8_REAL_XCODEGEN='/synthetic/xcodegen')
  test=['test-without-building','-destination','platform=iOS Simulator,id='+u,c.CASE]
  clip=['simctl','io',u,'recordVideo','--display=1','--codec=hevc','citation-proof/01-epub8-return.mp4']
  called=[]
  def execute(p,a):called.append(('exec',p,a))
  def run(a,**kw):
   called.append(('run',a,kw));return sp.CompletedProcess(a,0)
  for name,args,reserve in (('xcodebuild',test,c.TEST_RESERVE),('xcrun',clip,c.CLIP_RESERVE)):
   before=len(called)
   with self.assertRaises(RuntimeError):c.dispatch(name,args,env,now=lambda:7000-reserve+.01,execute=execute,run=run)
   self.assertEqual(len(called),before)
   self.assertEqual(c.dispatch(name,args,env,now=lambda:7000-reserve,execute=execute,run=run),0)
   self.assertEqual(called[-1][0],'exec')
   self.assertEqual(called[-1][1],'/usr/bin/'+name)
  self.assertEqual(c.dispatch('xcrun',['simctl','delete',u],env,now=lambda:7001,execute=execute,run=run),0)
  self.assertEqual(called[-1][0],'exec')
  for bad in ([*test[:-1],'-only-testing:Old'],['simctl','io','ffffffff-ffff-ffff-ffff-ffffffffffff',*clip[3:]],clip[:-1]+['02-import.mp4']):
   with self.assertRaises(RuntimeError):c.action('xcrun' if bad[0]=='simctl' else 'xcodebuild',bad,u)
  build=['build-for-testing','-destination','platform=iOS Simulator,id='+u]
  with self.assertRaises(RuntimeError):c.dispatch('xcodebuild',build,env,now=lambda:4500,execute=execute,run=run)
  self.assertEqual(c.dispatch('xcodebuild',build,env,now=lambda:4200,execute=execute,run=run),0)
  self.assertEqual(called[-1][2],dict(timeout=900,check=False))
  self.assertEqual(c.WORK+600,c.JOB);self.assertGreaterEqual(c.TEST_RESERVE,c.CLIP_RESERVE+1200+650)
 def test_scope(self):
  import yaml
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,pins,counts=g.render(src,parent);wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
  self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn(parent,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(len(pins),111);self.assertTrue({r for r,_ in g.FREEZES}<=set(counts));self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  g.reserve({'x':1015})
  with self.assertRaises(ValueError):g.reserve({'x':1016})
  self.assertIn('--depth=1024',script);self.assertIn('time.monotonic()+6600',script);self.assertEqual(script.count('EPUB8_CLOCK_DEADLINE='),2);self.assertLess(script.index('time.monotonic()+6600'),script.index('umask 077'));self.assertLess(script.index('time.monotonic()+6600'),script.index('git -c credential.helper= fetch'));self.assertIn('clock_gate.py admit "$EPUB8_CLOCK_DEADLINE"',script);self.assertIn('EPUB8_REAL_XCODEGEN',script)
  for phase in ('toolchain','metal','generator','runtime'):self.assertIn(g.SETUP+' '+phase,script)
  self.assertIn(g.NATIVE+'/run.py --repo',script);self.assertNotIn(g.OLD_RECEIPT+'/run.py --repo',script)
  self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/epub8-first-readable-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3)
  self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertIn('if-no-files-found',steps[1]['with']);self.assertEqual(steps[3]['if'],'always()')
  sp.run(['bash','-n'],input=script.encode(),check=True)
 def test_actual_shallow(self):
  import yaml
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,_,_=g.render(src,parent);script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run']
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';sp.run(['git','clone','--shared','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(repo,'checkout','--detach',parent)
   (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
   body=script.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
   real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
   for dep,ok in ((1024,True),(512,False),(256,False)):
    with tempfile.TemporaryDirectory(dir=real) as t:
     env={**os.environ,'RUNNER_TEMP':t,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias),'RECIPIENT':'age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'}
     for n in ('RUNNER_DEBUG','EPUB16_TEST_AGE','EPUB16_TEST_AGE_KEYGEN'):env.pop(n,None)
     p=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(dep))+'\nprintf "PRETOOLCHAIN_SENTINEL\\n" >&3\n'],env=env,text=True,capture_output=True,timeout=420)
     self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
     self.assertEqual('PRETOOLCHAIN_SENTINEL' in p.stdout,ok)
     if ok:self.assertEqual(p.stdout.count(' PASS exit=0'),15);self.assertIn('EPUB8 SOURCE REGRESSIONS OK',p.stdout);self.assertIn('CANDIDATE OK',p.stdout)
     else:self.assertNotIn('EPUB8 SOURCE REGRESSIONS OK',p.stdout)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);pin=repo/g.NATIVE/'receipt.py';pin.write_bytes(pin.read_bytes()+b'\n');mixed=commit(repo,g.NEW,g.NATIVE+'/receipt.py')
   with self.assertRaises(ValueError):g.verify(repo,parent,mixed)
   with self.assertRaises(ValueError):g.render(repo,mixed)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);wrong=commit(repo,g.NEW,message='wrong trigger')
   with self.assertRaises(ValueError):g.verify(repo,parent,wrong)
   git(repo,'reset','--hard',parent);p=repo/g.NEW;p.write_text(raw);p.chmod(0o755);wrong=commit(repo,g.NEW)
   with self.assertRaises(ValueError):g.verify(repo,parent,wrong)
if __name__=='__main__':unittest.main()
