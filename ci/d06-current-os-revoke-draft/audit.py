"""Independent passive evidence component; never certifies OS transaction."""
import math,re,uuid
STAGES={'grant':('fresh','granted'),'deny':('revoked','rechecked','reopened')}
MARKS={'grant':('permission-tap','native-grant-tap','grant-close-tap','grant-close-returned','grant-stopped'),
       'deny':('deny-first-close-tap','deny-first-close-returned','deny-second-close-tap','deny-second-close-returned','deny-stopped')}
FIELDS={'auth','phase','ready','net','mainland','country','projected','checking','request','permit','instance','session','generation'}
SCOPES={'本地典藏','中国大陆','通用书源','美国'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def clock(raw):
 n=float(raw);need(math.isfinite(n) and n>0,'actual finite positive timestamp');return n
def state(raw):
 row={}
 for line in raw.split(';'):
  x=line.split('=',1);need(len(x)==2 and x[0] not in row,'exact passive state fields');row[x[0]]=x[1]
 need(set(row)==FIELDS and row['auth'] in ('notDetermined','authorizedWhenInUse','denied') and row['net'] in ('online','offline','unknown') and row['permit'] in ('none','general','us'),'exact state shape')
 for k in ('phase','ready','mainland','country','projected','checking','request'):need(row[k] in ('true','false'),'exact state bool')
 need(str(uuid.UUID(row['instance'])).upper()==row['instance'],'actual observer UUID')
 for k in ('session','generation'):
  need(re.fullmatch(r'[1-9][0-9]{0,11}',row[k]) is not None,'positive actual generation/session');row[k]=int(row[k])
 return row
def foreground(row,auth,scope):
 need(row['auth']==auth and row['phase']==row['ready']=='true' and row['net']!='unknown' and scope in SCOPES,'actual authorization and foreground observations')
 if auth=='authorizedWhenInUse':
  need(row['country']==row['projected'],'actual authorized projection')
  need(row['permit']=={'美国':'us','通用书源':'general'}.get(scope,'none'),'actual scope and permit consistency')
 else:
  need(all(row[k]=='false' for k in ('country','projected','checking','request')) and row['permit']=='none','actual unauthorized settled source never admits')
  need(scope==('中国大陆' if row['net']=='online' and row['mainland']=='true' else '本地典藏'),'actual no-fix scope must not expand')
def phase(log,audit,kind):
 need(type(log) is type(audit) is str and len(log.encode())<=8<<20 and len(audit.encode())<=8<<20,'bounded private evidence component')
 rows={};marks={}
 for line in log.splitlines():
  if line.strip().startswith('D06_CURRENT_OS_STATE'):
   m=re.fullmatch(r'\s*D06_CURRENT_OS_STATE (\w+) ([0-9.]+) (\S+) (\S+)\s*',line);need(m is not None,'exact state marker')
   n,t,scope,raw=m.groups();need(n in STAGES[kind] and n not in rows,'exact stage inventory')
   v=state(raw);foreground(v,{'fresh':'notDetermined','granted':'authorizedWhenInUse'}.get(n,'denied'),scope);rows[n]=(clock(t),v)
  if line.strip().startswith('D06_CURRENT_OS_MARK'):
   m=re.fullmatch(r'\s*D06_CURRENT_OS_MARK ([a-z-]+) ([0-9.]+)\s*',line);need(m is not None,'exact action marker')
   n,t=m.groups();need(n in MARKS[kind] and n not in marks,'exact action inventory');marks[n]=clock(t)
 need(set(rows)==set(STAGES[kind]) and set(marks)==set(MARKS[kind]),'mandatory actual UI stages')
 if kind=='grant':
  a,b=map(rows.get,STAGES[kind]);chain=[a[0],marks['permission-tap'],marks['native-grant-tap'],b[0],marks['grant-close-tap'],marks['grant-close-returned'],marks['grant-stopped']]
  need(a[1]['instance']==b[1]['instance'] and a[1]['session']<=b[1]['session'] and a[1]['generation']<b[1]['generation'],'same locator across OS prompt, possibly foreground session restart')
  groups=(('grant-close',b[1]),)
 else:
  a,b,c=map(rows.get,STAGES[kind]);chain=[a[0],b[0],marks['deny-first-close-tap'],marks['deny-first-close-returned'],c[0],marks['deny-second-close-tap'],marks['deny-second-close-returned'],marks['deny-stopped']]
  need(a[1]['instance']==b[1]['instance'] and a[1]['session']==b[1]['session'] and a[1]['generation']<b[1]['generation'],'actual revoked recheck new generation')
  need(c[1]['instance']!=b[1]['instance'] or c[1]['session']>b[1]['session'],'actual source session reopen')
  groups=(('deny-first-close',b[1]),('deny-second-close',c[1]))
 need(chain==sorted(set(chain)),'strict actual stage order')
 events=[]
 for line in audit.splitlines():
  parts=line.split('\t',3)
  if len(parts)!=4:continue
  pid,uptime,epoch,label=parts
  if label.startswith('D06_CURRENT_OS_CLOSE ') or label in ('D06-return-action-true','D06-store-disappeared'):
   need(re.fullmatch(r'[1-9][0-9]{0,10}',pid) is not None,'actual audit PID')
   events.append((int(pid),clock(uptime),clock(epoch),label))
 need(len(events)==len(groups)*3 and len({x[0] for x in events})==1,'same-process actual close event inventory')
 for n,(label,prior) in enumerate(groups):
  close,ret,dis=events[n*3:n*3+3]
  need(close[3].startswith('D06_CURRENT_OS_CLOSE ') and ret[3]=='D06-return-action-true' and dis[3]=='D06-store-disappeared','actual clear before return/disappearance')
  v=state(close[3].split(' ',1)[1])
  need(v['auth']==prior['auth'] and all(v[k]=='false' for k in ('phase','ready','mainland','country','projected','checking','request')) and v['net']=='unknown' and v['permit']=='none','actual post-clear empty scope')
  need(v['instance']==prior['instance'] and v['session']>prior['session'] and v['generation']>prior['generation'],'actual close invalidates session/generation')
  need(marks[label+'-tap']<close[2]<=ret[2]<=dis[2]<=marks[label+'-returned'] and close[1]<=ret[1]<=dis[1],'actual close within real UI timestamps')
 return dict(first=rows[STAGES[kind][0]][0],last=chain[-1],firstObserver=rows[STAGES[kind][0]][1]['instance'],pid=events[0][0])
def validate(grant_log,grant_audit,deny_log,deny_audit):
 a=phase(grant_log,grant_audit,'grant');b=phase(deny_log,deny_audit,'deny')
 need(a['last']<b['first'] and a['firstObserver']!=b['firstObserver'],'actual fresh launch after prior stopped phase')
 return {'classification':'passive-two-phase-component-only-requires-host-revoke-transaction','nativeAccepted':False,'actualOSRevocationTransaction':False,'grant':a,'deny':b}
