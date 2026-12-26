import sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import lifecycle as l
REPO=Path(sys.argv.pop(1)).resolve()
class Offline(unittest.TestCase):
 def test_exact_preparation(self):
  with tempfile.TemporaryDirectory() as d:
   b=Path(d)/'isolated';m=l.prepare(REPO,b);self.assertEqual(m['case'],l.CASE)
   self.assertEqual(len(m['archivePatchPostimages']),5);self.assertEqual(len(m['diagnosticPostimages']),4)
   self.assertIn('Donor/Courier.swift',m['sourceSHA256']);self.assertNotIn('Donors/txt/Courier.swift',m['sourceSHA256'])
   self.assertIn('class ArchiveLiveRestoreTests', (b/'DuoReaderUITests/ArchiveLiveRestoreTests.swift').read_text());l.check_manifest(b,m)
   (b/'DuoReader/CollectionStore.swift').write_text('modified')
   with self.assertRaises(ValueError):l.check_manifest(b,m)
 def test_donor_extra_refused(self):
  with tempfile.TemporaryDirectory() as d:
   b=Path(d)/'isolated';m=l.prepare(REPO,b);(b/'Donor/evil.swift').write_text('extra')
   with self.assertRaises(ValueError):l.check_manifest(b,m)
 def test_exact_commands(self):
  u=str(uuid.uuid4()).upper();base=Path('/private/isolation');cmds=l.build_commands(base,u)
  self.assertEqual(len(cmds),4);self.assertEqual(cmds[-1][1][1],'build-for-testing');self.assertIn('ARCHS=arm64',cmds[-1][1]);self.assertEqual(cmds[2][0],base/'Donor')
  test=l.test_command(base/'plan',u,base/'out');self.assertEqual([x for x in test if x.startswith('-only-testing:')],['-only-testing:'+l.CASE])
  with self.assertRaises(ValueError):l.build_commands(base,'wrong')
 def test_display_geometry(self):
  raw='(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206, 2622}\n';self.assertEqual(l.panel(raw),'0')
  for bad in (raw.replace('1206','1207'),raw+raw,raw.replace('Integrated','External')):
   with self.assertRaises(ValueError):l.panel(bad)
 def test_summary(self):
  obj=dict(result='Passed',totalTestCount=1,passedTests=1,failedTests=0);self.assertTrue(l.summary_ok(obj))
  for edit in (dict(totalTestCount=True),dict(passedTests=2),dict(skippedTests=1),dict(result='Failed')):self.assertFalse(l.summary_ok(dict(obj,**edit)))
 def test_active_log_and_symlink(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'log';p.write_bytes(b'');self.assertEqual(l.active_log(p),b'');p.write_bytes(b'Recording started');self.assertEqual(l.active_log(p),b'Recording started')
   q=Path(d)/'link';q.symlink_to(p)
   with self.assertRaises(OSError):l.active_log(q)
 def test_no_native_linux(self):
  with patch.object(l.platform,'system',return_value='Linux'),patch.object(l,'command') as cmd:
   with self.assertRaises(ValueError):l.diagnostic(REPO,Path('/tmp/no-build'),Path('/tmp/no-output'))
   cmd.assert_not_called()
if __name__=='__main__':unittest.main()
