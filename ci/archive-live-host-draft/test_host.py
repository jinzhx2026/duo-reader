"""Synthetic-only local request/ACK, state replay, native adapter source checks.
No actual device, subprocess recorder, callback log, receipt or native run.
"""
import json,plistlib,tempfile,time,unittest,uuid,sys
from pathlib import Path
from unittest.mock import patch
import host as h
REPO=Path(sys.argv.pop(1)).resolve()
class FakeProcess:
 def __init__(self,status=None):self.status=status
 def poll(self):return self.status
class Offline(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.top=Path(tmp.name).resolve()
  self.out=self.top/"private";self.out.mkdir(mode=0o700)
  self.device=self.top/"device";self.device.mkdir()
  self.runner=self.device/"runner";self.folder=self.runner/"Documents"/("archive-live-"+str(uuid.uuid4()));self.folder.mkdir(parents=True)
  self.c=h.contract(REPO);self.digest=h.sha(self.c.TXT);self.key="owned."+self.digest
  self.udid=str(uuid.uuid4()).upper();self.name="DuoArchive-"+str(uuid.uuid4())
  self.binaries={b:"a"*64 for b in (h.BUNDLE,h.DONOR,h.RUNNER)};self.plugin="b"*64
  self.since=time.time()-2
  self.callbacks=[dict(bundle=h.DONOR,event="export",file="OrbitHarbor.txt",digest=self.digest,time=self.since+0.1),
                  dict(bundle=h.BUNDLE,event="select",file="OrbitHarbor.txt",digest="-",time=self.since+0.2)]
  self.current=None;outer=self
  class Native:
   root=outer.device;udid=outer.udid;name=outer.name;since=outer.since;preflight_done=True
   binaries=outer.binaries;plugin_sha=outer.plugin
   def runner(self):return outer.runner
   def donor(self):return outer.c.TXT
   def snapshot(self,stage):return outer.current
   def callbacks(self):return list(outer.callbacks)
  self.native=Native();self.test=FakeProcess();self.record=FakeProcess()
  self.host=h.Host(REPO,self.out,self.native,self.test,self.record,time.monotonic()+90)
 def snapshot(self,stage):
  row=dict(id=self.digest,title="OrbitHarbor",file=self.digest+".txt",source=None,author="synthetic",group="inbox",manual=False)
  cat=dict(groups=[dict(id="inbox",name="待整理",words=[])],automatic=True,volumes=[row],removed=[])
  if stage=="archived":cat.update(volumes=[],removed=[dict(book=row,position=0,batch=str(uuid.uuid4()))])
  rec=dict(page=1,paragraphCount=2,visited=[1],bookmarks=[],extracts=[dict(index=1,text=self.c.PARAS[1],
             capturedRevision="import-1:"+self.digest,dwellRevision="import-1:"+self.digest,terms=["灯塔"])])
  prefs=plistlib.dumps({self.key:json.dumps(rec).encode(),self.key+".paragraph":1})
  return dict(catalog=json.dumps(cat).encode(),prefs=prefs if stage!="imported" else b"",originals={row["file"]:self.c.TXT})
 def checkpoint(self,stage,nonce=None):
  self.current=self.snapshot(stage)
  t=time.time();nonce=nonce or str(uuid.uuid4());path=self.folder/(stage+".request")
  path.write_text(json.dumps(dict(name=stage,nonce=nonce,time=str(t),bookID=self.digest if stage in h.STAGES[2:] else "")))
  r=self.host.inspect(stage)
  with patch.object(h.time,"sleep",return_value=None):self.host.capture(stage,r)
 def complete(self):
  for stage in h.STAGES:self.checkpoint(stage)
 def replay(self):return h.replay(REPO,self.out,udid=self.udid,name=self.name,binaries=self.binaries,plugin_sha=self.plugin)
 def stage(self,name):return self.out/"archive-state"/h.name_at(h.STAGES.index(name),name)
 def test_positive_synthetic_actual_local_ack(self):
  self.complete()
  for stage in h.STAGES:self.assertTrue((self.folder/(stage+".ack")).is_file())
  result=self.replay();self.assertEqual(result["checkpoints"],5);self.assertEqual(result["visual"],"not-evaluated")
 def test_wrong_callback_refuses_actual_ack(self):
  self.callbacks[1]["bundle"]="other"
  with self.assertRaisesRegex(ValueError,"callback identity"):self.checkpoint("imported")
  self.assertFalse((self.folder/"imported.ack").exists())
 def test_changed_original_refuses_actual_ack(self):
  self.checkpoint("imported")
  original=self.host.native.snapshot
  with patch.object(self.native,"snapshot",side_effect=lambda stage:{**original(stage),"originals":{self.digest+".txt":b"changed"}}):
   with self.assertRaisesRegex(ValueError,"original missing/changed"):self.checkpoint("baseline")
  self.assertFalse((self.folder/"baseline.ack").exists())
 def test_changed_during_private_storage(self):
  self.checkpoint("imported")
  original=self.host.evidence.before_ack
  def change(*args):
   original(*args);self.current={**self.current,"prefs":b"changed"}
  with patch.object(self.host.evidence,"before_ack",side_effect=change):
   with self.assertRaisesRegex(ValueError,"actual evidence changed before ACK"):self.checkpoint("baseline")
  self.assertFalse((self.folder/"baseline.ack").exists())
  self.assertFalse((self.stage("baseline")/"ack.json").exists())
 def test_duplicate_nonce_and_stale_ack(self):
  n=str(uuid.uuid4());self.checkpoint("imported",n)
  with self.assertRaisesRegex(ValueError,"duplicate nonce"):self.checkpoint("baseline",n)
  (self.folder/"baseline.request").unlink()
  (self.folder/"baseline.ack").write_text("stale")
  with self.assertRaisesRegex(ValueError,"unexpected stale"):self.host.inspect("baseline")
 def test_prior_request_mutation(self):
  self.checkpoint("imported")
  (self.folder/"imported.request").write_text("wrong")
  with self.assertRaisesRegex(ValueError,"prior actual"):self.host.inspect("baseline")
 def test_recorder_or_test_dead(self):
  self.record.status=0
  with self.assertRaisesRegex(ValueError,"expired"):self.host.inspect("imported")
  self.record.status=None;self.test.status=1
  with self.assertRaisesRegex(ValueError,"expired"):self.host.inspect("imported")
 def test_stale_request_timestamp(self):
  t=time.time()-100
  (self.folder/"imported.request").write_text(json.dumps(dict(name="imported",nonce=str(uuid.uuid4()),time=str(t),bookID="")))
  with self.assertRaisesRegex(ValueError,"stale/future"):self.host.inspect("imported")
 def test_replay_missing_ack_and_modified_snapshot(self):
  self.complete()
  (self.stage("restored")/"ack.json").unlink()
  with self.assertRaises(ValueError):self.replay()
 def test_replay_raw_bytes_changed(self):
  self.complete();p=self.stage("archived")/"prefs.bin";p.write_bytes(p.read_bytes()+b"x")
  with self.assertRaisesRegex(ValueError,"snapshot changed"):self.replay()
 def test_replay_wrong_session(self):
  self.complete()
  with self.assertRaisesRegex(ValueError,"integration/session"):
   h.replay(REPO,self.out,udid=str(uuid.uuid4()).upper(),name=self.name,binaries=self.binaries,plugin_sha=self.plugin)
 def test_replay_file_permissions_and_extra(self):
  self.complete();p=self.stage("baseline")/"prefs.bin";p.chmod(0o644)
  with self.assertRaisesRegex(ValueError,"nonprivate"):self.replay()
  p.chmod(0o600);(self.stage("baseline")/"extra").write_bytes(b"x")
  with self.assertRaisesRegex(ValueError,"unexpected raw"):self.replay()
 def test_cleanup_exact_created_device_only(self):
  d=h.DeviceLease();d.issued=True;d.udid=self.udid
  row=dict(name=d.name,udid=d.udid,deviceTypeIdentifier=h.TYPE,state="Shutdown")
  with patch.object(h,"inventory",side_effect=[[(h.RUNTIME,row)],[(h.RUNTIME,row)],[]]),patch.object(h,"command",return_value="") as cmd:
   self.assertTrue(d.cleanup()["cleanupConfirmed"]);cmd.assert_called_once_with([*h.SIM,"delete",d.udid],90)
 def test_cleanup_refuses_other_device_and_unknown_create(self):
  d=h.DeviceLease();d.issued=True;d.udid=self.udid
  row=dict(name="other",udid=d.udid,deviceTypeIdentifier=h.TYPE,state="Shutdown")
  with patch.object(h,"inventory",return_value=[(h.RUNTIME,row)]),patch.object(h,"command") as cmd:
   with self.assertRaisesRegex(ValueError,"unrelated"):d.cleanup()
   cmd.assert_not_called()
  d.udid=None
  with patch.object(h,"inventory",return_value=[]),patch.object(h,"command") as cmd:
   with self.assertRaisesRegex(ValueError,"unknown create"):d.cleanup()
   cmd.assert_not_called()
 def test_native_adapter_exact_generic_host_pins(self):
  n=h.native_class(REPO)
  self.assertEqual(n.__name__,"ArchiveNative")
  with patch.dict(h.PINS,{"ci/knowledge-two-files-host-draft/host.py":"0"*64}):
   with self.assertRaisesRegex(ValueError,"source drift"):h.native_class(REPO)
if __name__=="__main__":unittest.main()
