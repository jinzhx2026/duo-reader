"""Exact current-only source extraction + independent disposable POSIX model."""
import hashlib,sys,tempfile,unittest,uuid
from pathlib import Path
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_current_selected36_and_async_boundaries(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'extract';self.assertEqual(p.stage(REPO,out),p.GENERATED)
   self.assertEqual({x.name for x in out.iterdir()},set(p.GENERATED))
   transfer=(out/'TransferChecks.swift').read_text();key=(out/'IncomingAdmissionKey.swift').read_text();region=(out/'RegionHarness.swift').read_text()
   start=transfer.index('    func download(_ source: BookSource, eligibility:')
   method=transfer[start:transfer.index('\n}\n\n@MainActor final class LiveSyntheticAuthorization',start)]
   self.assertEqual(method.count('eligibility().notice'),6)
   fetch=method.index('try await Self.fetch(source, to: staged)')
   retry=method.index('try await Self.fetch(source, to: staged)',fetch+1)
   move=method.index('try FileManager.default.moveItem(at: staged, to: target)')
   gate='if let notice = eligibility().notice { message = notice; return }'
   self.assertLess(method.index(gate),method.index('busy = true'))
   self.assertIn(gate,method[fetch:retry]);self.assertIn('Task.sleep(for: .seconds(1))',method[fetch:retry])
   self.assertIn(gate,method[retry:move]);self.assertNotIn('await',method[method.rindex(gate,0,move):move])
   self.assertIn('IncomingAdmissionKey.generatedDownload(target)',method[retry:move]);self.assertIn('enqueue(target, source: source, admittedKey: key)',method[move:])
   self.assertIn('try? FileManager.default.removeItem(at: staged)',method)
   self.assertIn('authorizedSourceCountry',region);self.assertIn('SourcePolicy.currentAuthorizedFix(country, authorized: authorized)',region)
   self.assertIn('static func generatedDownload',key)
   self.assertNotIn('URLSession(',transfer);self.assertNotIn('UserDefaults.standard',transfer);self.assertNotIn('CLLocationManager()',transfer)
   for token in ('denied-before-start','denied-after-fetch','restricted-before-retry','healthy-control','permission-invalid transfer never visible/admitted','no second fetch and defer drained once','D06_EXTRACTED_CURRENT_AUTHORIZATION_TRANSFER_BOUNDARIES_OK'):
    self.assertIn(token,transfer)
   with self.assertRaises(ValueError):p.stage(REPO,out)
 def test_independent_disposable_posix_admission_model(self):
  """Independent synthetic model only, not the extracted Swift execution."""
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();payload=b'fixture-no-provider'
   for case in ('before','after','retry','healthy'):
    with self.subTest(case=case):
     incoming=root/case;incoming.mkdir();sentinel=incoming/'unrelated.txt';sentinel.write_bytes(b'keep')
     leaf=str(uuid.uuid4()).upper()+'-download.epub';staged=incoming/('.'+leaf);visible=incoming/leaf
     queued=[];calls=0;authorized=case!='before'
     if authorized:
      calls+=1;staged.write_bytes(payload)
      # Synthetic invalidation while actual disposable leaf exists.
      if case in ('after','retry'):authorized=False
      if authorized:staged.replace(visible);queued.append(visible)
      else:staged.unlink()
     self.assertFalse(staged.exists());self.assertEqual(sentinel.read_bytes(),b'keep')
     self.assertEqual(calls,0 if case=='before' else 1)
     self.assertEqual(queued,[visible] if case=='healthy' else [])
     if case=='healthy':self.assertEqual(visible.read_bytes(),payload)
     else:self.assertFalse(visible.exists())
if __name__=='__main__':unittest.main()
