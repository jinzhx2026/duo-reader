"""Synthetic V6 exact source, owned query cap, stale ACK and receiver evidence."""
import copy,json,os,subprocess as sp,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
import run as r,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=r.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';ARGS=['xcrun','simctl','io',UID,'enumerate']
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=r.load(REPO);cls.receiver=d.load(REPO)
  old=r.module(r.exact(REPO,REF,r.OLD,r.OLD_SHA),REPO/r.OLD,'v5_test_native')
  dx=r.module(r.exact(REPO,REF,d.OLD,d.OLD_SHA),REPO/d.OLD,'v5_test_receiver')
  cls.old_receiver=dx.load(REPO)
  test='ci/duo-pose-metal-prefix-v5-draft/test_prefix.py'
  raw=r.exact(REPO,REF,test,'d3c745715fda01efb82aa692a98895d37b5e9684412ea44bfa446781371ecc2b')
  need=lambda ok:None if ok else (_ for _ in ()).throw(ValueError('exact V5 fixture freeze'))
  need(raw==r.git(REPO,'show',r.FREEZE+':'+test))
  text=r.once(raw.decode(),'\nimport run as r,diagnostic as d\n','\n')
  text=r.once(text,'\nREPO=Path(sys.argv.pop(1)).resolve()\n','\n')
  m=types.ModuleType('exact_v5_query_fixture');m.__dict__.update(r=old,d=dx,REPO=REPO)
  exec(compile(text,str(REPO/test),'exec'),m.__dict__)
  m.FullLedger.setUpClass();cls.fixture=m.FullLedger()
  cls.rawfixture=cls.fixture.fixture.fixture
 def test_exact_native_and_receiver_source(self):
  _,old=r.previous(REPO);new=r.derive(old)
  reverted=new.replace("'kind':'"+r.KIND+"'","'kind':'"+r.OLD_KIND+"'")
  reverted=reverted.replace("                need(test.poll() is None,'native test exited before pose query')\n                raw=pose_query(v2,strict_inventory_run,emit,'pose-'+phase,SIM+['io',fresh,'enumerate'],r['requestEpoch'],q0,deadline);q1=time.time();m=maps(raw,phase,rec)","                raw=cmd('pose-'+phase,SIM+['io',fresh,'enumerate'],20);q1=time.time();m=maps(raw,phase,rec)")
  reverted=reverted.replace("\n                pose_window(r['requestEpoch'],times[-1],q0,q1,acktime);ack_fresh(test,r['requestEpoch'],acktime,deadline)","")
  reverted=reverted.replace("                need(not os.path.lexists(ack),'stale ACK');ack_fresh(test,r['requestEpoch'],acktime,deadline);os.rename(temp,ack);ack_fresh(test,r['requestEpoch'],acktime,deadline)","                need(not os.path.lexists(ack),'stale ACK');os.rename(temp,ack)")
  self.assertEqual(reverted,old)
  _,old=d.previous(REPO);new=d.derive(old)
  self.assertEqual(new.replace(r.KIND,r.OLD_KIND).replace("\n        pose_window(item['request']['requestEpoch'],times[-1],q0,q1,ack)",""),old)
  cwd=Path.cwd()
  try:os.chdir(REPO);self.native.check()
  finally:os.chdir(cwd)
 def test_single_query_and_minimum_remaining_budget(self):
  for req,q0,deadline,mono,want in ((100,108,1000,100,40),(100,130,1000,100,25),(100,108,108,100,8)):
   calls=[];rows=[]
   def run(args,timeout,**kw):
    calls.append((args,timeout));return sp.CompletedProcess(args,0,b'actual-sized synthetic enum',b'')
   with patch.object(r.time,'monotonic',return_value=mono):
    self.assertEqual(r.pose_query(self.rawfixture.v,run,rows.append,'pose-closed-before',ARGS,req,q0,deadline),'actual-sized synthetic enum')
   self.assertEqual(calls,[(ARGS,want)])
   self.assertEqual(rows,[dict(label='pose-closed-before',argv=ARGS,code=0,stdout='actual-sized synthetic enum',stderr='')])
  for failed in ('timeout','nonzero'):
   calls=[];rows=[]
   def run(args,timeout,**kw):
    calls.append((args,timeout))
    if failed=='timeout':raise sp.TimeoutExpired(args,timeout)
    return sp.CompletedProcess(args,1,b'',b'error')
   with patch.object(r.time,'monotonic',return_value=100):
    with self.assertRaises((RuntimeError,sp.TimeoutExpired)):r.pose_query(self.rawfixture.v,run,rows.append,'pose-opened',ARGS,100,101,200)
   self.assertEqual(calls,[(ARGS,40)]);self.assertEqual(len(rows),0 if failed=='timeout' else 1)
  for args,req,q0,deadline in ((ARGS,100,155,200),(ARGS,100,101,100),(ARGS,100,99,200),(ARGS[:-1]+['other'],100,101,200)):
   calls=[]
   with patch.object(r.time,'monotonic',return_value=100):
    with self.assertRaises(RuntimeError):r.pose_query(self.rawfixture.v,lambda *a,**kw:calls.append(a),lambda _:None,'pose-opened',args,req,q0,deadline)
   self.assertEqual(calls,[])
 def test_query_and_ack_windows(self):
  r.pose_window(100,101,105,145,155)
  for case in ((100,101,105,145.0001,155),(100,101,105,145,155.0001),(100,101,100,110,111),(100,101,105,104,110),(100,101,105,110,109),(float('nan'),101,105,110,111)):
   with self.assertRaises(RuntimeError):r.pose_window(*case)
  for now,mono,poll,ok in ((154,99,None,True),(155,100,None,True),(155.01,99,None,False),(149,99,None,False),(154,101,None,False),(154,99,0,False)):
   with patch.object(r.time,'time',return_value=now),patch.object(r.time,'monotonic',return_value=mono):
    test=types.SimpleNamespace(poll=lambda:poll)
    if ok:r.ack_fresh(test,100,150,100)
    else:
     with self.assertRaises(RuntimeError):r.ack_fresh(test,100,150,100)
 def receipt(self,a=False,b=False,c=False):
  report,rows=self.fixture.receipt(a,b,c);report['kind']=r.KIND;rows[-1]['diagnostic']=copy.deepcopy(report);return report,rows
 def replay(self,report,rows,old=False):
  receiver=self.old_receiver if old else self.receiver
  return receiver.positive(self.rawfixture.pack(report,rows),self.rawfixture.r,self.rawfixture.v,self.rawfixture.rec)
 def test_receiver_all_prior_eight_variants(self):
  for a in (False,True):
   for b in (False,True):
    for c in (False,True):
     report,rows=self.receipt(a,b,c);x=self.replay(report,rows)
     self.assertTrue(x['metalReady']);self.assertTrue(x['mappingObserved']);self.assertFalse(x['productEvidence'])
 def test_actual_query_interval_and_ack_stale_rejected(self):
  for late in ('query','ack'):
   report,rows=self.receipt(True,True,True);item=report['rows'][-1]
   item.update(queryStart=53,queryEnd=93.1 if late=='query' else 54,ackEpoch=94 if late=='query' else 106)
   item['end']['post'][0]['epoch']=item['ackEpoch']+1;item['end']['post'][1]['epoch']=item['ackEpoch']+2
   for row in rows:
    if row.get('pose',{}).get('phase')=='closed-after':row['pose']=copy.deepcopy(item)
    if row.get('label')=='summary':
     data=json.loads(row['stdout']);data['finishTime']=item['ackEpoch']+3;row['stdout']=json.dumps(data)
   rows[-1]['diagnostic']=copy.deepcopy(report)
   with self.assertRaises((RuntimeError,ValueError)):self.replay(report,rows)
   # Old gate would accept these otherwise perfectly coherent synthetic times.
   report['kind']=r.OLD_KIND;rows[-1]['diagnostic']=copy.deepcopy(report)
   self.assertTrue(self.replay(report,rows,old=True)['mappingObserved'])
 def test_exact_command_and_kind_rejected(self):
  for bad in ('version','argv','duplicate','prior-cleanup','prior-case'):
   report,rows=self.receipt(True,True,True)
   if bad=='version':report['kind']=r.OLD_KIND
   elif bad=='argv':next(x for x in rows if x.get('label')=='pose-closed-before')['argv'][-1]='other'
   elif bad=='duplicate':
    i=next(i for i,x in enumerate(rows) if x.get('label')=='pose-closed-before');rows.insert(i,copy.deepcopy(rows[i]))
   elif bad=='prior-cleanup':report['cleanupConfirmed']=False
   else:rows[-2]['stdout']=rows[-2]['stdout'].replace('testNativePoseMapping','testWrong')
   rows[-1]['diagnostic']=copy.deepcopy(report)
   with self.assertRaises((ValueError,RuntimeError)):self.replay(report,rows)
if __name__=='__main__':unittest.main()
