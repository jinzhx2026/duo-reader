import copy,subprocess as sp,unittest,sys,uuid
from pathlib import Path
from unittest.mock import Mock
import localize as m
U=str(uuid.uuid4()).upper();ROOT=Path('/private/synthetic')/U/'data'
class Tests(unittest.TestCase):
 def test_observer_existing_command_only(self):
  obs=m.Observer(U,ROOT,{})
  argv=['xcrun','simctl','get_app_container',U,m.RUNNER,'app']
  p=sp.CompletedProcess(argv,1,b'',b'An error was encountered processing the command (domain=NSPOSIXErrorDomain, code=2):\nnot found\n')
  orig=Mock(return_value=p);wrapped=obs.wrap(orig)
  self.assertIs(wrapped(argv,timeout=45),p);orig.assert_called_once_with(argv,timeout=45)
  self.assertEqual(obs.rows[0]['errorCode'],['NSPOSIXErrorDomain',2]);self.assertIsNone(obs.rows[0]['ownedPath'])
  wrapped(argv[:-1]+['foreign'],timeout=45);self.assertEqual(obs.count,1)
  phase=dict(complete=False,blocker='ValueError',start=0,failureOrigin=obs.failure(ValueError(),object()))
  m.validate(phase,U,ROOT)
  for key,val in [('rc','bad'),('ownedPath','/foreign'),('timeout',120),('argv',argv[:-1])]:
   x=copy.deepcopy(phase);x['failureOrigin']['lastQueries'][0][key]=val
   with self.assertRaises(ValueError):m.validate(x,U,ROOT)
 def test_path_and_privacy(self):
  p=ROOT/'Containers/Bundle/Application'/str(uuid.uuid4()).upper()/'Runner.app';self.assertEqual(m.own_path(str(p).encode(),ROOT,'app'),str(p))
  self.assertIsNone(m.own_path(b'/foreign/private/path',ROOT,'app'))
  self.assertIsNone(m.error_code(b'foreign private raw'));self.assertEqual(set(m.stream(b'private')),{'bytes','sha256'})
  with self.assertRaises(ValueError):m.validate(dict(complete=True,failureOrigin={}),U,ROOT)
 def test_exact_install(self):
  repo=Path(sys.argv[1]).resolve()
  sys.path.insert(0,str(repo/'ci/f02-f03-migration-boot-v5-draft'));import support as s
  b,h,life,r=s.modules(repo);m.install(repo,s,b,h,life)
  self.assertEqual(life.run_phase.__name__,'run_phase')
  # Original traceback functions and line numbers distinguish unrelated failures.
  files={str(Path(h.__file__)):'bridge.py',str(Path(b.__file__)):'build.py'}
  class Fail:
   def bounded_run(self,*a,**k):return sp.CompletedProcess(a,1,b'',b'')
  lease=h.Lease(Fail());lease.udid=U
  try:lease.cmd('get_app_container',U,m.RUNNER,'app')
  except ValueError as e:frames=m.origin(e,files)
  self.assertIn(['bridge.py','cmd',39],frames)
  native=object.__new__(h.Native);native.root=ROOT;native.lease=lease;native.binaries={}
  native.command=lambda *a:'/foreign'
  class Host:
   def confined(self,*a):raise ValueError('synthetic wrong confinement')
  native.host=Host()
  try:native.runner()
  except ValueError as e:frames=m.origin(e,files)
  self.assertIn(['bridge.py','app',88],frames);self.assertNotIn(['bridge.py','cmd',39],frames)
  import plistlib
  app=ROOT/'Containers/Bundle/Application'/str(uuid.uuid4()).upper()/'Runner.app'
  native.command=lambda *a:str(app)
  class Safe:
   def confined(self,*a):pass
   def safe(self,p,*a):
    if p.name=='Info.plist':return plistlib.dumps(dict(CFBundleIdentifier=b.RUNNER,CFBundleExecutable='Runner'))
    return b'mismatched binary'
  native.host=Safe();native.binaries={b.RUNNER:'0'*64}
  try:native.runner()
  except ValueError as e:frames=m.origin(e,files)
  self.assertIn(['bridge.py','app',95],frames);self.assertNotIn(['bridge.py','cmd',39],frames)
if __name__=='__main__':
 # preserve repo arg for test but hide from unittest parser
 repo=sys.argv[1];unittest.main(argv=[sys.argv[0],*sys.argv[2:]])
