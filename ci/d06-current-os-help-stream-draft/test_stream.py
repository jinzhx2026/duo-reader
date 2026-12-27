"""Exact historical source transforms, synthetic command/receiver controls only."""
import copy,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
import transform as x
REPO=Path(sys.argv.pop(1)).resolve();sys.path.insert(0,str(REPO/x.BASE))
import support as s
def module(n,b):
 m=types.ModuleType(n);m.__file__=str(REPO/x.BASE/(n+'.py'));sys.modules[n]=m;exec(compile(b,m.__file__,'exec'),m.__dict__);return m
rows=x.rows(REPO);t=module('transaction',rows['transaction.py']);r=module('replay',rows['replay.py'])
prior=(REPO/x.BASE/'test_native.py').read_text().split('class Tests(unittest.TestCase):')[0]
oldargs=sys.argv[:];sys.argv=['fixture',str(REPO)];f=types.ModuleType('prior_fixture');exec(compile(prior,'prior_fixture','exec'),f.__dict__);sys.argv=oldargs
class Tests(unittest.TestCase):
 def test_exact_source(self):
  self.assertEqual(x.sha(rows['transaction.py']),'d46c057f8fcccb208dddb2b59934f8f96bb5996220d9feb4ef10c93410fce73d')
  self.assertEqual(x.sha(rows['replay.py']),'ab4951cb18b8f32d6a6f3b7bdc7a1e1c73628142b3b1e7f0e8d03099b411e67e')
  self.assertIn(b'checked_help(m,rows)',rows['transaction.py']);self.assertIn(b"checked_help(m,record['commands'])",rows['transaction.py'])
 def test_sender_actual_command_rows(self):
  for a,b,ok in ((f.HELP,b'',True),(b'',f.HELP,True),(f.HELP,f.HELP,False),(b'',b'',False),(b'',f.HELP.replace(b'location ',b'location-always '),False)):
   m=types.SimpleNamespace(h=f.H,collector=types.SimpleNamespace(bounded_run=lambda *args,**kw:types.SimpleNamespace(stdout=a,stderr=b,returncode=0)))
   rows=[]
   if ok:self.assertTrue(t.checked_help(m,rows))
   else:
    with self.assertRaises(ValueError):t.checked_help(m,rows)
   self.assertEqual(len(rows),1);self.assertEqual(rows[0]['argv'],t.HELP)
 def test_receiver_both_supported_and_failure(self):
  v=f.observed()
  with patch.object(r,'build',return_value=(f.ROOT,f.ROOT/'build',f.OUT)),patch.object(r,'preflight'),patch.object(s,'facts',return_value=v['source']):
   for a,b,ok in ((f.HELP,b'',True),(b'',f.HELP,True),(f.HELP,f.HELP,False),(b'',b'',False),(b'',f.HELP.replace(b'revoke ',b'reset '),False)):
    y=copy.deepcopy(v);row=y['revoke']['commands'][0];row.update(stdout=f.H.blob(a),stderr=f.H.blob(b))
    if ok:self.assertTrue(r.validate(REPO,y,f.M)['actualOSRevocationTransaction'])
    else:
     with self.assertRaises(ValueError):r.validate(REPO,y,f.M)
if __name__=='__main__':unittest.main()
