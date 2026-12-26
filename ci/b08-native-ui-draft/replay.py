"""Passive B08 simulator request-intent replay; not physical haptics."""
import argparse,json,math,re
from pathlib import Path
STAGES=(
 ('boundary',1,1,'boundary'),('cancel',1,1,'cancel'),
 ('corner-slow-forward',1,2,'normal'),('center-slow-backward',2,1,'normal'),
 ('center-slow-forward',1,2,'normal'),('center-fast-backward',2,1,'normal'),
 ('center-fast-forward',1,2,'normal'),('reset-backward',2,1,'normal'),
 ('quiet-forward',1,2,'quiet'))
LIMIT=64<<10
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'nonfinite/non-numeric B08 observation')
    return float(v)
def close(a,b):return math.isclose(num(a),num(b),rel_tol=1e-9,abs_tol=1e-9)
def integer(v):need(type(v) is int and 0<=v<2**64,'invalid actual sequence');return v
def identity(s):
    need(type(s) is str and re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',s),'invalid actual landing identity')
    return s.lower()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate observation JSON key');d[k]=v
    return d
def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT,'bounded native B08 event log')
    return [json.loads(x,object_pairs_hook=unique,parse_constant=lambda q:(_ for _ in ()).throw(ValueError('nonfinite JSON'))) for x in raw.decode('utf8','strict').splitlines()]
def marks(log):
    stages=[];quiet=[]
    for row in log.splitlines():
        if row.startswith('B08_UI '):
            v=row.split();need(len(v)==5 and re.fullmatch('[0-9]+',v[3]) is not None,'B08 XCTest stage schema');stages.append((v[1],v[2],int(v[3]),num(float(v[4]))))
        elif row.startswith('B08_QUIET '):
            v=row.split();need(len(v)==3,'quiet UI mark schema');quiet.append((v[1],num(float(v[2]))))
    expected=[(p,n,k) for n,a,b,_ in STAGES for p,k in (('begin',a),('end',b))]
    need([x[:3] for x in stages]==expected,'exact actual B08 UI stage/order')
    need(all(a[3]<b[3] for a,b in zip(stages,stages[1:])),'actual UI chronology')
    need([x[0] for x in quiet]==['关闭','开启','关闭'] and quiet[0][1]<stages[0][3]<stages[-3][3]<quiet[1][1]<stages[-2][3]<stages[-1][3]<quiet[2][1],'actual quiet UI toggle/restore chronology')
    return {n:(stages[2*i][3],stages[2*i+1][3]) for i,(n,*_) in enumerate(STAGES)}
SCHEMAS={
 'boundary':{'base','page','from','projected','target','sequence','intensity'},
 'release':{'landing','base','page','from','projected','target','grip','speed','sequence','intensity'},
 'settled':{'landing','target','pageBefore','pageAfter','oldSequence','newSequence','oldIntensity','newIntensity'},
 'feedback':{'oldSequence','newSequence','oldIntensity','newIntensity','request'}}
def schema(e):
    need(type(e) is dict and e.get('phase') in SCHEMAS and set(e)==SCHEMAS[e['phase']]|{'phase','epoch','quiet','reduced'},'exact passive event schema')
    num(e['epoch']);need(type(e['quiet']) is bool and type(e['reduced']) is bool,'actual quiet/reduced flags')
    for key in ('sequence','oldSequence','newSequence','page','base','pageBefore','pageAfter'):
        if key in e:integer(e[key])
    for key in ('intensity','oldIntensity','newIntensity'):
        if key in e:need(0<=num(e[key])<=1,'actual intensity range')
    if 'landing' in e:identity(e['landing'])
    if 'target' in e and e['target'] is not None:integer(e['target'])
    if 'request' in e and e['request'] is not None:need(0<num(e['request'])<=1,'actual callback request range')
def check_silent_feedback(rows,settled):
    for f in rows:
        need(f['request'] is None and f['oldSequence']==settled['oldSequence']==settled['newSequence']==f['newSequence'] and close(f['oldIntensity'],settled['oldIntensity']) and close(f['newIntensity'],settled['newIntensity']),'unexpected feedback request for silent turn')
    need(len(rows)<=1,'duplicate silent feedback evaluation')
