"""Synthetic-only runtime admission and exact inherited receiver checks."""
import copy,hashlib,importlib.util,json,os,sys,tempfile,types,unittest
from pathlib import Path
import run as r,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
def ready(available=True):return {'runtimes':[dict(identifier=r.RT,version='27.3',buildversion='24C64',isAvailable=available)]}
def js(x):return json.dumps(x,sort_keys=True).encode()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=r.load(REPO);cls.receiver=d.load(REPO)
  old=REPO/'ci/duo-pose-mapping-diagnostic-draft/test_diagnostic.py';raw=old.read_bytes();assert hashlib.sha256(raw).hexdigest()=='77a41e45143dde920212ee0512986f7d40fdb965b64450b2dc0a12efd95e61dd'
  # Reuse existing exact synthetic fixture generator only, not its old test results.
  text=raw.decode();text=text.replace('import diagnostic as d','').replace("REPO=Path(sys.argv.pop(1)).resolve();RUN=", "RUN=")
  m=types.ModuleType('old_pose_fixture');m.__dict__.update(d=cls.receiver,REPO=REPO);exec(compile(text,str(old),'exec'),m.__dict__)
  m.Tests.setUpClass();cls.fixture=m.Tests()
 def reports(self,values,fail=False):
  calls=[];report=dict(runtimeInitialStatus='unknown',runtimePostStatus='unknown',runtimeReady=False,runtimeInstallAttempted=False)
  def jsoncmd(label,argv,timeout):calls.append((label,argv,timeout));return values.pop(0)
  def cmd(label,argv,timeout):
   calls.append((label,argv,timeout))
   if fail:raise TimeoutError('synthetic timeout')
  return report,calls,cmd,jsoncmd
 def test_native_source_no_other_change(self):
  old=(REPO/r.OLD).read_bytes();derived=r.derive(old)
  self.assertEqual(derived[derived.index("            types=jsoncmd"):],old.decode()[old.decode().index("            types=jsoncmd"):])
  self.assertIn("ensure_runtime(cmd,jsoncmd,report)",derived);self.assertNotIn("native runtime unavailable')",derived)
  cwd=Path.cwd()
  try:os.chdir(REPO);self.native.check()
  finally:os.chdir(cwd)
 def test_no_download_when_ready(self):
  report,calls,cmd,j=self.reports([ready()]);r.ensure_runtime(cmd,j,report)
  self.assertEqual(calls,[('runtimes',r.LIST,45)]);self.assertEqual(report,dict(runtimeInitialStatus='ready',runtimePostStatus='not-needed',runtimeReady=True,runtimeInstallAttempted=False))
 def test_exact_one_download_and_recheck(self):
  for initial,status in (({'runtimes':[]},'missing'),(ready(False),'unavailable')):
   report,calls,cmd,j=self.reports([initial,ready()]);r.ensure_runtime(cmd,j,report)
   self.assertEqual(calls,[('runtimes',r.LIST,45),('runtime-install',r.INSTALL,540),('runtimes-post-install',r.LIST,45)]);self.assertEqual(report['runtimeInitialStatus'],status);self.assertTrue(report['runtimeReady'])
  for post in ({'runtimes':[]},ready(False),{'runtimes':[dict(identifier=r.RT,version='27.2',buildversion='bad',isAvailable=True)]}):
   report,calls,cmd,j=self.reports([{'runtimes':[]},post])
   with self.assertRaises(RuntimeError):r.ensure_runtime(cmd,j,report)
   self.assertFalse(report['runtimeReady']);self.assertEqual(len(calls),3)
 def test_invalid_or_timeout_never_ready(self):
  for init in ({},{'runtimes':[ready()['runtimes'][0]]*2},{'runtimes':[dict(identifier=r.RT,version='27.3',buildversion='other',isAvailable=True)]},{'runtimes':[dict(identifier=r.RT,version='27.3',buildversion='24C64',isAvailable=1)]}):
   report,calls,cmd,j=self.reports([init])
   with self.assertRaises(RuntimeError):r.ensure_runtime(cmd,j,report)
   self.assertFalse(report['runtimeReady']);self.assertFalse(report['runtimeInstallAttempted']);self.assertEqual(len(calls),1)
  report,calls,cmd,j=self.reports([{'runtimes':[]}],True)
  with self.assertRaises(TimeoutError):r.ensure_runtime(cmd,j,report)
  self.assertFalse(report['runtimeReady']);self.assertEqual(len(calls),2)
 def receipt(self,installed):
  report,rows=self.fixture.fixture()
  report.update(kind=r.KIND,runtimeInstallAttempted=installed,runtimeReady=True,runtimeInitialStatus='missing' if installed else 'ready',runtimePostStatus='ready' if installed else 'not-needed')
  if installed:
   rows[2]['stdout']=js({'runtimes':[]}).decode()
   rows[3:3]=[dict(label='runtime-install',argv=r.INSTALL,code=0,stdout='',stderr=''),dict(label='runtimes-post-install',argv=r.LIST,code=0,stdout=js(ready()).decode(),stderr='')]
  rows[-1]['diagnostic']=copy.deepcopy(report);return report,rows
 def replay(self,report,rows):return self.receiver.positive(self.fixture.pack(report,rows),self.fixture.r,self.fixture.v,self.fixture.rec)
 def test_receiver_both_paths_and_negative(self):
  for installed in (False,True):
   report,rows=self.receipt(installed);x=self.replay(report,rows);self.assertEqual(x['runtimeInstallAttempted'],installed);self.assertTrue(x['runtimeReady']);self.assertFalse(x['productEvidence']);self.assertFalse(x['recordingAttempted'])
  for change in ('old-kind','missing-post','no-ready','initial-ready','other-version','duplicate','wrong-command','install-failure','post-unavailable','wrong-pose'):
   report,rows=self.receipt(True)
   if change=='old-kind':report['kind']='duo-native-pose-mapping-preflight-v1'
   elif change=='missing-post':rows.pop(4)
   elif change=='no-ready':report['runtimeReady']=False
   elif change=='initial-ready':rows[2]['stdout']=js(ready()).decode()
   elif change=='other-version':rows[4]['stdout']=js({'runtimes':[dict(identifier=r.RT,version='27.2',buildversion='wrong',isAvailable=True)]}).decode()
   elif change=='duplicate':rows.insert(4,copy.deepcopy(rows[3]))
   elif change=='wrong-command':rows[3]['argv']=['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.2']
   elif change=='install-failure':rows[3]['code']=1
   elif change=='post-unavailable':rows[4]['stdout']=js(ready(False)).decode()
   elif change=='wrong-pose':rows[17]['argv'][3]='wrong'
   rows[-1]['diagnostic']=copy.deepcopy(report)
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):self.replay(report,rows)
  report,rows=self.receipt(True);report.update(nativeHingeVerified=False,mappingObserved=False,runtimeReady=False,blocker='runtime unavailable')
  self.assertEqual(self.replay(report,rows)['classification'],'blocked-or-incomplete-no-pose-proof')
if __name__=='__main__':unittest.main()
