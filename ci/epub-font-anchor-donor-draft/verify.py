"""Independent deterministic donor/source-range verifier; no iOS rendering/parser claim."""
import hashlib,io,json,posixpath,re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZIP_STORED
HERE=Path(__file__).resolve().parent
DIGEST='30871607b06235fbee5f5936f5d5ac0554cd39cad114f1cdec6a1aeba968ce03'
TARGET_SHA='7f2524a30c27f32619c265f852ba53d3a83a542e6b42f9893c92b0442c88e488'
NS={'c':'urn:oasis:names:tc:opendocument:xmlns:container','opf':'http://www.idpf.org/2007/opf','x':'http://www.w3.org/1999/xhtml','dc':'http://purl.org/dc/elements/1.1/'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:need(k not in out,'duplicate manifest field');out[k]=v
    return out
def load_manifest():return json.loads((HERE/'manifest.json').read_bytes(),object_pairs_hook=unique)
def verify(raw,m):
    need(len(raw)<64<<10 and sha(raw)==DIGEST==m['epubSHA256'],'exact new EPUB bytes')
    with ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need([x.filename for x in entries]==['mimetype','META-INF/container.xml','OPS/book.opf','OPS/later.xhtml','OPS/nav.xhtml','OPS/first.xhtml'],'exact deterministic archive inventory')
        need(all(x.compress_type==ZIP_STORED and x.file_size<32<<10 and x.date_time==(2020,1,1,0,0,0) for x in entries),'bounded exact archive members')
        need(z.read('mimetype')==b'application/epub+zip','exact EPUB mimetype')
        container=ET.fromstring(z.read('META-INF/container.xml'));package=container.find('c:rootfiles/c:rootfile',NS).attrib['full-path'];need(package=='OPS/book.opf','exact package')
        opf=ET.fromstring(z.read(package));metadata=opf.find('opf:metadata',NS);need(metadata.find('dc:identifier',NS).text==m['publication']=='urn:duo:synthetic:estuary-shift-sentence-reflow-v1','exact independent publication')
        need(metadata.find('dc:title',NS).text=='雾汐测绘簿','exact unique title')
        items={x.attrib['id']:x.attrib['href'] for x in opf.findall('opf:manifest/opf:item',NS)}
        spine=[x.attrib['idref'] for x in opf.findall('opf:spine/opf:itemref',NS) if x.attrib.get('linear')!='no'];need(spine==['first','later'],'actual linear spine, nav excluded')
        rows=[]
        for ident in spine:
            path=posixpath.join(posixpath.dirname(package),items[ident]);doc=ET.fromstring(z.read(path));paragraphs=doc.findall('x:body/x:p',NS)
            need(all(len(p)==0 and p.text and not p.tail for p in paragraphs),'direct unambiguous source paragraphs')
            rows.extend(p.text for p in paragraphs)
    # Chinese text uses single BMP non-combining characters and simple
    # punctuation only; no whitespace normalization or >350 splitting is
    # needed under the frozen ImportedBook parser. Still not an actual run.
    need(len(rows)==m['expectedParagraphCount']==17 and m['targetParagraph']==3,'expected exact row inventory')
    need(all(re.fullmatch(r'[\u4e00-\u9fff，。、]+',x) and 0<len(x)<=350 for x in rows),'source avoids parser split/normalization ambiguity')
    exact_rows=[dict(index=i,utf16Length=len(x.encode('utf-16-le'))//2,utf8SHA256=sha(x.encode())) for i,x in enumerate(rows)]
    need(exact_rows==m['rows'],'exact original source row hashes')
    row=rows[3];u=row.encode('utf-16-le');need(len(row)==m['targetUTF16Length']==344 and sha(row.encode())==m['targetUTF8SHA256']==TARGET_SHA and sha(u)==m['targetUTF16LESHA256'],'exact long target row')
    need(type(m['sentences']) is list and len(m['sentences'])==2,'exact two independent sentence identities')
    previous=0
    for item,want in zip(m['sentences'],((6,229,38,'青铜罗盘'),(7,267,38,'黄色风筝'))):
        index,start,length,begin=want
        need((item['sentenceIndex'],item['paragraphIndex'],item['startUTF16'],item['lengthUTF16'])==(index,3,start,length) and start>=previous,'exact distinct UTF16 source ranges')
        selected=u[2*start:2*(start+length)].decode('utf-16-le')
        need(selected.startswith(begin) and selected.endswith('。') and selected.count('。')==1 and row.count(selected)==1 and row[start-1]=='。','exact complete unique sentence boundary')
        need(sha(selected.encode())==item['utf8SHA256'] and sha(selected.encode('utf-16-le'))==item['utf16LESHA256'],'exact sentence digest');previous=start+length
    return dict(paragraphs=len(rows),target=3,targetUTF16=344,sentenceRanges=[(x['startUTF16'],x['lengthUTF16']) for x in m['sentences']],epubSHA256=DIGEST)