def evaluate(raw,log):
    events=parse(raw);windows=marks(log)
    for e in events:schema(e)
    need(all(a['epoch']<=b['epoch'] for a,b in zip(events,events[1:])),'native observer chronology')
    segments={n:[] for n,*_ in STAGES}
    for e in events:
        where=[n for n,(a,b) in windows.items() if a<e['epoch']<b]
        need(len(where)==1,'passive event outside exact real UI action')
        segments[where[0]].append(e)
    seen=set();previous=(0,0.);normal={};requests=0
    for name,before,after,kind in STAGES:
        rows=segments[name];need(rows,'missing actual passive gesture '+name)
        need(all(r['quiet'] is (kind=='quiet') and r['reduced'] is False for r in rows),'actual quiet/reduced state differs from intended UI stage')
        if kind=='boundary':
            need(len(rows)==1 and rows[0]['phase']=='boundary','boundary must not create landing/request')
            e=rows[0]
            need(e['page']==e['base']==before-1 and num(e['from'])<0 and -1<=num(e['from']) and math.isfinite(num(e['projected'])) and e['target'] is None and e['sequence']==previous[0] and close(e['intensity'],previous[1]),'actual boundary rejection')
            continue
        release=[r for r in rows if r['phase']=='release'];done=[r for r in rows if r['phase']=='settled'];feedback=[r for r in rows if r['phase']=='feedback']
        need(len(release)==len(done)==1 and len(rows)==2+len(feedback),'exact single release/settle per real gesture')
        r,s=release[0],done[0];lid=identity(r['landing'])
        need(lid==identity(s['landing']) and lid not in seen and r['epoch']<s['epoch'],'duplicate/unsettled landing identity');seen.add(lid)
        need(r['base']==r['page']==s['pageBefore']==before-1 and s['pageAfter']==after-1,'native committed page mismatch')
        target=None if kind=='cancel' else after-1
        need(r['target']==s['target']==target and (target is None or type(r['target']) is int),'actual target mismatch')
        directed=num(r['from']);grip=num(r['grip']);speed=num(r['speed']);num(r['projected'])
        need(-1<=directed<=1 and directed!=0 and 0<=grip<=1 and speed>=0 and (directed>0 if after>=before else directed<0),'actual directed gesture fields')
        need(r['sequence']==s['oldSequence'] and close(r['intensity'],s['oldIntensity']),'actual release to commit trigger mismatch')
        if kind!='quiet':need((r['sequence']==previous[0]) and close(r['intensity'],previous[1]),'ordinary reader impact continuity')
        if kind=='normal':
            potency=0.24+0.15*(1-abs(2*grip-1))+0.14*min(1,speed/4)
            need(s['newSequence']==s['oldSequence']+1 and close(s['newIntensity'],potency),'actual committed force differs from measured release')
            need(len(feedback)==1,'expected one actual sensoryFeedback callback')
            f=feedback[0]
            need(r['epoch']<=f['epoch'] and f['request'] is not None and f['oldSequence']==s['oldSequence'] and f['newSequence']==s['newSequence'] and close(f['oldIntensity'],s['oldIntensity']) and close(f['newIntensity'],potency) and close(f['request'],potency),'actual sensoryFeedback request differs from commit')
            normal[name]=dict(grip=grip,directedSpeed=speed,request=potency);requests+=1
        else:
            need(s['newSequence']==s['oldSequence'] and close(s['newIntensity'],s['oldIntensity']),'cancel/quiet changed impact trigger')
            if kind=='cancel':need(speed==0.,'cancel must have no directed completed-turn velocity')
            check_silent_feedback(feedback,s)
        previous=(s['newSequence'],s['newIntensity'])
    corner=normal['corner-slow-forward'];slow=normal['center-slow-forward'];fast=normal['center-fast-forward']
    need((corner['grip']<=.30 or corner['grip']>=.70) and all(.35<=normal[n]['grip']<=.65 for n in ('center-slow-forward','center-fast-forward','center-slow-backward','center-fast-backward')),'measured grips do not establish corner/center contrast')
    need(slow['request']-corner['request']>=.03,'measured same-direction corner/center request contrast absent')
    for direction in ('forward','backward'):
        a=normal['center-slow-'+direction];b=normal['center-fast-'+direction]
        need(min(1,b['directedSpeed']/4)-min(1,a['directedSpeed']/4)>=.10 and b['request']-a['request']>=.01,'measured same-direction slow/fast contrast absent')
    return dict(scope='actual-simulator-feedback-request-intent-only',requests=requests,measured=normal,boundarySilent=True,cancelSilent=True,quietSilent=True,physicalVibrationEvidence=False,systemReduceMotionEvidence=False,interruptedLandingRaceEvidence=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--events',type=Path,required=True);p.add_argument('--xctest-log',type=Path,required=True);a=p.parse_args()
    print(json.dumps(evaluate(a.events.read_bytes(),a.xctest_log.read_text()),sort_keys=True))
