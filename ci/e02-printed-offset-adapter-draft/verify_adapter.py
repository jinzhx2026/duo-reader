from pathlib import Path
import hashlib,re,subprocess,tempfile
root=Path(__file__).resolve().parent
import sys
raw=Path(sys.argv[1]).read_bytes()
assert subprocess.check_output(['git','hash-object','--stdin'],input=raw).decode().strip()=='744cebd38fe9bdef75637e9a1d498727c0052a25'
assert hashlib.sha256((root/'PrintedPageAdapterSupport.swift.txt').read_bytes()).hexdigest()=='8cc90aab626e8a12153347f5ee1f1242d282a0be82c3a28699996d0d717b7366'
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'DuoReader/SpreadReader.swift';p.parent.mkdir();p.write_bytes(raw)
 patch=root/'spread-page-adapter.patch'
 for args in (['--check'],[],['--reverse','--check'],['--reverse']):
  subprocess.run(['git','apply',*args,str(patch)],cwd=d,check=True)
  if not args: new=p.read_text()
 assert p.read_bytes()==raw
old=raw.decode()
def styles(src):
 return re.findall(r'^\s*(?:body\[\w+\]\.(?:foregroundColor|backgroundColor|underlineStyle|link) = .*|\? Color\(.*|: Color\(.*|if note.important \{ body\[\w+\].underlineStyle.*)$',src,re.M)
assert [i.strip().replace('[hit]','[range]') for i in styles(new)]==[i.strip() for i in styles(old)]
assert new.count('page.highlight(')==2
assert old.count('onQuote?(i, block)')==new.count('onQuote?(i, block)')==1
assert new.index('let painted = printedPageBlocks')<new.index('ForEach(blocks, id:')
def extract(pattern):
 mo=re.search(pattern,new,re.M|re.S); assert mo; return mo.group()
offset=extract(r'^        func offsets\([^\n]+\n.*?^        }')
range_=extract(r'^            func range\([^\n]+\n.*?^            }')
fixture=(root/'AdapterOffsetChecks.swift').read_text().replace('OFFSET_FUNCTION',offset).replace('RANGE_FUNCTION',range_)
Path(sys.argv[2]).write_text(fixture)
print('Exact stock patch applies/reverses; both offsets extracted verbatim and source style/callback checks pass')
