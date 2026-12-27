"""Source-only exact patch, independent deterministic model; optional real Swift host."""
import hashlib,math,os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
BASE='7cc0432a30491c6fe59aeb9cf8df387be2bfc76e';TREE='d2697b9c096d85bc2422db16e26c4bd4f766e40a';PATH='DuoReader/LibraryView.swift'
PRE='34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1';POST='86080b6cce5d7b81350d132da4a3d822828f1eb3842bf1e8f507f828e5291f8d'
PATCH='521c4cc2426f9d803d11c4c99f0f396ecb7cd8deb1e15c9d1d446cf1ed77d5b7'
PINS={'DuoReader/ArchiveCourse.swift':'f750a0535c89b8aa988e48ae415fd161e2e8e27cb2eaca1525263bd0d9efebc1','DuoReader/LibraryCatalog.swift':'1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9'}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def exact(path,h):
 b=git('show',BASE+':'+path);p=REPO/path
 if not(p.is_file() and p.resolve()==p and p.read_bytes()==b==git('show',REF+':'+path) and sha(b)==h):raise ValueError('exact source '+path)
 return b
def reconstruct():
 if not(git('rev-parse','HEAD').decode().strip()==REF and git('rev-parse',BASE+'^{tree}').decode().strip()==TREE):raise ValueError('exact baseline')
 git('merge-base','--is-ancestor',BASE,REF);pre=exact(PATH,PRE)
 for p,h in PINS.items():exact(p,h)
 patch=(HERE/'live-reduction.patch').read_bytes();assert sha(patch)==PATCH
 with tempfile.TemporaryDirectory() as d:
  tmp=Path(d);file=tmp/PATH;file.parent.mkdir();file.write_bytes(pre)
  def apply(*a):return sp.check_output(['git','apply',*a,'-'],input=patch,cwd=tmp,stderr=sp.PIPE,timeout=30)
  assert apply('--numstat').decode().split('\t')[-1].strip()==PATH
  apply('--check','--whitespace=error');apply('--whitespace=error');post=file.read_bytes();assert sha(post)==POST
  apply('-R','--check');apply('-R');assert file.read_bytes()==pre
 return pre.decode(),post.decode()
def policy(post):return 'enum CategoryTurnMotion {'+post.split('enum CategoryTurnMotion {',1)[1].split('enum CategoryStrip {',1)[0]
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.pre,cls.post=reconstruct()
 def test_source_boundary(self):
  a,b=self.pre,self.post
  def block(x,start,end):return x.split(start,1)[1].split(end,1)[0]
  for start,end in (
   ('private func visit(_ target: LibrarySection)','private func stopRotation()'),
   ('private func stopRotation()','private func liveTransit('),
   ('private func zoneButton(','private func shelfLabel('),
   ('enum CategoryStrip {','\n}'),
   ('private var visibleBooks:','private func zoneButton(')):
   self.assertEqual(block(a,start,end),block(b,start,end))
  self.assertEqual(a.count('collection.showFloor('),b.count('collection.showFloor('))
  self.assertEqual(a.count('visit('),b.count('visit('))
  self.assertEqual(a.count('@AppStorage('),b.count('@AppStorage('))
  self.assertIn('reduced ? 1 : Float(date.timeIntervalSince(started) / duration)',policy(b))
  self.assertIn('active == started && selection == target',policy(b))
  settle=block(b,'private func settleCategoryTurn(','private func navigation(')
  self.assertIn('course = course.browsing(target, fraction: 1)',settle);self.assertIn('steering = nil',settle)
  self.assertNotIn('section =',settle);self.assertNotIn('collection.',settle);self.assertNotIn('visit(',settle)
  self.assertIn('guard reduced, reduceMotion, let steering, let section else { return }',b)
  self.assertIn('guard !Task.isCancelled else { return }\n                settleCategoryTurn(steering, target: section)',b)
  self.assertIn('let t = CategoryTurnMotion.fraction(at: date, started: steering, duration: turnDuration, reduced: reduceMotion)',b)
 def test_deterministic_model_not_native(self):
  # Independently reproduce the state boundary, not SwiftUI scheduling or pixels.
  def fraction(elapsed,reduced):return 1 if reduced else elapsed/1.58
  def settle(current,expected,course):
   if current!=expected or current is None:return current,course
   return None,('endpoint',expected[1])
  for target in range(4):
   self.assertAlmostEqual(fraction(.79,False),.5)
   self.assertEqual(fraction(0,True),1)
   self.assertEqual(fraction(.79,True),1)
   self.assertEqual(fraction(1.58,False),1)
   current=(100,target);endpoint=settle(current,current,'old');self.assertEqual(endpoint,(None,('endpoint',target)))
   self.assertEqual(settle(endpoint[0],current,endpoint[1]),endpoint)
   for other in range(4):
    replacement=(101,other);self.assertEqual(settle(replacement,current,'new'),(replacement,'new'))
    if other!=target:self.assertEqual(settle((100,other),current,'new'),((100,other),'new'))
    self.assertEqual(settle(replacement,replacement,'new'),(None,('endpoint',other)))
 def test_optional_real_swift_host(self):
  swift=shutil.which('swiftc')
  if not swift:self.skipTest('swiftc unavailable; exact source and Python only')
  catalog=exact('DuoReader/LibraryCatalog.swift',PINS['DuoReader/LibraryCatalog.swift']).decode()
  m=re.search(r'^enum LibrarySection: Int, CaseIterable \{\n    case literature, geography, astronomy, cartography$',catalog,re.M)
  self.assertIsNotNone(m)
  # Actual full ArchiveCourse and exact policy extraction, only the actual
  # enum declaration/cases extracted (not its unused catalog dependencies).
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'Motion.swift').write_text('import Foundation\n'+m[0]+'\n}\n'+policy(self.post));(p/'ArchiveCourse.swift').write_bytes(exact('DuoReader/ArchiveCourse.swift',PINS['DuoReader/ArchiveCourse.swift']))
   exe=p/'test';sp.run([swift,str(p/'Motion.swift'),str(p/'ArchiveCourse.swift'),str(HERE/'CategoryTurnMotionTests.swift'),'-o',str(exe)],check=True,timeout=120);self.assertEqual(sp.check_output([str(exe)],timeout=30).strip(),b'D03_LIVE_REDUCTION_FOUNDATION_HOST_OK')
if __name__=='__main__':unittest.main()
