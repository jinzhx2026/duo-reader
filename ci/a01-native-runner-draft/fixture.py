"""Exact existing synthetic owned fixture producer and actual archive byte binding."""
import hashlib,io,json,os,re,stat,subprocess as sp,sys,zipfile
from pathlib import Path
NAMES=('ImportProof.txt','ImportProof.epub')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pairs(values):
    d={}
    for k,v in values:need(k not in d,'duplicate fixture JSON field');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs)
def regular(path,limit):
    path=Path(path);need(path.resolve(strict=True)==path,'unsafe synthetic fixture path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe synthetic fixture bytes')
        raw=f.read(limit+1);b=os.fstat(f.fileno());need(len(raw)==a.st_size and (a.st_ino,a.st_dev,a.st_mtime_ns,a.st_ctime_ns,a.st_size)==(b.st_ino,b.st_dev,b.st_mtime_ns,b.st_ctime_ns,b.st_size),'fixture changed during read');return raw
def inspect(txt,epub):
    t=txt.decode('utf8','strict');found=re.findall(r'Our room number was ([0-9]{4})\.',t)
    need(len(found)==1 and 1101<=int(found[0])<=9988 and 'The boat was almost home.' in t,'actual synthetic TXT fixture')
    n=found[0]
    with zipfile.ZipFile(io.BytesIO(epub)) as z:
        names=z.namelist();need(len(names)==len(set(names)) and set(names)=={'mimetype','META-INF/container.xml','OPS/book.opf','OPS/art/front board.png','OPS/a.xhtml','OPS/b.xhtml'},'actual synthetic EPUB member inventory')
        need(all(0<i.file_size<=128<<10 for i in z.infolist()),'bounded synthetic EPUB')
        opf=z.read('OPS/book.opf').decode();first=z.read('OPS/a.xhtml').decode()
        need('<dc:title>远方的钟声</dc:title>' in opf and '<itemref idref="a"/><itemref idref="b"/>' in opf and f'第{n}号信箱旁边' in first and '<em>树叶</em>落在小路上' in first and '门开了，外婆笑着说' in z.read('OPS/b.xhtml').decode(),'actual existing two source paragraphs')
    return dict(number=int(n),files={name:dict(bytes=len(b),sha256=sha(b)) for name,b in zip(NAMES,(txt,epub))})
def from_proof(proof):
    raw=[regular(proof/name,512<<10) for name in NAMES]
    result=inspect(*raw)
    need(parse(regular(proof/'fixture-input.json',4096))==result,'exact fixture input manifest')
    return result,raw
def generate(root,proof):
    for name in NAMES:need(not (root/'DuoReader'/name).exists() and not (root/'DuoReader'/name).is_symlink(),'fixture path not fresh')
    env=dict(os.environ);env.pop('PASSAGE_EPUB',None)
    proc=sp.run([sys.executable,'-I','-B','ci/import_fixture.py'],cwd=root,env=env,check=True,timeout=30,capture_output=True,text=True)
    raw=[regular(root/'DuoReader'/name,512<<10) for name in NAMES];result=inspect(*raw)
    need(proc.stdout.strip()=='Fresh import fixture '+str(result['number']) and not proc.stderr,'exact fresh producer output')
    for name,b in zip(NAMES,raw):
        with (proof/name).open('xb') as f:f.write(b)
    with (proof/'fixture-input.json').open('x') as f:json.dump(result,f,sort_keys=True,separators=(',',':'))
    return result
def verify_built(root,proof,app):
    result,raw=from_proof(proof)
    for name,b in zip(NAMES,raw):
        need(regular(root/'DuoReader'/name,512<<10)==b and regular(app/name,512<<10)==b,'exact source/bundled fixture bytes')
    return result
def replay_archive(proof):
    expected,raw=from_proof(proof)
    catalog=regular(proof/'archive-index.json',2<<20)
    rows=parse(catalog)['volumes'];names={}
    for name,b,target in zip(NAMES,raw,('archive.txt','archive.epub')):
        digest=sha(b);suffix=Path(name).suffix;file=digest+suffix
        need(regular(proof/target,512<<10)==b,'actual archived original bytes differ from generated fixture')
        names[digest]=(file,suffix)
    need(type(rows) is list and len(rows)==2 and {r['id'] for r in rows}==set(names),'actual duplicate suppression and local catalog identity')
    for row in rows:
        file,suffix=names[row['id']]
        need(row['file']==file and row['source'] is None and type(row['title']) is str and bool(row['title']),'actual local catalog entry')
        if suffix=='.epub':need(row['title']=='远方的钟声','actual imported EPUB title')
    return dict(catalogSHA256=sha(catalog),files=expected['files'],epubKey='owned.'+sha(raw[1]),catalogRows=rows)
def archive(data,proof):
    expected,raw=from_proof(proof)
    root=data/'Library/Application Support/Collection';need(root.is_dir() and root.resolve()==root,'actual local collection directory')
    catalog=regular(root/'index.json',2<<20);actual={}
    for name,b,target in zip(NAMES,raw,('archive.txt','archive.epub')):
        file=sha(b)+Path(name).suffix
        original=regular(root/file,512<<10);need(original==b,'actual imported archive bytes')
        actual[file]=(target,original)
    inventory={p.name for p in root.iterdir() if p.suffix.lower() in ('.txt','.epub','.pdf','.docx')}
    need(inventory==set(actual),'unexpected archive bytes')
    with (proof/'archive-index.json').open('xb') as f:f.write(catalog)
    for target,b in actual.values():
        with (proof/target).open('xb') as f:f.write(b)
    return replay_archive(proof)
