"""Exact passive E02 quote-rejection diagnostic; original success predicate remains mandatory."""
import hashlib,importlib.util,math,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
DIR='ci/e02-note-ax-native-draft'; SOURCE='ci/e02-note-ax-diagnostic-draft'
FREEZE='01702248bea52440ac2cc7fd51ea771ea070e0c9';TREE='7d8faa7053224b6dd9b5198e9f28211406857b80'
V2_ACT='3473de49d66dba3769b6a826b4fce01ed7c0a1c6'; V2_TREE='b7639800e545a626b462f2aee31b1242d0161a32'; V2_DIR='ci/e02-ordinary-build-ref-draft'
PINS={V2_DIR+'/adapter.py':'c2d1bc1be9238edadebf0b60e9ad595ad7b3496ea0616815df46088fe0a99e3e',SOURCE+'/check.py':'a58fc218ad7dd6b9214658ccfffee594251b4cfe33bfec5620706cd12178403e',SOURCE+'/README.md':'50cf5345302614dcf10698f0c537532dc027a76c8d1c9e917c55f2a54ea79e51',SOURCE+'/test_check.py':'3ebe224e8453cec8f30b9edb07af079c5a6339560af07c43fbb493fd9b31e241'}
VERSION='E02-CANVAS-ORDINARY-PHONE-NOTE-AX-3'; MARK='E02_NOTE_AX_SOURCE_OK ';PREFIX='E02_NOTE_AX_REJECT';BEGIN=PREFIX+'_BEGIN';END=PREFIX+'_END'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(n):
    p=ROOT/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular diagnostic input')
    raw=p.read_bytes();need(sha(raw)==PINS[n],'exact diagnostic input hash');return raw
