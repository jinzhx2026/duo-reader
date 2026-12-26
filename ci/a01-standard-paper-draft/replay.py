"""Strict A01 actual standard viewport geometry/AX replay; optical remains pending."""
import json,math,re
STAGES=('fixed-portrait','fixed-landscape','flow-landscape','flow-portrait','owned-portrait','owned-landscape')
KINDS={'fixed-paper','flow-paper','flow-ink','owned-paper','owned-viewport'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'finite native value');return float(v)
def pairs(values):
    out={}
    for k,v in values:need(k not in out,'duplicate JSON key');out[k]=v
    return out
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def vec(v,count,positive=False):
    need(type(v) is list and len(v)==count,'exact geometry vector')
    out=list(map(num,v))
    if positive:need(all(x>0 for x in out),'positive extent')
    return out
def rect(v):
    r=vec(v,4);need(r[2]>0 and r[3]>0,'nonempty actual rectangle');return r
def near(a,b,tol=1.):
    return len(a)==len(b) and all(abs(x-y)<=tol for x,y in zip(a,b))
def contains(outer,inner,tol=1.):
    x,y,w,h=outer;a,b,c,d=inner
    return x-tol<=a and y-tol<=b and a+c<=x+w+tol and b+d<=y+h+tol
def overlaps(a,b):
    x,y,w,h=a;u,v,e,f=b
    return max(x,u)<min(x+w,u+e) and max(y,v)<min(y+h,v+f)
def geometry(raw):
    need(type(raw) is bytes and 0<len(raw)<=65536 and raw.endswith(b'\n'),'bounded passive original JSONL')
    rows=[parse(x) for x in raw.decode('utf8','strict').splitlines()]
    for row in rows:
        need(type(row) is dict and set(row)=={'kind','key','page','frame','extent','safe','spread','stacked','epoch','pid'} and row['kind'] in KINDS,'exact native geometry schema')
        need(type(row['key']) is str and (row['key']=='reader.sample.mist' or re.fullmatch(r'owned\.[0-9a-f]{64}',row['key'])),'actual reader identity')
        need(type(row['page']) is int and row['page']>=0 and type(row['pid']) is int and row['pid']>0,'actual page/process values')
        need(row['spread'] is False and row['stacked'] is False,'ordinary single LCD only')
        rect(row['frame']);vec(row['extent'],2,True)
        need(all(n>=0 for n in vec(row['safe'],4)),'nonnegative native insets');num(row['epoch'])
    need(len({row['pid'] for row in rows})==1 and all(a['epoch']<=b['epoch'] for a,b in zip(rows,rows[1:])),'one native process in order')
    return rows
def markers(log):
    out=[]
    for line in log.splitlines():
        if line.startswith(('A01_BEGIN ','A01_END ')):
            f=line.split();need(len(f)==3,'exact UI stage marker');out.append((f[0],f[1],num(float(f[2]))))
        elif line.startswith('A01_SNAPSHOT '):
            row=parse(line[len('A01_SNAPSHOT '):]);need(type(row) is dict and set(row)=={'stage','epoch','window','margin','ink','toolsAbsent'},'exact actual AX snapshot')
            out.append(('A01_SNAPSHOT',row['stage'],num(row['epoch']),row))
    need([(x[0],x[1]) for x in out]==[(p,s) for s in STAGES for p in ('A01_BEGIN','A01_SNAPSHOT','A01_END')],'exact six standard viewport stages')
    need(all(a[2]<b[2] for a,b in zip(out,out[1:])),'actual UI stage chronology')
    return out
def evaluate(raw,log):
    rows=geometry(raw);events=markers(log);result={};last=0.;owned=None
    for i,stage in enumerate(STAGES):
        begin,snapshot,end=events[i*3:i*3+3];s=snapshot[3];mode,orientation=stage.split('-')
        window=rect(s['window']);margin=rect(s['margin']);landscape=orientation=='landscape'
        need((window[2]>window[3])==landscape and s['toolsAbsent'] is True,'expected actual orientation and hidden tools')
        need(contains(window,margin) and margin[2]>=87 and margin[3]>=43,'actual collapsed paper footer hit target')
        def latest(kind):
            matches=[r for r in rows if r['kind']==kind and last<r['epoch']<=snapshot[2]]
            need(matches,'missing fresh actual geometry '+kind+' '+stage);return matches[-1]
        root=latest(mode+'-paper')
        need(near(root['frame'],window) and near(root['extent'],window[2:]),'actual edge-to-edge geometry extent mismatch')
        need(root['page']==0,'exact first real paper anchor')
        key=root['key']
        if mode=='owned':
            need(key.startswith('owned.'),'actual local import identity')
            if owned is None:owned=key
            need(owned==key,'same actual local import')
        else:need(key=='reader.sample.mist','same standard sample edition')
        top,left,bottom,right=root['safe']
        need((left+right>0 if landscape else top+bottom>0),'orientation native safe-area evidence absent')
        safe=[window[0]+left,window[1]+top,window[2]-left-right,window[3]-top-bottom];rect(safe)
        need(contains(safe,margin),'footer outside native safe-area geometry')
        ink=s['ink'];need(type(ink) is list,'exact actual AX ink list')
        for row in ink:
            need(type(row) is dict and set(row)=={'id','frame'} and type(row['id']) is str,'actual AX ink schema')
            frame=rect(row['frame']);need(contains(safe,frame) and not overlaps(frame,margin),'actual AX ink unsafe/overlapping footer')
        ids=[r['id'] for r in ink];need(len(ids)==len(set(ids)),'duplicate AX ink')
        if mode=='fixed':
            need(len(ids)>=2 and all(re.fullmatch(r'ink-0-[0-9]+',x) for x in ids),'actual fixed paragraph AX')
        else:
            child=latest('flow-ink' if mode=='flow' else 'owned-viewport')
            need(child['key']==key and child['page']==0 and near(child['extent'],root['extent']) and near(child['safe'],root['safe']) and contains(safe,child['frame']),'actual native printed Canvas/owned viewport unsafe')
            if mode=='flow':need(not ids and not overlaps(child['frame'],margin),'continuous Canvas unsafe/overlapping footer or fake AX ink')
            else:need(ids==['owned-ink-0'] and contains(child['frame'],ink[0]['frame']),'actual imported paragraph outside scroll viewport')
        result[stage]=dict(window=window,safe=safe,margin=margin,inkCount=len(ink),geometryEpoch=root['epoch'],sourceKey=key)
        last=snapshot[2]
    return dict(scope='actual-standard-ordinary-phone-native-geometry-only',stages=result,pid=rows[0]['pid'],fullEdgeOpticalAcceptance='pending',systemFilesIngress=False,physicalDisplayClaim=False)
