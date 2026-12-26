"""B08-independent A02 actual passive first-hint lifecycle, not optical proof."""
import argparse,json,math,re
from pathlib import Path
STAGES=('first-paper','first-footer','warm-paper','warm-footer','cold-paper')
MAX=64<<10
EVENTS={'mount','task-start','already-introduced','hint-appeared','hint-disappeared','first-completed','footer-reveal','unmount'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'invalid native epoch');return float(v)
def unique(items):
    d={}
    for k,v in items:need(k not in d,'duplicate native JSON key');d[k]=v
    return d
def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX and raw.endswith(b'\n'),'bounded actual first-hint JSONL')
    events=[json.loads(x,object_pairs_hook=unique,parse_constant=lambda q:(_ for _ in ()).throw(ValueError('nonfinite observation'))) for x in raw.decode('utf8','strict').splitlines()]
    for e in events:
        need(type(e) is dict and set(e)=={'event','margin','pid','introduced','hint','epoch'} and e['event'] in EVENTS and e['margin']=='controls','exact first-paper passive event')
        need(type(e['pid']) is int and e['pid']>0 and type(e['introduced']) is bool and type(e['hint']) is bool,'exact native state/PID types')
        num(e['epoch'])
    need(all(a['epoch']<=b['epoch'] for a,b in zip(events,events[1:])),'passive native chronology')
    return events
def marks(log):
    rows=[];terminated=[];relaunched=[]
    for line in log.splitlines():
        if line.startswith('A02_UI '):
            f=line.split();need(len(f)==4,'actual A02 stage syntax');rows.append((f[1],f[2],num(float(f[3]))))
        elif line.startswith('A02_COLD_TERMINATED '):
            f=line.split();need(len(f)==2,'actual cold exit marker');terminated.append(num(float(f[1])))
        elif line.startswith('A02_COLD_RELAUNCHED '):
            f=line.split();need(len(f)==2,'actual cold launch marker');relaunched.append(num(float(f[1])))
    need([p[:2] for p in rows]==[(phase,n) for n in STAGES for phase in ('begin','end')],'exact actual A02 stage/order')
    need(all(a[2]<b[2] for a,b in zip(rows,rows[1:])),'actual UI chronology')
    need(len(terminated)==len(relaunched)==1 and rows[7][2]<terminated[0]<relaunched[0]<rows[8][2],'actual terminate/relaunch between paper sessions')
    return {n:(rows[2*i][2],rows[2*i+1][2]) for i,n in enumerate(STAGES)},terminated[0],relaunched[0]
def evaluate(raw,log):
    events=parse(raw);windows,terminated,relaunched=marks(log)
    stages={n:[] for n in STAGES};outside=[]
    for e in events:
        matches=[n for n,(a,b) in windows.items() if a<e['epoch']<b]
        need(len(matches)<=1,'ambiguous real UI window')
        if matches:stages[matches[0]].append(e)
        else:outside.append(e)
    # Any actual hint occurrence outside the first window is a recurrence,
    # even if the source later writes its usual introduced value.
    need(all(e['event']=='unmount' and e['introduced'] is True and e['hint'] is False for e in outside),'unexpected passive hint event outside actual stage')
    first=stages['first-paper']
    def one(rows,event):
        a=[e for e in rows if e['event']==event];need(len(a)==1,'missing/duplicate actual '+event);return a[0]
    need(sorted(e['event'] for e in first)==sorted(('mount','task-start','hint-appeared','hint-disappeared','first-completed')),'exact first actual hint lifecycle')
    mount=one(first,'mount');task=one(first,'task-start');shown=one(first,'hint-appeared');hidden=one(first,'hint-disappeared');complete=one(first,'first-completed')
    need(mount['introduced'] is task['introduced'] is False and mount['hint'] is task['hint'] is False,'fresh first UI not previously introduced')
    need(shown['introduced'] is False and shown['hint'] is True and complete['introduced'] is True and complete['hint'] is False,'native hint shown/completed state')
    delay=shown['epoch']-task['epoch'];span=hidden['epoch']-shown['epoch']
    need(mount['epoch']<shown['epoch'] and .30<=delay<=2. and 2.5<=span<=4.5 and shown['epoch']<complete['epoch'] and abs(complete['epoch']-hidden['epoch'])<=1.5,'actual passive first hint timing')
    p=mount['pid'];need(all(e['pid']==p for e in first),'first paper one native process')
    for n in ('first-footer','warm-footer'):
        enter=one(stages[n],'footer-reveal')
        need(enter['introduced'] is True and enter['hint'] is False and enter['pid']==p and all(e['event'] in ('footer-reveal','unmount') and e['introduced'] is True and e['hint'] is False and e['pid']==p for e in stages[n]),'actual footer reveal without reintroducing hint')
    def suppressed(n):
        rows=stages[n]
        need(sorted(e['event'] for e in rows)==['already-introduced','mount','task-start'],'explicit real reopened hint task and suppression witness required')
        m=one(rows,'mount');t=one(rows,'task-start');skip=one(rows,'already-introduced')
        need(t['epoch']<=skip['epoch'] and all(e['introduced'] is True and e['hint'] is False and e['pid']==m['pid'] for e in rows),'actual reopened introduced state')
        return m['pid']
    warm=suppressed('warm-paper');cold=suppressed('cold-paper')
    need(warm==p and cold!=p,'warm and actual distinct cold process identity')
    need(all((e['pid']==p and e['epoch']<terminated) or (e['pid']==cold and e['epoch']>relaunched) for e in events),'native events cross actual process boundary')
    return dict(scope='actual-passive-hint-lifecycle-only',firstPID=p,warmPID=warm,coldPID=cold,firstShown=True,firstCompleted=True,warmSuppressed=True,coldSuppressed=True,firstTaskDelay=delay,firstVisibleLifecycleSeconds=span,actualOpticalAcceptance='pending',physicalDisplayClaim=False)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--events',type=Path,required=True);a.add_argument('--xctest-log',type=Path,required=True);p=a.parse_args();print(json.dumps(evaluate(p.events.read_bytes(),p.xctest_log.read_text()),sort_keys=True))
