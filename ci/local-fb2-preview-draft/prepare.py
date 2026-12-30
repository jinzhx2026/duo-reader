"""Only deterministic synthetic FB2 XML; no external reads or schema fetch."""
import argparse,hashlib
from pathlib import Path
PINS={"LocalFB2Preview.swift":"6f054f1b7a69d6e7cd26016a2716dafb14fcf664","LocalFB2PreviewChecks.swift":"d49e2637feea5b17dbeda364a1f5cc752671d82c"}
X="<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
N="http://www.gribuser.ru/xml/fictionbook/2.0"
L="http://www.w3.org/1999/xlink"
D="<description><title-info><genre>sf</genre><author><first-name>A</first-name><last-name>Tester</last-name></author><book-title>Metadata not body text</book-title><lang>ru</lang></title-info><document-info><author><first-name>B</first-name><last-name>Tester</last-name></author><date>2026-12-30</date><id>synthetic-fb2-1</id><version>1.0</version></document-info></description>"
A="<?xml version=\"1.0\" encoding=\"UTF-8\"?><FictionBook xmlns=\"http://www.gribuser.ru/xml/fictionbook/2.0\"><description><title-info><genre>sf</genre><author><first-name>A</first-name><last-name>Tester</last-name></author><book-title>Metadata not body text</book-title><lang>ru</lang></title-info><document-info><author><first-name>B</first-name><last-name>Tester</last-name></author><date>2026-12-30</date><id>synthetic-fb2-1</id><version>1.0</version></document-info></description><body><title><p>Книга</p></title><section><title><p>Глава 1</p></title><section><title><p>Подраздел</p></title><p>Текст &amp; <emphasis>海风</emphasis>。</p><subtitle>小标题</subtitle><empty-line/><p>！？</p></section></section><section><p>শেষ</p></section></body></FictionBook>"
B="<?xml version=\"1.0\" encoding=\"UTF-8\"?><FictionBook xmlns=\"http://www.gribuser.ru/xml/fictionbook/2.0\" xmlns:l=\"http://www.w3.org/1999/xlink\"><description><title-info><genre>sf</genre><author><first-name>A</first-name><last-name>Tester</last-name></author><book-title>Metadata not body text</book-title><lang>ru</lang></title-info><document-info><author><first-name>B</first-name><last-name>Tester</last-name></author><date>2026-12-30</date><id>synthetic-fb2-2</id><version>1.0</version></document-info></description><body><section><p>第二本 <strong>👩‍🚀</strong></p><p>End.</p></section></body></FictionBook>"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def wrap(body,decl="",desc=D):return X+f'<FictionBook xmlns="{N}"{decl}>{desc}<body>{body}</body></FictionBook>'
def fixtures():
    a=A.encode("utf-8");b=B.encode("utf-8")
    assert len(a)==793 and blob(a)=="a51d1a6f987586a2c7a711b859ac1f0d6c36e68c"
    assert len(b)==618 and blob(b)=="cc0a78f3a188ffd3319e068cf2ffab2a5ed2dc71"
    base=wrap("<section><p>Text</p></section>")
    cases={
      "nested":a,"simple":b,
      "wrong-root":base.replace("FictionBook","NotBook"),
      "wrong-ns":base.replace(N,"urn:example:foreign"),
      "no-namespace":base.replace(f' xmlns="{N}"',""),
      "foreign-prefix":wrap("<section><p>Text</p></section>",' xmlns:q="urn:example:foreign"'),
      "nested-rebind":wrap(f'<section xmlns="{N}"><p>Text</p></section>'),
      "missing-description":wrap("<section><p>Text</p></section>",desc=""),
      "bad-order":X+f'<FictionBook xmlns="{N}"><body><section><p>Text</p></section></body>{D}</FictionBook>',
      "duplicate-metadata":wrap("<section><p>Text</p></section>",desc=D.replace("<genre>sf</genre>","<genre>sf</genre><genre>sf</genre>")),
      "extra-metadata-url":wrap("<section><p>Text</p></section>",desc=D.replace("<id>","<src-url>urn:example:inert</src-url><id>")),
      "missing-metadata-leaf":wrap("<section><p>Text</p></section>",desc=D.replace("<genre>sf</genre>","")),
      "bad-author":wrap("<section><p>Text</p></section>",desc=D.replace("<last-name>Tester</last-name>","",1)),
      "metadata-body":wrap("<section><p>Text</p></section>",desc=D.replace("</description>","<p>Not body</p></description>")),
      "duplicate-body":base.replace("</FictionBook>","<body><section><p>Duplicate</p></section></body></FictionBook>"),
      "notes-body":base.replace("</FictionBook>",'<body name="notes"><section><p>Note</p></section></body></FictionBook>'),
      "mixed-section":wrap("<section><p>Text</p><section><p>Child</p></section></section>"),
      "empty-section":wrap("<section/>"),
      "empty-row":wrap("<section><p> </p></section>"),
      "title-late":wrap("<section><p>Text</p><title><p>Heading</p></title></section>"),
      "link":wrap('<section><p><a l:href="urn:example:link">Text</a></p></section>',f' xmlns:l="{L}"'),
      "image":wrap('<section><image l:href="urn:example:image"/><p>Text</p></section>',f' xmlns:l="{L}"'),
      "binary":base.replace("</FictionBook>",'<binary id="synthetic" content-type="image/png">AA==</binary></FictionBook>'),
      "stylesheet":base.replace("<description>",'<stylesheet type="text/css">p{}</stylesheet><description>'),
      "poem":wrap("<section><poem><stanza><v>Text</v></stanza></poem></section>"),
      "table":wrap("<section><table><tr><td>Text</td></tr></table></section>"),
      "dtd":base.replace(X,X+'<!DOCTYPE FictionBook [<!ENTITY y "synthetic">]>'),
      "custom-entity":wrap("<section><p>&custom;</p></section>"),
      "numeric-entity":wrap("<section><p>&#65;</p></section>"),
      "processing":base.replace(X,X+"<?synthetic test?>"),
      "malformed":base.replace("</p>","</title>"),
      "invalid-utf8":b"\xff",
      "text-cap":wrap("<section><p>"+"x"*((256<<10)+1)+"</p></section>"),
      "depth-cap":wrap("<section>"*33+"<p>Text</p>"+"</section>"*33),
      "package-cap":b"x"*((4<<20)+1),
      "raw-control":wrap("<section><p>one\ntwo</p></section>")
    }
    assert len(cases)==36
    return {k:v.encode("utf-8") if isinstance(v,str) else v for k,v in cases.items()}
def main():
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);args=p.parse_args()
    out=args.out;assert not out.exists() and not out.is_symlink()
    here=Path(__file__).resolve().parent;files={}
    for name,pin in PINS.items():
        q=here/name;assert q.is_file() and not q.is_symlink()
        raw=q.read_bytes();assert blob(raw)==pin;files[name]=raw
    for name,raw in fixtures().items():files[name+".fb2"]=raw
    out.mkdir(mode=0o700);sums=[]
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
        sums.append(hashlib.sha256(raw).hexdigest()+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(sums),encoding="ascii")
    print("LOCAL FB2 STRICT TEXT SUBSET INPUTS VERIFIED")
if __name__=="__main__":main()
