"""E02-CANVAS-2 gross original PTS-to-actual UI arm span adjunct; no optical inference."""
import argparse,hashlib,importlib.util,json,math,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CI=HERE.parent
BASE=CI/'e02-generated-scope-draft/adapter.py';BASE_SHA='615055dfb1a21f6e814577c1e7dc33da65cac442ed0d53b8247e731bf46a4ec5'
def need(ok,msg):
    if not ok:raise ValueError(msg)
need(BASE.is_file() and not BASE.is_symlink() and BASE.stat().st_nlink==1 and hashlib.sha256(BASE.read_bytes()).hexdigest()==BASE_SHA,'exact frozen E02 V2 adapter drift')
spec=importlib.util.spec_from_file_location('e02_exact_span_base',BASE);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
MARK='E02 ORIGINAL GROSS SPAN OK ';SCOPE='gross-original-metadata-span-only';TOL=2.
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'actual finite original timing');return float(v)
def parse(raw):return json.loads(raw,object_pairs_hook=a.g.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite evidence JSON')))
def coverage(root,*,prepared):
    # Caller first runs original native/sample predicate or authenticated replay.
    d,_,_,old=a.h.modules(prepared);old.CLIPS=a.h.CLIPS
    pts=old.decoder_rows(d.evidence_file(root/'pts.txt',4<<20));rows=[parse(x) for x in d.evidence_file(root/'clips.jsonl',128<<10).splitlines()];need(all(type(x) is dict and x.get('clip') in a.h.CLIPS for x in rows),'exact original clip inventory');out={};prior_stop=0.
    for name in a.h.CLIPS:
        events=[x for x in rows if x['clip']==name];need([x.get('phase') for x in events]==['request','ready','released','result','stop','original'],'exact original recorder phases');req,ready,released,result,stop,original=events
        start,finish=num(req['runner']),num(result['runner']);st=[num(x['epoch']) for x in events];need(prior_stop<=start<=st[0]<=st[1]<=st[2]<=finish<=st[3]<=st[4]<=st[5],'actual ordered original UI/recorder times')
        # This test has ordered saved/refont/reopen markers, but no distinct
        # checkpoint epochs. Arm end is the actual UI runner end signal after
        # the final required state assertion. Do not invent per-marker time.
        stamps=pts[name];first=num(stamps[0]);span=num(stamps[-1])-first;ready_to_finish=finish-st[1];release_to_finish=finish-st[2];stop_to_request=st[4]-st[0]
        need(-0.01<=first<=1 and 0<span and span>=max(ready_to_finish,release_to_finish)-TOL and span<=stop_to_request+TOL,'gross original span incompatible with actual UI/recording window '+name)
        out[name]=dict(scope=SCOPE,firstPTS=first,spanSeconds=span,readyToFinishSeconds=ready_to_finish,releaseToFinishSeconds=release_to_finish,stopToRequestSeconds=stop_to_request,maxGapSeconds=max(b-c for c,b in zip(stamps,stamps[1:])),sampleCount=len(stamps));prior_stop=st[4]
    return out

def gate(ref):
    a.h.gate(ref);root=a.OUT;value=coverage(root,prepared=True);print(MARK+a.g.canonical(value).decode(),flush=True)
def derived_shell(name):
    raw=a.derived_shell(name);old=b'ci/e02-generated-scope-draft/adapter.py';new=b'ci/e02-generated-span-draft/span.py';need(raw.count(old)==1,'exact V2 shell adapter anchor');return raw.replace(old,new)
def engine(commit,prepared):
    m=a.engine(commit,prepared);original=m.native_binding
    def bind(root,mode):
        value=original(root,mode);span=coverage(Path(root),prepared=prepared);lines=(Path(root)/'run.log').read_bytes().decode('utf8','strict').splitlines();hits=[i for i,x in enumerate(lines) if x.startswith(MARK)];old=[i for i,x in enumerate(lines) if x.startswith('E02 ORIGINAL SAMPLE GATE OK ')];need(len(hits)==len(old)==1 and old[0]<hits[0] and lines[hits[0]]==MARK+a.g.canonical(span).decode(),'actual exact original span marker missing/drift');return dict(**value,originalGrossSpan=span)
    m.native_binding=bind;return m

def main():
    args=sys.argv[1:];mode=args[0]
    if mode=='shell':sys.stdout.buffer.write(derived_shell(args[1]));return
    if mode=='gate':gate(args[1]);return
    if mode in ('pack','verify'):
        p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--commit',required=True)
        if mode=='pack':p.add_argument('--proof',type=Path,default=a.OUT);p.add_argument('--result',choices=('pass','fail'),required=True)
        else:p.add_argument('archive');p.add_argument('--zip-sha',required=True);p.add_argument('--cipher-sha',required=True);p.add_argument('--identity',required=True);p.add_argument('--age',default='age')
        x=p.parse_args(args[1:]);a.h.verify_source_freeze(x.commit);m=engine(x.commit,mode=='pack')
        if mode=='pack':need(os.environ.get('GITHUB_RUN_ID')==x.run and os.environ.get('GITHUB_SHA')==x.commit and a.git('rev-parse','HEAD').decode().strip()==x.commit,'actual sender identity');m.pack(x.proof,sys.stdout.buffer,x.result,'phone',x.run,x.commit)
        else:print('PRIVATE E02 V2 SPAN RECEIPT VERIFIED',m.verify_zip(x.archive,x.zip_sha,x.cipher_sha,'phone',x.run,x.commit,x.identity,x.age))
        return
    os.execv(sys.executable,[sys.executable,'-I','-B',str(BASE),*args])
if __name__=='__main__':main()
