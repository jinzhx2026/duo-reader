"""Offline endpoint verifier draft. Does not replace movie/decode/receipt verifier."""
import json
import math
import re
from pathlib import Path

PHASES = ("outer-ready", "outer-before", "inner", "inner-controls", "outer-after", "outer-controls", "outer-final")
TEXT = ("落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def num(x):
    require(type(x) in (float,int) and math.isfinite(x), "bad numeric evidence")
    return float(x)

def near(x,y,tol):
    require(abs(num(x)-y)<=tol, "wrong measured value")

def rect(x):
    require(type(x)==list and len(x)==4, "bad frame shape")
    u,v,w,h=map(num,x)
    require(w>0 and h>0,"empty frame")
    return u,v,w,h

def object_pairs(items):
    data={}
    for k,v in items:
        require(k not in data, "duplicate JSON key")
        data[k]=v
    return data

def strict_load(p):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size<=8192,"missing bounded endpoint evidence")
    return json.loads(p.read_text(), object_pairs_hook=object_pairs)

def endpoints(path, open):
    rows=strict_load(path)
    require(type(rows)==list and len(rows)==2,"need two endpoint samples")
    width,height=(951,669) if open else (466,678)
    times=[]
    expected = {"source":"api","status":"open" if open else "closed",
                "size":f"{width}x{height}","axis":"vertical" if open else "none",
                "title":"OrbitHarbor"}
    for row in rows:
        require(set(row)=={"epoch","nativeRadians","viewport","appFrame","ink"},"wrong endpoint shape")
        times.append(num(row["epoch"]))
        near(row["nativeRadians"], math.pi if open else 0, .05)
        tokens=row["viewport"].split()
        fields=object_pairs([x.split("=",1) for x in tokens])
        require(set(fields)==set(expected)|{"seam","deg"} and all(fields[k]==v for k,v in expected.items()),"wrong actual viewport")
        near(float(fields["deg"]),180 if open else 0,5)
        near(float(fields["seam"]),width/2 if open else 0,1)
        _,_,aw,ah=rect(row["appFrame"])
        if open:
            near(min(aw,ah),height,2)
            near(max(aw,ah),width,2)
        else:
            near(aw,width,2)
            near(ah,height,2)
        require(len(row["ink"])==2,"wrong fixture count")
        for i,ink in enumerate(row["ink"]):
            require(set(ink)=={"index","text","frame"} and type(ink["index"])==int and ink["index"]==i and ink["text"]==TEXT[i],"fixture drift")
            x,y,w,h=rect(ink["frame"])
            require(x>=0 and y>=0 and x+w<=width and y+h<=height,"original text outside viewport")
    require(times[0]<times[1],"stale endpoint samples")
    return times

def request(path, open):
    obj=strict_load(path)
    require(set(obj)=={"epoch","fromRadians","toRadians"},"bad request shape")
    near(obj["fromRadians"],0 if open else math.pi,.05)
    near(obj["toRadians"],math.pi if open else 0,.05)
    return num(obj["epoch"])

def verify(folder, released, runner_end, host_stop, logs):
    require(num(released)<num(runner_end)<=num(host_stop),"bad capture window")
    def marks(stage):
        name="transition-"+stage
        matches=re.findall(r"(?m)^\s*D09 "+re.escape(name)+r" ([0-9]+(?:\.[0-9]+)?)\s*$",logs)
        require(len(matches)==1,"missing/duplicate mark "+name)
        return num(float(matches[0]))
    samples={}
    for phase in PHASES:
        samples[phase]=endpoints(folder/("transition-"+phase+".json"),phase.startswith("inner"))
        require(samples[phase][-1]<=marks(phase),"endpoint after marked")
    opening=request(folder/"transition-unfold-request.json",True)
    closing=request(folder/"transition-fold-request.json",False)
    a,b,c,d,e,f,g=[samples[p] for p in PHASES]
    # Need timestamp order of actual action requests, native returns, endpoint
    # observations and enabled controls; don't claim continuous hinge telemetry.
    chain=[a[0],a[1],marks("outer-ready"),released,b[0],b[1],
        marks("outer-before"),opening,marks("unfold-request"),marks("unfold-returned"),
        c[0],c[1],marks("inner"),marks("inner-tools"),marks("inner-listen"),
        marks("inner-listen-enabled"),marks("inner-hide"),d[0],d[1],marks("inner-controls"),
        closing,marks("fold-request"),marks("fold-returned"),e[0],e[1],
        marks("outer-after"),marks("outer-tools"),marks("outer-listen"),
        marks("outer-listen-enabled"),marks("outer-hide"),f[0],f[1],
        marks("outer-controls"),runner_end,host_stop,g[0],g[1],marks("outer-final")]
    require(all(x<=y for x,y in zip(chain,chain[1:])),"endpoint/operation outside paired recording window")
    return dict(firstNativeRequest=opening,lastStableRecordedEndpoint=f[-1],lastPostRecordingEndpoint=g[-1])
