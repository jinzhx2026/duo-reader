"""Exact reversible source and synthetic state/receipt-negative tests."""
import copy,json,plistlib,subprocess as sp,sys,tempfile,unittest,uuid
from pathlib import Path
import contract as c,prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
def uid():return str(uuid.uuid4()).upper()
def fixture():
 container,app,runner=uid(),uid(),uid()
 cat=json.dumps(dict(volumes=[dict(id=c.DIGEST,title='OrbitHarbor',file=c.FILE,source=None)],removed=[])).encode()
 r=json.dumps(dict(paragraphCount=2,page=1,visited=[1],annotations={'1':dict(text=c.NOTE,quote=c.QUOTE,capturedRevision=c.REV,important=False)}),sort_keys=True).encode()
 def state(raw,record=True):return dict(catalog=cat,prefs=plistlib.dumps({c.KEY:r,c.KEY+'.paragraph':1} if record else {}),originals={c.FILE:raw} if raw is not None else {})
 rows=[]
 for i,s in enumerate(c.STAGES):
  t=100+i*10;n=uid();before=after=None;pid=None if i==0 else 321
  if i==1:before=after=state(c.TXT,False)
  elif s in c.MUTATIONS:before,after=[state(x) for x in c.MUTATIONS[s]]
  elif s in c.EXPECTED:before=after=state(c.EXPECTED[s])
  callbacks=[dict(zip(('bundle','event','file','digest','time'),(*e,90+j))) for j,e in enumerate(c.CALLBACKS[:2 if i==0 else 3])]
  rows.append(dict(stage=s,request=json.dumps(dict(name=s,nonce=n,time=str(t))).encode(),ack=n.encode(),requestMtime=t,ackTime=t+1,container=container,app=app,runner=runner,pid=pid,callbacks=callbacks,before=before,after=after))
 return rows,container,app,runner
class Tests(unittest.TestCase):
 def test_exact_source_and_reverse(self):
  rendered=p.render(REPO);self.assertEqual({n:p.sha(b) for n,b in rendered.items()},p.GENERATED)
  self.assertEqual(len(rendered),5)
  with tempfile.TemporaryDirectory() as d:
   repo=Path(d)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True);p.git(repo,'checkout','-q','--detach',p.FREEZE)
   patch=str(REPO/p.PATCH);p.git(repo,'apply','--check',patch);p.git(repo,'apply',patch)
   self.assertEqual((repo/'DuoReader/StarAtlas.swift').read_bytes(),rendered['DuoReader/StarAtlas.swift']);self.assertEqual(p.git(repo,'diff','--name-only').strip(),b'DuoReader/StarAtlas.swift')
   p.git(repo,'apply','-R',patch);self.assertEqual(p.git(repo,'status','--porcelain'),b'')
  test=rendered['DuoReaderUITests/K2NoteSourceTests.swift'].decode()
  self.assertEqual(test.count('func testMountedNoteOriginalInvalidRestore()'),1)
  self.assertEqual(test.count('app.activate()'),1);self.assertEqual(test.count('app.launch()'),1)
  self.assertNotIn('UserDefaults',test);self.assertNotIn('simctl',test);self.assertNotIn('app.terminate()',test)
  self.assertIn('XCTAssertFalse(quote.exists || title.exists || source.exists || edit.exists)',test)
  self.assertIn('app.state == .runningBackground || app.state == .runningBackgroundSuspended',test)
  self.assertIn('verifyModalQuote(app, original',test)
  for x in c.STAGES:self.assertIn('"'+x+'"',test)
 def test_synthetic_raw_state_replay(self):
  self.assertEqual(len(c.TXT),len(c.ALT));self.assertNotEqual(c.TXT,c.ALT)
  rows,*ids=fixture();self.assertEqual(c.check(rows,*ids)['stages'],9)
  for fault in ('original','removed','restore','note','anchor','catalog','pid','callback','nonce','order','container','injected'):
   x=copy.deepcopy(rows)
   if fault=='original':x[3]['after']['originals'][c.FILE]=c.TXT
   if fault=='removed':x[6]['before']['originals'][c.FILE]=c.ALT
   if fault=='restore':x[7]['after']['originals'][c.FILE]=c.ALT
   if fault in ('note','anchor','injected'):
    row=x[1 if fault=='injected' else 4]['before'];prefs=plistlib.loads(row['prefs'])
    if fault=='note':
     note=json.loads(prefs[c.KEY]);note['annotations']['1']['text']='changed';prefs[c.KEY]=json.dumps(note).encode()
    elif fault=='anchor':prefs[c.KEY+'.paragraph']=0
    else:prefs[c.KEY]=b'fake'
    row['prefs']=plistlib.dumps(prefs)
   if fault=='catalog':x[5]['before']['catalog']+=b' '
   if fault=='pid':x[7]['pid']=999
   if fault=='callback':x[4]['callbacks'][0]['digest']='0'*64
   if fault=='nonce':x[6]['ack']=x[5]['ack']
   if fault=='order':x[2],x[3]=x[3],x[2]
   if fault=='container':x[8]['container']=uid()
   with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):c.check(x,*ids)
if __name__=='__main__':unittest.main()
