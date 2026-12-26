"""Separate synthetic address-confusion archives, retaining legacy text."""
import pathlib, subprocess, sys, tempfile, warnings, zipfile
HERE=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
nfc='café.xhtml';nfd='cafe\u0301.xhtml'
with tempfile.TemporaryDirectory() as temp:
    subprocess.run(['python',str(HERE/'make_fixtures.py'),temp],check=True)
    with zipfile.ZipFile(pathlib.Path(temp)/'valid.epub') as z:
        entries=[(i.filename,z.read(i)) for i in z.infolist()]
def case(name, edits=(), renames=(), extras=()):
    out=[]
    for path,data in entries:
        for target,old,new in edits:
            if path==target:data=data.replace(old.encode(),new.encode())
        path=dict(renames).get(path,path)
        out.append((path,data))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',UserWarning)
        with zipfile.ZipFile(root/(name+'.epub'),'w') as z:
            for path,data in out+list(extras):
                z.writestr(zipfile.ZipInfo(path,(2020,1,1,0,0,0)),data)
opf='OPS/book.opf'; nav='OPS/nav/toc.xhtml'; a='OPS/text/a.xhtml'
original=dict(entries)[a]
different=original.replace('灯塔。'.encode(),'海港。'.encode())
composed='OPS/text/'+nfc; decomposed='OPS/text/'+nfd
case('canonical-target-missing',[(opf,'text/a.xhtml','text/'+nfc),(nav,'../text/a.xhtml','../text/'+nfd)],[(a,composed)])
case('canonical-target-other',[(opf,'text/a.xhtml','text/'+nfc),(nav,'../text/a.xhtml','../text/'+nfd)],[(a,composed)],[(decomposed,different)])
case('duplicate-zip-source',extras=[(a,different)])
case('duplicate-zip-nav',extras=[(nav,dict(entries)[nav])])
case('canonical-nav-missing',[(opf,'nav/toc.xhtml','nav/'+nfd)],[(nav,'OPS/nav/'+nfc)])
case('canonical-spine-missing',[(opf,'text/a.xhtml','text/'+nfd),(nav,'../text/a.xhtml','../text/'+nfd)],[(a,composed)])
case('canonical-idref',[(opf,'id="a"','id="café"'),(opf,'idref="a"','idref="cafe\u0301"')])
