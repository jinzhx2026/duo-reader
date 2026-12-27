import contextlib,importlib.util,io,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
REF="1662ee20e35bc03721dc27bbd06455ea302f0dda";UID="12345678-1234-1234-1234-123456789ABC"
class Test(unittest.TestCase):
 def test_actual_dispatch_and_marker(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(r)],check=True);sp.run(["git","-C",str(r),"checkout","-q","--detach",REF],check=True)
   dest=r/"ci/e02-ordinary-build-ref-draft";dest.mkdir();p=dest/"adapter.py";p.write_bytes((HERE/"adapter.py").read_bytes())
   s=importlib.util.spec_from_file_location("ref_adapter",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
   m.freeze(REF)
   parent=sp.check_output(["git","-C",str(r),"rev-parse",REF+"^"],text=True).strip()
   with self.assertRaisesRegex(ValueError,"exact checked-out activation commit"):m.freeze(parent)
   with self.assertRaisesRegex(ValueError,"exact E02 activation ref"):m.old.verify_freeze(UID)
   for name in ("run.sh","seal.sh"):
    raw=m.shell(name);self.assertEqual(raw,m.old.derived_shell(name).replace(m.OLD.encode(),(m.DIR+"/adapter.py").encode()));sp.run(["bash","-n"],input=raw,check=True)
   out=Path(tmp)/"proof";out.mkdir();created=dict(uuid=UID.lower(),runtime=m.old.a.h.RUNTIME,experiment=m.old.a.h.EXPERIMENT);(out/"created.json").write_text(json.dumps(created))
   with patch.object(m.old.a,"OUT",out),patch.object(m.old.a,"build") as called,patch.dict(os.environ,PHONE_UDID=UID):
    with contextlib.redirect_stdout(io.StringIO()) as log:m.build(UID)
    called.assert_called_once_with(UID);marker=log.getvalue().strip()
   with patch.object(m.old.a,"OUT",out),patch.object(m.old.a,"build") as called,patch.dict(os.environ,PHONE_UDID=UID):
    (out/"created.json").write_text(json.dumps(dict(created,uuid="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")))
    with self.assertRaisesRegex(ValueError,"exact created device"):m.build(UID)
    called.assert_not_called()
    (out/"created.json").write_text(json.dumps(created))
   (out/"run.log").write_text("E02_CREATED {}\n"+marker+"\nE02 GENERATED BUILD OK synthetic\n")
   self.assertEqual(m.check_marker(out,REF),dict(commit=REF,uuid=UID.lower()))
   for wrong in (marker.replace(REF,"a"*40),marker+"\n"+marker,marker.replace(UID.lower(),"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")):
    (out/"run.log").write_text("E02_CREATED {}\n"+wrong+"\nE02 GENERATED BUILD OK synthetic\n")
    with self.assertRaises(ValueError):m.check_marker(out,REF)
   with self.assertRaises(ValueError):m.bound(UID,REF,created,"AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA")
   self.assertNotEqual(m.VERSION,"E02-CANVAS-ORDINARY-PHONE-1")
if __name__=="__main__":unittest.main()
