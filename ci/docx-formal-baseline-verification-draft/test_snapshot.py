import base64,json,plistlib,subprocess,sys,tempfile,types,unittest
from pathlib import Path
from verify_snapshot import *
# Exact public synthetic generator, not user content.
ACT='4aa692301e70d4169c569963324a4852dd2e34fd'
REPO=Path(sys.argv.pop(1)).resolve()
def blob(repo,p):
 return subprocess.check_output(['git','-C',str(repo),'show',ACT+':'+p],timeout=120)
def corpus(repo):
 raw=blob(repo,'ci/docx-nonzero-anchor-draft/fixture.py')
 need(hashlib.sha256(raw).hexdigest()=='056bce66ce3ab212e8e3964a2415bf1593d024dc85c7e190895e4f115c5865cc','fixture drift')
 m=types.ModuleType('fixture');exec(compile(raw,'pinned fixture','exec'),m.__dict__)
 return m.build(base64.b64decode(b''.join(blob(repo,'ci/docx-sdk273/Harbor.b64').splitlines()),validate=True))
def make(p,original):
 d=p/FOLDER;d.mkdir(parents=True);(d/FILENAME).write_bytes(original)
 cat=d/'index.json';cat.write_text(json.dumps({'volumes':[dict(id=DOC,title='HarborAnchor',file=FILENAME)],'removed':[]}))
 q=p/PREFS;q.parent.mkdir(parents=True);q.write_bytes(plistlib.dumps({KEY:10}))
 return cat,q,d/FILENAME
class Test(unittest.TestCase):
 def test_same_owned_payload_contract_and_negatives(self):
  original=corpus(REPO)
  with tempfile.TemporaryDirectory() as td:
   a,b=Path(td)/'a',Path(td)/'b';make(a,original);cat,pref,doc=make(b,original)
   result=pair(a,b,10);self.assertEqual(result['after']['paragraph'],10);self.assertFalse(result['callbackProved'])
   original_catalog=cat.read_text()
   for change in ('{"volumes":[], "volumes":[]}',json.dumps({'volumes':json.loads(original_catalog)['volumes']*2}),original_catalog.replace('HarborAnchor','Other')):
    cat.write_text(change)
    with self.assertRaises(ValueError):pair(a,b,10)
   cat.write_text(original_catalog)
   for n in (False,0,11):
    pref.write_bytes(plistlib.dumps({KEY:n}))
    with self.assertRaises(ValueError):pair(a,b,10)
   pref.write_bytes(plistlib.dumps({KEY:10}));doc.write_bytes(original[:-1]+b'X')
   with self.assertRaises(ValueError):pair(a,b,10)
   doc.unlink();doc.symlink_to(a/FOLDER/FILENAME)
   with self.assertRaises(ValueError):pair(a,b,10)
   with self.assertRaises(ValueError):pair(a,a,10)
if __name__=='__main__':unittest.main()
