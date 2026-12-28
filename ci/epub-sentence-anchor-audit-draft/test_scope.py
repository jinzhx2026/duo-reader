"""Offline source information-boundary audit; not simulated SwiftUI/reflow."""
import hashlib,importlib.util,io,subprocess as sp,sys,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
REPO=Path(sys.argv.pop(1)).resolve()
BASE='bcbacf815816ba1cbf5b8e1776d2118e19243794';TREE='9d001174cffa91e13d0d72a0567b8d85f7aa72c2'
PINS={'DuoReader/PersonalShelf.swift':'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89',
'ci/a06-owned-appearance-ordered-draft/owned-appearance-after-second-batch.patch':'04465cb55a3c2b91d8ff6c7dc9d596477932931092afb4f334b0b2c38568c8c5',
'ci/epub-d09/build_fixture.py':'dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567',
'ci/epub-resume/position.patch':'63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2'}
def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*args],timeout=60)
def exact(name):
    p=REPO/name;b=p.read_bytes()
    if not (p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(b).hexdigest()==PINS[name] and b==git('show',BASE+':'+name)==git('show','HEAD:'+name)):raise ValueError('exact source drift '+name)
    return b
def fixture():
    path=REPO/'ci/epub-d09/build_fixture.py';exact(str(path.relative_to(REPO)))
    s=importlib.util.spec_from_file_location('exact_epub_donor',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    raw=m.build()
    if hashlib.sha256(raw).hexdigest()!='c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a':raise ValueError('exact donor bytes')
    with ZipFile(io.BytesIO(raw)) as z:
        ns={'p':'http://www.w3.org/1999/xhtml'}
        rows=[p.text for name in ('OPS/a.xhtml','OPS/b.xhtml') for p in ET.fromstring(z.read(name)).findall('.//p:p',ns)]
    if tuple(rows)!=m.PARAGRAPHS:raise ValueError('exact original paragraph inventory')
    return rows
class Tests(unittest.TestCase):
 def test_exact_existing_state_boundary(self):
    self.assertEqual(git('rev-parse',BASE+'^{tree}').decode().strip(),TREE);git('merge-base','--is-ancestor',BASE,'HEAD')
    formal=exact('DuoReader/PersonalShelf.swift').decode();p=exact('ci/a06-owned-appearance-ordered-draft/owned-appearance-after-second-batch.patch').decode()
    source=formal.split('struct VolumeText: View {',1)[1].split('private struct',1)[0]
    self.assertIn('@State private var requestedParagraph: Int?',source)
    for token in ('@State private var position: Int?','UserDefaults.standard.set(i, forKey: key)','Text(paragraphs[i])','.id(i)','.scrollPosition(id: $position, anchor: .top)'):
        self.assertIn(token,formal)
    for token in ('+    @State private var settingsAnchor: Int?','+        let anchor = requestedParagraph ?? readingAnchor ?? reading.page','+        settingsAnchor = anchor','+            requestedParagraph = anchor','+            position = anchor','+        settingsAnchor = nil'):
        self.assertIn(token,p)
    # The old independent resume patch also tracks only paragraph ID.
    resume=exact('ci/epub-resume/position.patch').decode()
    for token in ('@State private var pendingPositionRestore: Int?','proxy.scrollTo(target, anchor: .top)','pendingPositionRestore = position'):
        self.assertIn(token,resume)
 def test_same_paragraph_distinct_source_sentence_identity(self):
    rows=fixture();self.assertEqual(len(rows),16)
    # This does NOT model rendered lines or assert either sentence is visible.
    # It demonstrates two distinct exact source positions represented by the
    # same paragraph identifier, which is the only value the pinned state
    # above carries through settings/restore.
    row=rows[7];first,second,*rest=row.split('。')
    self.assertTrue(first and second and rest)
    a=(7,0,len((first+'。').encode('utf-16-le'))//2)
    b=(7,a[2],len((second+'。').encode('utf-16-le'))//2)
    def exact_range(r):
        index,start,length=r
        return rows[index].encode('utf-16-le')[2*start:2*(start+length)].decode('utf-16-le')
    self.assertEqual(exact_range(a),first+'。');self.assertEqual(exact_range(b),second+'。')
    self.assertNotEqual(a,b);self.assertNotEqual(exact_range(a),exact_range(b));self.assertEqual(a[0],b[0])
    # A persisted Int / paragraph identity cannot distinguish these two.
    # No assertion of SwiftUI's actual preservation of pixel scroll offset.
if __name__=='__main__':unittest.main()
