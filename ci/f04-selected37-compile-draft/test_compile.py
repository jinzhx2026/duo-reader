"""Offline actual-source + synthetic receiver controls, never a genuine compile."""
import os,sys,tempfile,unittest,ast,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s,invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=s.expected_map(REPO);cls.tools=s.inputs(REPO)
 def test_exact_full_app_prepare(self):
  import subprocess as sp
  old={**self.m,s.CIT:s.new.PRE}
  self.assertEqual(s.sha(s.canon(old)),s.new.OLD_FULL)
  self.assertEqual(s.old.summary(old)['targetSources'],s.summary(self.m)['targetSources'])
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'build-source';runner=Path(s.__file__).resolve()
   raw=sp.check_output([sys.executable,'-I','-B',str(runner),'--repo',str(REPO),'--out',str(out)],timeout=180)
   self.assertEqual(raw,s.canon(s.summary(self.m))+b'\n');s.source_guard(out,self.m)
   self.assertEqual(s.sha((out/s.CIT).read_bytes()),s.new.POST)
   self.assertEqual({n:len(xs) for n,xs in s.targets(self.m).items()},{'DuoReader':82,'BookShare':2,'DuoReaderUITests':16})
   (out/s.CIT).write_bytes(b'changed')
   with self.assertRaises(ValueError):s.source_guard(out,self.m)
 def test_exact_inherited_commands_aliases(self):
  self.assertEqual(i.PHASES,('toolchain','source','metal','generator','build','audit','validate-result'))
  args=i.build_args(Path('/private/synthetic/derived'))
  self.assertEqual(args[1],'build-for-testing');self.assertNotIn('simctl',' '.join(args));self.assertNotIn('test-without-building',' '.join(args))
  for name,h in [('invoke.py','c57db5ed96cf2509410fcc667795aad9bb8d68089e332ae84c4c153f88c948d4'),('receipt.py','900f6bd4155dbbf08261956fd9e711e362c0dc47a621ab246f045a56e1f9e259')]:
   tree=ast.parse(s.exact(REPO,s.PREVIOUS+'/'+name,h))
   self.assertTrue(all(hasattr(s,x.attr) for x in ast.walk(tree) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='s'))
  self.assertEqual((s.COLLECT,s.COLLECT_SHA),(s.old.COLLECT,s.old.COLLECT_SHA))
 def test_new_receiver_and_rejection_controls(self):
  path=s.PREVIOUS+'/test_execution.py'
  raw=s.exact(REPO,path,'b5801927063909bce168be51ba29a8dc7e31939af3bc241678f4161f509d2daa')
  argv=list(sys.argv)
  try:
   sys.argv=['test_execution.py',str(REPO)];m=s.module(raw,REPO/path,'f04_compile_synthetic_fixture')
  finally:sys.argv[:]=argv
  with patch.object(s,'expected_map',lambda repo:self.m):
   for missing in (False,True):
    r=m.complete(self.m,self.tools,missing)
    if missing:r['phaseLedger'][2]['commands'][0]=m.cmd('metal-probe',rc=1,err=('error: error: '+self.tools[1].MISSING+'\n').encode())
    parsed=q.parse(s.canon(r),m.RUN,m.COMMIT,REPO,'complete')
    self.assertEqual(parsed['classification'],'complete-f04-selected37-app-share-xct-compile-only');self.assertFalse(parsed['actualNativeTest']);self.assertEqual(parsed['sourceMapSHA256'],s.NEW_FULL)
   for kind in ('old-map','prior-schema','old-citation','missing-path','wrong-count','changed-plist','wrong-arch','native','wrong-metal'):
    r=m.complete(self.m,self.tools)
    if kind in ('old-map','old-citation'):
     if kind=='old-map':r['result']['source']['sourceMapSHA256']=s.new.OLD_FULL
     else:r['result']['source']['changed'][s.CIT]=s.new.PRE
     r['phaseLedger'][1]['commands'][0]=m.cmd('prepare',s.canon(r['result']['source'])+b'\n');m.resign_audit(r)
    elif kind=='prior-schema':r['schema']='COMBINED36-F02-F03-E06-D06-APP-COMPILE-2'
    elif kind=='missing-path':
     row=r['result']['filelists']['DuoReader'];raw=s.unpayload(row['raw']).replace(b'CitationReview.swift',b'CitationReview.swift.disabled');row['raw']=s.payload(raw);row['matchingSHA256']=[s.sha(raw)];m.resign_audit(r)
    elif kind=='wrong-count':r['result']['filelists']['DuoReader']['required']=81;m.resign_audit(r)
    elif kind=='changed-plist':
     rows=r['result']['generated'];n='Config/Reader.plist';rows['plists'][n]=s.payload(s.unpayload(rows['plists'][n])+b'\n');r['phaseLedger'][3]['generatedSHA256']=s.sha(s.canon(rows));m.resign_audit(r)
    elif kind=='wrong-arch':r['phaseLedger'][5]['commands'][0]=m.cmd('arch-app',b'x86_64\n')
    elif kind=='native':r['result']['actualNativeTest']=True
    elif kind=='wrong-metal':r['phaseLedger'][2]['commands'][0]=m.cmd('metal-probe',rc=1,err=b'unknown')
    with self.subTest(kind=kind),self.assertRaises(ValueError):q.parse(s.canon(r),m.RUN,m.COMMIT,REPO,'complete')
   # Failure-only envelope cannot be confused with complete proof.
   r=dict(schema=i.SCHEMA,run=m.RUN,commit=m.COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
   self.assertFalse(q.parse(s.canon(r),m.RUN,m.COMMIT,REPO,'blocked')['actualAppCompile'])
if __name__=='__main__':unittest.main()
