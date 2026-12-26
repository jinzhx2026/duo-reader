"""Source-state reproduction, not Swift runtime or UI evidence."""
import re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent;BASE='b8d13731ef26871b412385d8c021d0c816edcc21'
def state_projection(src,kind):
    # Interpret only actual local assignment statements in exact apply catch.
    # Initial state: real previously confirmed+grouped review, nonempty preview.
    apply=src.split('    private func apply(_ action: Choice) {',1)[1].split('    private var isSource:',1)[0]
    body=apply.split('} catch CollectionStore.CitationDecisionError.'+kind+' {',1)[1] if kind!='other' else apply.rsplit('} catch {',1)[1]
    body=body.split('\n            }',1)[0]
    state={'confirmed':True,'grouped':True,'preview':True,'conflict':False}
    for name,value in re.findall(r'^\s+(confirmed|grouped|preview|conflict) = (nil|false|true|\[\])$',body,re.M):state[name]={'nil':None,'false':False,'true':True,'[]':False}[value]
    # Actual review predicate is exact, never infer through a different UI.
    m=re.search(r'if (.*?)grouped && !preview\.isEmpty \{',src)
    prefix=m.group(1);assert prefix in ('','confirmed == true && ')
    return state, bool(state['grouped'] and state['preview'] and (not prefix or state['confirmed'] is True))
class Offline(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);clone=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(clone)],check=True);sp.run(['git','-C',str(clone),'checkout','-q','--detach',BASE],check=True)
  cls.before=(clone/'DuoReader/CitationBrowser.swift').read_text();cls.before_decision=(clone/'DuoReader/CitationDecision.swift').read_text()
  sp.run(['git','-C',str(clone),'apply','--check',str(HERE/'f04-decision-failclosed.patch')],check=True);sp.run(['git','-C',str(clone),'apply',str(HERE/'f04-decision-failclosed.patch')],check=True)
  cls.after=(clone/'DuoReader/CitationBrowser.swift').read_text();cls.after_decision=(clone/'DuoReader/CitationDecision.swift').read_text()
  assert set(sp.check_output(['git','-C',str(clone),'diff','--name-only'],text=True).splitlines())=={'DuoReader/CitationBrowser.swift','DuoReader/CitationDecision.swift'}
 def test_reproduce_actual_generic_write_error_projection(self):
  state,claims=state_projection(self.before,'other');self.assertIsNone(state['confirmed']);self.assertTrue(claims)
  state,claims=state_projection(self.after,'other');self.assertIsNone(state['confirmed']);self.assertFalse(claims);self.assertFalse(state['grouped']);self.assertFalse(state['preview'])
 def test_corrupt_records_not_valid_competitor(self):
  self.assertEqual(self.before_decision.count('throw CitationDecisionError.conflict'),2);self.assertEqual(self.after_decision.count('throw CitationDecisionError.invalidRecords'),2)
  self.assertNotIn('throw CitationDecisionError.conflict',self.after_decision)
  _,claims=state_projection(self.after,'conflict');self.assertTrue(claims) # genuine competing valid decision preserves current known group
 def test_unavailable_fails_closed(self):
  state,claims=state_projection(self.after,'unavailable');self.assertIsNone(state['confirmed']);self.assertFalse(claims)
 def test_no_automatic_action_or_model(self):
  self.assertIn('try await store.setAtlasDisplay(change, for: action.pair, in: atlas)',self.after);self.assertIn('try await store.setCitationConfirmed(action.confirm, for: action.pair)',self.after)
  self.assertEqual(self.before.count('apply(action)'),self.after.count('apply(action)'));self.assertNotIn('FoundationModels',self.after)
if __name__=='__main__':unittest.main()
