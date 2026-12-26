"""Exact baseline/candidate diagnostic cut reproduction using mocked native calls only."""
import contextlib,hashlib,json,subprocess,sys,tempfile,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
REPO=Path(sys.argv.pop(1)).resolve();BASE='0e410406aa3b8551312cddfd6262a6a0a6ec976f';PATH='ci/archive-live-lifecycle-draft/lifecycle.py'
BASE_SHA='9affe0f2d0c6208b9134405678aacb6ba8654eecfe7608ef8855cefb94295d9e'
def module(raw,filename):
    m=types.ModuleType('creation_cut');m.__file__=str(filename);exec(compile(raw,str(filename),'exec'),m.__dict__);return m
class BuildSentinel(RuntimeError):pass
class Offline(unittest.TestCase):
 def exercise(self,src,old):
  l=module(src,REPO/PATH);u=str(uuid.uuid4()).upper();name='DuoArchive-'+str(uuid.uuid4())
  class Lease:
   def __init__(self):self.udid=None;self.name=name
   def create(self):self.udid=u;return u
   def cleanup(self):return dict(cleanupConfirmed=True,created=True,udid=self.udid)
  def store(root,path,raw,limit):
   assert path.is_relative_to(root) and len(raw)<=limit
   with path.open('xb') as f:f.write(raw)
  h=types.SimpleNamespace(DeviceLease=Lease,store=store,canonical=lambda x:json.dumps(x,sort_keys=True).encode())
  with tempfile.TemporaryDirectory() as d:
   t=Path(d).resolve();out=t/'out';build=t/'build';manifest={'syntheticSourceManifest':127}
   with patch.object(l.platform,'system',return_value='Darwin'),patch.object(l.platform,'machine',return_value='arm64'),patch.object(l,'command',side_effect=['Xcode 27.3\nBuild version 27C47','27.3']),patch.object(l,'module',return_value=h),patch.object(l,'prepare',return_value=manifest),patch.object(l.sp,'run',side_effect=BuildSentinel('mock build reached')) as build_call:
    if old:
     with self.assertRaisesRegex(TypeError,"multiple values for argument 'name'"):l.diagnostic(REPO,build,out)
     build_call.assert_not_called()
    else:
     with self.assertRaisesRegex(BuildSentinel,'mock build reached'):l.diagnostic(REPO,build,out)
     build_call.assert_called_once()
   life=json.loads((out/'lifecycle.json').read_bytes());clean=json.loads((out/'cleanup.json').read_bytes())
   self.assertEqual(json.loads((out/'source-manifest.json').read_bytes()),manifest);self.assertEqual(life['udid'],u);self.assertFalse(life['diagnosticCompleted']);self.assertEqual(clean,dict(cleanupConfirmed=True,created=True,udid=u,name=name))
   if old:
    self.assertEqual(life['events'],[]);self.assertFalse((out/'build.log').exists())
   else:
    self.assertEqual(len(life['events']),1);e=life['events'][0];self.assertEqual({k:v for k,v in e.items() if k!='epoch'},dict(event='created',name=name,udid=u));self.assertTrue((out/'build.log').exists())
 def test_exact_baseline_matches_observed_cut(self):
  raw=subprocess.check_output(['git','-C',str(REPO),'show',BASE+':'+PATH]);self.assertEqual(hashlib.sha256(raw).hexdigest(),BASE_SHA);self.exercise(raw,True)
 def test_candidate_reaches_build_after_verified_created_event(self):
  raw=(Path(__file__).resolve().parent/'lifecycle.py').read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'425fb85b925da291c8d13d4c6e3fb11d83acc58a01ff6aa86eeccab70f04d862')
  old=subprocess.check_output(['git','-C',str(REPO),'show',BASE+':'+PATH])
  self.assertEqual(raw,old.replace(b'def event(name,**kw):events.append(dict(event=name,epoch=time.time(),**kw))',b'def event(kind,**kw):events.append(dict(event=kind,epoch=time.time(),**kw))'))
  self.exercise(raw,False)
if __name__=='__main__':unittest.main()
