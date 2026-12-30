"""Create exact bounded synthetic ODT packages, no filesystem extraction."""
import argparse,binascii,hashlib,struct
from pathlib import Path
PINS={"LocalODTPreview.swift":"b7cdab536fb5feb4d2ed125d11af7989527d5708","LocalODTPreviewChecks.swift":"fba6ce718a20efec7d6880ebc7af0ceb250d7d75"}
M="application/vnd.oasis.opendocument.text"
O="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
T="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
N="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"
X="<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
MAN="<?xml version=\"1.0\" encoding=\"UTF-8\"?><manifest:manifest xmlns:manifest=\"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0\" manifest:version=\"1.3\"><manifest:file-entry manifest:full-path=\"/\" manifest:media-type=\"application/vnd.oasis.opendocument.text\" manifest:version=\"1.3\"/><manifest:file-entry manifest:full-path=\"content.xml\" manifest:media-type=\"text/xml\"/></manifest:manifest>"
A="<?xml version=\"1.0\" encoding=\"UTF-8\"?><office:document-content xmlns:office=\"urn:oasis:names:tc:opendocument:xmlns:office:1.0\" xmlns:text=\"urn:oasis:names:tc:opendocument:xmlns:text:1.0\" office:version=\"1.3\"><office:body><office:text><text:h text:outline-level=\"1\">标题</text:h><text:p>潮汐 &amp; <text:span>海风</text:span></text:p><text:p>！？</text:p></office:text></office:body></office:document-content>"
B="<?xml version=\"1.0\" encoding=\"UTF-8\"?><office:document-content xmlns:office=\"urn:oasis:names:tc:opendocument:xmlns:office:1.0\" xmlns:text=\"urn:oasis:names:tc:opendocument:xmlns:text:1.0\" office:version=\"1.3\"><office:body><office:text><text:h text:outline-level=\"2\">第二本</text:h><text:p>Plain text</text:p></office:text></office:body></office:document-content>"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def content(body):return X+f'<office:document-content xmlns:office="{O}" xmlns:text="{T}" office:version="1.3"><office:body><office:text>{body}</office:text></office:body></office:document-content>'
def member(name,text,method=0,flags=0):
    return name.encode("ascii"),text.encode("utf-8"),method,flags
def build(members):
    local=bytearray();central=bytearray()
    for name,raw,method,flags in members:
        if method==8:
            assert len(raw)<=65535
            packed=b"\x01"+struct.pack("<HH",len(raw),(~len(raw))&65535)+raw
        else:assert method==0;packed=raw
        crc=binascii.crc32(raw)
        off=len(local)
        local+=struct.pack("<I5H3I2H",0x04034b50,20,flags,method,0,0x21,crc,len(packed),len(raw),len(name),0)+name+packed
        central+=struct.pack("<I6H3I5H2I",0x02014b50,0x0314,20,flags,method,0,0x21,crc,len(packed),len(raw),len(name),0,0,0,0,0x81800000,off)+name
    return bytes(local+central+struct.pack("<I4H2IH",0x06054b50,0,0,len(members),len(members),len(central),len(local),0))
def package(text=A,manifest=MAN,method=0,mime=M,mime_method=0,flags=0):
    return build([member("mimetype",mime,mime_method,flags),member("content.xml",text,method,flags),member("META-INF/manifest.xml",manifest,method,flags)])
def changed(raw,off,value):
    b=bytearray(raw);b[off:off+len(value)]=value;return bytes(b)
def fixtures():
    plain=package();deflated=package(B,method=8)
    assert len(plain)==1169 and blob(plain)=="23a417399c949207b8dc1cc416d95194a9b54ac6"
    assert len(deflated)==1127 and blob(deflated)=="37b7192831edc68491ac836d63f08b4bcb3d856c"
    directory=struct.unpack_from("<I",plain,len(plain)-22+16)[0]
    content_offset=30+len("mimetype")+len(M)+30+len("content.xml")
    cases={
      "plain":plain,"deflated":deflated,
      "bad-mimetype":package(mime="application/vnd.oasis.opendocument.spreadsheet"),
      "compressed-mimetype":package(mime_method=8),
      "reordered":build([member("content.xml",A),member("mimetype",M),member("META-INF/manifest.xml",MAN)]),
      "duplicate":build([member("mimetype",M),member("content.xml",A),member("content.xml",A)]),
      "extra-script":build([member("mimetype",M),member("content.xml",A),member("META-INF/manifest.xml",MAN),member("Scripts/test.xml","<script/>")]),
      "uppercase":build([member("mimetype",M),member("CONTENT.XML",A),member("META-INF/manifest.xml",MAN)]),
      "traversal":build([member("mimetype",M),member("../content.xml",A),member("META-INF/manifest.xml",MAN)]),
      "local-name":changed(plain,30,b"X"),
      "encrypted":package(flags=1),
      "descriptor":package(flags=8),
      "crc":changed(plain,content_offset,b"?"),
      "overlap":changed(plain,directory+46+len("mimetype")+42,struct.pack("<I",0)),
      "trailing":plain+b"!",
      "manifest-media":package(manifest=MAN.replace(M,"wrong")),
      "manifest-duplicate":package(manifest=MAN.replace("</manifest:manifest>",'<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>')),
      "manifest-encryption":package(manifest=MAN.replace('manifest:media-type="text/xml"/>','manifest:media-type="text/xml"><manifest:encryption-data/></manifest:file-entry>')),
      "manifest-path":package(manifest=MAN.replace("content.xml","other.xml")),
      "foreign-namespace":package(text=A.replace(T,"urn:example:foreign")),
      "script":package(text=content("<text:p>Text<text:script>inert</text:script></text:p>")),
      "link":package(text=content('<text:p>Text<text:a href="urn:example:link">inert</text:a></text:p>')),
      "object":package(text=content("<text:p>Text<text:object/></text:p>")),
      "malformed":package(text=A.replace("</text:p>","</text:h>",1)),
      "dtd":package(text=A.replace(X,X+'<!DOCTYPE x [<!ENTITY y "inert">]>')),
      "whitespace":package(text=content("<text:p>two  spaces</text:p>")),
      "heading":package(text=content('<text:h text:outline-level="7">Heading</text:h>')),
      "namespace-rebind":package(text=content(f'<text:p xmlns:text="{T}">Text</text:p>')),
      "styles":package(text=content('<text:p text:style-name="Named">Text</text:p>')),
      "no-rows":package(text=content("")),
      "xml-cap":package(text=content("<text:p>"+"x"*(1<<20)+"</text:p>")),
      "local-extra":changed(plain,28,struct.pack("<H",1))
    }
    assert len(cases)==32 and len(set(cases))==32
    return cases
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);args=ap.parse_args()
    out=args.out;assert not out.exists() and not out.is_symlink()
    here=Path(__file__).resolve().parent;files={}
    for name,pin in PINS.items():
        q=here/name;assert q.is_file() and not q.is_symlink()
        raw=q.read_bytes();assert blob(raw)==pin;files[name]=raw
    for name,raw in fixtures().items():files[name+".odt"]=raw
    out.mkdir(mode=0o700);sums=[]
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
        sums.append(hashlib.sha256(raw).hexdigest()+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(sums),encoding="ascii")
    print("LOCAL ODT EXACT PACKAGE INPUTS VERIFIED")
if __name__=="__main__":main()
