"""Strict offline A09 observed AX stage and final raw sample-record replay."""
import json, math, re
from typing import Any

SEQUENCE=(
 ("A09_TRAIL","fresh-left",1,1,0),
 ("A09_NOTE",1,False,"A09 ordinary note only"),
 ("A09_TRAIL","ordinary-not-important",1,1,0),
 ("A09_NOTE",2,True,""),
 ("A09_TRAIL","right-future-important",2,1,0),
 ("A09_JUMP",9),
 ("A09_TRAIL","jump-position-with-prior-important",9,9,1),
 ("A09_NOTE",9,True,""),
 ("A09_TRAIL","current-important",9,9,2),
 ("A09_JUMP",1),
 ("A09_TRAIL","return-left-original",1,1,0),
 ("A09_DONE",1),
)
INK={
 1:["雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。","信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"],
 2:["雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。","他把信封迎着灯看了看。那枚邮戳里有一只展翅的小鸟，是从前跟船的邮局用的。"],
 9:["信纸背面画着一条歪歪斜斜的航线，从栈桥一直连到灯塔。旁边是她小时候写的字。","爸爸，你下班的时候，也能看见我吗？"],
 10:["信封内侧还藏着一枚邮戳。日期比外面的晚一天，印泥是父亲惯用的蓝。","她把信纸翻回来。那个一直没敢读的答案，只有小小一行。"],
}
KEY="reader.sample.mist"
NOTE_IDS={0:(False,"A09 ordinary note only",INK[1][0]),1:(True,"",INK[2][0]),8:(True,"",INK[9][0])}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(rows):
    result={}
    for n,v in rows:
        need(n not in result,"duplicate JSON key");result[n]=v
    return result
def parse(raw):
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def num(x):return type(x) in (int,float) and math.isfinite(x)
def normalize(x):
    need(type(x) is str,"expected AX label");return re.sub(r"\s+"," ",x)
def rect(v,side=None):
    need(type(v) is list and len(v)==4 and all(num(x) for x in v),"actual frame schema")
    x,y,w,h=v;need(w>0 and h>0 and x>=0 and y>=0,"positive actual frame")
    if side is not None:
        need(x+w<=951 and y+h<=669 and (x+w<=475.5 if side else x>=475.5),"actual measured side/viewport")
    return v
def fields(raw,anchor,left):
    need(type(raw) is str,"actual hinge feedback");rows={}
    for item in raw.split(" "):
        need(item.count("=")==1,"actual feedback token");k,v=item.split("=");need(k not in rows,"duplicate feedback token");rows[k]=v
    expected=dict(source="api",status="open",mode="book",anchor=str(anchor),pages=f"{left},{left+1}",axis="vertical",size="951x669",seam="475.5")
    need(all(rows.get(k)==v for k,v in expected.items()) and re.fullmatch(r"[0-9]+",rows.get("deg","")) and abs(int(rows["deg"])-180)<=5,"real opened Duo feedback")
def same_frames(a,b):
    return a.keys()==b.keys() and all(all(abs(x-y)<=1 for x,y in zip(a[n],b[n])) for n in a)
