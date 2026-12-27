"""V2 fail-only D04 purge durability replay with exact phase evidence, no film."""
import argparse,base64,hashlib,importlib.util,math,re,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import invoke as i
OLD='ci/d04-purge-durability-native-draft/receipt.py'
def number(x):i.need(type(x) in (int,float) and math.isfinite(x),'invalid phase clock');return x
def verify_error(e):
 i.need(type(e) is dict and {'type','detail'}<=set(e)<={'type','detail','returnCode','timeoutSeconds'} and type(e['type']) is type(e['detail']) is str and 0<len(e['type'])<=120 and len(e['detail'])<=1200,'invalid phase failure detail')
 if 'returnCode' in e:i.need(type(e['returnCode']) is int,'invalid failure code')
 if 'timeoutSeconds' in e:i.need(number(e['timeoutSeconds'])>=0,'invalid timeout')
def verify_tail(v):
 i.need(type(v) is dict and v.get('status') in ('available','absent','unavailable'),'invalid private log tail')
 if v['status']!='available':i.need(set(v)=={'status'},'unexpected absent log content');return
 i.need(set(v)=={'status','size','tailBytes','tailSHA256','base64','truncated'} and type(v['size']) is type(v['tailBytes']) is int and 0<=v['tailBytes']<=128<<10 and v['size']>=v['tailBytes'] and type(v['truncated']) is bool and v['truncated']==(v['size']>v['tailBytes']),'private log tail bounds')
 i.need(type(v['base64']) is str and len(v['base64'])==4*((v['tailBytes']+2)//3),'private tail b64 bound')
 raw=base64.b64decode(v['base64'],validate=True);i.need(len(raw)==v['tailBytes'] and i.sha(raw)==v['tailSHA256'],'private tail byte identity')
def ledger(rows,expected,complete,cleanup=None):
 i.need(type(rows) is list and len(rows)<=len(expected)+1,'exact phase ledger cap')
 names=[];last=None
 for row in rows:
  i.need(type(row) is dict and {'phase','start','end','status'}<=set(row)<={'phase','start','end','status','error'} and row['phase'] in expected+(cleanup,) and row['phase'] not in names and row['status'] in ('ok','error'),'exact phase ledger shape')
  a,z=number(row['start']),number(row['end']);i.need(a<=z and (last is None or last<=a),'phase clock order');last=z;names.append(row['phase'])
  if 'error' in row:i.need(row['status']=='error','success phase contains error');verify_error(row['error'])
 if complete:i.need(tuple(names)==expected and all(r['status']=='ok' for r in rows),'actual complete phase ledger required')
 else:
  body=names[:-1] if names and names[-1]==cleanup else names
  expected_body=expected[:-1] if expected and expected[-1]==cleanup else expected
  i.need(tuple(body)==expected_body[:len(body)],'invalid incomplete phase sequence')
def verify_ledger(report):
 complete=report.get('diagnosticCompleted') is True
 ledger(report.get('setupLedger'),i.SETUP,complete)
 ledger(report.get('phaseLedger'),i.GLOBAL,complete,'partial-cleanup')
 cases=report.get('cases');i.need(type(cases) is list and len(cases)<=2,'invalid case ledger inventory')
 for c in cases:
  good=complete or (c.get('complete') is True and c.get('testGroupCleaned') is True and c.get('cleanup',{}).get('cleanupConfirmed') is True and 'failureLogTail' not in c)
  ledger(c.get('phaseLedger'),i.CASE,good,'cleanup')
  if 'failureLogTail' in c:verify_tail(c['failureLogTail'])
 if 'failureLogTails' in report:
  i.need(type(report['failureLogTails']) is dict and set(report['failureLogTails'])<={'build.log','success/xctest.log','rollback/xctest.log','setup.log'},'private diagnostic log allowlist')
  for v in report['failureLogTails'].values():verify_tail(v)
 if 'outerError' in report:verify_error(report['outerError'])
 if complete:i.need(len(cases)==2 and 'failureLogTails' not in report and 'outerError' not in report,'unexpected complete diagnostic failure')
 return True
def load(repo):
 repo=Path(repo).resolve();b,life=i.load(repo);raw=i.exact(repo,OLD,i.RECEIPT_SHA)
 text=i.once(raw.decode(),"report.get('kind')=='d04-synthetic-purge-durability-diagnostic-v1'","report.get('kind')=='d04-synthetic-purge-durability-diagnostic-v2'")
 text=i.once(text," if report.get('diagnosticCompleted') is not True:"," verify_ledger(report)\n if report.get('diagnosticCompleted') is not True:")
 mods={'bridge':b,'lifecycle':life};prior={n:sys.modules.get(n) for n in mods};sys.modules.update(mods)
 try:
  m=types.ModuleType('d04_v2_receipt');m.__file__=str(repo/OLD);m.__dict__['verify_ledger']=verify_ledger;exec(compile(text,m.__file__,'exec'),m.__dict__)
 finally:
  for n,v in prior.items():
   if v is None:sys.modules.pop(n,None)
   else:sys.modules[n]=v
 return m
def classify(root,run,commit,repo):return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(i.canon(classify(a.authenticated_proof,a.run,a.commit,a.repo)).decode())
