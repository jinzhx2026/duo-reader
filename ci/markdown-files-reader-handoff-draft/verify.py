"""Pinned source verification in disposable scratch only; no Swift or App run."""
import hashlib
from pathlib import Path
import subprocess as sp
import sys,tempfile

HERE=Path(__file__).resolve().parent
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
MAP='6e3ff871433cc47056933fefa23cf32dbf378a72'
ACT='f910b94de228da339829b2fa6e10bde8ae05261e'
PATHS={'DuoReader/CollectionStore.swift':'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d',
       'DuoReader/LibraryView.swift':'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1'}
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x):
    if not x:raise ValueError('exact source scope mismatch')
def source(repo,ref,path):
    return sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',ref+':'+path],timeout=45,stderr=sp.DEVNULL)
def check_patch(pre,patch,postcheck):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for name,data in pre.items():
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        for flag in ('--check',None):
            sp.run(['git','apply',*([flag] if flag else []),str(HERE/patch)],cwd=root,check=True,capture_output=True,timeout=10)
        postcheck(root)
        sp.run(['git','apply','-R',str(HERE/patch)],cwd=root,check=True,capture_output=True,timeout=10)
        got={str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}
        need(got==pre)
def files_check(root):
    admission=(root/'DuoReader/MarkdownSnapshotAdmission.swift').read_bytes()
    need(sha(admission)=='3423cf4bf8c2f6cbb3ead2355d62fec08d024ee02c7e870f7f20cf86831f5bc6')
    c=(root/'DuoReader/MarkdownFilesCarrier.swift').read_text()
    s=(root/'DuoReader/CollectionStore.swift').read_text()
    l=(root/'DuoReader/LibraryView.swift').read_text()
    need(l.count('collection.receiveFromShelfFiles(urls)')==1 and 'ShelfDocumentPicker { urls in' in l)
    need(c.count('Darwin.open(')==1 and c.index('fstat(fd, &post)')<c.index('MarkdownAdmission.evaluate('))
    scope=s[s.index('    func receiveFromShelfFiles('):s.index('    func receive(_ urls:')]
    need('markdownFilesToken == stage.token' in scope and 'revision == stage.generation' in scope)
    need(all(v not in scope for v in ('arrival =','change({','.write(')))
    sweep=s[s.index('    func collect()'):s.index('    private func enqueue(_ url:')]
    need('["epub","txt","pdf","docx"]' in sweep and '"md"' not in sweep)
def reader_check(root):
    raw=(root/'MarkdownVolume.swift').read_bytes()
    need(sha(raw)=='b59a0e682423c828f808c4dbbe7bccd4e4fe673de8af1b6036baf8649f9431a8')
    need(raw.count(b'UserDefaults.standard.set(')==1 and b'UserDefaults.standard.set(' not in raw.split(b'.task(id: volume.id)',1)[1])
def main(repo,reader):
    w=source(repo,ACT,'.github/workflows/duo-markdown-feff-apple-v2.yml')
    need(sha(w)=='1a207bf83a83bde4760c9a64329be4632f8a9fc93e07f753cfe87c8e53de1cbd')
    formal={p:source(repo,BASE,p) for p in PATHS}
    need({p:sha(b) for p,b in formal.items()}==PATHS)
    check_patch(formal,'FILES_CARRIER_FEFF.review.diff',files_check)
    mapper=source(repo,MAP,'ci/markdown-archive-recovery-nofollow-product-mapping-draft/derive.py')
    need(sha(mapper)=='280c349c1e8c4beadf4447508fd4e9b14751b9a305dbd8a210b4559c0882ee16')
    ctx={'__name__':'exact_standalone_mapping'};exec(compile(mapper,'exact_standalone_mapping.py','exec'),ctx)
    _,out=ctx['derive'](reader)
    raw=out['DuoReader/MarkdownVolume.swift']
    need(sha(raw)=='48d681cae3e88c6ab533fb0d91ca7d27b312412b575143e89e9a3d217854e917')
    check_patch({'MarkdownVolume.swift':raw},'MARKDOWN_READER_MODE.review.diff',reader_check)
    print('MARKDOWN PUBLIC HANDOFF: BOTH EXACT PATCHES APPLY AND REVERSE; NO APP')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[-1]).resolve())
