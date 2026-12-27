"""Source-proven actual old/candidate route tests; no actual audio/native calls."""
import copy,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=c.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m,cls.initial,cls.final,cls.before,cls.fixture=c.load(REPO,REF)
 def test_exact_actual_prior36_and_new_single_path(self):
  self.assertEqual(self.m['previousMapSHA'],'29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f')
  self.assertEqual(self.m['newMapSHA'],'b97368ca8f51d6534dc6a5f0ed883678e5b1bc4200e9056db887867d27b3c15e')
  self.assertEqual({n for n in self.m['previousMap'] if self.m['previousMap'][n]!=self.m['newMap'][n]},{'DuoReader/ParallelReading.swift'})
  self.assertEqual(c.sha(self.before),self.m['previousMap']['DuoReader/ParallelReading.swift'])
  self.assertEqual(c.sha(self.final['DuoReader/ParallelReading.swift']),self.m['newMap']['DuoReader/ParallelReading.swift'])
 def test_actual_source_gate_and_view_lifecycle(self):
  new=self.final['DuoReader/ParallelReading.swift'];c.wiring(self.before,new,self.m)
  # Coherent source-looking alternatives still fail the explicit wiring checks.
  for a,b in ((b'readyForMedia(track)\n    }',b'audio.start(track.audio, speed: 1)\n    }'),(b'mediaIntent.cancel()\n        volumeObservation?.invalidate()',b'volumeObservation?.invalidate()\n        mediaIntent.cancel()'),(b'self.readyForMedia(selected)',b'self.startAudio(selected)'),(b'.onDisappear { endComparison(); player.pause() }',b'.onDisappear { endComparison() }')):
   self.assertIn(a,new)
   with self.assertRaises((ValueError,IndexError)):c.wiring(self.before,new.replace(a,b,1),self.m)
 def test_actual_source_bytes_unchanged_other_audio_paths(self):
  self.assertEqual(c.sha(self.final['DuoReader/ListeningIntent.swift']),self.m['listeningIntentSHA'])
  self.assertIn(b'volume.consume(ticket, volume: level, playing: playing)',self.fixture)
  self.assertEqual(c.sha(self.final['DuoReader/StudioPlayer.swift']),self.m['studioSHA'])
  self.assertIn(b'previous: savedTime, reset: reset',self.final['DuoReader/StudioPlayer.swift'])
  self.assertIn(b'guard player === source else { return }',self.final['DuoReader/StudioPlayer.swift'])
 def test_wrong_package_input(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td).resolve()/'policy.patch';p.write_bytes((c.HERE/c.PATCH).read_bytes()+b'\n')
   with self.assertRaises(ValueError):c.bytes_exact(p,self.m['patchSHA'])
 @unittest.skipUnless(shutil.which('swiftc'),'Swift compiler unavailable; pure new fixture not run')
 def test_new_pure_swift_direct_track_fixture(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'ListeningIntent.swift';p.write_bytes(self.final['DuoReader/ListeningIntent.swift']);f=root/'Fixture.swift';f.write_bytes(self.fixture);out=root/'fixture'
   sp.run([shutil.which('swiftc'),'-swift-version','5',str(p),str(f),'-o',str(out)],check=True,timeout=120)
   result=sp.check_output([str(out)],timeout=30,text=True).strip()
   self.assertEqual(result,'PARALLEL_MEDIA_ADMISSION_HOST_OK')
if __name__=='__main__':unittest.main()
