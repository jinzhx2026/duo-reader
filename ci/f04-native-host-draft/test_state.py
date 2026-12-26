"""Synthetic-only F04 state contract and source preparation tests, no native."""
import json,plistlib,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import state as s,prepare_runner as p,host as h,lifecycle as l
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def fixture(self,stage):
  m=p.module(REPO);left=m.epub(['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。']);right=m.epub(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。']);raw={s.sha(left):left,s.sha(right):right};self.assertEqual(tuple(raw),s.ORIGINALS)
  cat=s.canonical(dict(volumes=[dict(id=d,file=d+'.epub') for d in s.ORIGINALS]));fixture={'catalog':cat};prefs={}
  for d,b in raw.items():
   k='owned.'+d;prefs[k]=s.canonical(dict(page=1,paragraphCount=3,bookmarks=[1]));prefs[k+'.paragraph']=1;fixture[k]=prefs[k];fixture[k+'.source']=b;fixture[k+'.paragraph']=b'Optional(1)'
  decision=b'broken' if stage.startswith('malformed') else s.canonical([s.expected(True),s.expected(True)] if stage.startswith('duplicate') else [s.expected(stage=='baseline')])
  return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),decision=decision,**raw)
 def check(self,snaps):
  # Actual deterministic self-authored EPUB originals from the real fixture;
  # only catalog/record rows are synthetic offline test inputs.
  return s.validate_prefix(snaps)
 def test_seven_states_and_raw_duplicate_preservation(self):
  snaps={x:self.fixture(x) for x in s.STAGES};self.assertEqual(self.check(snaps)['stages'],7)
  snaps['duplicate-after']['decision']+=b' '
  with self.assertRaises(ValueError):self.check(snaps)
 def test_malformed_changed_and_wrong_final(self):
  for stage,b in [('malformed-after',b'changed'),('final',s.canonical([s.expected(True)]))]:
   snaps={x:self.fixture(x) for x in s.STAGES};snaps[stage]['decision']=b
   with self.assertRaises(ValueError):self.check(snaps)
 def test_reading_record_drift(self):
  snaps={x:self.fixture(x) for x in s.STAGES};v=plistlib.loads(snaps['final']['prefs']);v['owned.'+s.ORIGINALS[0]+'.paragraph']=0;snaps['final']['prefs']=plistlib.dumps(v)
  with self.assertRaises(ValueError):self.check(snaps)
 def test_actual_source_prepare(self):
  import os;os.chdir(REPO)
  with tempfile.TemporaryDirectory() as d:
   m=p.prepare(REPO,Path(d).resolve()/'out');self.assertEqual(m['checkpointTestPostSHA256'],'d31ba67e29ca3b1620e120714a2204e2547fc9dafcdae5ab69c25130a6d92db8');self.assertEqual(m['case'],p.CASE);self.assertEqual(m['stages'],list(s.STAGES));self.assertEqual(len(m['sourceSHA256']),134)
   src=(Path(d)/'out'/p.TEST).read_text();self.assertIn('try checkpoint("baseline")',src);self.assertIn('try checkpoint(stage + "-after")',src);self.assertEqual(src.count('try checkpoint("final")'),1)
   build=Path(d).resolve()/'out';l.check_sources(REPO,build,m)
   g=l.load(REPO,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(REPO)
   for name,value in audit.EXPECTED.items():(build/name).write_bytes(audit.canonical(value))
   pbx=build/'DuoReader.xcodeproj/project.pbxproj';pbx.parent.mkdir();pbx.write_bytes(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\n')
   generated=l.check_sources(REPO,build,m,generated=True);self.assertEqual(set(generated['plists']),set(g.EXPECTED))
   (build/'Config/unexpected.txt').write_text('unexpected')
   with self.assertRaises(ValueError):l.check_sources(REPO,build,m,generated=True)
if __name__=='__main__':unittest.main()
