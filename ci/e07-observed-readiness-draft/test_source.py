"""Actual source/reversibility and deterministic state projection only."""
import sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=c.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 def test_exact_source_and_unchanged_authorization(self):
  m,_,final,fixture=c.load(REPO,REF)
  self.assertEqual(m['newMapSHA'],'7f1704076635efa09df5223e13aab4be45ad3060ef5dead0d41803f30f89651e')
  self.assertEqual(len(final),36)
  self.assertEqual(c.sha(fixture),m['fixtureSHA'])
  self.assertEqual({n for n in m['oldMap'] if m['oldMap'][n]!=m['newMap'][n]},{c.PRODUCT,c.CARD})
  b=final[c.CARD].decode();self.assertEqual(b.count('LanguageModelSession('),1);self.assertEqual(b.count('session.respond('),1)
  self.assertEqual(b.count('request.observeAvailability('),1)
  self.assertIn('let observedAvailabilityTicket = request.availabilityTicket',b)
  self.assertIn('request.observeAvailability(available, for: observedAvailabilityTicket)',b)
  self.assertIn('guard request.permits(ticket, in: context) else { return }',b)
  self.assertIn('guard await verified(ticket) else { return }',b)
  self.assertIn('LocalInsightConsent.current()',b)
  self.assertIn('model.supportsLocale(Locale(identifier: "zh-Hans"))',b)
  self.assertNotIn('URLSession',b)
  self.assertIn('availabilityTicket == observed else { return }',final[c.PRODUCT].decode())
 def test_deterministic_projection_old_revival_and_new_captured_observation(self):
  # Explicit synthetic model of only the exact state branch under review.
  # Neither Apple Swift nor observation delivery of real SwiftUI is exercised.
  class State:
   def __init__(self):self.pending=None;self.presentation=None
   def ticket(self):return self.pending or self.presentation
   def begin(self,t):self.pending=t;self.presentation=None
   def visible(self,available):return self.presentation if available else None
   def complete(self,t):
    if self.pending==t:self.pending=None;self.presentation=t
   def observe(self,available,ticket):
    if not available and ticket is not None and self.ticket()==ticket:
     self.pending=self.presentation=None
  s=State();s.begin('a');s.complete('a')
  self.assertIsNone(s.visible(False));self.assertEqual(s.visible(True),'a') # preimage projection
  s.observe(False,'a');s.observe(True,'a');self.assertIsNone(s.visible(True))
  s.begin('b');s.observe(False,'b');s.observe(True,'b');s.complete('b');self.assertIsNone(s.visible(True))
  s.begin('c');s.observe(False,'b');s.observe(False,None);s.complete('b');self.assertEqual(s.pending,'c')
  s.observe(True,'c');s.complete('c');self.assertEqual(s.visible(True),'c')
  s.observe(False,'b');self.assertEqual(s.visible(True),'c')
  s.observe(False,'c');self.assertIsNone(s.visible(True))
if __name__=='__main__':unittest.main()
