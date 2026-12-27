"""V3 actual-shaped synthetic phone fixtures, immutable V2 regressions."""
import ast,copy,io,json,tempfile,unittest
from pathlib import Path
import diagnostic as d
REPO=Path.cwd().resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
d.v3_provenance(REPO,REF)
v2test=(REPO/d.V3_PREV_FOLDER/'test_capability.py').read_bytes()
d.v3_need(d.sha(v2test)==d.V3_PREV_PINS['test_capability.py'],'exact V2 tests')
t=v2test.decode()
t=d._one(t,"\nif __name__=='__main__':unittest.main()","")
t=d._one(t,"exec(compile(text,str(REPO/d.V1_FOLDER/'test_capability.py'),'exec'),globals())",'''text=d._one(text," Screen ID: 1\\\\n Pixel Size: {1206, 2622}"," Screen ID: 1\\\\n Name: LCD\\\\n Device Name: primary\\\\n Chrome ID: com.apple.dt.devicekit.chrome.phone11\\\\n UI Orientation: Portrait\\\\n Preferred UI Scale: 3\\\\n Unique ID: 12345678-9ABC-4DEF-8012-3456789ABCD1\\\\n Mask ID: 12345678-9ABC-4DEF-8012-3456789ABCDE\\\\n Pixel Size: {1206, 2622}")
text=d._one(text,"chromeIdentifier='synthetic'","chromeIdentifier='com.apple.dt.devicekit.chrome.phone11'")
text=d._one(text,"physicalSize=[1206/400,2622/400]","physicalSize=[2.621739149093628,5.699999809265137]")
text=d._one(text,"currentDeviceOrientation='portrait'","currentDeviceOrientation='unknown'")
exec(compile(text,str(REPO/d.V1_FOLDER/'test_capability.py'),'exec'),globals())''')
t=d._one(t,"d.VERSION.endswith('-2')","d.VERSION.endswith('-3')")
t=d._one(t,"'COREDEVICE-PHONE-CAP-2'","'COREDEVICE-PHONE-CAP-3'")
exec(compile(t,str(REPO/d.V3_PREV_FOLDER/'test_capability.py'),'exec'),globals())
class Altered(Fake):
 def __init__(self,s,out,change):super().__init__(s,out);self.change=change
 def query(self,label,leaf,uid,timeout):
  row=super().query(label,leaf,uid,timeout)
  if label!='before-displays':return row
  v=json.loads(row['json']['raw']);r=v['result'];p=r['displays'][0];o=r['orientation']
  if self.change=='portrait':o['currentDeviceOrientation']='portrait'
  elif self.change=='locked':o['currentDeviceOrientationLocked']=True
  elif self.change=='other-orientation':o['currentDeviceNonFlatOrientation']='landscapeLeft'
  elif self.change=='wrong-id':p['uniqueId']=UID
  elif self.change=='wrong-mask':p['framebufferMaskIdentifier']=DISPLAY
  elif self.change=='wrong-chrome':p['chromeIdentifier']='synthetic'
  elif self.change=='other-rotation':p['currentOrientation']='rot90'
  elif self.change=='other-geometry':p['nativeSize']=[1207,2622]
  elif self.change=='wrong-number':p['displayId']=2
  elif self.change=='extra':r['unexpected']=True
  raw=json.dumps(v);row['json']=dict(raw=raw,bytes=len(raw.encode()),sha256=d.sha(raw.encode()));return row
class ActualPhoneSchemaTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.s=d.source(REPO,REF);cls.r=receipt.configure(REPO,REF)
 def test_v3_only_schema_and_native_crosscheck_functions(self):
  a=ast.parse(d.derive(raw));b=ast.parse(d.derive_v3(d.derive(raw)))
  def nodes(x):return {n.name:ast.dump(n,include_attributes=False) for n in x.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  av,bv=nodes(a),nodes(b);self.assertEqual(set(av),set(bv));self.assertEqual({n for n in av if av[n]!=bv[n]},{'source','bracket'})
 def test_observed_unknown_retained_and_mismatch_stops_before_capture(self):
  for change in ('none','portrait','locked','other-orientation','wrong-id','wrong-mask','wrong-chrome','other-rotation','other-geometry','wrong-number','extra'):
   with self.subTest(change=change),tempfile.TemporaryDirectory() as t:
    out=Path(t).resolve()/'citation-proof';out.mkdir(mode=0o700);f=Altered(self.s,out,change);r=d.plan(self.s,f,True,out)
    self.assertEqual(r['recordingAttempted'],change=='none');self.assertTrue(r['cleanupConfirmed']);self.assertFalse(r['capabilityPass']);self.assertFalse(r['readinessEstablished'])
    if change=='none':
     self.assertEqual(r['displayBefore']['orientation']['currentDeviceOrientation'],'unknown');self.assertEqual(r['displayAfter']['orientation']['currentDeviceOrientation'],'unknown')
    else:self.assertEqual(r['stage'],'before-displays');self.assertFalse(any('capture'==x['label'] for x in f.rows))
    put(out,'checks.json',d.canon(r));put(out,'run.log',b''.join(d.canon(x)+b'\n' for x in f.rows)+d.canon({'phoneCapability':r})+b'\n');put(out,'toolchain.txt',('\n'.join(d.SDK)+'\n').encode());self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'))
    stream=io.BytesIO();m=self.r.pack(out,stream,'1',REF,reason='lifecycle-incomplete');self.assertEqual(m['version'],d.V3_VERSION);stream.seek(0);self.assertEqual(self.r.replay(REPO,stream,'1',REF)['recordingAttempted'],change=='none')
if __name__=='__main__':unittest.main()
