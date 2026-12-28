"""Offline source and harmless local child tests only; not Apple."""
import os,sys,tempfile,types,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(sys.argv.pop(1)).resolve()
m=types.ModuleType('runner')
p=Path(__file__).with_name('runner.py')
exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__)
class Check(unittest.TestCase):
 def test_exact_real_source(self):
  pair=m.source(ROOT,{'PATH':'/usr/bin:/bin','GIT_NO_REPLACE_OBJECTS':'1','GIT_TERMINAL_PROMPT':'0'})
  self.assertEqual(m.sha(pair[0]),m.HOST)
  self.assertEqual(m.sha(pair[1]),'e7d83d47e8e1e78c42ce05de84d58efb28a618d018c02f414e428bac2646b24f')
 def test_fixture_exact_inverse_and_no_silent_cleanup(self):
  raw=(ROOT/m.FOLDER/'PDFDescriptorChecks.swift').read_bytes()
  out=m.fixture(raw)
  self.assertNotIn(m.OLD_ROOT,out);self.assertIn(m.NEW_ROOT,out)
  self.assertEqual(out.replace(m.NEW_ROOT,m.OLD_ROOT).replace(m.NEW_LEGACY,m.OLD_LEGACY),raw)
  self.assertIn(b'precondition(legacyHookRan && legacy == original)',out)
  self.assertIn(b'precondition(candidateHookRan)',out)
  with self.assertRaises(ValueError):m.fixture(raw+b'\n')
 def test_strict_result(self):
  self.assertEqual(m.outcome(0,m.SUCCESS,b''),'ALL_ASSERTIONS')
  self.assertEqual(m.outcome(0,m.LEGACY_REJECTED,b''),'LEGACY_NOT_REPRODUCED')
  for rc,o,e in ((1,m.SUCCESS,b''),(0,m.SUCCESS,b'error'),(0,m.SUCCESS+m.SUCCESS,b''),(0,m.SUCCESS+m.LEGACY_REJECTED,b''),(0,m.LEGACY_REJECTED,b'error'),(1,m.LEGACY_REJECTED,b''),(0,b'',b'')):
   self.assertEqual(m.outcome(rc,o,e),'FIXTURE_BLOCKED')
 def test_exact_proven_toolchain_functions(self):
  gate=(ROOT/m.E02_PATH).read_bytes()
  self.assertEqual(m.sha(gate),m.E02_SHA)
  a=gate[gate.index(b'def physical_sdk('):gate.index(b'def run(config,')]
  b=p.read_bytes();b=b[b.index(b'def physical_sdk('):b.index(b'def main(repo):')]
  self.assertEqual(a,b)
  self.assertEqual(m.one_line(b'27.3\n'),'27.3')
  for raw in (b'27.3',b'27.3\n\n',b'27.3\r\n'):
   with self.assertRaises(ValueError):m.one_line(raw)
  self.assertIn(b"stage='FINAL_TOOLCHAIN';require(selected_developer()==developer and physical_sdk(",p.read_bytes())
 def test_real_physical_sdk_aliases_and_escape(self):
  with tempfile.TemporaryDirectory(prefix='pdf-sdk-fixture-') as d:
   root=Path(d).resolve();dev=root/'Developer';parent=dev/'Platforms/MacOSX.platform/Developer/SDKs';parent.mkdir(parents=True)
   official=parent/'MacOSX.sdk';versioned=parent/'MacOSX27.3.sdk'
   versioned.mkdir();official.symlink_to(versioned.name)
   self.assertEqual(m.physical_sdk(str(versioned),dev),versioned)
   official.unlink();versioned.rmdir();official.mkdir();versioned.symlink_to(official)
   self.assertEqual(m.physical_sdk(str(versioned),dev),official)
   # Same physical final path, but nonofficial chained alias.
   versioned.unlink();bridge=parent/'Bridge';bridge.symlink_to(official.name);versioned.symlink_to(bridge.name)
   with self.assertRaises(ValueError):m.physical_sdk(str(versioned),dev)
   versioned.unlink();bridge.unlink();official.rmdir()
   outside=root/'MacOSX27.3.sdk';outside.mkdir();official.symlink_to(outside);versioned.symlink_to(outside)
   with self.assertRaises(ValueError):m.physical_sdk(str(versioned),dev)
   official.unlink();versioned.unlink();parent.rmdir()
   outside_parent=root/'OtherSDKs';outside_parent.mkdir();(outside_parent/'MacOSX.sdk').mkdir();(outside_parent/'MacOSX27.3.sdk').symlink_to('MacOSX.sdk')
   parent.symlink_to(outside_parent)
   with self.assertRaises(ValueError):m.physical_sdk(str(versioned),dev)
 def test_real_selected_developer_exact_alias(self):
  with tempfile.TemporaryDirectory(prefix='pdf-developer-fixture-') as d:
   root=Path(d).resolve();named=root/'Xcode_27.3.app/Contents/Developer';rc=root/'Xcode_27.3_Release_Candidate.app/Contents/Developer'
   rc.mkdir(parents=True);named.parent.mkdir(parents=True);named.symlink_to(rc)
   with patch.object(m,'DEVELOPER',str(named)),patch.object(m,'DEVELOPER_RC',str(rc)):
    self.assertEqual(m.selected_developer(),rc)
    named.unlink();named.mkdir();self.assertEqual(m.selected_developer(),named)
    named.rmdir();outside=root/'Unreviewed.app';outside.mkdir();named.symlink_to(outside)
    with self.assertRaises(ValueError):m.selected_developer()
 def test_real_compiler_alias_and_escape(self):
  with tempfile.TemporaryDirectory(prefix='pdf-swift-fixture-') as d:
   root=Path(d).resolve();dev=root/'Developer';b=dev/'Toolchains/XcodeDefault.xctoolchain/usr/bin';b.mkdir(parents=True)
   exe=b/'swift-frontend';exe.write_bytes(b'only synthetic file');exe.chmod(0o700)
   alias=b/'swiftc';alias.symlink_to(exe.name)
   self.assertEqual(m.compiler_path(str(alias),dev),str(alias))
   exe.chmod(0o600)
   with self.assertRaises(ValueError):m.compiler_path(str(alias),dev)
   alias.unlink();outside=root/'swift-frontend';outside.write_bytes(b'outside synthetic');outside.chmod(0o700);alias.symlink_to(outside)
   with self.assertRaises(ValueError):m.compiler_path(str(alias),dev)
   with self.assertRaises(ValueError):m.compiler_path('swiftc',dev)
 def test_exact_account_env_without_inherited_secrets(self):
  with tempfile.TemporaryDirectory(prefix='pdf-account-fixture-') as d,patch.dict(os.environ,{'GH_TOKEN':'synthetic','GITHUB_TOKEN':'synthetic','ACTIONS_RUNTIME_TOKEN':'synthetic','GITHUB_ENV':'synthetic','AWS_SECRET_ACCESS_KEY':'synthetic','USER':'wrong','LOGNAME':'wrong'}):
   env=m.environment(Path(d).resolve(),'runner')
   self.assertEqual(env['USER'],'runner');self.assertEqual(env['LOGNAME'],'runner')
   self.assertEqual(set(env),{'USER','LOGNAME','HOME','TMPDIR','PATH','LANG','DEVELOPER_DIR','GIT_TERMINAL_PROMPT','GIT_NO_REPLACE_OBJECTS','GIT_CONFIG_NOSYSTEM','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','PYTHONDONTWRITEBYTECODE'})
   self.assertNotIn('synthetic',env.values())
 def test_actual_harmless_owned_child(self):
  r=m.command([sys.executable,'-B','-c','print("ok")'],5,ROOT,{'PATH':'/usr/bin:/bin'})
  self.assertEqual((r.returncode,r.stdout,r.stderr),(0,b'ok\n',b''))
  with self.assertRaises(ValueError):m.command([sys.executable,'-B','-c','import time;time.sleep(10)'],.1,ROOT,{'PATH':'/usr/bin:/bin'})
  with self.assertRaises(ValueError):m.command([sys.executable,'-B','-c','import sys;sys.stdout.buffer.write(b"x"*(2**20+1))'],5,ROOT,{'PATH':'/usr/bin:/bin'})
if __name__=='__main__':unittest.main()
