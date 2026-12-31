"""Offline source materializer for one historic synthetic ordinary-phone experiment.
Never applies to the provided checkout; creates only a new caller-owned directory.
"""
import argparse,base64,hashlib,io,json,pathlib,stat,subprocess,zipfile
from xml.sax.saxutils import escape
HERE=pathlib.Path(__file__).resolve().parent

def ident(raw):
    return {'bytes':len(raw),'git':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'sha256':hashlib.sha256(raw).hexdigest()}

def checked(root,rel,want):
    path=root/rel
    assert path.resolve()==path and stat.S_ISREG(path.lstat().st_mode),'non-regular or substituted input'
    assert path.stat().st_size==want['bytes'],'input size drift'
    raw=path.read_bytes();assert ident(raw)==want,'input digest drift'
    return raw

def verified_output(work,m):
    files={str(p.relative_to(work)):ident(p.read_bytes()) for p in work.rglob('*') if p.is_file()}
    assert files==m['output'],'output inventory drift'

def build_fixture(raw):
    original=base64.b64decode(b''.join(raw.splitlines()),validate=True)
    assert hashlib.sha256(original).hexdigest()=='8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2'
    rows=tuple(f'合成归架锚点第{i+1:02d}段。'+('水位观察只用于阅读布局验证，记录员沿石桥与码头逐一检查标记。'*9)+f'本段结束编号{i+1:02d}。' for i in range(18))
    with zipfile.ZipFile(io.BytesIO(original)) as src:
        assert src.testzip() is None
        doc=src.read('word/document.xml');assert doc.count(b'<w:sectPr ')==1
        inserted=b''.join(('<w:p><w:r><w:t>'+escape(row)+'</w:t></w:r></w:p>').encode() for row in rows)
        revised=doc.replace(b'<w:sectPr ',inserted+b'<w:sectPr '); buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_STORED) as dst:
            for old in src.infolist():
                item=zipfile.ZipInfo(old.filename,(1980,1,1,0,0,0));item.compress_type=zipfile.ZIP_STORED;item.create_system=3;item.external_attr=0o100644<<16
                dst.writestr(item,revised if old.filename=='word/document.xml' else src.read(old.filename))
        return buf.getvalue()

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--stock',required=True,type=pathlib.Path);a.add_argument('--historical',required=True,type=pathlib.Path);a.add_argument('--out',required=True,type=pathlib.Path);args=a.parse_args()
    stock,hist,out=args.stock.resolve(),args.historical.resolve(),args.out.absolute();assert out.resolve()==out and not out.exists() and out.parent.is_dir()
    m=json.loads((HERE/'manifest.json').read_text());assert m['formal_base']=='1cede001a6f0767e31b81f4980e47b206ff31c60' and len(m['stock'])==121 and len(m['output'])==125
    patch=checked(HERE,'product.patch',m['patch']);inputs={n:checked(stock,n,v) for n,v in m['stock'].items()};fixtures={n:checked(hist,n,v) for n,v in m['fixture_refs'].items()}
    assert set(m['product_delta'])=={'DuoReader/PersonalShelf.swift','DuoReader/LibraryView.swift','DuoReaderUITests/DOCXRootTests.swift'} and 'DuoReaderUITests/DOCXRootTests.swift' not in inputs
    out.mkdir(mode=0o700);prod=out/'product';prod.mkdir();donor=out/'donor';donor.mkdir()
    for n,b in inputs.items():
        f=prod/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    # A portable patch is applied solely to the new directory, never to stock.
    subprocess.run(['git','apply','--check','-'],cwd=prod,input=patch,check=True,timeout=20)
    subprocess.run(['git','apply','-'],cwd=prod,input=patch,check=True,timeout=20)
    (donor/'Courier.swift').write_bytes(fixtures['ci/docx-d09/Courier.swift'].replace(b'Harbor',b'HarborAnchor'))
    project=fixtures['ci/docx-d09/project.yml'].replace(b'Harbor',b'HarborAnchor');assert project.count(b'iOS: "27.3"')==1
    (donor/'project.yml').write_bytes(project.replace(b'iOS: "27.3"',b'iOS: "27.2"'))
    (donor/'HarborAnchor.docx').write_bytes(build_fixture(fixtures['ci/docx-sdk273/Harbor.b64']))
    verified_output(out,m)
    # Exact inverse check against every original selected product file.
    subprocess.run(['git','apply','--reverse','--check','-'],cwd=prod,input=patch,check=True,timeout=20)
    subprocess.run(['git','apply','--reverse','-'],cwd=prod,input=patch,check=True,timeout=20)
    assert {str(p.relative_to(prod)):ident(p.read_bytes()) for p in prod.rglob('*') if p.is_file()}==m['stock'],'inverse stock drift'
    subprocess.run(['git','apply','-'],cwd=prod,input=patch,check=True,timeout=20);verified_output(out,m)
    print('DOCX_PUBLIC_SYNTHETIC_SOURCE_REPLAY_ONLY_OK stock=121 output=125 inverse=exact APPLE_NOT_RUN')

if __name__=='__main__':main()
