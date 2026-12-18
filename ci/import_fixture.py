"""A synthetic book. No narration resources. The manifest order differs from the spine."""
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from pathlib import Path
import random
import argparse

# Default to new content. Explicit replay is for paired hardware comparisons only.
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--replay-number", type=int)
number = parser.parse_args().replay_number
if number is None:
    number = random.SystemRandom().randint(1101, 9988)
    print("Fresh import fixture", number)
elif 1101 <= number <= 9988:
    print("Replay import fixture", number)
else:
    parser.error("Replay number must be 1101 through 9988")

Path("DuoReader/ImportProof.txt").write_text(
    f"\ufeff\n\n  On a quiet morning, a little boat crossed the river. We could hear music from the other shore. Our room number was {number}. The captain pointed out a small white house on the hill. My sister took out an old photograph and held it up to the window. The trees were taller now, but we could still see the same green door.\n\n"
    "The boat was almost home.\n", encoding="utf-8")

with ZipFile("DuoReader/ImportProof.epub", "w", ZIP_DEFLATED) as book:
    book.writestr("mimetype", "application/epub+zip", ZIP_STORED)
    book.writestr("META-INF/container.xml", """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
    <rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>""")
    book.writestr("OPS/book.opf", """<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:language>zh-CN</dc:language>
    <dc:title>远方的钟声</dc:title><dc:identifier id="id">urn:duo:import</dc:identifier></metadata>
    <manifest><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/>
    <item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest>
    <spine><itemref idref="a"/><itemref idref="b"/></spine></package>""")
    for key, text in [("a", f"第{number}号信箱旁边，一阵风从河岸吹来，<em>树叶</em>落在小路上。我们沿着那条熟悉的小路，慢慢走回老屋。院墙边的那棵桂花树已经长过了屋顶。小时候，每到秋天，外婆就会搬来两把竹椅，让我帮她把落在白布上的花朵拣干净。如今那两把椅子还靠在窗下，椅背被午后的阳光晒得暖洋洋的。我把手里的信放进口袋，轻轻敲了三下门。"),
                      ("b", "门开了，外婆笑着说，快进来吧。桌上的茶还热着呢。")]:
        book.writestr(f"OPS/{key}.xhtml", f"""<html xmlns="http://www.w3.org/1999/xhtml">
        <head><title>跳过标题</title></head><body><p>{text}</p></body></html>""")
