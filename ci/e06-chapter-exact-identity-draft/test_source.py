"""Pure candidate source/inverse checks; optional real local Swift clearly separate."""
import hashlib,shutil,subprocess as sp,sys,tempfile,unittest,unicodedata
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
PINS={
 'ci/chapter-suggestions-draft/ChapterSuggestions.swift':'6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715',
 'ci/chapter-suggestions-ui-draft/Tests.swift':'eed27c045399a7f26cf6f7e5beb9df0cc1238b1f4dc963aa333a838c525b92a8',
 'ci/chapter-suggestions-utf16-boundaries-draft/ChapterSuggestionPresentation.swift':'555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8',
 'ci/chapter-suggestions-utf16-boundaries-draft/BoundaryTests.swift':'b2c705d079510152d0f66edc6f30d94c07b66dc1db6af0644b65109adc8d50b7',
}
class Tests(unittest.TestCase):
 def test_exact_one_identity_delta(self):
  for p,h in PINS.items():
   raw=(REPO/p).read_bytes()
   self.assertEqual(hashlib.sha256(raw).hexdigest(),h)
   self.assertEqual(raw,sp.check_output(['git','--no-replace-objects','-C',str(REPO),'show','HEAD:'+p]))
  old=(REPO/next(iter(PINS))).read_text(); new=(HERE/'ChapterSuggestions.swift').read_text()
  a=new.index('\n\n        // Archive path, chapter ID')
  b=new.index('\n    }',a)
  self.assertEqual(new[:a]+new[b:],old)
  addition=new[a:b]
  for field in ('edition','chapter','revision'):
   self.assertEqual(addition.count(f'lhs.{field}.utf8.elementsEqual(rhs.{field}.utf8)'),1)
   self.assertEqual(addition.count(f'hasher.combine(Data({field}.utf8))'),1)
  self.assertIn('static func == (lhs: Self, rhs: Self) -> Bool',addition)
  self.assertIn('func hash(into hasher: inout Hasher)',addition)
 def test_alias_vector_and_fixture_scope(self):
  a='e\u0301';b='é'
  self.assertEqual(unicodedata.normalize('NFC',a),b);self.assertNotEqual(a.encode(),b.encode())
  # Independent Python identity policy projection (not Swift execution).
  text="灯塔。地图。".encode()
  canonical=lambda fields:tuple(unicodedata.normalize("NFC",x) for x in fields)
  exact=lambda fields:tuple(x.encode() for x in fields)
  for n in range(3):
   old=list(("same","same","same"));new=old.copy();old[n]=a;new[n]=b
   self.assertEqual(canonical(old),canonical(new))
   self.assertNotEqual(exact(old),exact(new))
   # Old canonical key can alias a ticket and its original shown/offer;
   # exact source key forces empty evidence before any fresh observation.
   for key,expected in ((canonical,True),(exact,False)):
    bound=(key(old),text);incoming=(key(new),text)
    ticket=(bound,"ticket");shown={0,1,2};offer=(bound,"灯塔。")
    self.assertEqual(ticket[0]==incoming,expected)
    self.assertEqual(offer[0]==incoming,expected)
    current_shown=shown if bound==incoming else set()
    self.assertEqual(bool(current_shown),expected)
  s=(HERE/'ExactIdentityChecks.swift').read_text()
  self.assertIn('Set([old,new]).count == 2',s)
  self.assertIn('!oldEntry.isCurrent',s)
  self.assertIn('!stale.commit(ticket,current:b',s)
  self.assertIn('session.refresh(identity:new',s)
  self.assertIn('precondition(state.rows(b,display:full).isEmpty)',s)
 @unittest.skipUnless(shutil.which('swiftc'),'local Swift unavailable; no actual Swift/UI claim')
 def test_real_swift_if_available(self):
  # Old already-actual fixtures remain historical; execute only new identity
  # fixture here if available, with the exact frozen grapheme adapter.
  with tempfile.TemporaryDirectory() as d:
   binary=Path(d)/'new-identity'
   sp.run(['swiftc',str(HERE/'ChapterSuggestions.swift'),str(REPO/'ci/chapter-suggestions-utf16-boundaries-draft/ChapterSuggestionPresentation.swift'),str(HERE/'ExactIdentityChecks.swift'),'-o',str(binary)],check=True,timeout=180)
   self.assertEqual(sp.check_output([str(binary)],timeout=30).decode().strip(),'E06_CHAPTER_EXACT_IDENTITY_HOST_OK')
if __name__=='__main__':unittest.main()
