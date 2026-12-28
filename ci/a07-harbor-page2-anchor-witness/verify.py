"""Public stock source + synthetic acceptance-relation check. No native receipts."""
import hashlib,json,re,sys
from pathlib import Path
PINS={
'LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
'ReaderScreen.swift':'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76',
'ReadingWindow.swift':'283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462',
'SpreadReader.swift':'2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'}
BOOK='reader.sample.mist'
QUOTE='58e3a2eb1409d2f77f744e4153b5288971c5fcd870e4589d11536ae04a9407f2'
OTHER='e35bc06de262e129cd21c4cdf232e419a4981145b8476c6aee82ab838c8eeede'
HEADING='c225bccdc16378b014632b3168061103f93dacd1a9d0571d80585611d4e64f4f'
def need(ok):
    if not ok: raise ValueError('exact fixed-page source/witness mismatch')
def sha(b): return hashlib.sha256(b).hexdigest()
def leaves(anchor,spread):
    step=2 if spread else 1
    base=anchor//step*step
    return tuple(range(base,min(base+step,12)))
def validate(book,cover,inner,return_cover,reopen,stored):
    # Only typed, already-admitted observed identities; no transcript or video parser.
    # Rendered leaf identity uses zero-based pages; strict identity excludes duplicate leaves.
    if book!=BOOK or type(stored) is not int or stored!=1 or type(inner) is not tuple or inner!=(0,1):
        return False
    for row in (cover,return_cover,reopen):
        if type(row) is not tuple or len(row)!=3: return False
        visible,heading,quote=row
        if type(visible) is not tuple or len(visible)!=1 or type(visible[0]) is not int or visible!=(1,):
            return False
        if heading!=HEADING or quote!=QUOTE:return False
    return all(type(p) is int for p in inner)
def main(root):
    data={}
    for n,p in PINS.items():
        raw=(root/'DuoReader'/n).read_bytes();need(sha(raw)==p);data[n]=raw.decode()
    need('spread ? 2 : 1' in data['ReadingWindow.swift'] and 'anchor / step * step' in data['ReadingWindow.swift'])
    need('record.visit(window)' in data['ReaderScreen.swift'] and 'record.save(key: book.storageKey, store: store)' in data['ReaderScreen.swift'])
    need('ink-\\(i)-\\(number)' in data['SpreadReader.swift'] and 'page-\\(i + 1)' in data['SpreadReader.swift'])
    m=re.search(r'static let harbor = LibraryText\(.*?pages: \[(.*?)\n        \]\)', data['LibraryTexts.swift'],re.S);need(m)
    pages=[json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',m[1])]
    need(len(pages)==12)
    page=pages[1].encode();heading,quote,other=pages[1].split('\n\n')
    for text,size,offset,h in ((heading,12,0,HEADING),(quote,81,14,QUOTE),(other,108,97,OTHER)):
        raw=text.encode()
        need(sha(raw)==h and len(raw)==size and page.find(raw)==page.rfind(raw)==offset)
        need(sum(p.encode().count(raw) for p in pages)==1)
    need(leaves(0,True)==leaves(1,True)==(0,1) and leaves(0,False)!=(1,) and leaves(1,False)==(1,))
    target=((1,),HEADING,QUOTE);joint=(BOOK,target,(0,1),target,target,1)
    bad=((0,),HEADING,QUOTE)
    need(validate(*joint))
    for index,incorrect in (
        (0,'wrong-book'),(1,bad),(2,(0,0)),(2,(False,1)),(3,((0,1),HEADING,QUOTE)),
        (3,((1,),HEADING,OTHER)),(4,bad),(5,0),(5,True)):
        rows=list(joint);rows[index]=incorrect;need(not validate(*rows))
    print('A07_PAGE2_SOURCE_AND_10_SYNTHETIC_RELATION_CHECKS_OK')
if __name__=='__main__':main(Path(sys.argv[1]))
