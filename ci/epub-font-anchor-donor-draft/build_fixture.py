"""Deterministic original synthetic EPUB for an independent sentence-reflow case."""
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import argparse,hashlib,io,json
NAME='EstuaryShift.epub';TITLE='雾汐测绘簿';AUTHOR='合成校验';TARGET=3
SENTENCES=(
    '天还没有亮透，测绘员就沿着安静的河堤向北走去，木质标尺上残留着昨夜的细小水珠。',
    '她把第一张纸平放在石桌上，用蓝色铅笔标出旧渡口的位置，再记下潮水退去的方向。',
    '一辆送面包的推车经过拱桥，车轮碾过两块松动的石板，远处传来清晰而短促的响声。',
    '守桥人递来一杯温茶，指着东岸新立的白色界桩，说明今早巡查路线临时发生了变化。',
    '第二次测量开始时，云层已经散开，河面出现一条柔和的金色水纹，跟着风慢慢延伸。',
    '她在地图边缘画下三枚小圆圈，分别对应岸边的石阶、沉船标志和一只空着的系缆环。',
    '青铜罗盘终于停止晃动，指针正对北边的盐仓，她立即将这一读数写在红色记录格里。',
    '黄色风筝越过高高的塔尖，细线从湿润的栏杆上滑过，河岸的孩子笑着追向开阔草地。',
    '午后的钟声响起以前，她把不同颜色的纸条按顺序收进帆布袋，又核对了最后一个编号。',
)
PARAGRAPHS=(
    '清晨的工作从仓房门口开始。记录员取出昨天整理好的图册，确认纸页和工具都完整。',
    '沿河的小路刚刚清扫过，桥边的花盆在风中轻轻摇晃。她先检查了西岸所有公开标记。',
    '天气预报说午前不会下雨，她便把备用伞留在门厅。出发前又仔细读了一遍巡查计划。',
    ''.join(SENTENCES),
    '回到工作站后，记录员整理了桌上的铅笔与地图，把当天收集的数字交给同事复核。',
    '晚餐前她经过空旷的码头，发现几只海鸟停在栏杆上。太阳正在缓缓落到山的背后。',
    '最后一页只记录了当天的天气和步行路线。笔记本合上时，窗外已经亮起了第一盏路灯。',
    '夜班人员接过记录册，先把工作站的门窗检查一遍，再确认储物柜已经全部锁好。',
    '一盏蓝色台灯照着桌角，新的登记表整齐地排在文件夹里，旁边放着一支削好的铅笔。',
    '厨房里飘出烤苹果的香气，值班的同事把温水倒进玻璃杯，准备稍后送给守桥人。',
    '街道安静下来以后，河边的石阶逐渐变凉，几片湿润的树叶贴在灯光照亮的台面上。',
    '明早要核对的木牌已经按区域分类，东岸的编号放在左边，西岸的编号放在右边。',
    '办公室墙上的时钟走得很准，每到整点便发出轻微的响声，没有打扰隔壁正在读书的人。',
    '窗台上的植物需要少量清水，同事顺手拿起绿色喷壶，把几片卷起来的叶子轻轻润湿。',
    '窗外的渡船慢慢驶离码头，亮着暖色的船灯，船尾留下两道逐渐消散的细小波纹。',
    '有人从门口送来新印的通知，纸张还带着淡淡油墨味，墙边的公告栏因此多了一页。',
    '当天的值班工作终于完成，所有地图都已归入档案盒，明日再从河堤的北端开始巡查。',
)
SELECTED=(6,7)
PUBLICATION='urn:duo:synthetic:estuary-shift-sentence-reflow-v1'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def utf16(s):return s.encode('utf-16-le')
def xhtml(rows):
    return ('<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>测绘记录</title></head><body>'+
            ''.join('<p>'+escape(row)+'</p>' for row in rows)+'</body></html>').encode()
def build():
    entries=(
      ('mimetype',b'application/epub+zip'),
      ('META-INF/container.xml',b'<?xml version="1.0" encoding="utf-8"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'),
      ('OPS/book.opf',('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">'+PUBLICATION+'</dc:identifier><dc:title>'+TITLE+'</dc:title><dc:creator>'+AUTHOR+'</dc:creator><dc:language>zh-CN</dc:language><meta property="dcterms:modified">2020-01-01T00:00:00Z</meta></metadata><manifest><item id="later" href="later.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="first" href="first.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="first"/><itemref idref="nav" linear="no"/><itemref idref="later"/></spine></package>').encode()),
      ('OPS/later.xhtml',xhtml(PARAGRAPHS[TARGET:])),
      ('OPS/nav.xhtml',b'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><h1>SKIP-NAV-ESTUARY-SHIFT</h1><ol><li><a href="first.xhtml">First</a></li><li><a href="later.xhtml">Later</a></li></ol></nav></body></html>'),
      ('OPS/first.xhtml',xhtml(PARAGRAPHS[:TARGET])),
    )
    out=io.BytesIO()
    with ZipFile(out,'w',compression=ZIP_STORED,allowZip64=False) as z:
        for name,data in entries:
            info=ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=ZIP_STORED;info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data)
    return out.getvalue()
def manifest():
    rows=PARAGRAPHS;row=rows[TARGET];chosen=[]
    for index in SELECTED:
        sentence=SENTENCES[index];prefix=''.join(SENTENCES[:index]);start=len(utf16(prefix))//2;length=len(utf16(sentence))//2
        chosen.append(dict(sentenceIndex=index,paragraphIndex=TARGET,startUTF16=start,lengthUTF16=length,utf8SHA256=sha(sentence.encode()),utf16LESHA256=sha(utf16(sentence))))
    return dict(schema='EPUB-SAME-PARAGRAPH-REFLOW-SOURCE-1',filename=NAME,publication=PUBLICATION,epubSHA256=sha(build()),expectedParagraphCount=len(rows),targetParagraph=TARGET,targetUTF16Length=len(utf16(row))//2,targetUTF8SHA256=sha(row.encode()),targetUTF16LESHA256=sha(utf16(row)),rows=[dict(index=i,utf16Length=len(utf16(x))//2,utf8SHA256=sha(x.encode())) for i,x in enumerate(rows)],sentences=chosen)
def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--manifest',type=Path,required=True);a=p.parse_args()
    with a.output.open('xb') as f:f.write(build())
    with a.manifest.open('x') as f:json.dump(manifest(),f,sort_keys=True,indent=2);f.write('\n')
if __name__=='__main__':main()
