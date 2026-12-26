"""Exact lifecycle/sender/wrapper integration with mocked native boundary only."""
import hashlib,json,subprocess,sys,tempfile,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import lifecycle as l
import structural as s
import run as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
FOLDER='ci/archive-live-integrated-v4-draft'
OLD='ci/archive-live-lifecycle-draft/lifecycle.py'
OLD_SHA='9affe0f2d0c6208b9134405678aacb6ba8654eecfe7608ef8855cefb94295d9e'
NEW_SHA='425fb85b925da291c8d13d4c6e3fb11d83acc58a01ff6aa86eeccab70f04d862'
OLD_V4='5845b7b7cf7408076b93140f4bf38391739ab28bc5d1bcd497ed8e5a75e20e62'
OLD_WRAPPER='694653ea203d83371594192f88b9f20cb407d02733a94b7505bab53b73d93422'
def sha(b):return hashlib.sha256(b).hexdigest()
class BuildSentinel(RuntimeError):pass
class Tests(unittest.TestCase):
 def test_exact_source_only_delta_and_paths(self):
  old=(REPO/OLD).read_bytes();new=(HERE/'lifecycle.py').read_bytes()
  self.assertEqual(sha(old),OLD_SHA);self.assertEqual(sha(new),NEW_SHA)
  a=b'def event(name,**kw):events.append(dict(event=name,epoch=time.time(),**kw))'
  b=b'def event(kind,**kw):events.append(dict(event=kind,epoch=time.time(),**kw))'
  self.assertEqual(old.count(a),1);self.assertEqual(new,old.replace(a,b))
  structural=(HERE/'structural.py').read_bytes();wrapper=(HERE/'run.py').read_bytes()
  # Positive evaluator and exact case/device tree checks are byte-identical
  # to independently reviewed V4; only failure binding and final absence
  # guards changed elsewhere in sender.
  for a,b,digest in ((b'def actual_tests(', b'def evaluate(', '4266a9cb83dca88a27269c277ed0b129693d2d0587d1b2d5028401291a9f89c7'),(b'def evaluate(', b'def partial_state(', 'c49fa54167c5f539690c2c3a9dd20273a9930cb8bb3e9f5b1dde3c37e5eade67'),):
   self.assertEqual(sha(structural[structural.index(a):structural.index(b)]),digest)
  reverted=wrapper.replace((FOLDER+'/lifecycle.py').encode(),OLD.encode()).replace(NEW_SHA.encode(),OLD_SHA.encode()).replace((FOLDER+'/structural.py').encode(),b'ci/archive-live-structural-v4-draft/structural.py').replace(sha(structural).encode(),OLD_V4.encode())
  self.assertEqual(sha(reverted),OLD_WRAPPER)
  self.assertEqual(s.PINS[FOLDER+'/lifecycle.py'],NEW_SHA);self.assertNotIn(OLD,s.PINS)
  self.assertEqual(r.PINS[FOLDER+'/lifecycle.py'],NEW_SHA);self.assertEqual(r.PINS[FOLDER+'/structural.py'],sha(structural));self.assertNotIn(OLD,r.PINS)
  h,receiver_lifecycle,p,o=s.modules(REPO)
  self.assertEqual(Path(receiver_lifecycle.__file__),REPO/FOLDER/'lifecycle.py')
  self.assertEqual(r.load(REPO,FOLDER+'/structural.py').VERSION,'D10-ARCHIVE-4')
  self.assertEqual(r.load(REPO,FOLDER+'/lifecycle.py').CASE,l.CASE)
 def test_exact_prepared_source_manifest_parity(self):
  old=types.ModuleType('old_lifecycle');old.__file__=str(REPO/OLD)
  exec(compile((REPO/OLD).read_bytes(),old.__file__,'exec'),old.__dict__)
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp).resolve();a=root/'old';b=root/'new'
   self.assertEqual(old.prepare(REPO,a),l.prepare(REPO,b))
 def test_wrapper_actual_corrected_lifecycle_reaches_build_and_records_failure(self):
  newlife=r.load(REPO,FOLDER+'/lifecycle.py');sender=r.load(REPO,FOLDER+'/structural.py')
  u=str(uuid.uuid4()).upper();name='DuoArchive-'+str(uuid.uuid4())
  class Lease:
   def __init__(self):self.udid=None;self.name=name
   def create(self):self.udid=u;return u
   def cleanup(self):return dict(cleanupConfirmed=True,created=True,udid=u)
  def store(root,path,raw,limit):
   self.assertTrue(path.is_relative_to(root));self.assertLessEqual(len(raw),limit)
   with path.open('xb') as f:f.write(raw)
   path.chmod(0o600)
  h=types.SimpleNamespace(DeviceLease=Lease,store=store,canonical=lambda x:json.dumps(x,sort_keys=True).encode())
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp).resolve();scratch=root/'scratch';scratch.mkdir(mode=0o700);transfer=root/'transfer';transfer.mkdir(mode=0o700);age=root/'age';age.write_text('not actual age');cipher=transfer/'object.age'
   def mockseal(repo,out,cipher,run,commit,**kw):
    self.assertTrue(kw['native_failed'])
    d=s.validate_failure_diagnostic((out/s.FAILURE_FILE).read_bytes())
    self.assertEqual(d['phase'],'native-lifecycle-exception')
    self.assertEqual(d['lifecycle']['lastEvent'],'created')
    self.assertEqual(d['lifecycle']['eventCount'],1)
    self.assertTrue(d['cleanup']['cleanupConfirmed'])
    self.assertTrue(d['exceptions'][0]['errorType']['text'].endswith('.BuildSentinel'))
    self.assertTrue((out/'build.log').is_file())
    cipher.write_bytes(b'age-encryption.org/v1\n-> X25519synthetic-only');cipher.chmod(0o600);return 'fail'
   commit=subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
   with patch.object(newlife.platform,'system',return_value='Darwin'),patch.object(newlife.platform,'machine',return_value='arm64'),patch.object(newlife,'command',side_effect=['Xcode 27.3\nBuild version 27C47','27.3']),patch.object(newlife,'module',return_value=h),patch.object(newlife,'prepare',return_value={'syntheticManifest':True}),patch.object(newlife.sp,'run',side_effect=BuildSentinel('mock first build reached')) as build_call,patch.object(r.subprocess,'check_output',return_value=commit+'\n'),patch.object(sender,'seal',side_effect=mockseal),patch.object(r,'load',side_effect=[newlife,sender]):
    self.assertEqual(r.run(REPO,scratch,cipher,age,'1',commit),1)
    build_call.assert_called_once()
   self.assertTrue(cipher.is_file())
if __name__=='__main__':unittest.main(verbosity=2)
