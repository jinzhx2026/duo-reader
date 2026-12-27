import copy,unittest
import live_start as m
ID='12345678-9ABC-4DEF-8012-3456789ABCD1';OTHER='12345678-9ABC-4DEF-8012-3456789ABCDE'
HEADER=m.START+b'\nDisplay: '+ID.encode()+b'\n'+m.HEADER+b'\n'
class Tests(unittest.TestCase):
 def start(self):return m.StartObservation(ID,100,0)
 def ready(self,s,epoch=103,ns=3_000_000_000,**kw):return s.candidate(epoch,ns,**dict(dict(child_alive=True,owned_group=True,drained=True),**kw))
 def test_exact_split_and_full_lines(self):
  s=self.start();s.feed('stdout',HEADER[:5],101,1_000_000_000);self.assertFalse(self.ready(s,101,1_000_000_000));s.feed('stdout',HEADER[5:-1],102,2_000_000_000);self.assertFalse(self.ready(s,102,2_000_000_000));s.feed('stdout',b'\n',103,3_000_000_000);self.assertTrue(self.ready(s));self.assertEqual(s.ready,(103,3_000_000_000))
  a=dict(epoch=103,monotonicNs=3_000_000_000,childAlive=True,ownedGroup=True,drained=True);r,ack=m.replay(s.rows,ID,(100,0),a);self.assertEqual(ack,(103,3_000_000_000));self.assertFalse(self.ready(r))
 def test_wrong_display_or_protocol_and_batch_end_not_admitted(self):
  for data in (HEADER.replace(ID.encode(),OTHER.encode()),HEADER.replace(b'65.0',b'15.0'),HEADER.replace(b'Recording started.',b'Recording starting.'),HEADER+b'Stopping recording...\n',HEADER+b'Recording started.\n',b'xx\n'+HEADER,HEADER+b'Stopping',HEADER[:-1]):
   with self.subTest(data=data):s=self.start();s.feed('stdout',data,103,3_000_000_000);self.assertFalse(self.ready(s))
 def test_not_live_not_owned_or_not_drained(self):
  s=self.start();s.feed('stdout',HEADER,103,3_000_000_000)
  for k in ('child_alive','owned_group','drained'):self.assertFalse(self.ready(s,**{k:False}))
  s.close();self.assertFalse(self.ready(s))
 def test_late_read_late_ack_stderr_and_clock(self):
  s=self.start();s.feed('stdout',HEADER,121,21_000_000_000);self.assertFalse(self.ready(s,121,21_000_000_000))
  s=self.start();s.feed('stdout',HEADER,103,3_000_000_000);self.assertFalse(self.ready(s,105,5_000_000_000));s.feed('stderr',b'warning',104,4_000_000_000);self.assertFalse(self.ready(s,104,4_000_000_000))
  with self.assertRaises(ValueError):s.feed('stdout',b'x',105,9_000_000_000)
 def test_replay_wrong_raw_or_fabricated_ready(self):
  s=self.start();s.feed('stdout',HEADER,103,3_000_000_000);a=dict(epoch=103,monotonicNs=3_000_000_000,childAlive=True,ownedGroup=True,drained=True)
  for rows,attempt in (([],a),(s.rows,dict(a,childAlive=False)),(s.rows,dict(a,drained=False)),(s.rows,dict(a,epoch=105,monotonicNs=5_000_000_000)),(s.rows,dict(a,readinessEstablished=True))):
   with self.assertRaises(ValueError):m.replay(rows,ID,(100,0),attempt)
  bad=copy.deepcopy(s.rows);bad[0]['bytesB64']+='='
  with self.assertRaises(ValueError):m.replay(bad,ID,(100,0),a)
 def test_large_partial_line_rejected(self):
  with self.assertRaises(ValueError):self.start().feed('stdout',b'x'*(m.MAX_LINE+1),101,1_000_000_000)
if __name__=='__main__':unittest.main()
