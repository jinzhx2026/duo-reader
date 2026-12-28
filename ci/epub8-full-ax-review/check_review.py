"""Verify one exact AX review diff and geometry counterexamples, no XCTest."""
from pathlib import Path
from hashlib import sha256
from difflib import unified_diff
from math import isfinite
a=Path("base.py").read_bytes()
def need(ok):
 if not ok: raise ValueError("review invariant")
need(sha256(a).hexdigest()=="6b8c2d42ab066f2f58a5e157f4edab4cfb71f590f2853af4fe50bd2d8fdbad62")
s=a.decode()
old="            guard valid(clipped), clipped.height >= min(20, inkFrame.height) else { return false }"
new="            guard valid(clipped), clipped == inkFrame else { return false }"
need(s.count(old)==1)
t=s.replace(old,new,1)
need(t.replace(new,old,1)==s)
compile(t,"check.py","exec")
delta="".join(unified_diff(s.splitlines(True),t.splitlines(True),"a/check.py","b/check.py"))
Path("COMPLETE_AX_FRAME.review.diff").write_text(delta)
def valid(r):return all(map(isfinite,r)) and r[0]<r[2] and r[1]<r[3]
def accepted(view,ink):
 if not(valid(view) and valid(ink)):return False,False
 a,b,c,d=view;x,y,z,w=ink
 clipped=(max(a,x),max(b,y),min(c,z),min(d,w))
 return valid(clipped) and clipped[3]-clipped[1]>=min(20,w-y),valid(clipped) and clipped==ink
v=(0,0,200,300)
for ink,expect in (
 ((0,0,200,80),(True,True)),
 ((0,-10,200,69),(True,False)),
 ((0,240,200,330),(True,False)),
 ((-1,12,130,69),(True,False)),
 ((0,300,200,320),(False,False)),
 ((0,11,200,11),(False,False)),
 ((float("nan"),1,200,21),(False,False)),
):
 need(accepted(v,ink)==expect)
print("7 geometry surrogate cases; not optical/XCTest")
print("candidate",sha256(t.encode()).hexdigest())