def load(n,name):
    exact(n);s=importlib.util.spec_from_file_location(name,ROOT/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v2=load(V2_DIR+'/adapter.py','e02_ax_exact_v2');c=load(SOURCE+'/check.py','e02_ax_exact_check')
old=v2.old;a=old.a;prior_freeze=v2.freeze;prior_configure=old.configure;original_engine=v2.engine
def freeze(ref):
    prior_freeze(ref);g=a.git
    need(g('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact note AX source freeze');g('merge-base','--is-ancestor',FREEZE,ref);g('merge-base','--is-ancestor',V2_ACT,ref);need(g('rev-parse',V2_ACT+'^{tree}').decode().strip()==V2_TREE,'exact prior actual failed activation')
    for folder in (SOURCE,V2_DIR):need(g('ls-tree','-r',FREEZE,'--',folder)==g('ls-tree','-r',ref,'--',folder),'exact frozen note AX support package')
    for n in PINS:need(exact(n)==g('show',FREEZE+':'+n)==g('show',ref+':'+n),'exact committed note AX input')
def configure(host):
    # Existing closures read old.GENERATED dynamically; preserve the prior hash
    # throughout the complete previous generation, then apply one exact change.
    prior=old.GENERATED;old.GENERATED=c.PRE
    try:prior_configure(host)
    finally:old.GENERATED=prior
    generation=host.generate;need(host.GENERATED==c.PRE,'exact prior generated source')
    def generate(raw):
        saved=old.GENERATED;current=host.GENERATED
        old.GENERATED=c.PRE;host.GENERATED=c.PRE
        try:before=generation(raw)
        finally:old.GENERATED=saved;host.GENERATED=current
        return c.transform(before)
    host.generate=generate;host.GENERATED=c.POST
def configure_all():
    for h in (a.h,a.r.h):configure(h)
    old.GENERATED=c.POST
def marker():return MARK+c.PRE+' '+c.POST
def prepare(ref):
    freeze(ref);a.h.prepare(ref);print(old.marker(),flush=True);print(marker(),flush=True)
def shell(name):
    raw=v2.shell(name);p=(V2_DIR+'/adapter.py').encode();q=(DIR+'/adapter.py').encode();need(raw.count(p)==1,'exact V2 shell anchor');return raw.replace(p,q)
def lines(root):
    p=Path(root)/'run.log'
    if not p.exists():return []
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=8<<20,'bounded diagnostic log')
    return p.read_bytes().decode('utf8','strict').splitlines()
def position(rows,prefix,exact=None):
    hits=[i for i,x in enumerate(rows) if x.startswith(prefix)]
    need(len(hits)==1 and (exact is None or rows[hits[0]]==exact),'exact diagnostic chronology marker');return hits[0]
def source(rows):
    exp=position(rows,'E02_CAPTURE_EXPERIMENT ','E02_CAPTURE_EXPERIMENT '+a.h.EXPERIMENT+' '+c.POST)
    ordinary=position(rows,old.MARK,old.marker());ax=position(rows,MARK,marker());created=position(rows,'E02_CREATED ')
    need(exp<ordinary<ax<created,'exact note AX generated source chronology');return ax
NUM=r'(?:nonfinite|-?(?:[0-9]+(?:\.[0-9]+)?)(?:[eE][+-]?[0-9]+)?)'
FRAME=NUM+r'(?:,'+NUM+r'){3}'
ROW=re.compile(PREFIX+r' role=(quote|heading|editor|scroll-[0-7]) count=(0|[1-9][0-9]{0,9}) exists=(false|true)(?: hittable=(false|true) enabled=(false|true) exactQuote=(false|true) frame=('+FRAME+r') app=('+FRAME+r'))?')
def frame(raw):
    result=[]
    for v in raw.split(','):
        if v=='nonfinite':result.append(None);continue
        need(len(v)<=32 and math.isfinite(float(v)),'finite diagnostic numeric or explicit nonfinite');result.append(float(v))
    return tuple(result)
def decode_row(text):
    m=ROW.fullmatch(text);need(m is not None,'exact diagnostic row syntax')
    role,count,exists,hit,enabled,quote,rect,app=m.groups();count=int(count);need(count<=2**31-1,'bounded diagnostic count')
    if exists=='false':
        need(hit is None,'absent diagnostic element has no frame fields');return dict(role=role,count=count,exists=False)
    need(hit is not None and (role=='quote' or quote=='false'),'exact diagnostic boolean fields')
    return dict(role=role,count=count,exists=True,hittable=hit=='true',enabled=enabled=='true',exactQuote=quote=='true',frame=frame(rect),app=frame(app))
def diagnostic(root,ref,positive=False):
    rows=lines(root);selected=[(i,x) for i,x in enumerate(rows) if x.startswith(PREFIX)]
    if positive:
        source(rows);need(not selected,'rejected note AX cannot pass');return None
    if not selected:return None # Honest pre-UI/other failure can have no probe.
    need(5<=len(selected)<=13 and selected[0][1]==BEGIN and selected[-1][1]==END,'single bounded complete diagnostic block')
    values=[decode_row(x) for _,x in selected[1:-1]]
    need([x['role'] for x in values[:3]]==['quote','heading','editor'],'ordered diagnostic core roles')
    scrolls=values[3:]
    if scrolls:need(len(scrolls)==min(scrolls[0]['count'],8) and all(x['role']=='scroll-'+str(i) and x['count']==scrolls[0]['count'] for i,x in enumerate(scrolls)),'ordered bounded scroll snapshot')
    # Nonatomic snapshots: do not infer existence from query count or require
    # a negative isHittable now, nor assume the rectangle proves a hit point.
    app_frames=[x['app'] for x in values if x['exists']]
    need(not app_frames or all(x==app_frames[0] for x in app_frames),'one captured application frame')
    ax=source(rows);v2.check_marker(root,ref);case=position(rows,'E02_CAPTURE_CASE ','E02_CAPTURE_CASE '+a.h.CASE)
    built=position(rows,'E02 GENERATED BUILD OK ');need(ax<built<case,'exact prior build before diagnostic')
    arms=[]
    for i,x in enumerate(rows):
        if not x.startswith('E02_CAPTURE_ARM '):continue
        fields=x.split();need(len(fields)==4 and len(fields[3])<=32,'exact diagnostic arm syntax')
        stamp=float(fields[3]);need(math.isfinite(stamp) and (not arms or arms[-1][3]<stamp),'ordered finite diagnostic arm times')
        arms.append((i,fields[1],fields[2],stamp))
    begin,end=selected[0][0],selected[-1][0]
    need([(x[1],x[2]) for x in arms] in ([('01-note','start')],[('01-note','start'),('01-note','end'),('02-reopen','start')]) and case<arms[0][0]<=arms[-1][0]<begin<end,'diagnostic belongs to actual active arm')
    clip=arms[-1][1]
    need(not any(x.startswith('E02_CAPTURE_ARM '+clip+' end ') for x in rows) and not any(x.startswith('E02_ACTUAL_NOTE_SAVED ' if clip=='01-note' else 'E02_ACTUAL_NOTE_REOPENED ') for x in rows) and not any(x.startswith('E02 ORIGINAL SAMPLE GATE OK ') for x in rows),'failed arm cannot carry success markers')
    return dict(arm=clip,rows=values)
def engine(ref,prepared):
    m=original_engine(ref,prepared);m.VERSION=VERSION;need(m.GENERATED==c.POST,'exact diagnostic generated identity')
    original=m.native_binding
    def binding(root,mode):
        value=original(root,mode);diagnostic(root,ref,True);return dict(value,noteAXDiagnosticSource=c.POST)
    m.native_binding=binding
    # Keep the exact bounded transport including private streaming TAR, hash,
    # inventory and manifest checks; add only a failure semantic validation
    # before sender inventory recheck and receiver after native-null check.
    transport=a.r.TRANSPORT;raw=a.r.h.regular(transport);need(sha(raw)==a.r.TRANSPORT_SHA,'exact bounded transport source')
    text=raw.decode();m.failure_binding=lambda root:diagnostic(root,ref)
    for name,end,anchor,addition in (
      ('pack','check_bundle',"        native=native_binding(root,mode) if result=='pass' else None\n","        if result=='fail':failure_binding(root)\n"),
      ('check_bundle','verify_zip',"        else:need(manifest['native'] is None,'failure must not carry native pass binding')\n","        if manifest['result']=='fail':failure_binding(root)\n")):
        start='def '+name+'(';stop='def '+end+'(';need(text.count(start)==text.count(stop)==1,'exact transport function boundaries')
        body=text[text.index(start):text.index(stop)];need(body.count(anchor)==1,'exact transport failure anchor')
        exec(compile(body.replace(anchor,anchor+addition,1),str(transport),'exec'),m.__dict__)
    return m
def main():
    args=sys.argv[1:];need(bool(args),'exact diagnostic mode')
    if args[0]=='shell':need(len(args)==2,'exact shell args');sys.stdout.buffer.write(shell(args[1]));return
    v2.freeze=freeze;old.engine=engine;old.VERSION=VERSION;old.verify_freeze=freeze;old.configure_all=configure_all;old.prepare=prepare
    if args[0]=='build':need(len(args)==2,'exact build args');configure_all();v2.build(args[1]);return
    old.main()
if __name__=='__main__':main()
