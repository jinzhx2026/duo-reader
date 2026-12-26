"""Synthetic process/log schema and exact source pin tests only, no Mac or age."""
import datetime as dt,hashlib,json,os,signal,subprocess,sys,tempfile,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import callback_stream as c
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
class Offline(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name).resolve();self.udid=str(uuid.uuid4()).upper();self.name='DuoArchive-'+str(uuid.uuid4());self.since=1000.
  self.paths={}
  for b,app in ((c.BUNDLE,'DuoReader'),(c.DONOR,'OrbitCourier')):
   p=f'/private/Users/test/Library/Developer/CoreSimulator/Devices/{self.udid}/data/Containers/Bundle/Application/{str(uuid.uuid4()).upper()}/{app}.app/{app}';self.paths[p]=b
  self.by={b:p for p,b in self.paths.items()};self.device_root=Path(self.by[c.BUNDLE]).parents[5];self.digest='a'*64;self.head=('Filtering the log data using "'+c.PREDICATE+'"\n').encode()
 def record(self,bundle,event,t=1002,**kw):
  msg='D10|'+event+'|OrbitHarbor.txt|'+(self.digest if event=='export' else '-')
  row=dict(subsystem=c.SUBSYSTEM,category=c.CATEGORY,processImagePath=self.by[bundle],processID=100 if bundle==c.DONOR else 200,eventMessage=msg,timestamp=dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat());row.update(kw);return c.canonical(row)+b'\n'
 def rows(self):return self.record(c.DONOR,'export')+self.record(c.BUNDLE,'select',1003)
 def parse(self,out=None,err=b'',complete=True,stopped=False):return c.parse_stream(self.head+self.rows() if out is None else out,err,since=self.since,paths=self.paths,complete=complete,stopped=stopped)
 def test_actual_schema_and_header(self):
  ready,events,records=self.parse();self.assertTrue(ready);self.assertEqual([e['event'] for e in events],['export','select']);self.assertEqual([r['processID'] for r in records],[100,200])
  self.assertEqual(self.parse(self.rows(),self.head)[1],events)
  with self.assertRaises(ValueError):self.parse(self.rows())
  with self.assertRaises(ValueError):self.parse(self.head+self.rows(),self.head)
 def test_exact_observed_startup_notice_and_terminal_footer(self):
  # Actual reported startup/controlled stop control metadata only; no real callback rows.
  observed=self.head+b'\n';notice=b'getpwuid_r did not find a match for uid 501\n';footer=b'{"count":0,"finished":1}\n'
  self.assertEqual(self.parse(observed,notice),(True,[],[]))
  with self.assertRaisesRegex(ValueError,'premature'):self.parse(observed+footer,notice)
  self.assertEqual(self.parse(observed+footer,notice,stopped=True),(True,[],[]))
  for err in (notice+notice,b'getpwuid_r did not find a match for uid 502\n',notice+b'other warning\n',self.head+notice):
   with self.subTest(err=err),self.assertRaises(ValueError):self.parse(observed,err)
  # Existing synthetic callback rows keep exact independent count/identity gates.
  # Nonzero count is syntactically a control number; semantics are unobserved.
  for count in (0,2,99):
   terminal=c.canonical(dict(count=count,finished=1))+b'\n'
   self.assertEqual(len(self.parse(observed+self.rows()+terminal,notice,stopped=True)[1]),2)
  for raw in (b'{"count":true,"finished":1}\n',b'{"count":-1,"finished":1}\n',b'{"count":0,"finished":true}\n',b'{"count":0,"finished":0}\n',b'{"count":0,"finished":1,"extra":0}\n',footer+footer,footer+self.rows(),footer+self.head):
   with self.subTest(raw=raw),self.assertRaises(ValueError):self.parse(observed+raw,notice,stopped=True)
  with self.assertRaises(ValueError):self.parse(observed+footer[:-1],notice,stopped=True)
  with self.assertRaises(ValueError):self.parse(observed+footer,notice,complete=False,stopped=True)
 def test_duplicate_wrong_process_stale_subsystem(self):
  for raw in (self.head+self.rows()+self.record(c.BUNDLE,'select',1004),self.head+self.record(c.DONOR,'export',999),self.head+self.record(c.DONOR,'export',processImagePath='/fake'),self.head+self.record(c.DONOR,'export',subsystem='wrong'),self.head+self.record(c.DONOR,'export',processID=0),self.head+self.record(c.BUNDLE,'select'),self.head+self.record(c.DONOR,'export',eventMessage='D10|fake|OrbitHarbor.txt|-')):
   with self.subTest(raw=raw),self.assertRaises(ValueError):self.parse(raw)
 def test_partial_and_loss(self):
  raw=self.head+self.rows()[:-1]
  self.assertEqual(len(self.parse(raw,complete=False)[1]),1)
  with self.assertRaises(ValueError):self.parse(raw)
  with self.assertRaises(ValueError):self.parse(self.head+b'{"eventType":"lossEvent"}\n')
 def test_growing_file_identity_and_prefix(self):
  p=self.out/'x';p.write_bytes(b'one\n');p.chmod(0o600);a=p.stat();identity=(a.st_dev,a.st_ino)
  self.assertEqual(c.read_growing(p,self.out,100,b'',identity),b'one\n')
  with p.open('ab') as f:f.write(b'two\n')
  self.assertEqual(c.read_growing(p,self.out,100,b'one\n',identity),b'one\ntwo\n')
  p.write_bytes(b'bad\ntwo\n')
  with self.assertRaises(ValueError):c.read_growing(p,self.out,100,b'one\n',identity)
  p.unlink();p.write_bytes(b'one\n');p.chmod(0o600)
  with self.assertRaises(ValueError):c.read_growing(p,self.out,100,b'one\n',identity)
 def fixture(self):
  callbacks=self.parse()[1];records=self.parse()[2];pins={'apps':{c.BUNDLE:'b'*64,c.DONOR:'c'*64,'com.jin.duoreader.uitests.xctrunner':'d'*64}}
  life={'events':[dict(event='created',epoch=999),dict(event='record-request',epoch=1001,pid=10),dict(event='test-start',epoch=1001.5,pid=11),dict(event='test-exit',epoch=1005),dict(event='record-stop',epoch=1007)]}
  phone={'udid':self.udid,'name':self.name};r=dict(version='D10-CALLBACK-STREAM-2',udid=self.udid,name=self.name,since=self.since,command=c.stream_command(self.udid),collectorPID=12,startEpoch=1000.1,readyEpoch=1000.5,stopRequestedEpoch=1005.5,stopEpoch=1006,exitCode=0,startupStderrSHA256=c.sha(b''),deviceRoot=str(self.device_root),paths=self.paths,binaries=pins['apps'],stdout=c.blob(self.head+self.rows()),stderr=c.blob(b''),callbacks=callbacks,records=records)
  session=dict(udid=self.udid,name=self.name,since=self.since,binaries=pins['apps']);entries={'session.json':c.blob(c.canonical(session))}
  for i in range(5):entries[f'{i}/state.json']=c.blob(c.canonical(dict(callbacks=callbacks,capturedAt=1004+i*.1)))
  return r,life,phone,pins,dict(entries=entries)
 def test_raw_replay_bound_to_actual_state_and_session(self):
  r,life,phone,pins,state=self.fixture();self.assertEqual(c.verify_report(c.canonical(r),life,phone,pins,c.canonical(state))['callbacks'],2)
  import copy
  for field,bad in [('udid',str(uuid.uuid4()).upper()),('deviceRoot','/fake/'+self.udid+'/data'),('collectorPID',11),('stopEpoch',1004),('stopRequestedEpoch',1004),('startupStderrSHA256','0'*64),('command',['fake']),('callbacks',[]),('stdout',c.blob(self.head+self.rows()+self.record(c.BUNDLE,'select',1004)))]:
   x=copy.deepcopy(r);x[field]=bad
   with self.subTest(field=field),self.assertRaises(ValueError):c.verify_report(c.canonical(x),life,phone,pins,c.canonical(state))
  state['entries']['1/state.json']=c.blob(c.canonical(dict(callbacks=[],capturedAt=1004)))
  with self.assertRaises(ValueError):c.verify_report(c.canonical(r),life,phone,pins,c.canonical(state))
 def test_mock_collector_readiness_and_shutdown(self):
  outer=self
  class Native:
   udid=outer.udid;name=outer.name;since=outer.since;root=outer.device_root;binaries={c.BUNDLE:'b'*64,c.DONOR:'c'*64};preflight_done=False
   def app(self,b,k):return Path(outer.by[b])
  class Proc:
   pid=123;returncode=None
   def poll(self):return self.returncode
   def wait(self,timeout):self.returncode=0;return 0
  def launch(args,stdout,stderr,**kw):
   self.assertEqual(args,c.stream_command(self.udid));self.assertEqual(kw['env']['NSUnbufferedIO'],'YES');self.assertEqual(kw['env']['SIMCTL_CHILD_NSUnbufferedIO'],'YES');stdout.write(self.head);stdout.flush();stderr.write(c.STARTUP_NOTICE+b'\n');stderr.flush();return Proc()
  def footer(pid,sig):
   with (self.out/c.STDOUT).open('ab') as f:f.write(b'{"count":0,"finished":1}\n')
  native=Native();collector=c.LiveCallbacks(native,self.out)
  with patch.object(c.sp,'Popen',side_effect=launch),patch.object(c.os,'killpg',side_effect=footer) as kill,patch.object(c.time,'time',return_value=1000.5):
   collector.start();self.assertEqual(collector.callbacks(),[]);native.preflight_done=True
   with (self.out/c.STDOUT).open('ab') as f:f.write(self.rows())
   rows=collector.callbacks();r=collector.finish(rows);self.assertEqual(r['callbacks'],rows);self.assertEqual(c.unblob(r['stderr'],c.MAX_ERR),c.STARTUP_NOTICE+b'\n');self.assertEqual(r['startupStderrSHA256'],c.sha(c.STARTUP_NOTICE+b'\n'));self.assertTrue(c.unblob(r['stdout'],c.MAX_STREAM).endswith(b'{"count":0,"finished":1}\n'));kill.assert_called_once_with(123,signal.SIGINT)
  self.assertTrue((self.out/c.REPORT).is_file())
 def test_late_stderr_and_no_actual_controlled_signal_fail_closed(self):
  outer=self
  class Native:
   udid=outer.udid;name=outer.name;since=outer.since;root=outer.device_root;binaries={c.BUNDLE:'b'*64,c.DONOR:'c'*64};preflight_done=False
   def app(self,b,k):return Path(outer.by[b])
  class Proc:
   pid=123;returncode=None
   def poll(self):return self.returncode
   def wait(self,timeout):self.returncode=0;return 0
  def launch(args,stdout,stderr,**kw):stdout.write(self.head);stdout.flush();return Proc()
  native=Native();collector=c.LiveCallbacks(native,self.out)
  with patch.object(c.sp,'Popen',side_effect=launch),patch.object(c.time,'time',return_value=1000.5):
   collector.start()
   with (self.out/c.STDERR).open('ab') as f:f.write(c.STARTUP_NOTICE+b'\n')
   with self.assertRaisesRegex(ValueError,'stderr changed after startup'):collector.callbacks()
  # Separate fresh collector, real signal delivery required before positive footer.
  fresh=self.out/'second';fresh.mkdir(mode=0o700);collector=c.LiveCallbacks(native,fresh)
  with patch.object(c.sp,'Popen',side_effect=launch),patch.object(c.os,'killpg',side_effect=ProcessLookupError),patch.object(c.time,'time',return_value=1000.5):
   collector.start();native.preflight_done=True
   with (fresh/c.STDOUT).open('ab') as f:f.write(self.rows())
   with self.assertRaisesRegex(ValueError,'controlled stop failure'):collector.finish(collector.callbacks())
   self.assertFalse((fresh/c.REPORT).exists())
 def test_terminal_footer_report_replay_and_startup_only_not_positive(self):
  r,life,phone,pins,state=self.fixture();notice=c.STARTUP_NOTICE+b'\n';footer=b'{"count":0,"finished":1}\n'
  r['stderr']=c.blob(notice);r['startupStderrSHA256']=c.sha(notice);r['stdout']=c.blob(self.head+self.rows()+footer)
  self.assertEqual(c.verify_report(c.canonical(r),life,phone,pins,c.canonical(state))['callbacks'],2)
  r['stdout']=c.blob(self.head+b'\n'+footer)
  with self.assertRaisesRegex(ValueError,'raw actual callback replay mismatch'):c.verify_report(c.canonical(r),life,phone,pins,c.canonical(state))
 def test_failure_keeps_raw_stream_without_final_report(self):
  import io,structural as s
  for name,raw in ((c.STDOUT,b'unsupported synthetic first line\n'),(c.STDERR,b'synthetic diagnostic stderr\n')):
   p=self.out/name;p.write_bytes(raw);p.chmod(0o600)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertEqual(set(m['files']),{c.STDOUT,c.STDERR});self.assertIn(c.REPORT,m['missing']);stream.seek(0)
  self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
  with self.assertRaisesRegex(ValueError,'unsupported actual callback line'):self.parse(self.head+b'not JSON\n')
 def test_observed_startup_failure_raw_footer_stays_failure_only(self):
  import io,structural as s
  out=self.head+b'\n'+b'{"count":0,"finished":1}\n';err=c.STARTUP_NOTICE+b'\n'
  for name,raw in ((c.STDOUT,out),(c.STDERR,err)):
   p=self.out/name;p.write_bytes(raw);p.chmod(0o600)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertEqual(m['files'],{c.STDOUT:dict(bytes=len(out),sha256=c.sha(out)),c.STDERR:dict(bytes=len(err),sha256=c.sha(err))})
  self.assertIn(c.REPORT,m['missing']);stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
 def test_positive_callback_transport_binding(self):
  import structural as s
  report={'callbackStream':dict(scope='actual-live-unified-log-only',callbacks=2,reportSHA256='a'*64,collectorPID=13)}
  files={'callback-stream.json':{'bytes':1,'sha256':'a'*64}}
  s.bind_callback_report(report,files)
  for bad in ({}, {'callbackStream':dict(report['callbackStream'],callbacks=1)}, {'callbackStream':dict(report['callbackStream'],reportSHA256='b'*64)}):
   with self.assertRaises(ValueError):s.bind_callback_report(bad,files)
 def test_exact_v7_pins_and_old_positive_controls(self):
  import lifecycle as l,structural as s,run as r,ast
  path='ci/archive-live-callback-v7-draft/'
  self.assertEqual(l.PINS[path+'callback_stream.py'],c.sha((HERE/'callback_stream.py').read_bytes()))
  self.assertEqual(s.PINS[path+'lifecycle.py'],c.sha((HERE/'lifecycle.py').read_bytes()));self.assertEqual(r.PINS[path+'structural.py'],c.sha((HERE/'structural.py').read_bytes()))
  old=(REPO/'ci/archive-live-generated-v5-draft/structural.py').read_text();new=(HERE/'structural.py').read_text()
  funcs=lambda src:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
  for k in ('actual_tests','generated_prefix','replay_plain'):self.assertEqual(funcs(old)[k],funcs(new)[k])
  self.assertIn('o.verify_samples(repo,out,recorded_identity=ev[5][\'original\'])',new)
  # Every old V6 lifecycle function and every structural function body is identical except exact new version source paths.
  old_v6=REPO/'ci/archive-live-callback-v6-draft'
  self.assertEqual(funcs((old_v6/'lifecycle.py').read_text()),funcs((HERE/'lifecycle.py').read_text()))
  self.assertEqual(funcs((old_v6/'structural.py').read_text()),funcs(new.replace('archive-live-callback-v7-draft','archive-live-callback-v6-draft')))
if __name__=='__main__':unittest.main()
