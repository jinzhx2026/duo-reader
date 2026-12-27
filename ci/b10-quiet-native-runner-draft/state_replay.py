"""B10 native private snapshot envelope and same-session replay, no native calls."""
import base64,hashlib,math,re,uuid
FIELDS={'arm','stage','udid','appContainer','runnerContainer','requestEpoch','readStart','readEnd','ackStart','ackEnd','request','ledger','plist','session','requestMtime','ack','installed'}
LIMITS={'request':64,'ack':64,'ledger':64<<10,'plist':256<<10}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'invalid epoch')
    return float(v)
def uid(v):
    need(type(v) is str and re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',v),'invalid UUID')
    return str(uuid.UUID(v))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw,limit):
    need(type(raw) is bytes and 0<len(raw)<=limit,'bounded raw member')
    return {'bytes':len(raw),'sha256':sha(raw),'base64':base64.b64encode(raw).decode('ascii')}
def unblob(obj,limit):
    need(type(obj) is dict and set(obj)=={'bytes','sha256','base64'} and type(obj['bytes']) is int and 0<obj['bytes']<=limit and type(obj['base64']) is str and len(obj['base64'])==4*((obj['bytes']+2)//3),'bounded blob envelope')
    raw=base64.b64decode(obj['base64'],validate=True);need(blob(raw,limit)==obj,'raw member digest');return raw
def pack(snapshot):
    need(type(snapshot) is dict and set(snapshot)==FIELDS,'exact snapshot fields')
    return {k:blob(v,LIMITS[k]) if k in LIMITS else v for k,v in snapshot.items()}
def replay(rows,phone,start,finish,log,bridge,binary_pins):
    need(type(rows) is list and len(rows)==6 and num(start)<num(finish),'six actual snapshot rows')
    phone=uid(phone);expected={k:binary_pins[k] for k in ('apps','pluginSHA256','shareSHA256')}
    observer=bridge.Bridge(start);prior=start;session=None;containers=None
    for i,(row,(arm,stage)) in enumerate(zip(rows,bridge.ORDER)):
        need(type(row) is dict and set(row)==FIELDS and (row['arm'],row['stage'])==(arm,stage),'actual stage order')
        need(uid(row['udid'])==phone,'foreign device')
        ids=(uid(row['appContainer']),uid(row['runnerContainer']));need(ids[0]!=ids[1] and containers in (None,ids),'changed or colliding app containers');containers=ids
        s=row['session'];need(type(s) is str and s.startswith('b10-cover-'),'actual session nonce')
        n=uid(s.removeprefix('b10-cover-'));need(session in (None,n),'changed session nonce');session=n
        t,a,b,c,d,m=map(num,(row['requestEpoch'],row['readStart'],row['readEnd'],row['ackStart'],row['ackEnd'],row['requestMtime']))
        need(prior<t<=a<=b<=c<=d<t+55 and d<=finish and abs(m-t)<=2,'request/read/ACK chronology');prior=d
        raw={k:unblob(row[k],lim) for k,lim in LIMITS.items()}
        need(re.fullmatch(rb'[0-9]{1,13}(?:\.[0-9]{1,16})?',raw['request']) and float(raw['request'])==t and raw['ack']==raw['request'],'actual ACK echo or time mismatch')
        need(row['installed']==expected,'installed binary identity mismatch')
        observer.accept(arm,stage,t,a,b,raw['ledger'],raw['plist'])
    result=observer.finish(log)
    reserved=[line.split() for line in log.splitlines() if line.startswith('B10_')]
    need(start<=num(float(reserved[0][-1]))<=num(float(reserved[-1][-1]))<=finish,'actual UI log case bounds')
    for i in (0,3):
        arm=bridge.ORDER[i][0];tap=[r for r in reserved if r[:2]==['B10_TAP_CLOSE',arm]]
        need(len(tap)==1 and num(float(tap[0][-1]))>=num(rows[i]['ackStart']),'actual tap before ACK')
    need(result['opticalEvidence'] is False and result['observedOSReduceMotion'] is False and result['systemSettingChanged'] is False,'diagnostic scope')
    return dict(result,checkpoints=6,sameAppContainer=True,sameRunnerContainer=True,sameSessionNonce=True,requestEchoVerified=True)
