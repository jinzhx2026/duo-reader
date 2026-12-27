"""Pinned scratch verifier for one real stock-reader negative control fixture."""
import base64, hashlib, importlib.util, io, json, subprocess, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
HIST='4aa692301e70d4169c569963324a4852dd2e34fd'
PARSER='b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A="甲句灯塔收卷，港口管理员 👩‍🔬 在带有 cafe\u0301 标注的旧纸卷上"
A+='；'.join(f"第{i:02d}栏记录北堤石阶的湿痕与避风处铁环的位置" for i in range(1,17))
A+="，并将封蜡交给站在左侧库门的抄写员。"
B="乙句潮汐开卷，另一位记录员 🧭 核对写有 e\u0301 标注的南湾登记页"
B+='；'.join(f"第{i:02d}栏记录不同船灯的顺序与仓库借阅回单编号" for i in range(21,41))
B+="，最后把校正页送到右侧窗边。"
ROW=A+"\n"+B
assert A.count("。")==B.count("。")==1 and len(A)>=400 and len(B)>=450
def read(repo,ref,p):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),'show',f'{ref}:{p}'])
def sha(b): return hashlib.sha256(b).hexdigest()
def build(repo):
    parser=read(repo,FORMAL,'DuoReader/ImportedBook.swift')
    assert sha(parser)==PARSER and b'case "br","cr": text += "\\n"' in parser and b'} else { emit(line, p, heading: level) }' in parser
    historical_source=read(repo,HIST,'ci/docx-nonzero-anchor-draft/fixture.py')
    spec=importlib.util.spec_from_loader('pinned_historical',loader=None)
    m=importlib.util.module_from_spec(spec);exec(compile(historical_source,'<pinned public fixture>','exec'),m.__dict__)
    source=base64.b64decode(b''.join(read(repo,HIST,'ci/docx-sdk273/Harbor.b64').splitlines()),validate=True)
    prior=m.build(source)
    assert sha(prior)==m.DIGEST
    before=("<w:p><w:r><w:t>"+escape(m.ROWS[0])+"</w:t></w:r></w:p>").encode()
    after=("<w:p><w:r><w:t>"+escape(A)+"</w:t><w:br/><w:t>"+escape(B)+"</w:t></w:r></w:p>").encode()
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(prior)) as i,zipfile.ZipFile(out,"w") as o:
        doc=i.read(m.DOC)
        assert doc.count(before)==1 and doc.count(b'\0')==0
        for p in i.infolist():
            data=doc.replace(before,after,1) if p.filename==m.DOC else i.read(p.filename)
            o.writestr(p,data)
    proof=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(prior)) as old,zipfile.ZipFile(io.BytesIO(proof)) as new:
        assert old.namelist()==new.namelist() and not new.testzip()
        assert all(old.read(k)==new.read(k) for k in old.namelist() if k!=m.DOC)
        assert new.read(m.DOC)==old.read(m.DOC).replace(before,after,1)
        direct=ET.fromstring(new.read(m.DOC)).find(W+'body')
        children=[p for p in direct if p.tag==W+'p']
        witnesses=[(j,p) for j,p in enumerate(children) if A in ''.join(p.itertext()) or B in ''.join(p.itertext())]
        assert len(witnesses)==1
        slot,p=witnesses[0]
        runs=list(p.iter(W+'r'));assert len(runs)==1
        pieces=list(runs[0]);assert [k.tag for k in pieces]==[W+'t',W+'br',W+'t']
        # Mirrors only this identified WordFlow branch, not the real parser.
        row=''.join(k.text if k.tag==W+'t' else '\n' for k in pieces)
        assert row.encode()==ROW.encode()
    cut=len(A.encode()); final=len(ROW.encode())
    return prior,proof,dict(parserSha256=PARSER,previousSha256=sha(prior),fixtureSha256=sha(proof),archiveBytes=len(proof),directXMLRow=slot,expectedFormalRow=10,expectedParagraphCount=29,text=ROW,a=[0,cut],b=[cut+1,final],separateLineBreak=[cut,cut+1],exactFormalOracleRun=False,canReachVisibleBOnSimulator=False)
def main(repo,out):
    out.mkdir(exist_ok=False)
    old,a,p=build(repo)
    old2,b,q=build(repo)
    assert old==old2 and a==b and p==q
    (out/'HarborAnchorLongControl.docx').write_bytes(a)
    (out/'HarborAnchorHistorical.docx').write_bytes(old)
    (out/'control.json').write_text(json.dumps(p,ensure_ascii=False,sort_keys=True),encoding='utf-8')
    print(json.dumps({k:v for k,v in p.items() if k!='text'},sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
