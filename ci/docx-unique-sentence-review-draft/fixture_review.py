"""Synthetic long derivative; never overwrites the original DOCX fixture."""
from pathlib import Path
import base64,hashlib,io,zipfile
from xml.sax.saxutils import escape
BASE="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
SOURCE=Path("ci/docx-sdk273/Harbor.b64")
NAME="HarborAnchorSentence.docx"
DOC="word/document.xml"
LEADS=("雾港观测记录","清晨，白鹭停在石桥尽头。〔脚注1〕","第一节 潮线",
       "表1 第1行 第1列：区域","表1 第1行 第2列：水位","表1 第2行 第1列：东岸",
       "表1 第2行 第2列：三米","〔图形仅保留于原件〕","图一：蓝色与绿色柱。","原文末句：潮线 D09。")
TAIL="〔脚注1〕此处为合成读数。"
ROWS=tuple(f"合成归架锚点第{i+1:02d}段。"+"".join(f"水位观察只用于阅读布局验证，记录员沿石桥与码头逐一检查第{i+1:02d}段第{j:02d}号标记。" for j in range(1,10))+f"本段结束编号{i+1:02d}。" for i in range(18))
EXPECTED=LEADS+ROWS+(TAIL,)
def sha(b):return hashlib.sha256(b).hexdigest()
def build(raw):
    if sha(raw)!=BASE:raise ValueError("original fixture drift")
    with zipfile.ZipFile(io.BytesIO(raw)) as src:
        doc=src.read(DOC)
        if doc.count(b"<w:sectPr ")!=1:raise ValueError("body insertion drift")
        inserted=b"".join(("<w:p><w:r><w:t>"+escape(row)+"</w:t></w:r></w:p>").encode() for row in ROWS)
        revised=doc.replace(b"<w:sectPr ",inserted+b"<w:sectPr ")
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_STORED) as dest:
            for old in src.infolist():
                info=zipfile.ZipInfo(old.filename,(1980,1,1,0,0,0))
                info.compress_type=zipfile.ZIP_STORED
                info.create_system=3;info.external_attr=0o100644<<16
                dest.writestr(info,revised if old.filename==DOC else src.read(old.filename))
        return out.getvalue()
def original(root=Path.cwd()):
    return base64.b64decode(b"".join((root/SOURCE).read_bytes().splitlines()),validate=True)

def first_is_same(row, before, after):
    """Synthetic oracle: takes reviewed first *complete* sentence labels; no optics."""
    if type(row) is not int or not 0 <= row < len(ROWS): return False
    if type(before) is not str or type(after) is not str: return False
    return before == after and ROWS[row].count(before) == 1 and before in tuple(s+"。" for s in ROWS[row].split("。")[1:10])

def self_test(raw):
    import xml.etree.ElementTree as ET
    built=build(raw)
    assert built==build(raw) and sha(raw)==BASE
    with zipfile.ZipFile(io.BytesIO(raw)) as a, zipfile.ZipFile(io.BytesIO(built)) as z:
        assert z.namelist()==a.namelist()
        assert all(a.read(n)==z.read(n) for n in a.namelist() if n!=DOC)
        original=a.read(DOC)
        revised=z.read(DOC)
        i=original.index(b"<w:sectPr ")
        assert revised.startswith(original[:i]) and revised.endswith(original[i:])
        inserted=revised[i:len(revised)-len(original[i:])]
        w="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        assert tuple(n.find(".//"+w+"t").text for n in ET.fromstring(revised).findall(".//"+w+"p") if n.find(".//"+w+"t") is not None)[-18:]==ROWS
    assert len(EXPECTED)==29 and len(ROWS)==18
    for j,row in enumerate(ROWS):
        sentences=tuple(s+"。" for s in row.split("。")[:-1])
        assert len(sentences)==len(set(sentences))==11
        a,b=sentences[3],sentences[6]
        for target, wrong in ((a,b),(b,a)):
            assert first_is_same(j,target,target)
            assert not first_is_same(j,target,wrong)
            assert not first_is_same(j,target,target[:-2])
            assert not first_is_same((j+1)%len(ROWS),target,target)
            assert not first_is_same(j,target,sentences[-1])
        assert len(sentences)-1-6==4
    print(NAME,len(built),sha(built),len(EXPECTED),"18 rows x 2 unique targets; exact/swap/truncation/wrong-row/end controls")
if __name__=="__main__":
    import sys
    self_test(base64.b64decode(b"".join(sys.stdin.buffer.read(250000).split()),validate=True))
