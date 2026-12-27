"""Exact actual D01 UI marker sequence/card geometry; independent optical remains pending."""
import json,math
STAGES={
 'fallback-ground':[0,1,2,3],'fallback-upper':[0,1,2,3],'one-after-mist':[0],
 'selected-river':[1],'two-after-river':[1,0],'two-after-repeat':[0,1],
 'one-after-unpin':[1],'fallback-after-clear':[0,1,2,3]}
SEQUENCE=(
 ('D01_CARDS','fallback-ground'),('D01_FLOOR',(1,True)),('D01_CARDS','fallback-upper'),('D01_FLOOR',(2,False)),
 ('D01_READ',0),('D01_RETURN',0),('D01_FLOOR',(1,False)),('D01_CARDS','one-after-mist'),('D01_CARDS','selected-river'),
 ('D01_READ',1),('D01_RETURN',1),('D01_CARDS','two-after-river'),('D01_READ',0),('D01_RETURN',0),('D01_CARDS','two-after-repeat'),
 ('D01_UNPIN',0),('D01_CARDS','one-after-unpin'),('D01_UNPIN',1),('D01_CARDS','fallback-after-clear'))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'finite actual marker number');return float(v)
def pairs(values):
    d={}
    for k,v in values:need(k not in d,'duplicate marker field');d[k]=v
    return d
def rect(v):
    need(type(v) is list and len(v)==4,'actual frame schema');x,y,w,h=map(num,v)
    need(w>0 and h>0,'nonempty actual card frame');return x,y,w,h
def contains(a,b):
    x,y,w,h=a;xx,yy,ww,hh=b
    return x-.5<=xx and y-.5<=yy and xx+ww<=x+w+.5 and yy+hh<=y+h+.5
def evaluate(log):
    seen=[];times=[];cards={}
    for line in log.splitlines():
        kind,_,payload=line.partition(' ')
        if kind not in {k for k,_ in SEQUENCE}:continue
        row=json.loads(payload,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
        need(type(row) is dict,'real marker schema');times.append(num(row['epoch']))
        if kind=='D01_CARDS':
            need(set(row)=={'stage','epoch','window','management','floorButton','cards','fallback'},'actual card marker fields')
            stage=row['stage'];need(stage in STAGES,'actual known card stage');order=STAGES[stage];fallback=stage.startswith('fallback-')
            need(type(row['fallback']) is bool and row['fallback']==fallback,'actual fallback marker')
            window=rect(row['window']);manage=rect(row['management']);floor=rect(row['floorButton'])
            need(window[3]>window[2] and contains(window,manage) and contains(window,floor) and manage[0]+manage[2]<=floor[0]+.5,'actual ordinary card row width/bounds')
            if fallback:need(abs(floor[2]-64)<=1,'actual existing compact floor entry width')
            rows=row['cards'];need(type(rows) is list and len(rows)==len(order),'actual exact card count/no-fill')
            right=floor[0]+floor[2];widths=[]
            for item,n in zip(rows,order):
                need(type(item) is dict and set(item)=={'sample','id','rect'} and type(item['sample']) is int and item['sample']==n and item['id']==f'volume-{n}','actual exact card order and identity')
                frame=rect(item['rect']);need(contains(window,frame) and frame[0]>=right-.5 and frame[2]>=44 and frame[3]>=43.9,'actual card outside/overlap/minimum target')
                right=frame[0]+frame[2];widths.append(frame[2])
            if fallback:need(all(47<=w<=105 for w in widths),'actual compact fallback card widths')
            cards[stage]=dict(order=order,widths=widths,window=list(window),fallback=fallback)
            seen.append((kind,stage))
        elif kind=='D01_FLOOR':
            need(set(row)=={'epoch','floor','ascend'} and type(row['floor']) is int and type(row['ascend']) is bool,'actual floor marker')
            seen.append((kind,(row['floor'],row['ascend'])))
        else:
            need(set(row)==({'epoch','sample','page'} if kind=='D01_READ' else {'epoch','sample'}) and type(row['sample']) is int,'exact actual read/remove marker')
            if kind=='D01_READ':need(type(row['page']) is int and row['page']==1,'actual read page')
            seen.append((kind,row['sample']))
    need(tuple(seen)==SEQUENCE and all(a<b for a,b in zip(times,times[1:])),'actual stage sequence/chronology mismatch')
    return dict(scope='actual-ordinary-phone-D01-live-history-card-geometry',stages=cards,realSampleOpens=[0,1,0],explicitUnpin=[0,1],fiveDistinctOpens=False,coldReload=False,archivePermanentDelete=False,physicalDisplayClaim=False,visualReview='pending')
