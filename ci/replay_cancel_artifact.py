from pathlib import Path
import re, struct
from voice_stages import cancel_pair

base=Path("proof")
text=next(base.rglob("a04-summary.txt")).read_text()
events=[]
for row in text.splitlines():
    m=re.fullmatch(r"([0-9.]+)ms s(\d+) g(\d+) (\w+) mark(?: quality=(\w+))?",row)
    if m:
        t,s,g,k,q=m.groups()
        events.append(dict(ns=round(float(t)*1e6),speaker=int(s),generation=int(g),stage=k,quality=q))
    elif " mark" in row: raise ValueError("unparsed event")
assert events[-1]["stage"]=="didCancel" and events[-1]["generation"]==11
cancel_pair(events)
print("Duo artifact 52285836507: original mark sequence accepted",len(events))
data=next(base.rglob("continuous.mp4")).read_bytes()
def atom(key):
    i=data.index(key)
    return i+4
def u(pos):
    return int.from_bytes(data[pos:pos+4],"big")
i=atom(b"mvhd")
duration=(u(i+16)/u(i+12) if not data[i] else int.from_bytes(data[i+24:i+32],"big")/u(i+20))
j=atom(b"stts")
entries=[struct.unpack_from(">II",data,j+8+n*8) for n in range(u(j+4))]
print("original bytes",len(data),"duration",duration,"samples",sum(x for x,_ in entries))
assert duration>0 and sum(x for x,_ in entries)>10
for p in base.rglob("record.status"):
    status=p.read_text()
    assert "alive_at_stop=True exit=0" in status
    elapsed=float(status.split("seconds=")[1])
    print("recorder alive, exit 0",elapsed)
    assert elapsed-4 <= duration <= elapsed+8
