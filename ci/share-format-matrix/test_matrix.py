import hashlib,json, tempfile, unittest
from pathlib import Path
import matrix as m

class MatrixTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.group=self.base/"group";self.group.mkdir()
        self.inbox=self.group/"BookInbox";self.inbox.mkdir()
        self.data=self.base/"data"
        self.root=self.data/"Library/Application Support/Collection";self.root.mkdir(parents=True)
        (self.data/"tmp").mkdir()
    def final(self,route,fmt):
        spec=m.SPECS[fmt]
        path=self.root/(spec.digest+"."+fmt)
        path.write_bytes(m.fixture(fmt))
        row=dict(id=spec.digest,title=spec.title,author=spec.author,file=path.name,source=None,manual=False)
        (self.root/"index.json").write_text(json.dumps({"volumes":[row]}))
        marker=self.group/m.TYPE_MARK if route=="share" else self.data/"tmp"/m.OPEN_MARK
        marker.write_text(spec.identifiers[0])
        pre={"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":spec.identifiers[0]} if route=="share" else {"initial_group_empty":True}
        return path,row,marker,pre
    def test_all_exact_fixtures_and_native_case_ids(self):
        self.assertEqual(len(set(m.case(route,fmt) for fmt in m.SPECS for route in m.smoke.CASES)),8)
        for fmt,spec in m.SPECS.items():
            self.assertEqual(hashlib.sha256(m.fixture(fmt)).hexdigest(),spec.digest)
            self.assertTrue(spec.filename.endswith("."+fmt))
            self.assertIn("read",m.marks("share",fmt))
        m.verify_inputs()
    def test_real_share_prelaunch_and_wrong_type(self):
        for fmt,spec in m.SPECS.items():
            marker=self.group/m.TYPE_MARK
            marker.write_text(spec.identifiers[0])
            item=self.inbox/("uuid-"+spec.filename)
            item.write_bytes(m.fixture(fmt))
            self.assertEqual(m.precheck("share",fmt,self.group)["identifier"],spec.identifiers[0])
            marker.write_text("public.data")
            with self.assertRaises(RuntimeError):m.precheck("share",fmt,self.group)
            marker.write_text(spec.identifiers[0]);item.write_bytes(b"wrong")
            with self.assertRaises(RuntimeError):m.precheck("share",fmt,self.group)
            item.unlink();marker.unlink()
    def test_open_prelaunch_rejects_share_trace(self):
        self.assertEqual(m.precheck("open","epub",self.group),{"initial_group_empty":True})
        (self.group/m.TYPE_MARK).write_text("org.idpf.epub-container")
        with self.assertRaises(RuntimeError):m.precheck("open","epub",self.group)
    def test_exact_final_metadata_and_bytes(self):
        for route in ("share","open"):
            for fmt,spec in m.SPECS.items():
                path,row,marker,pre=self.final(route,fmt)
                m.contract(m.flags(route,fmt,self.data,self.group,pre))
                for field,value in (("title","wrong"),("author","wrong"),("source",{"site":"unexpected"}),("manual",0)):
                    bad=dict(row);bad[field]=value
                    (self.root/"index.json").write_text(json.dumps({"volumes":[bad]}))
                    self.assertFalse(m.flags(route,fmt,self.data,self.group,pre)["catalog"])
                (self.root/"index.json").write_text(json.dumps({"volumes":[row]}))
                path.write_bytes(b"wrong")
                self.assertFalse(m.flags(route,fmt,self.data,self.group,pre)["archive_bytes"])
                path.unlink();marker.unlink()
    def test_final_extra_archive_and_type_mismatch(self):
        _,_,marker,pre=self.final("share","txt")
        marker.write_text("public.utf8-plain-text") # valid but not same as pre
        self.assertFalse(m.flags("share","txt",self.data,self.group,pre)["native_type"])
        marker.write_text("public.plain-text")
        (self.root/(("a"*64)+".data")).write_bytes(b"extra archive")
        self.assertFalse(m.flags("share","txt",self.data,self.group,pre)["archive_single"])
    def test_no_generic_or_cross_route_marker(self):
        _,_,marker,pre=self.final("open","docx")
        marker.write_text("public.file-url")
        self.assertFalse(m.flags("open","docx",self.data,self.group,pre)["native_type"])
        marker.write_text(m.SPECS["docx"].identifiers[0])
        (self.group/m.TYPE_MARK).write_text(m.SPECS["docx"].identifiers[0])
        self.assertFalse(m.flags("open","docx",self.data,self.group,pre)["native_type"])
    def test_exact_boolean_contract(self):
        _,_,_,pre=self.final("open","pdf")
        result=m.flags("open","pdf",self.data,self.group,pre)
        m.contract(result)
        for bad in (dict(result,extra=True),dict(result,native_type=1),dict(result,group_drained=False)):
            with self.assertRaises(RuntimeError):m.contract(bad)
if __name__=="__main__":unittest.main()
