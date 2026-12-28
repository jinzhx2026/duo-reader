import copy,importlib.util,sys,unittest,subprocess as sp,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_fixture as b,verify as v
REPO=Path(sys.argv.pop(1)).resolve()
BASE='bcbacf815816ba1cbf5b8e1776d2118e19243794'
PARSER='DuoReader/ImportedBook.swift';PARSER_SHA='b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f'
class Tests(unittest.TestCase):
 def test_deterministic_raw_and_independent_source(self):
    raw=b.build();self.assertEqual(raw,b.build());m=v.load_manifest();self.assertEqual(m,b.manifest());self.assertEqual(v.verify(raw,m)['sentenceRanges'],[(229,38),(267,38)])
    self.assertNotEqual(m['epubSHA256'],'c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a')
 def test_parser_boundary_pins(self):
    git=lambda *a:sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=30)
    raw=git('show',BASE+':'+PARSER);self.assertEqual(hashlib.sha256(raw).hexdigest(),PARSER_SHA)
    self.assertEqual(git('show','HEAD:'+PARSER),raw)
    source=raw.decode()
    for token in ('rest.prefix(350)','prefix.suffix(230)','buffer.split(whereSeparator: { $0.isWhitespace }).joined(separator: " ")','if a["linear"] != "no"','blocks.append(contentsOf: part.blocks)'):
        self.assertIn(token,source)
 def test_mutations_fail_closed(self):
    raw=b.build();m=v.load_manifest()
    for bad in (raw+b'\0',raw.replace(b'OPS/later.xhtml',b'OPS/alter.xhtml',1)):
        with self.assertRaises(ValueError):v.verify(bad,m)
    for field,value in (('startUTF16',230),('lengthUTF16',37),('paragraphIndex',2),('utf8SHA256','0'*64),('sentenceIndex',7)):
        bad=copy.deepcopy(m);bad['sentences'][0][field]=value
        with self.assertRaises(ValueError):v.verify(raw,bad)
    bad=copy.deepcopy(m);bad['sentences'].reverse()
    with self.assertRaises(ValueError):v.verify(raw,bad)
    bad=copy.deepcopy(m);bad['rows'][3]['utf8SHA256']='0'*64
    with self.assertRaises(ValueError):v.verify(raw,bad)
if __name__=='__main__':unittest.main()
