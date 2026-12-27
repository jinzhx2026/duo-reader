"""Exact V2 runtime sender/receiver counterexample; no native commands."""
import hashlib,importlib,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent;DIR='ci/f02-f03-migration-preflight-v2-draft'
PINS={'preflight.py':'243ce1ec5f2f8f8bfcb884952e7d84a65348975a03db0d96af9fb4575f9b86fb','receipt.py':'8ef9f8257b54481c0517c507bb054df6a64548e56b3d25edbc9aa46533e6a4c4','test_preflight.py':'e27f4649e4f1e941f3c6448975e0bb7b4baf57e01c8040324b1079b727083986'}
FREEZE='e2440e664c46a64a5d679dd989ee54a1b113bdc3';TREE='e97b300626030aa90fae883e4842ff40da1a052b'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*args],timeout=120)
def source(n):
 p=REPO/DIR/n;raw=p.read_bytes();assert sha(raw)==PINS[n] and raw==git('show',FREEZE+':'+DIR+'/'+n)==git('show','HEAD:'+DIR+'/'+n);return raw
assert git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE
for n in PINS:source(n)
sys.path.insert(0,str(REPO/DIR))
import support as s,preflight as old,receipt as q,diagnostic as d
def candidate():
 raw=source('preflight.py');old_line=b"s.need(type(rows) is list,'actual runtime array shape')";new_line=b"s.need(type(rows) is list and all(type(r) is dict for r in rows),'actual runtime array shape')"
 assert raw.count(old_line)==1
 new=raw.replace(old_line,new_line)
 with tempfile.TemporaryDirectory() as t:
  root=Path(t).resolve();p=root/DIR/'preflight.py';p.parent.mkdir(parents=True);p.write_bytes(raw)
  args=['git','-C',str(root),'apply','--whitespace=error',str(HERE/'runtime-shape.patch')]
  sp.run(args,check=True);assert p.read_bytes()==new
  sp.run([*args[:4],'--reverse',*args[4:]],check=True);assert p.read_bytes()==raw
 m=types.ModuleType('f02_v2_runtime_shape_candidate');m.__file__=str(REPO/DIR/'preflight.py');exec(compile(new,m.__file__,'exec'),m.__dict__);return m
class T(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.h,cls.life,cls.replay=s.modules(REPO);cls.new=candidate()
 def test_actual_sender_receiver_disagreement_and_fix(self):
  h=self.h;good=dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64')
  for unexpected in ('unexpected',None,5,[]):
   raw=self.b.canon({'runtimes':[good,unexpected]})
   self.assertTrue(old.runtime(raw,h));self.assertEqual(q.runtime_observation(raw,h),'runtime-inventory-unparseable')
   with self.assertRaisesRegex(ValueError,'actual runtime array shape'):self.new.runtime(raw,h)
  valid=self.b.canon({'runtimes':[good,dict(identifier='other')]})
  self.assertTrue(self.new.runtime(valid,h));self.assertEqual(q.runtime_observation(valid,h),'exact-runtime-available')
  for rows in ([],[good,good],[dict(good,isAvailable=False)],[dict(good,version='wrong')],[dict(good,buildversion='bad')]):
   with self.assertRaises(ValueError):self.new.runtime(self.b.canon({'runtimes':rows}),h)
 def test_exact_existing_native_diagnostic_boundary(self):
  # Exact old synthetic diagnostic helper, inject only a malformed runtime record.
  src=source('test_preflight.py').decode();src=src.replace("REPO=Path(sys.argv.pop(1)).resolve();","")
  anchor="    out=b.canon({'runtimes':rows})";assert src.count(anchor)==1
  src=src.replace(anchor,"    if kind=='malformed-row':rows.append(None)\n"+anchor)
  m=types.ModuleType('runtime_shape_actual_diagnostic_test');m.__dict__['REPO']=REPO
  exec(compile(src,'exact_v2_test_preflight.py','exec'),m.__dict__);m.Tests.setUpClass();case=m.Tests()
  old_report,old_result,old_seen=case.actual_source_fake_native('malformed-row')
  self.assertEqual(old_result['preCreateEvidence']['blockedStage'],'lease-create')
  self.assertEqual(old_result['preCreateEvidence']['runtimeObservation'],'runtime-inventory-unparseable')
  self.assertIn([*self.h.SIM,'list','devices','-j'],old_seen)
  with patch.object(d,'p',self.new),patch.object(q,'p',self.new):
   new_report,new_result,new_seen=case.actual_source_fake_native('malformed-row')
  self.assertEqual(new_result['preCreateEvidence']['blockedStage'],'pre-create-toolchain-runtime')
  self.assertEqual(new_result['preCreateEvidence']['runtimeObservation'],'runtime-inventory-unparseable')
  self.assertNotIn([*self.h.SIM,'list','devices','-j'],new_seen)
  self.assertFalse(new_report['cleanup']['creationAttempted'])
if __name__=='__main__':unittest.main()
