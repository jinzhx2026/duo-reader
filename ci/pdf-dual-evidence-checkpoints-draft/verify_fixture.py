"""Scratch-only semantic fixture audit; no Apple/runtime/UI claims."""
import base64, hashlib, subprocess as sp, sys
from pathlib import Path
BASE="95dcf5ee258f8531276d890ea4b08072263eb82d"
repo=Path(sys.argv[1]).resolve()
def blob(path): return sp.check_output(["git","-C",str(repo),"show",BASE+":"+path])
def sha(data): return hashlib.sha256(data).hexdigest()
A=blob("ci/pdf-d09/HarborMixed.pdf")
B=base64.b64decode(b"".join(blob("ci/pdf-sdk273/Harbor-text.pdf.b64").splitlines()),validate=True)
assert sha(A)=="a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5"
assert sha(B)=="44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"
def page(tool,data,n,*opts):
    args=[tool,*opts,"-f",str(n),"-l",str(n),"-"]
    if tool=="pdftotext": args.append("-")
    return sp.check_output(args,input=data)
for data,count in ((A,3),(B,2)):
    assert f"Pages:           {count}" in sp.check_output(["pdfinfo","-"],input=data,text=False).decode()
    t=page("pdftotext",data,1).decode()
    assert all(term in t for term in ("雾港观察手记","石桥","浅滩","灯塔","06:00","07:00","08:00"))
assert not page("pdftotext",A,2).strip()
assert "潮线 D09-273" in page("pdftotext",A,3).decode()
assert "潮线 D09-273" in page("pdftotext",B,2).decode()
a1,a2,a3=(page("pdftoppm",A,i,"-r","72") for i in (1,2,3))
b1,b2=(page("pdftoppm",B,i,"-r","72") for i in (1,2))
assert a1==b1 and a3==b2 and a2 not in (a1,a3)
for name, data in zip(("A1=B1","A2 scan","A3=B2"), (a1,a2,a3)): print(name, sha(data))
sp.run(["git","-C",str(repo),"apply","--check",str(Path(__file__).with_name("double-pdf-evidence.patch"))],check=True)
print("PASS: exact fixture digests, page count/text, reference render relation, clean patch")
