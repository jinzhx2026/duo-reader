"""Synthetic EPUBs; no copyrighted material. Exact paragraph expectations in Swift."""
import zipfile, pathlib, sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "fixtures")
root.mkdir(parents=True,exist_ok=True)
def html(body, typ=""):
    return f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Sample</title></head><body{typ}>{body}</body></html>'
container='<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>'
a=html('<h1>第一章</h1><p>灯塔。    潮汐。</p><p>'+'甲'*360+'。</p><p>  </p>', ' epub:type="chapter"')
b=html('<h1>第二章</h1><p>海风。</p>', ' epub:type="chapter"')
front=html('<p>封面说明。</p>')
def build(name, links, second=b, repeat=False, nested=False, duplicate_manifest=False, nav=True):
    toc=''.join(f'<li><a href="{path}">{label}</a></li>' for path,label in links)
    if nested: toc='<li><a href="../text/a.xhtml">第一章</a><ol><li><a href="../text/b.xhtml">第二章</a></li></ol></li>'
    nav_xml=html(f'<nav epub:type="toc"><h1>目录</h1><ol>{toc}</ol></nav>')
    manifest='<item id="a" href="text/a.xhtml"/><item id="b" href="text/b.xhtml"/><item id="f" href="text/front.xhtml"/>'
    if nav: manifest+='<item id="nav" href="nav/toc.xhtml" properties="nav"/>'
    if duplicate_manifest: manifest+='<item id="a" href="text/a.xhtml"/>'
    spine='<itemref idref="f"/><itemref idref="a"/><itemref idref="b"/>' + ('<itemref idref="a"/>' if repeat else '')
    opf=f'<package xmlns="http://www.idpf.org/2007/opf"><manifest>{manifest}</manifest><spine>{spine}</spine></package>'
    with zipfile.ZipFile(root/(name+'.epub'),'w') as z:
        for path,data in [('mimetype','application/epub+zip'),('META-INF/container.xml',container),('OPS/book.opf',opf),('OPS/text/a.xhtml',a),('OPS/text/b.xhtml',second),('OPS/text/front.xhtml',front),('OPS/nav/toc.xhtml',nav_xml)]:
            i=zipfile.ZipInfo(path,(2020,1,1,0,0,0)); z.writestr(i,data)
links=[('../text/a.xhtml','第一章'),('../text/b.xhtml','第二章')]
build('valid',links)
build('no-nav',links,nav=False)
build('fragment',[('../text/a.xhtml#section','第一章'),links[1]])
build('external',[('https://example.test/a.xhtml','第一章'),links[1]])
build('duplicate-link',[links[0],links[0],links[1]])
build('missing-chapter',[links[0]])
build('wrong-order',list(reversed(links)))
build('duplicate-spine',links,repeat=True)
build('duplicate-manifest',links,duplicate_manifest=True)
build('nested-toc',links,nested=True)
build('not-chapter',links,second=html('<h1>第二章</h1><p>海风。</p>'))
build('nested-chapter',links,second=html('<section epub:type="chapter"><h1>第二章</h1><p>海风。</p></section>'))