def evaluate(log):
    rows=[]
    for line in log.splitlines():
        if line.startswith("A09_"):
            kind,sep,raw=line.partition(" ");need(bool(sep),"A09 marker syntax");rows.append((kind,parse(raw)))
    need(len(rows)==len(SEQUENCE),"exact actual stage count")
    last=0;baseline={};stages={}
    for (kind,obj),expected in zip(rows,SEQUENCE):
        need(kind==expected[0] and type(obj) is dict and num(obj.get("epoch")) and obj["epoch"]>last,"actual ordered marker chronology");last=obj["epoch"]
        if kind=="A09_TRAIL":
            _,stage,anchor,left,marks=expected
            need(set(obj)=={"stage","anchor","left","marks","caption","captionFrame","feedback","appFrame","ink","footers","hinge","epoch"},"exact observed trail marker")
            need(obj["stage"]==stage and all(type(obj[n]) is int and obj[n]==v for n,v in (("anchor",anchor),("left",left),("marks",marks))),"actual trail identity")
            fields(obj["feedback"],anchor,left);need(num(obj["hinge"]) and abs(obj["hinge"]-math.pi)<0.05,"actual hinge angle")
            w=rect(obj["appFrame"]);need(abs(min(w[2:])-669)<=1 and abs(max(w[2:])-951)<=1,"actual inner app frame")
            need(normalize(obj["caption"])==f"阅读位置 {100*left//12}% · 至此重点 {marks} 处","actual caption position/count")
            cf=rect(obj["captionFrame"],True);geometry={}
            ink_ids={f"ink-{page-1}-{i}" for page in (left,left+1) for i in range(len(INK[page]))}
            footer_ids={f"page-{page}" for page in (left,left+1)}
            need(type(obj["ink"]) is dict and set(obj["ink"])==ink_ids and type(obj["footers"]) is dict and set(obj["footers"])==footer_ids,"exact original rendered text inventory")
            for page in (left,left+1):
                within_left=page==left;fid=f"page-{page}";footer=obj["footers"][fid]
                need(type(footer) is dict and set(footer)=={"label","frame"} and normalize(footer["label"])==f"{page} / 12","actual footer")
                f=rect(footer["frame"],within_left);geometry[fid]=f
                if within_left:need(cf[1]+cf[3]<=f[1]+1,"caption above original footer")
                for i,text in enumerate(INK[page]):
                    n=f"ink-{page-1}-{i}";row=obj["ink"][n]
                    need(type(row) is dict and set(row)=={"label","frame"} and row["label"]==text,"actual original printed paragraph")
                    f=rect(row["frame"],within_left);geometry[n]=f
                    if within_left:need(f[1]+f[3]<=cf[1]+1,"caption below original ink")
            if left in baseline:need(same_frames(baseline[left],geometry),"original ink/footer bounds changed")
            else:baseline[left]=geometry
            stages[stage]={"anchor":anchor,"left":left,"marks":marks,"positionPercent":100*left//12}
        elif kind=="A09_NOTE":
            _,page,important,text=expected
            need(set(obj)=={"page","important","text","quote","epoch"} and type(obj["page"]) is int and obj["page"]==page and obj["important"] is important and obj["text"]==text and obj["quote"]==INK[page][0],"actual note draft identity")
        elif kind=="A09_JUMP":
            need(set(obj)=={"page","epoch"} and type(obj["page"]) is int and obj["page"]==expected[1],"actual contents action")
        else:
            need(set(obj)=={"anchor","epoch"} and type(obj["anchor"]) is int and obj["anchor"]==1,"actual final anchor")
    return stages
def validate_final_record(raw):
    """Read-only exact selected JSON data from genuine sample defaults, never create it."""
    need(type(raw) is bytes and 0<len(raw)<=1<<20,"actual selected record bytes")
    r=parse(raw)
    need(type(r) is dict and type(r.get("page")) is int and r["page"]==0 and r.get("bookmarks")==[] and (r.get("continuous") is None or r.get("continuous") is False) and r.get("paragraphCount") is None,"actual final fixed page")
    v=r.get("visited");need(type(v) is list and all(type(n) is int for n in v) and len(v)==4 and set(v)=={0,1,8,9},"exact nonsequential committed pages")
    notes=r.get("annotations");need(type(notes) is dict and set(notes)=={str(n) for n in NOTE_IDS},"exact actual annotations")
    for n,(important,text,quote) in NOTE_IDS.items():
        row=notes[str(n)];need(type(row) is dict and {"important","text","quote"}<=set(row) and not set(row)-{"important","text","quote","subject","evidenceTerms","capturedRevision"},"actual annotation schema")
        need(row["important"] is important and row["text"]==text and row["quote"]==quote,"actual persisted annotation")
        need(row.get("subject") is None or (type(row["subject"]) is str and row["subject"] in quote),"actual subject attestation")
        need(row.get("evidenceTerms") is None and row.get("capturedRevision") is None,"fixed sample record, no imported claim")
    return dict(page=0,seen=sorted(v),positionPercent=100//12,seenPercent=100*len(v)//12,importantPages=[1,8])
def replay(log,final_record):
    return dict(stages=evaluate(log),record=validate_final_record(final_record),visualReview="pending",physicalDuo=False,continuous=False,imported=False)
