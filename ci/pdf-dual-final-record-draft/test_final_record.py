"""Use exact pinned repo fixture and original collector; run synthetic tests only."""
import hashlib, importlib, json, os, plistlib, subprocess, sys, tempfile, unittest
from pathlib import Path
import final_record
REPO=Path(sys.argv.pop(1)).resolve(strict=True)
HEAD="4723c5f0ddc4926ee19943c4a4f91606c5acd72d"
PINNED={
"ci/pdf-dual-d09/pdf_dual_d09.py":"dc960ea759a212d15508c92874bc714d566eb83eabb26cf169d22a37c8195ca5",
"ci/pdf-dual-d09/test_pdf_dual_d09.py":"17dd5a07ba2ab02d68dc601897e60f79fd45a50232f477e44b79b2b94c3f01a4",
"DuoReader/PDFVolume.swift":"8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3",
"DuoReader/ReadingRecord.swift":"40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061",
"DuoReader/CollectionStore.swift":"3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d",
}
def git(*args):
 return subprocess.check_output(["git","--no-replace-objects","-C",str(REPO),*args],timeout=60)
assert git("rev-parse","HEAD").decode().strip()==HEAD
assert not git("status","--porcelain","--untracked-files=all")
for path,sha in PINNED.items():
 raw=git("show",HEAD+":"+path);assert hashlib.sha256(raw).hexdigest()==sha and raw==(REPO/path).read_bytes()
os.chdir(REPO);sys.path.insert(0,str(REPO/"ci/pdf-dual-d09"))
dual=importlib.import_module("pdf_dual_d09")
base=importlib.import_module("test_pdf_dual_d09")
class Cases(unittest.TestCase):
 def setUp(self):
  self.old=base.TwoBooks();self.old.setUp();self.addCleanup(self.old.doCleanups)
  self.p=self.old.prefs
  self.a="owned."+final_record.A;self.b="owned."+final_record.B
  self.state=plistlib.loads(self.p.read_bytes())
  self.state[self.a]=self.record(2,[2,0,1]);self.state[self.b]=self.record(1,[1,0])
  self.state["general-preference"]=True
  self.write()
 def record(self,page,visited,**extra):
  return json.dumps(dict(page=page,visited=visited,bookmarks=[],**extra)).encode()
 def write(self,fmt=plistlib.FMT_XML):self.p.write_bytes(plistlib.dumps(self.state,fmt=fmt))
 def verify(self):return final_record.verify(self.old.data,dual)
 def reject(self):
  self.assertTrue(all(self.old.checks().values()))
  with self.assertRaises((ValueError,TypeError,KeyError)):self.verify()
 def test_xml_and_binary(self):
  self.assertEqual(self.verify(),hashlib.sha256(self.p.read_bytes()).hexdigest())
  self.write(plistlib.FMT_BINARY);self.assertEqual(self.verify(),hashlib.sha256(self.p.read_bytes()).hexdigest())
 def test_duplicate_xml_anchor(self):
  old=self.p.read_bytes()
  other=plistlib.dumps({self.a+".pdf-v1":json.dumps(dict(page=0,reflow=True,points=16)).encode()})
  pair=other.split(b"<dict>",1)[1].split(b"</dict>",1)[0]
  self.p.write_bytes(old.replace(b"<dict>",b"<dict>"+pair,1));self.reject()
 def test_third_old_pdf_anchor(self):
  self.state["owned."+"f"*64+".pdf-v1"]=self.state[self.a+".pdf-v1"]
  self.write();self.reject()
 def test_third_old_record(self):
  self.state["owned."+"f"*64]=self.state[self.a]
  self.write();self.reject()
 def test_missing_reading_record(self):
  del self.state[self.a];self.write();self.reject()
 def test_swap_non_pdf_records(self):
  self.state[self.a],self.state[self.b]=self.state[self.b],self.state[self.a];self.write();self.reject()
 def test_stale_page(self):
  self.state[self.a]=self.record(0,[0,1,2]);self.write();self.reject()
 def test_missing_scan_visit(self):
  self.state[self.a]=self.record(2,[0,2]);self.write();self.reject()
 def test_cross_book_visit(self):
  self.state[self.b]=self.record(1,[0,1,2]);self.write();self.reject()
 def test_duplicate_visit(self):
  self.state[self.a]=self.record(2,[0,1,2,2]);self.write();self.reject()
 def test_boolean_visit(self):
  self.state[self.b]=self.record(1,[0,True]);self.write();self.reject()
 def test_note_residue(self):
  self.state[self.a]=self.record(2,[0,1,2],annotations={"0":{"text":"unexpected"}});self.write();self.reject()
 def test_duplicate_reading_json_key(self):
  self.state[self.a]=b'{"page":0,"page":2,"visited":[0,1,2],"bookmarks":[]}'
  self.write();self.reject()
 def test_preference_changes_during_legacy_check(self):
  old=dual.library
  def drift(data,fixtures):
   flags=old(data,fixtures)
   self.state["general-preference"]=False
   self.write()
   return flags
  dual.library=drift
  try:
   with self.assertRaises(ValueError):self.verify()
  finally:dual.library=old
 def test_existing_gate_preserved(self):
  self.old.marker.write_bytes(b"\x01")
  with self.assertRaises(ValueError):self.verify()
if __name__=="__main__":unittest.main()
