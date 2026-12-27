"""Exact source, deterministic real POSIX path swap, reversible candidate; no Swift."""
import hashlib,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='a15ab891d5b9b01f6d66bb44ac514f1b3172cc21';TREE='e06138ffc745e3afef2084c8e31e82511e0c3238'
P='DuoReader/CollectionPassages.swift';I='DuoReader/PassageIndex.swift'
PRE='766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9';POST='b55a1e67347b74cdc6babdfa83a26d0243f34900e8a7c69a95565a24dc64ba2e'
TERMS='6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0';TERMS_POST='6de5cbc53992b606535dad9f58045ef967b07f3fbc3b60e87b38153d6637dc36'
F03='37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68';F03_POST='e3c27b10286c4c45d65d678ca5b9176ad8171624f6017d7444ec6781dbfd3894'
PATCHES={'ci/index-lifecycle-draft/index-lifecycle.patch':'25c99913dc8b7f0b3ec9ea2a1e19346da97e5e844431e17ba2d9f88ce2831138','ci/index-terms-integrity-draft/terms-integrity.patch':'3686844a9e22e88659c2b2b496b35430ac2e3575b3ea35b1ce1e4d30aba1a1e1','ci/f03-cold-count-draft/cold-count.patch':'4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2','ci/docx-provenance-draft/provenance.patch':'9d251c8ac7ae28e4ae95743e9431ddee8648162533ab45bcda7cc03420aa852c'}
PINS={'DuoReader/PersonalShelf.swift':'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89','DuoReader/ImportedBook.swift':'b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f','DuoReader/AtlasBookDirectory.swift':'fe96957efa2f8a9d60bf0b54a40f4117357b1174b0b7c9ff7b431c523b7abefc','DuoReader/AtlasTopicCheck.swift':'e7775ca897a87beaea5c40e6de28a2de2b777fe6ba688fc69d1784f3dbb5ba06','DuoReader/CollectionStore.swift':'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d','DuoReader/CitationReview.swift':'11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c','DuoReader/KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1'}
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def blob(p):return git('show',BASE+':'+p)
def sha(b):return hashlib.sha256(b).hexdigest()
def apply(root,raw,reverse=False,check=True):
 args=['git','-C',str(root),'apply','--whitespace=error',*(['--reverse'] if reverse else [])]
 if check:sp.run(args+['--check','-'],input=raw,check=True,capture_output=True)
 return sp.run(args+['-'],input=raw,check=True,capture_output=True)
def setup(root):
 for p in (P,I):
  f=root/p;f.parent.mkdir(exist_ok=True);f.write_bytes(blob(p))
def region(s,a,b):return s.split(a,1)[1].split(b,1)[0]
def wiring(s):
 assert s.count('let bytes = try checkedSnapshot(source, stamp: stamp)')==2
 assert s.count('ImportedBook.openSnapshot(bytes, named: source.file).paragraphs')==2
 assert 'ImportedBook.open(source.file)' not in s and '.mappedIfSafe' not in s
 helper=region(s,'    private func checkedSnapshot','    static func database')
 for token in ('ext == "txt" || ext == "epub"','ext == "epub" ? 128 << 20 : 8 << 20','stamp.size > 0, stamp.size <= Int64(limit)','O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC','fstat(fd, &before) == 0, try Stamp(before) == stamp','try Task.checkCancellation()','n < 0 && errno == EINTR','n <= limit - bytes.count','bytes.append(contentsOf: buffer.prefix(n))','SHA256.hash(data: bytes)','fstat(fd, &after) == 0, try Stamp(after) == stamp','try Stamp(source.file) == stamp','return bytes'):assert token in helper,token
 assert 'docx' not in helper and 'pdf' not in helper
 return helper
