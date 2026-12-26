"""Synthetic long derivative; never overwrites the original DOCX fixture."""
from pathlib import Path
import base64,hashlib,io,zipfile
from xml.sax.saxutils import escape
BASE="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
DIGEST="f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898"
SOURCE=Path("ci/docx-sdk273/Harbor.b64")
NAME="HarborAnchor.docx"
DOC="word/document.xml"
LEADS=("雾港观测记录","清晨，白鹭停在石桥尽头。〔脚注1〕","第一节 潮线",
       "表1 第1行 第1列：区域","表1 第1行 第2列：水位","表1 第2行 第1列：东岸",
       "表1 第2行 第2列：三米","〔图形仅保留于原件〕","图一：蓝色与绿色柱。","原文末句：潮线 D09。")
TAIL="〔脚注1〕此处为合成读数。"
ROWS=tuple(f"合成归架锚点第{i+1:02d}段。"+("水位观察只用于阅读布局验证，记录员沿石桥与码头逐一检查标记。"*9)+f"本段结束编号{i+1:02d}。" for i in range(18))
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
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    raw=build(original())
    with a.out.open("xb") as f:f.write(raw)
    print(NAME,len(raw),sha(raw),len(EXPECTED))
