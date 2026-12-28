import hashlib
from pathlib import Path
import tempfile, unittest, os
import postbuild
import sys, subprocess, types
REPO=Path(sys.argv.pop(1)).resolve(strict=True)
HEAD="20bddffb0c16ac467b024e99afc4627a7adc2e8c"
def git(*args):
 return subprocess.check_output(["git","--no-replace-objects","-C",str(REPO),*args],timeout=60)
def pinned(name,path,sha):
 raw=git("show",HEAD+":"+path)
 assert hashlib.sha256(raw).hexdigest()==sha
 module=types.ModuleType(name)
 exec(compile(raw,path,"exec"),module.__dict__)
 return module
prebuild=pinned("prebuild","ci/e02-prebuild-source-list-draft/prebuild.py","555f6ce84dcc86be43beeb45e609c2c7db9acbebfdf2567502e7093aa8dbef15")
old_compile=pinned("old_compile","ci/e02-unsigned-app-share-compile-draft/compile.py","297769eda60e168f90e7bb322883b14443833712f0d61ce4c7a61ec85c63d357")
listing=git("ls-tree","-r","-z",prebuild.BASE,"--","DuoReader","Config","Share","DuoReaderUITests")
paths=[]
for item in listing.split(b"\0"):
 if not item:continue
 meta,name=item.split(b"\t");mode,kind,oid=meta.split()
 assert mode==b"100644" and kind==b"blob"
 paths.append(name.decode())
assert len(paths)==len(set(paths))
W=prebuild.expected(paths)
class Cases(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.d=Path(self.tmp.name).resolve();self.root=self.d/"variant";self.derived=self.d/"derived"
  self.files={}
  for source in set().union(*W.values()):
   p=self.root/source;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("synthetic")
  for t in postbuild.TARGETS:
   f=self.derived/f"Build/Intermediates.noindex/Fixture/{t}.build/Objects-normal/arm64/{t}.SwiftFileList"
   f.parent.mkdir(parents=True);self.files[t]=f;self.set_rows(t,sorted(str(self.root/n) for n in W[t]))
  for name in ("DuoReader","PlugIns/BookShare.appex/BookShare"):
   p=self.derived/"Build/Products/Debug-iphonesimulator/DuoReader.app"/name
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"synthetic")
 def tearDown(self): self.tmp.cleanup()
 def set_rows(self,t,rs):self.files[t].write_text("\n".join(rs)+"\n")
 def verify(self):return postbuild.verify(self.root,self.derived,W)
 def reject(self):
  with self.assertRaises((ValueError,OSError)):self.verify()
 def test_positive(self):self.assertEqual({k:v[0] for k,v in self.verify().items()},{"DuoReader":73,"BookShare":2})
 def test_old_minimal_pass(self):
  self.set_rows("DuoReader",[str(self.root/"DuoReader/SpreadReader.swift")]);self.set_rows("BookShare",[str(self.root/"Share/ShareViewController.swift")])
  self.assertEqual(len(old_compile.audit(self.derived,self.root)),2);self.reject()
 def test_duplicate(self):
  with self.files["DuoReader"].open("a") as f:f.write(str(self.root/"Config/Inbox.swift")+"\n")
  self.assertEqual(len(old_compile.audit(self.derived,self.root)),2);self.reject()
 def test_unknown_extra(self):
  p=self.d/"Extra.swift";p.write_text("synthetic");self.files["DuoReader"].write_text(self.files["DuoReader"].read_text()+str(p)+"\n");self.reject()
 def test_no_shared_inbox(self):
  self.set_rows("BookShare",[str(self.root/"Share/ShareViewController.swift")]);self.reject()
 def test_share_cross(self):
  self.files["BookShare"].write_text(self.files["BookShare"].read_text()+str(self.root/"DuoReader/SpreadReader.swift")+"\n");self.reject()
 def test_dotdot(self):
  p=self.files["DuoReader"];p.write_text(p.read_text().replace("/DuoReader/SpreadReader.swift","/DuoReader/../DuoReader/SpreadReader.swift"));self.reject()
 def test_source_alias(self):
  p=self.root/"DuoReader/SpreadReader.swift";p.unlink();p.symlink_to(self.root/"Config/Inbox.swift");self.reject()
 def test_list_alias(self):
  p=self.files["DuoReader"];q=self.d/"alias";p.rename(q);p.symlink_to(q);self.reject()
 def test_other_arch(self):
  p=self.files["DuoReader"];q=p.parent.parent/"x86_64"/p.name;q.parent.mkdir();p.rename(q);self.reject()
 def test_multiple(self):
  p=self.files["DuoReader"];q=p.parent.parent/"x86_64"/p.name;q.parent.mkdir();q.write_bytes(p.read_bytes());self.reject()
 def test_ui_test_list(self):
  p=self.derived/"Build/Intermediates.noindex/Fixture/DuoReaderUITests.build/Objects-normal/arm64/DuoReaderUITests.SwiftFileList"
  p.parent.mkdir(parents=True);p.write_text("unexpected\n");self.reject()
if __name__=="__main__":unittest.main()