class Tests(unittest.TestCase):
 def test_exact_formal_reversible_and_existing_atlas_safe(self):
  self.assertEqual(git('rev-parse',BASE+'^{tree}').decode().strip(),TREE)
  for p,h in {**PINS,**PATCHES}.items():self.assertEqual(sha(blob(p)),h)
  before=blob(P);self.assertEqual(sha(before),PRE)
  self.assertEqual(before.count(b'ImportedBook.open(source.file).paragraphs'),2)
  self.assertIn(b'let bytes = try Data(contentsOf: url)',blob('DuoReader/PersonalShelf.swift'));self.assertIn(b'ImportedBook.openSnapshot(bytes, named: url)',blob('DuoReader/PersonalShelf.swift'))
  parse=blob('DuoReader/ImportedBook.swift');self.assertIn(b'Archive(data: snapshot, accessMode: .read)',parse);self.assertIn(b'let data = try snapshot ?? Data(contentsOf: url)',parse)
  self.assertIn(b'item.file == item.id + ".txt" || item.file == item.id + ".epub"',blob('DuoReader/CollectionStore.swift'))
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);setup(r);patch=(HERE/'same-byte.patch').read_bytes();apply(r,patch)
   after=(r/P).read_bytes();self.assertEqual(sha(after),POST);wiring(after.decode());self.assertEqual((r/I).read_bytes(),blob(I))
   self.assertEqual(region(before.decode(),'    func search(','    func original('),region(after.decode(),'    func search(','    func original('))
   apply(r,patch,True);self.assertEqual((r/P).read_bytes(),before)
 def test_exact_ordered_f03_layers_and_no_other_path_change(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);setup(r)
   for n in tuple(PATCHES)[:2]:apply(r,blob(n))
   terms=(r/P).read_bytes();self.assertEqual(sha(terms),TERMS);sql=(r/I).read_bytes();p=(HERE/'same-byte-after-f03.patch').read_bytes()
   apply(r,p);self.assertEqual(sha((r/P).read_bytes()),TERMS_POST);base_helper=wiring((r/P).read_text());self.assertEqual((r/I).read_bytes(),sql);apply(r,p,True);self.assertEqual((r/P).read_bytes(),terms)
   count=tuple(PATCHES)[2];apply(r,blob(count));f03=(r/P).read_bytes();self.assertEqual(sha(f03),F03);sql=(r/I).read_bytes();apply(r,p)
   result=(r/P).read_bytes();self.assertEqual(sha(result),F03_POST);self.assertEqual(wiring(result.decode()),base_helper);self.assertEqual((r/I).read_bytes(),sql)
   self.assertEqual(region(f03.decode(),'    func search(','    func original('),region(result.decode(),'    func search(','    func original('))
   apply(r,p,True);self.assertEqual((r/P).read_bytes(),f03)
   # The new count layer can also follow the ordered snapshot patch on terms.
   apply(r,blob(count),True);apply(r,p);apply(r,blob(count));self.assertEqual((r/P).read_bytes(),result);self.assertEqual((r/I).read_bytes(),sql)
   apply(r,blob(count),True);apply(r,p,True);self.assertEqual((r/P).read_bytes(),terms)
 def test_real_path_swap_preserves_child_stamp_and_old_wrong_context(self):
  # Actual temporary filesystem operations, deterministic handoff points.
  # Linux POSIX projection of the exact old Swift Stamp fields, not Darwin UI.
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);a=root/'current';b=root/'alternate';parked=root/'parked';a.mkdir();b.mkdir()
   original=b'old context\nexact target\nold ending\n';alternate=b'new context\nexact target\nnew ending\n';self.assertEqual(len(original),len(alternate));self.assertNotEqual(sha(original),sha(alternate))
   name=sha(original)+'.txt';p=a/name;(a/name).write_bytes(original);(b/name).write_bytes(alternate)
   def stamp(p):
    s=p.lstat();return s.st_ino,s.st_size,s.st_ctime_ns
   oldstamp=stamp(p);verified=p.read_bytes();self.assertEqual(sha(verified),sha(original));self.assertEqual(stamp(p),oldstamp)
   a.rename(parked);b.rename(a)
   try:reopened=p.read_bytes();self.assertEqual(reopened,alternate)
   finally:a.rename(b);parked.rename(a)
   self.assertEqual(stamp(p),oldstamp);self.assertEqual(p.read_bytes(),original)
   # Exact old original gate target/selection still matches; wrong neighbor would be returned.
   old_lines=reopened.decode().splitlines();new_lines=verified.decode().splitlines()
   self.assertEqual(old_lines[1],new_lines[1]);self.assertIn('target',old_lines[1]);self.assertNotEqual(old_lines,new_lines)
   self.assertEqual(old_lines[0],'new context');self.assertEqual(new_lines[0],'old context')
   # The same immutable snapshot remains the verified bytes even when the path is swapped.
   fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
   try:
    owned=os.read(fd,len(original)+1);self.assertEqual(sha(owned),sha(original))
    a.rename(parked);b.rename(a)
    try:self.assertEqual(owned,original);self.assertEqual(p.read_bytes(),alternate)
    finally:a.rename(b);parked.rename(a)
   finally:os.close(fd)
   self.assertEqual(stamp(p),oldstamp);self.assertEqual(owned.splitlines(),original.splitlines())
if __name__=='__main__':unittest.main()
