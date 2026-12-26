"""Read-only D10 original integer timestamp diagnostic. Never music/video edit or receipt pass."""
import argparse, collections, hashlib, itertools, json, os, re, stat, types
from fractions import Fraction
from pathlib import Path
TABLE='ci/original_sample_table.py'
TABLE_SHA='85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5'
MAX_SAMPLES=2_000_000
MAX_LEDGER=128<<20
def need(ok,msg):
    if not ok:raise ValueError(msg)
def identity(path):
    p=Path(path);need(p.is_absolute() and p.resolve()==p,'unsafe original path')
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=1<<30,'unsafe original')
        h=hashlib.sha256();count=0
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk);count+=len(chunk)
        b=os.fstat(f.fileno())
    z=p.lstat();fields=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    need(count==a.st_size and fields(a)==fields(b)==fields(z),'original changed')
    return fields(a),h.hexdigest()
def load_table(repo):
    p=Path(repo).resolve()/TABLE;need(p.resolve()==p and p.is_file(),'unsafe strict sample source')
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==TABLE_SHA,'strict sample source drift')
    m=types.ModuleType('d10_original_strict_table');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def integer(value):
    if type(value) is str and re.fullmatch(r'-?[0-9]{1,20}',value):value=int(value)
    return value if type(value) is int and -(1<<63)<=value<(1<<63) else None
def deltas(values):
    equal=backward=0;examples=[];maxgap=None
    for i,(a,b) in enumerate(zip(values,values[1:]),1):
        if a is None or b is None:continue
        d=b-a
        maxgap=d if maxgap is None else max(maxgap,d)
        if d==0:equal+=1
        if d<0:backward+=1
        if d<=0 and len(examples)<12:examples.append(dict(index=i,prior=a,actual=b,delta=d))
    return dict(equalAdjacent=equal,backwardAdjacent=backward,firstNonIncreasing=examples,maxAdjacentGapTicks=maxgap)
def counts(values):
    present=[v for v in values if v is not None];freq=collections.Counter(present)
    return dict(samples=len(values),missing=len(values)-len(present),unique=len(freq),
                repeatedInstances=len(present)-len(freq),
                firstRepeatedTicks=list(itertools.islice((dict(tick=k,count=v) for k,v in freq.items() if v>1),12)))
def encoded_report(table):
    raw=table['compositionPTS'];n=table['count'];scale=table['timescale']
    need(type(n) is int and 1<n<=MAX_SAMPLES and len(raw)==n and type(scale) is int and 0<scale<=1_000_000_000 and all(type(x) is int for x in raw),'invalid original table')
    # Encoded composition metadata is in decode order; adjacent reversals
    # are reported only as order facts, not labelled visual regressions.
    return dict(codec=table['codec'],pixels=table['pixels'],timescale=scale,
                composition=counts(raw),decodeOrderCompositionDeltas=deltas(raw),
                compositionMinTick=min(raw),compositionMaxTick=max(raw),
                scope='encoded-composition-metadata-only')
def frame_report(table,frames,time_base):
    need(type(frames) is list and 1<len(frames)<=MAX_SAMPLES,'frame ledger bound')
    need(all(type(f) is dict for f in frames),'frame ledger row schema')
    need(type(time_base) is str and re.fullmatch(r'[0-9]{1,10}/[0-9]{1,10}',time_base),'invalid frame clock syntax')
    scale=Fraction(time_base);need(scale>0 and scale.numerator<=1_000_000_000 and scale.denominator<=1_000_000_000,'invalid frame clock')
    raw=[integer(f.get('pts')) for f in frames]
    best=[integer(f.get('best_effort_timestamp')) for f in frames]
    dts=[integer(f.get('pkt_dts')) for f in frames]
    differences=sum(a is not None and b is not None and a!=b for a,b in zip(raw,best))
    mapped=[];nonintegral=0
    for value in raw:
        if value is None:continue
        tick=value*scale*table['timescale']
        if tick.denominator!=1:nonintegral+=1
        else:mapped.append(tick.numerator)
    encoded=collections.Counter(table['compositionPTS']);actual=collections.Counter(mapped)
    raw_counts=counts(raw);best_counts=counts(best)
    # Never use the inferred/best-effort or DTS value in an original comparison.
    comparable=not raw_counts['missing'] and not nonintegral
    return dict(scope='external-frame-ledger-diagnostic-only',timeBase=str(scale),
                rawFramePTS=raw_counts,rawFrameDeltas=deltas(raw),
                inferredBestEffort=best_counts,inferredBestEffortDeltas=deltas(best),
                inferredDiffersFromRaw=differences,reportedFrameDTS=counts(dts),
                reportedFrameDTSDeltas=deltas(dts),nonIntegralMediaTicks=nonintegral,
                comparableRawClock=comparable,exactEncodedCount=(len(frames)==table['count']),
                rawToEncodedMultisetEqual=(actual==encoded if comparable else None),
                missingEncodedInstances=sum((encoded-actual).values()) if comparable else None,
                extraDecodedInstances=sum((actual-encoded).values()) if comparable else None)
def audit(repo,path,frames=None,time_base=None):
    path=Path(path);before=identity(path);table=load_table(repo).read(path)
    report=dict(scope='read-only-timestamp-diagnostic-not-native-pass',originalIdentity={'bytes':before[0][2],'sha256':before[1]},encoded=encoded_report(table),nativeAVFoundation='not-evaluated',visual='not-evaluated')
    if frames is not None:report['externalFrames']=frame_report(table,frames,time_base)
    need(identity(path)==before,'original changed during diagnostic')
    return report
def read_ledger(path):
    p=Path(path);fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=MAX_LEDGER,'unsafe external frame ledger')
        raw=f.read(MAX_LEDGER+1);b=os.fstat(f.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'external frame ledger changed')
    def unique(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate frame ledger key');d[k]=v
        return d
    obj=json.loads(raw,object_pairs_hook=unique)
    return obj['frames'] if type(obj) is dict else obj
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True);p.add_argument('--original',required=True);p.add_argument('--frames-json');p.add_argument('--time-base');a=p.parse_args()
    need(bool(a.frames_json)==bool(a.time_base),'supply actual raw frame ledger and actual rational time base together')
    result=audit(a.repo,Path(a.original).absolute(),read_ledger(a.frames_json) if a.frames_json else None,a.time_base)
    print(json.dumps(result,sort_keys=True,indent=2))
    # A diagnostic may reject an anomaly. Zero means no such anomaly was
    # identified by available diagnostic inputs, NEVER the native gate.
    e=result['encoded'];f=result.get('externalFrames')
    invalid=e['composition']['repeatedInstances']>0
    if f:invalid=invalid or not f['exactEncodedCount'] or f['rawToEncodedMultisetEqual'] is not True or f['rawFrameDeltas']['equalAdjacent']>0 or f['rawFrameDeltas']['backwardAdjacent']>0 or f['inferredDiffersFromRaw']>0
    return 1 if invalid else 0
if __name__=='__main__':raise SystemExit(main())
