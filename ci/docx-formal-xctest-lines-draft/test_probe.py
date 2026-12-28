"""Exact source-only preflight and synthetic localization/phase negatives."""
import contextlib,copy,io,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import probe as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m,cls.sources,cls.runner=p.preflight(REPO)
 def test_source(self):
  p.body_check(*self.sources[3:]);self.assertEqual([i for i,(a,b) in enumerate(zip(self.sources[3].splitlines(),self.sources[4].splitlines()),1) if a!=b],[4])
 def test_fixed_families_and_line_set(self):
  path=Path('/private/generated.swift');err=(str(path)+':14:2: error: value of type T has no member wait SECRET\n'+str(path)+':3:1: error: main actor-isolated class secret\n'+str(path)+':14:3: error: generic parameter T could not be inferred private\n'+str(path)+':14:4: error: value of type T has no member wait duplicate\n/foreign/private.swift:888:1: error: PRIVATE\nwarning: other\n').encode()
  x=p.validate_summary(p.summary(sp.CompletedProcess([],1,b'',err),path,self.sources[3]))
  self.assertEqual((x['sourceErrors'],x['externalErrorHeaders'],x['lines']),(4,1,[3,14]));self.assertEqual(x['anchors'],['basic-xcui-helpers','class-isolation'])
  self.assertEqual([(z['family'],z['count']) for z in x['families']],[('actor-isolation',1),('member-not-found',2),('inference',1)])
  self.assertNotRegex(str(x),r'SECRET|private|generated\.swift|foreign')
 def test_bounded_and_tamper_negatives(self):
  path=Path('/private/test.swift');body=self.sources[3]
  def result(line):return sp.CompletedProcess([],1,b'',line)
  for raw in ((str(path)+':369:1: error: unsupported\n').encode(),(str(path)+':1:0: error: unsupported\n').encode(),(str(path)+':1:1: error: unknown\n').encode()*129):
   with self.assertRaises(ValueError):p.summary(result(raw),path,body)
  with self.assertRaises(ValueError):p.summary(result(b''),path,body+b'\n')
  x=p.summary(result((str(path)+':14:2: error: value has no member\n').encode()),path,body)
  for key,value in (('sourceErrors',0),('lines',[369]),('anchors',['arbitrary']),('families',[dict(family='unexpected',count=1,lines=[14])]),('raw','secret')):
   bad={**x,key:value}
   with self.subTest(key=key),self.assertRaises((ValueError,TypeError)):p.validate_summary(bad)
 def case(self,kind):
  seen=[]
  def fake(argv,**kw):
   i=len(seen);seen.append((argv,kw));src=Path(argv[-1]);self.assertEqual(src.read_bytes(),self.sources[i]);self.assertEqual(kw['timeout'],self.m.TIMEOUTS[i])
   if kind=='prefix-block' and i==2:return sp.CompletedProcess(argv,1,b'',(str(src)+':1:1: error: some source issue').encode())
   if kind=='old-timeout' and i==3:raise sp.TimeoutExpired(argv,kw['timeout'])
   if kind=='both' and i>=3:return sp.CompletedProcess(argv,1,b'',(str(src)+':14:2: error: value has no member private\n').encode())
   if kind=='old-outside' and i==3:return sp.CompletedProcess(argv,1,b'',(str(src)+':369:2: error: private\n').encode())
   if kind=='rename-only' and i==4:return sp.CompletedProcess(argv,1,b'',(str(src)+':4:1: error: main actor-isolated class private\n').encode())
   return sp.CompletedProcess(argv,0,b'',b'')
  with tempfile.TemporaryDirectory() as d:rows,details,complete=p.run(self.m,self.sources,fake,'sdk','frameworks',d)
  with contextlib.redirect_stdout(io.StringIO()) as out:p.emit(rows,details)
  self.assertNotRegex(out.getvalue(),r'private|\.swift|/tmp|/private|error:');return rows,details,complete
 def test_same_host_prefix_and_outcomes(self):
  for kind,count,expected,ok in [('prefix-block',3,[],False),('old-timeout',4,[],False),('both',5,['historical-driver','renamed-driver'],False),('old-outside',5,['historical-driver','renamed-driver'],False),('rename-only',5,['historical-driver','renamed-driver'],False),('pass',5,['historical-driver','renamed-driver'],True)]:
   with self.subTest(kind=kind):
    rows,details,complete=self.case(kind);self.assertEqual((len(rows),list(details),complete),(count,expected,ok))
    if kind=='both':self.assertEqual(details['historical-driver']['summary'],details['renamed-driver']['summary'])
    if kind=='old-outside':self.assertEqual(details['historical-driver'],{'status':'bounded-summary-rejected'})
 def test_no_unsanitized_emit(self):
  for rows,detail in (([dict(phase='private',category='pass')],{}),([dict(phase=p.PHASES[0],category='secret')],{}),([dict(phase=p.PHASES[0],category='pass')],{'historical-driver':dict(status='private')})):
   with contextlib.redirect_stdout(io.StringIO()) as out:
    with self.assertRaises(ValueError):p.emit(rows,detail)
   self.assertEqual(out.getvalue(),'')
if __name__=='__main__':unittest.main()
