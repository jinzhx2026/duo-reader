"""Deterministic all-synthetic EPUB with manifest/spine mismatch and long reading."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_STORED

TITLE = "潮汐回声"
AUTHOR = "合成校验"
NAME = "PocketOrbit.epub"
PARAGRAPHS = tuple(
    f"第{i + 1:02d}段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。"
    f"远处的灯塔闪了一下，眼前的蓝色小旗在河风里轻轻摆动。这是合成阅读校验段{i + 1:02d}。"
    for i in range(16)
)


def build():
    def xhtml(rows):
        body = "".join("<p>" + escape(row) + "</p>" for row in rows)
        return ('<html xmlns="http://www.w3.org/1999/xhtml"><head><title>不读标题</title></head>'
                '<body>' + body + '</body></html>').encode()
    entries = (
        ("mimetype", b"application/epub+zip"),
        ("META-INF/container.xml", b'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'),
        ("OPS/book.opf", ('<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
                         '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">urn:duo:epub-d09</dc:identifier>'
                         '<dc:language>zh-CN</dc:language><dc:title>'+TITLE+'</dc:title><dc:creator>'+AUTHOR+'</dc:creator>'
                         '<meta property="dcterms:modified">2020-01-01T00:00:00Z</meta></metadata>'
                         '<manifest><item id="second" href="b.xhtml" media-type="application/xhtml+xml"/>'
                         '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                         '<item id="first" href="a.xhtml" media-type="application/xhtml+xml"/></manifest>'
                         '<spine><itemref idref="first"/><itemref idref="nav" linear="no"/><itemref idref="second"/></spine></package>').encode()),
        ("OPS/b.xhtml", xhtml(PARAGRAPHS[8:])),
        ("OPS/nav.xhtml", b'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><h1>SKIP-NAV-D09</h1><ol><li><a href="a.xhtml">First</a></li><li><a href="b.xhtml">Second</a></li></ol></nav></body></html>'),
        ("OPS/a.xhtml", xhtml(PARAGRAPHS[:8])),
    )
    out = io.BytesIO()
    with ZipFile(out, "w", compression=ZIP_STORED, allowZip64=False) as z:
        for name, raw in entries:
            info = ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_epub", type=Path)
    args = parser.parse_args()
    raw = build()
    with args.new_epub.open("xb") as f:
        f.write(raw)
    print("EPUB SYNTHETIC", len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
