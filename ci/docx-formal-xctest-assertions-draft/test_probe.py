"""Source-only pinned evidence and synthetic assertion namespace routes."""
import contextlib,copy,io,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import probe as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.lines,cls.old,cls.sources,cls.runner=p.preflight(REPO)
 def test_exact_source_relation(self):
  old,sources,_=self.lines.preflight(REPO);calls=p.inspect(sources[3],sources[4]);self.assertEqual(tuple(calls),p.ACTUAL_LINES);self.assertEqual(len(calls),39);self.assertEqual(tuple(list(calls.values()).count(n) for n in p.CALLS),p.COUNTS)
  a,b=p.make(False),p.make(True);self.assertEqual(b.replace(b'XCTest.XCT',b'XCT'),a)
  self.assertEqual(len(a.splitlines()),12)
 def test_fixed_site_localization(self):
  path=Path('/private/Admission.swift')
  raw=(str(path)+':5:1: error: cannot find secret in scope\n'+str(path)+':10:1: error: module has no member private\n'+str(path)+':3:1: error: private class\n/other/private.swift:1:1: error: foreign secret\n').encode()
  x=p.validate_summary(self.lines,p.summarize(self.lines,sp.CompletedProcess([],1,b'',raw),path,p.make(False)))
  self.assertEqual((x['assertionSiteErrors'],x['contextErrors'],x['externalErrorHeaders']),(2,1,1))
  self.assertEqual(x['sites'],[dict(publicCall='XCTAssertTrue',family='missing-symbol',count=1),dict(publicCall='XCTUnwrap',family='member-not-found',count=1)])
  self.assertNotRegex(str(x),r'private|secret|\.swift')
 def test_negative_summary(self):
  path=Path('/private/Admission.swift')
  for raw in ((str(path)+':13:1: error: bad\n').encode(),(str(path)+':5:0: error: bad\n').encode(),(str(path)+':5:1: error: bad\n').encode()*33):
   with self.assertRaises(ValueError):p.summarize(self.lines,sp.CompletedProcess([],1,b'',raw),path,p.make(False))
  raw=(str(path)+':5:1: error: cannot find private in scope\n').encode();x=p.summarize(self.lines,sp.CompletedProcess([],1,b'',raw),path,p.make(False))
  for k,v in (('assertionSiteErrors',2),('contextErrors',-1),('sites',[dict(publicCall='private',family='missing-symbol',count=1)]),('raw','private')):
   with self.assertRaises(ValueError):p.validate_summary(self.lines,{**x,k:v})
 def case(self,kind):
  seen=[]
  def fake(argv,**kw):
   i=len(seen);seen.append((argv,kw));src=Path(argv[-1]);self.assertEqual(src.read_bytes(),self.sources[i]);self.assertEqual(kw['timeout'],p.TIMEOUTS[i]);self.assertEqual(argv[:len(self.old.FLAGS)],self.old.FLAGS)
   if kind=='prefix-block' and i==2:return sp.CompletedProcess(argv,1,b'',(str(src)+':1:1: error: cannot find hidden in scope').encode())
   if kind=='unqualified-timeout' and i==3:raise sp.TimeoutExpired(argv,kw['timeout'])
   if kind in ('both','qualified-passes') and i==3:return sp.CompletedProcess(argv,1,b'',(''.join(str(src)+f':{j}:1: error: cannot find private in scope\n' for j in range(5,11))).encode())
   if kind=='both' and i==4:return sp.CompletedProcess(argv,1,b'',(''.join(str(src)+f':{j}:1: error: module has no member private\n' for j in range(5,11))).encode())
   if kind=='qualified-only' and i==4:return sp.CompletedProcess(argv,1,b'',(str(src)+':5:1: error: module has no member private\n').encode())
   return sp.CompletedProcess(argv,0,b'',b'')
  with tempfile.TemporaryDirectory() as d:rows=p.run(self.lines,self.old,self.sources,fake,'sdk','frameworks',d)
  self.assertEqual(len({x[0][-3] for x in seen}),len(seen))
  with contextlib.redirect_stdout(io.StringIO()) as out:rc=p.emit(self.lines,self.old,rows)
  self.assertNotRegex(out.getvalue(),r'private|\.swift|error:|/tmp')
  return rows,rc
 def test_same_host_routes(self):
  for kind,count,rc in [('prefix-block',3,2),('unqualified-timeout',4,2),('both',5,2),('qualified-passes',5,2),('qualified-only',5,2),('pass',5,0)]:
   with self.subTest(kind=kind):
    rows,status=self.case(kind);self.assertEqual((len(rows),status),(count,rc))
    if kind=='both':
     self.assertEqual([x['publicCall'] for x in rows[3]['localization']['summary']['sites']],list(p.CALLS));self.assertEqual([x['family'] for x in rows[4]['localization']['summary']['sites']],['member-not-found']*6)
 def test_no_raw_or_admission_bypass(self):
  rows,_=self.case('both')
  for mutate in ('prefix','private','no-detail','truncate'):
   x=copy.deepcopy(rows)
   if mutate=='prefix':x[0]['category']='source-diagnostic'
   elif mutate=='private':x[3]['localization']['summary']['sites'][0]['publicCall']='private'
   elif mutate=='no-detail':x[4].pop('localization')
   elif mutate=='truncate':x=x[:4]
   with contextlib.redirect_stdout(io.StringIO()) as out:
    with self.assertRaises(ValueError):p.emit(self.lines,self.old,x)
   self.assertEqual(out.getvalue(),'')
if __name__=='__main__':unittest.main()
