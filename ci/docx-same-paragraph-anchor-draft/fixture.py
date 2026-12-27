import hashlib,json,zipfile
from pathlib import Path
from xml.etree import ElementTree as E
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
TYPE='http://schemas.openxmlformats.org/package/2006/content-types'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
A="第一句，灯塔管理员 👩‍🔬 观察北岸，在记录本写下 café 后把旧信封塞回上层抽屉。"
B="第二句，潮汐记录员 🧭 核对南湾，写下 é 音节，并在另一张纸上记下今晚的借阅编号。"
body=A+B
def make(out):
 root=E.Element('{'+W+'}document');b=E.SubElement(root,'{'+W+'}body')
 for row in ['起始段。',body,'终止段。']:
  p=E.SubElement(b,'{'+W+'}p');r=E.SubElement(p,'{'+W+'}r');E.SubElement(r,'{'+W+'}t').text=row
 entries={'word/document.xml':E.tostring(root,encoding='utf-8'),
  '[Content_Types].xml':f'<Types xmlns="{TYPE}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
  '_rels/.rels':f'<Relationships xmlns="{REL}"><Relationship Id="rId1" Target="word/document.xml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"/></Relationships>'}
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for path,raw in entries.items():
   info=zipfile.ZipInfo(path,date_time=(2000,1,1,0,0,0))
   z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
  rows=[''.join(t.text or '' for t in p.findall('.//w:t',{'w':W})) for p in E.fromstring(z.read('word/document.xml')).findall('w:body/w:p',{'w':W})]
 assert rows==['起始段。',body,'终止段。']
 ab,bb=A.encode(),B.encode()
 assert bytes(rows[1],'utf8')[:len(ab)]==ab and bytes(rows[1],'utf8')[len(ab):]==bb
 digest=hashlib.sha256(out.read_bytes()).hexdigest()
 revision=hashlib.sha256(b''.join(len(x).to_bytes(8,'big')+x for x in (row.encode() for row in rows))).hexdigest()
 return dict(rows=rows,a=[0,len(ab)],b=[len(ab),len(ab)+len(bb)],archiveDigest=digest,revision=revision)
if __name__=='__main__':
 print(json.dumps(make(Path('two-sentences.docx')),ensure_ascii=False))
