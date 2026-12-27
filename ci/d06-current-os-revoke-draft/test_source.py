"""Actual exact source reconstruction + synthetic independent evidence negative suite."""
import os,sys,tempfile,unittest
from pathlib import Path
import prepare as p,audit as a
REPO=Path(sys.argv.pop(1)).resolve()
I='11111111-1111-1111-1111-111111111111';J='22222222-2222-2222-2222-222222222222';K='33333333-3333-3333-3333-333333333333'
def row(auth='denied',instance=J,session=2,generation=3,**kw):
 d=dict(auth=auth,phase='true',ready='true',net='online',mainland='false',country='false',projected='false',checking='false',request='false',permit='none',instance=instance,session=str(session),generation=str(generation));d.update(kw);return ';'.join(k+'='+v for k,v in d.items())
def state(n,t,r,scope='本地典藏'):return f'D06_CURRENT_OS_STATE {n} {t} {scope} {r}'
def mark(n,t):return f'D06_CURRENT_OS_MARK {n} {t}'
def close(pid,t,r):return '\n'.join(f'{pid}\t{x}\t{x}\t{label}' for x,label in [(t,'D06_CURRENT_OS_CLOSE '+r),(t+.1,'D06-return-action-true'),(t+.2,'D06-store-disappeared')])
def observed():
 g='\n'.join([state('fresh',1,row('notDetermined',I,1,2)),mark('permission-tap',2),mark('native-grant-tap',3),state('granted',4,row('authorizedWhenInUse',I,2,5,country='true',projected='true',permit='us'),'美国'),mark('grant-close-tap',5),mark('grant-close-returned',6),mark('grant-stopped',7)])
 ga=close(123,5.1,row('authorizedWhenInUse',I,3,6,phase='false',ready='false',net='unknown'))
 d='\n'.join([state('revoked',10,row()),state('rechecked',11,row(generation=4)),mark('deny-first-close-tap',12),mark('deny-first-close-returned',13),state('reopened',14,row(instance=K,generation=2,session=1,net='offline')),mark('deny-second-close-tap',15),mark('deny-second-close-returned',16),mark('deny-stopped',17)])
 da='\n'.join([close(124,12.1,row(session=3,generation=5,phase='false',ready='false',net='unknown')),close(124,15.1,row(instance=K,session=2,generation=3,phase='false',ready='false',net='unknown'))])
 return g,ga,d,da
class Tests(unittest.TestCase):
 def test_exact_selected_current_and_reversible_passive_source(self):
  f=p.HERE/'D06CurrentOSRevokeTests.swift';raw=f.read_bytes()
  m,src,rows=p.render(REPO,raw);r=p.guard(m,rows)
  self.assertEqual(r['sourceFiles'],132);self.assertEqual(p.instrument(rows[p.POLICY],True),src[p.POLICY])
  self.assertEqual({n for n in src if src[n]!=rows[n]},{p.POLICY});self.assertEqual(set(rows)-set(src),{p.FIXTURE})
  self.assertIn(b'fix: authorizedSourceCountry',src[p.POLICY]);self.assertIn(b'fix: locator.authorizedSourceCountry',src[p.POLICY])
  self.assertIn(b'let permit = downloadPermit(system: system)',rows[p.POLICY]);self.assertIn(b'projected=\\(authorizedSourceCountry != nil)',rows[p.POLICY])
  self.assertEqual(raw.count(b'app.launchArguments = ["-shelfAudit", "-d06CurrentOSAudit"]'),1)
  self.assertEqual(raw.count(b'func testActual'),2)
  for forbidden in (b'-sourceChanges',b'-regionProof',b'-accountProof',b'simctl',b'URLSession',b'CLLocationCoordinate2D',b'direct-Python',b'grant location'):
   self.assertNotIn(forbidden,raw)
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'candidate';self.assertEqual(p.prepare(REPO,out),r)
   with self.assertRaises(ValueError):p.prepare(REPO,out)
   (out/p.FIXTURE).write_bytes(b'corrupted')
   with self.assertRaises(ValueError):m.source_guard(out,p.hashes(rows))
 def test_passive_component_positive_and_negative_only(self):
  g,ga,d,da=observed();res=a.validate(g,ga,d,da)
  self.assertFalse(res['nativeAccepted']);self.assertFalse(res['actualOSRevocationTransaction'])
  bad=[(g.replace('authorizedWhenInUse','denied'),ga,d,da),(g.replace('native-grant-tap 3','native-grant-tap 9'),ga,d,da),(g,ga,d.replace('auth=denied','auth=notDetermined'),da),(g,ga,d.replace('projected=false','projected=true'),da),(g,ga,d.replace('permit=none','permit=us'),da),(g,ga,d.replace('本地典藏','美国'),da),(g,ga,d.replace('generation=4','generation=3'),da),(g,ga,d.replace(J,I),da.replace(J,I)),(g,ga,d,da.replace('D06-return-action-true','other',1)),(g,ga,d,da.replace('124\t15.1','125\t15.1')),(g,ga,d+'\n'+mark('deny-stopped',18),da)]
  for args in bad:
   with self.assertRaises(ValueError):a.validate(*args)
if __name__=='__main__':unittest.main()
