"""B02 native-before-tap audit and independent static poster visual gate."""
import hashlib,io,json,math
from pathlib import Path
REST_SHA="1d36c17473221c17727a46d2e666d9875c3f72d6d65234119a91ef737a12473f"
BOOK_SHA="30a95150d6aa9356debbc6e1699afe25e5b04391f20001f026f254790fa0e82e"
PIXELS=(1206,2622)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(value):
    need(type(value) in (float,int) and math.isfinite(value),"invalid actual epoch")
    return float(value)
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(rows):
    out={}
    for k,v in rows:need(k not in out,"duplicate marker key");out[k]=v
    return out
def marker(raw,keys):
    need(type(raw) is bytes and 0<len(raw)<=4096,"bounded actual marker")
    data=json.loads(raw,object_pairs_hook=pairs)
    need(type(data) is dict and set(data)==set(keys),"exact marker shape")
    return {k:num(v) for k,v in data.items()}
def audit(raw):
    need(type(raw) is bytes and 0<len(raw)<=2<<20,"bounded native audit")
    rows=[]
    for line in raw.decode("utf8","strict").splitlines():
        part=line.split("\t",3);need(len(part)==4 and part[0].isdigit() and 0<int(part[0])<=2**31-1 and part[3],"invalid audit row")
        rows.append((int(part[0]),num(float(part[1])),num(float(part[2])),part[3]))
    need(rows and len({p for p,_,_,_ in rows})==1 and all(a[1]<=b[1] and a[2]<=b[2] for a,b in zip(rows,rows[1:])),"single ordered actual process")
    return rows
def prefix(a,b):return a==b or b.startswith(a+b"\n")
def gate(raw,launch,request,capture_start,capture_end):
    rows=audit(raw);launch,request,capture_start,capture_end=map(num,(launch,request,capture_start,capture_end))
    need(launch<=request<=capture_start<=capture_end<=request+55,"actual capture chronology")
    names=[r[3] for r in rows]
    labels=("threshold-shown","canopy-decoder-failed","canopy-complete")
    need(all(names.count(n)==1 for n in labels),"missing/duplicate actual decoder fallback")
    i,j,k=map(names.index,labels)
    need(i<j and k==j+1 and 0<=rows[k][1]-rows[j][1]<=1 and launch<=rows[i][2]<=rows[j][2]<=rows[k][2]<=capture_start,"real failure must precede immediate poster completion")
    need(not any(n in names for n in ("threshold-tap","canopy-skipped","entry-source-programmatic","threshold-ready","controls-enabled")),"poster observation before any entry or skip")
    need(rows[0][2]>=launch and rows[-1][2]<=capture_end,"same current audit time window")
    return {"pid":rows[0][0],"failureEpoch":rows[j][2],"completeEpoch":rows[k][2],"auditSHA256":sha(raw)}
def final(before,after,launch,ack,tap,end):
    need(prefix(before,after),"native audit not append-only")
    a,b=audit(before),audit(after);need(a[0][0]==b[0][0],"same actual app PID")
    launch,ack,tap,end=map(num,(launch,ack,tap,end));need(launch<=ack<=tap<=end,"real tap after host ACK")
    labels=[r[3] for r in b]
    need(labels.count("canopy-decoder-failed")==labels.count("canopy-complete")==labels.count("threshold-tap")==labels.count("threshold-ready")==1,"exact actual failure and entry milestones")
    need("canopy-skipped" not in labels and "entry-source-programmatic" not in labels,"no skipped/programmatic entry")
    i=labels.index("threshold-tap");j=labels.index("threshold-ready")
    need(i<j and tap<=b[i][2]<=b[j][2]<=end and any(r[3]=="controls-enabled" and b[i][2]<=r[2]<=end for r in b[i+1:]),"actual entry not ready")
    need(b[-1][2]<=end and b[0][2]>=launch,"native audit chronology")
    return {"pid":b[0][0],"tapEpoch":b[i][2],"readyEpoch":b[j][2],"auditSHA256":sha(after)}
def poster(raw,rest,book):
    """Actual native screenshot: compare full-width 6:7 portrait art at unknown y.
    No visual claim from callbacks or synthetic images; raw PNG separately kept.
    """
    from PIL import Image,ImageChops,ImageStat
    need(sha(rest)==REST_SHA and sha(book)==BOOK_SHA,"exact existing poster references")
    need(type(raw) is bytes and 0<len(raw)<=24<<20 and raw.startswith(b"\x89PNG\r\n\x1a\n"),"bounded original PNG")
    def open_rgb(data,size):
        f=Image.open(io.BytesIO(data));need(f.format=="PNG" and f.size==size,"exact original visual dimensions");f.load()
        return f.convert("RGB")
    a=open_rgb(rest,(1080,1260)).resize((90,105),Image.Resampling.LANCZOS)
    b=open_rgb(book,(1080,1260)).resize((90,105),Image.Resampling.LANCZOS)
    native=open_rgb(raw,PIXELS).resize((90,196),Image.Resampling.LANCZOS)
    def score(x,y):return sum(ImageStat.Stat(ImageChops.difference(x,y)).mean)/3
    rs=[];bs=[]
    for y in range(196-105+1):
        panel=native.crop((0,y,90,y+105))
        rs.append((score(panel,a),y));bs.append((score(panel,b),y))
    rest_error,y=min(rs);book_error,_=min(bs)
    # Fixed conservative separation; fail closed on white/blank/unknown
    # artwork, wrong size, original launch art, or ambiguous measurement.
    need(rest_error<=10 and book_error-rest_error>=10,"actual static CanopyRest not established")
    return {"restMAE":rest_error,"bookMAE":book_error,"downsampleTop":y,"pixels":list(PIXELS),"snapshotSHA256":sha(raw)}
