import copy,json,os,plistlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import prepare as p,capture as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
NONCE='12345678-1234-1234-1234-123456789abc'
DEVICE=Path('/tmp/Simulator/12345678-1234-1234-1234-123456789abc/data')
EXE=DEVICE/'Containers/Bundle/Application/12345678-1234-1234-1234-123456789abd/DuoReader.app/DuoReader'
def raw(x):return json.dumps(x,separators=(',',':')).encode()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.rows,cls.donor,cls.manifest=p.reconstruct(REPO,REF)
  cls.verify=(REPO/'ci/e06-r1-passive-layout-draft/verify_observation.py').read_bytes()
 def test_source(self):
  self.assertEqual(self.manifest['fullMap'],'f26ae696d6dfbab8d8879e54ea63a5d3d4d89e3e84cea5c3f9d556b303928b04')
  self.assertEqual(p.sha(self.rows[p.TEST]),'2f005f201f7746e41e62863498e8b6fc2bbe18c94d63126247aee81fc9b9585e')
  self.assertEqual(p.sha(self.donor['valid.epub']),c.FIXTURE)
 def make(self):
  rows=[];cat=raw(dict(volumes=[dict(id=c.FIXTURE,title='valid',author='作者未标注',file=c.FIXTURE+'.epub')]))
  prefs=plistlib.dumps({'owned.'+c.FIXTURE:raw(dict(page=0,paragraphCount=7,bookmarks=[])),'owned.'+c.FIXTURE+'.paragraph':0})
  r=dict(x=1,y=2,width=80,height=20)
  ctx={k:False for k in ('active','idle','closing','tools','annotation','lamp','settings','settingsAnchor')}
  ctx.update(viewportWidth=402,viewportHeight=874,foldInset=0,dim=0,points=20,revision=1)
  e=[dict(sequence=0,uptime=1,epoch=171,type='layout',sample=dict(context=ctx,issues=[],rows=[dict(paragraph=3,truncated=False,originX=0,originY=0,lineRects=[r],runRects=[r],slices=1)])),dict(sequence=1,uptime=2,epoch=172,type='scroll',oldPhase='idle',newPhase='interacting',offsetX=0,offsetY=10),dict(sequence=2,uptime=3,epoch=173,type='scroll',oldPhase='interacting',newPhase='idle',offsetX=0,offsetY=0)]
  packet=(raw(dict(schema='E06-R1-LAYOUT-OBSERVATION-1',nonce=NONCE,fixture=c.FIXTURE,pid=456,capped=False,completedOnDisappear=True,events=e)),179)
  for i,stage in enumerate(c.STAGES):
   t=100+i*10;pid=123 if i in (1,2,3,4) else 456 if i in (7,8,9) else None
   def ps(a,b):return dict(command=c.PS,rc=0,start=t+a,end=t+b,stdout=((' 1 /bin/launchd\n'+(f' {pid} {EXE}\n' if pid else '')).encode()))
   s=dict(packet=packet if i>=8 else None,catalog=None,original=None,prefs=None)
   if i in (1,3,8):s.update(catalog=cat,original=self.donor['valid.epub'],prefs=prefs if i!=1 else None)
   rows.append(dict(stage=stage,request=raw(dict(stage=stage,nonce=NONCE,epoch=t)),requestMtime=t,before=ps(1,2),after=ps(3,4),state=s,ackEpoch=t+5,ack=NONCE.encode()))
  return rows
 def test_capture_negative(self):
  rows=self.make();result=c.replay(rows,NONCE,DEVICE,EXE,self.verify)
  self.assertEqual((result['baselinePID'],result['probePID']),(123,456));self.assertFalse(result['authenticated']);self.assertFalse(result['visualParityProven'])
  for kind in ('pid','earlier','packet','position','ack','nonce','source','clock'):
   r=self.make()
   if kind=='pid':r[7]['before']['stdout']=r[1]['before']['stdout']
   if kind=='earlier':r[7]['state']['packet']=r[8]['state']['packet']
   if kind=='packet':r[9]['state']['packet']=(b'bad',179)
   if kind=='position':r[8]['state']['prefs']=plistlib.dumps({'owned.'+c.FIXTURE+'.paragraph':1})
   if kind=='ack':r[8]['ack']=b'wrong'
   if kind=='nonce':r[8]['request']=raw(dict(stage='probe-closed',nonce='bad',epoch=180))
   if kind=='source':r[8]['state']['original']=b'wrong'
   if kind=='clock':r[8]['ackEpoch']=999
   with self.subTest(kind=kind),self.assertRaises((ValueError,KeyError)):c.replay(r,NONCE,DEVICE,EXE,self.verify)
if __name__=='__main__':unittest.main()
