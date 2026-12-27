"""Frozen source/fixture interface audit only; no Darwin compiler or native host."""
import hashlib,subprocess as sp,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();ADAPTER=Path(sys.argv.pop(1)).resolve()
FREEZE='953fba5e9af4a768ce534b425882782e0fc56a31';TREE='c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac'
PIN='6391bbc10188e37d05d9d2193e42814adafdc86d9ba0f0c27463e56757647dbd'
ADAPTER_PIN='9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb'
PATCHES={'same-byte.patch':'6db808aa0ba3d2866125ea9d504c0575cb255c59bc7dffa3972f5ec328d418d8','same-byte-after-f03.patch':'601d7abb9a322cdd29c0428116813364a689b6369d3987aed5c258ad76f603f2'}
def sha(x):return hashlib.sha256(x).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def region(s,a,b):return s.split(a,1)[1].split(b,1)[0]
class Tests(unittest.TestCase):
 def test_frozen_actual_candidate_contract(self):
  self.assertEqual(git('rev-parse',FREEZE+'^{tree}').decode().strip(),TREE)
  git('merge-base','--is-ancestor',FREEZE,'HEAD')
  for name,pin in PATCHES.items():
   raw=git('show',FREEZE+':ci/f02-same-byte-snapshot-draft/'+name);self.assertEqual(sha(raw),pin)
   s=raw.decode()
   self.assertEqual(s.count('+                    let paragraphs = try ImportedBook.openSnapshot(bytes, named: source.file).paragraphs'),1)
   self.assertEqual(s.count('+        let lines = try ImportedBook.openSnapshot(bytes, named: source.file).paragraphs'),1)
   for token in ('O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC','stamp.size > 0, stamp.size <= Int64(limit)','ext == "epub" ? 128 << 20 : 8 << 20','bytes.append(contentsOf: buffer.prefix(n))','try Stamp(after) == stamp','try Stamp(source.file) == stamp'):
    self.assertIn(token,s)
 def test_exact_shared_adapter_boundary(self):
  raw=ADAPTER.read_bytes();self.assertEqual(sha(raw),ADAPTER_PIN);s=raw.decode()
  legacy=region(s,'static func open(_ url: URL)','static func openSnapshot')
  self.assertLess(legacy.index('legacyObserver?(url)'),legacy.index('String(contentsOf: url'))
  self.assertLess(legacy.index('String(contentsOf: url'),legacy.index('legacyAfterRead?(url)'))
  owned=s.split('static func openSnapshot',1)[1]
  self.assertLess(owned.index('snapshotAttempts[url.path'),owned.index('guard url.isFileURL'))
  self.assertLess(owned.index('snapshotObserver?(bytes, url)'),owned.index('String(data: bytes'))
  self.assertLess(owned.index('String(data: bytes'),owned.index('snapshotAfterRead?(bytes, url)'))
  self.assertNotIn('Data(contentsOf:',owned);self.assertNotIn('String(contentsOf:',owned)
 def test_companion_narrow_interface_no_native_or_product_change(self):
  raw=(HERE/'F02SnapshotSwapCheck.swift').read_bytes();self.assertEqual(sha(raw),PIN);s=raw.decode()
  for token in ('try F02SnapshotSwapCheck.rename(current, parked)','try F02SnapshotSwapCheck.rename(alternate, current)','try F02SnapshotSwapCheck.rename(current, alternate)','try F02SnapshotSwapCheck.rename(parked, current)','st == originalStamp && old == original','stamp == alternateStamp','snapshotAfterRead = { bytes, url in try swap.end','legacyAfterRead = { url in try swap.end','snapshotInputs(swap.file) == [swap.original, swap.original]','snapshotAttemptCount(source.file) == 0','(128 << 20) + 1','(8 << 20) + 1','Darwin.mkfifo','parent.pathComponents.starts(with: base.pathComponents)','try await worker.original','F02_EXACT_LEGACY_WORKER_WRONG_CONTEXT_OBSERVED','F02_ACTUAL_WORKER_VERIFIED_SNAPSHOT_SWAP_OK','#if F02_SNAPSHOT_MAIN'):
   self.assertIn(token,s)
  self.assertNotIn('Task.detached',s);self.assertNotIn('UserDefaults',s);self.assertNotIn('XCUIApplication',s)
  self.assertEqual(s.count('static func legacyCounterexample'),1)
if __name__=='__main__':unittest.main()
