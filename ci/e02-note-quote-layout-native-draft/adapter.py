"""Exact E02 preliminary quote-layout adapter; original action and evidence gates remain mandatory."""
import hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
DIR='ci/e02-note-quote-layout-native-draft'; SOURCE='ci/e02-note-quote-layout-draft'
FREEZE='a32790b9f188f9d18c904dfa74759b944a88c8f1';TREE='2cfffcc6d04fd680c0fb43a8da68874a73d63cac'
V3_ACT='406cd2e99aff789542d18d619f0578a1ef4df528';V3_TREE='ce9fcf8b02184f2f6a74ebc2cf8856579077fe50'
V2_ACT='3473de49d66dba3769b6a826b4fce01ed7c0a1c6'; V2_TREE='b7639800e545a626b462f2aee31b1242d0161a32'; V2_DIR='ci/e02-ordinary-build-ref-draft'
PINS={V2_DIR+'/adapter.py':'c2d1bc1be9238edadebf0b60e9ad595ad7b3496ea0616815df46088fe0a99e3e',SOURCE+'/check.py':'2bf5e787c4c62324042b25b7e312b9df5cf5b3a8a539267d088f0896ba0d0406',SOURCE+'/README.md':'ccd05b3472b695af8eb810eb58eb0288daa1beb686d8b8b8794f0aeb76ed4b64',SOURCE+'/test_check.py':'de6d30ffa2b6aa047a54430bb3b150a8a4197514d1ecef33341451bc580881da'}
VERSION='E02-CANVAS-ORDINARY-PHONE-QUOTE-LAYOUT-4'; MARK='E02_NOTE_QUOTE_LAYOUT_SOURCE_OK ';PREFIX='E02_NOTE_QUOTE_LAYOUT_OK';LAYOUT=PREFIX+' preliminaryAXOnly=true exact=1 contained=1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(n):
    p=ROOT/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular quote layout input')
    raw=p.read_bytes();need(sha(raw)==PINS[n],'exact quote layout input hash');return raw
def load(n,name):
    exact(n);s=importlib.util.spec_from_file_location(name,ROOT/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v2=load(V2_DIR+'/adapter.py','e02_ax_exact_v2');c=load(SOURCE+'/check.py','e02_ax_exact_check')
old=v2.old;a=old.a;prior_freeze=v2.freeze;prior_configure=old.configure;original_engine=v2.engine
def freeze(ref):
    prior_freeze(ref);g=a.git
    need(g('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact quote layout source freeze');g('merge-base','--is-ancestor',FREEZE,ref);g('merge-base','--is-ancestor',V2_ACT,ref);need(g('rev-parse',V2_ACT+'^{tree}').decode().strip()==V2_TREE,'exact prior actual failed activation')
    need(g('rev-parse',V3_ACT+'^{tree}').decode().strip()==V3_TREE,'exact prior V3 failed activation');g('merge-base','--is-ancestor',V3_ACT,ref)
    for folder in (SOURCE,V2_DIR):need(g('ls-tree','-r',FREEZE,'--',folder)==g('ls-tree','-r',ref,'--',folder),'exact frozen quote layout support package')
    for n in PINS:need(exact(n)==g('show',FREEZE+':'+n)==g('show',ref+':'+n),'exact committed quote layout input')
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
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=8<<20,'bounded quote layout log')
    return p.read_bytes().decode('utf8','strict').splitlines()
def position(rows,prefix,exact=None):
    hits=[i for i,x in enumerate(rows) if x.startswith(prefix)]
    need(len(hits)==1 and (exact is None or rows[hits[0]]==exact),'exact quote layout chronology marker');return hits[0]
def source(rows):
    exp=position(rows,'E02_CAPTURE_EXPERIMENT ','E02_CAPTURE_EXPERIMENT '+a.h.EXPERIMENT+' '+c.POST)
    ordinary=position(rows,old.MARK,old.marker());ax=position(rows,MARK,marker());created=position(rows,'E02_CREATED ')
    need(exp<ordinary<ax<created,'exact quote layout generated source chronology');return ax
def layout_binding(root):
    rows=lines(root);source(rows)
    hits=[i for i,x in enumerate(rows) if x.startswith(PREFIX)]
    need(len(hits)==2 and all(rows[i]==LAYOUT for i in hits),'exact two preliminary AX quote layout markers')
    need(not any(x.startswith(('E02_NOTE_AX_REJECT','E02_NOTE_AX_SOURCE_OK ')) for x in rows),'old diagnostic cannot be new positive proof')
    case=position(rows,'E02_CAPTURE_CASE ','E02_CAPTURE_CASE '+a.h.CASE)
    arm1=position(rows,'E02_CAPTURE_ARM 01-note start ');end1=position(rows,'E02_CAPTURE_ARM 01-note end ')
    arm2=position(rows,'E02_CAPTURE_ARM 02-reopen start ');end2=position(rows,'E02_CAPTURE_ARM 02-reopen end ')
    saved=position(rows,'E02_ACTUAL_NOTE_SAVED ','E02_ACTUAL_NOTE_SAVED offset=12 original=1 font=20')
    refont=position(rows,'E02_ACTUAL_NOTE_REFLOW ','E02_ACTUAL_NOTE_REFLOW offset=12 original=1 font=22')
    cold=position(rows,'E02_ACTUAL_COLD_READER ','E02_ACTUAL_COLD_READER offset=12 original=1 font=22')
    reopened=position(rows,'E02_ACTUAL_NOTE_REOPENED ','E02_ACTUAL_NOTE_REOPENED offset=12 original=1 font=22')
    need(case<arm1<hits[0]<saved<refont<end1<arm2<cold<hits[1]<reopened<end2,'exact ordered preliminary quote layout markers in both real arms')
    return dict(source=c.POST,scope='preliminaryAXOnly',opticalReview='pending',arms=['01-note','02-reopen'])
def engine(ref,prepared):
    m=original_engine(ref,prepared);m.VERSION=VERSION;need(m.GENERATED==c.POST,'exact quote layout generated identity')
    original=m.native_binding
    def binding(root,mode):
        # Existing strict actual record, UI, original raw sample+PTS, span,
        # decoder, source/build/ref and cleanup checks all run first.
        value=original(root,mode)
        return dict(value,noteQuoteLayout=layout_binding(root))
    m.native_binding=binding;return m
def main():
    args=sys.argv[1:];need(bool(args),'exact quote layout mode')
    if args[0]=='shell':need(len(args)==2,'exact shell args');sys.stdout.buffer.write(shell(args[1]));return
    v2.freeze=freeze;old.engine=engine;old.VERSION=VERSION;old.verify_freeze=freeze;old.configure_all=configure_all;old.prepare=prepare
    if args[0]=='build':need(len(args)==2,'exact build args');configure_all();v2.build(args[1]);return
    old.main()
if __name__=='__main__':main()
