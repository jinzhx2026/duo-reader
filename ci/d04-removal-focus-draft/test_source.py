"""Exact source wiring and prior overlay compatibility; no Swift/UI emulation."""
import hashlib,importlib.util,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent;BASE='5b10b7f0379fd83638dfc2634f7be90ba3a787a6';STORE='DuoReader/CollectionStore.swift';PATCH=HERE/'d04-removal-focus.patch';REBASED=HERE/'d04-removal-focus-after-third.patch';os.chdir(REPO)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,p):return sp.check_output(['git','-C',str(REPO),'show',ref+':'+p])
def apply(raw,patch=PATCH):
 with tempfile.TemporaryDirectory() as d:
  root=Path(d).resolve();p=root/STORE;p.parent.mkdir();p.write_bytes(raw)
  sp.run(['git','apply','--check','--whitespace=error',str(patch)],cwd=root,check=True);sp.run(['git','apply','--whitespace=error',str(patch)],cwd=root,check=True)
  return p.read_bytes()
class Offline(unittest.TestCase):
 def test_exact_product_patch(self):
  before=blob(BASE,STORE);self.assertEqual(sha(before),'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d')
  after=apply(before);self.assertEqual(sha(after),'ffeab69667e91dd8ac37d33c6b09890c283958f04b38bd55b4c797d68f4f674a')
  self.assertEqual(sp.check_output(['git','apply','--numstat',str(PATCH)],text=True).split('\t')[-1].strip(),STORE)
 def test_actual_old_removal_branch_and_new_wiring(self):
  before=blob(BASE,STORE).decode();after=apply(before.encode()).decode()
  self.assertIn('let prior = display\n            index = next',before)
  self.assertIn('focus = prior.first(where: { $0.storageKey == removed.storageKey })?.address.section',before)
  self.assertIn('let priorDirectory = directory\n            let priorFloor = floor\n            index = next',after)
  self.assertIn('arrange()\n            focus = nil',after)
  self.assertIn('focus = priorDirectory.removalFocus(for: removed.storageKey, previousFloor: priorFloor,',after)
  self.assertIn('currentFloor: floor, racks: racks)',after)
  method=after.split('    func removalFocus(',1)[1].split('    func lookup(',1)[0]
  for x in ('place.floor == previousFloor','currentFloor == previousFloor','racks.indices.contains(place.rack)','racks[place.rack].groupID == group','return place.book.address.section'):self.assertIn(x,method)
  self.assertIn('cue = "移出 · "',after)
 def test_actual_consumer_visit_not_rewritten(self):
  view=blob(BASE,'DuoReader/LibraryView.swift').decode()
  self.assertIn('if let direction = collection.focus { visit(direction) }',view)
  visit=view.split('    private func visit(_ target: LibrarySection) {',1)[1].split('    private func stopRotation()',1)[0]
  self.assertIn('section = target',visit);self.assertNotIn('racks.indices.contains',visit)
  self.assertIn('return collection.display.enumerated().filter { $0.element.address.section == section }',view)
 def test_exact_third_ordered_overlay_application(self):
  ref=sp.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
  spec=importlib.util.spec_from_file_location('third',REPO/'ci/third-batch-compile-draft/check.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  _,_,overlay,manifest,_,_=m.load(REPO,ref);_,final=overlay.reconstruct(REPO,ref)
  self.assertEqual(len(final),34);self.assertEqual(sha(final[STORE]),manifest['final'][STORE])
  self.assertEqual(sha(final[STORE]),'ba17de731aa3e4dd593497e9d0106c501fd7ced0d38da5d7240ed929b15fb839')
  with self.assertRaises(sp.CalledProcessError):apply(final[STORE]) # frozen prior changes altered context
  post=apply(final[STORE],REBASED);self.assertIn(b'priorDirectory.removalFocus',post);self.assertEqual(sha(post),'cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41')
  helper=lambda raw:raw.split(b'    func removalFocus(',1)[1].split(b'    func lookup(',1)[0]
  self.assertEqual(helper(post),helper(apply(blob(BASE,STORE))))
  print('D04_OVERLAY_PRE',sha(final[STORE]));print('D04_OVERLAY_POST',sha(post))
if __name__=='__main__':unittest.main()
