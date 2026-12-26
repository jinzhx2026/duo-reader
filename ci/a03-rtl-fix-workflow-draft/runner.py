"""Derived phone-only runner: exact A03 preparation then reviewed logical offset patch."""
import argparse, hashlib, importlib.util, json, os, subprocess as sp, tempfile
from pathlib import Path
HERE=Path('ci/a03-rtl-fix-workflow-draft')
PRE=Path('ci/a03-decoder-preflight-draft/preflight.py')
PRE_SHA='72f7bdad499a59a96c95babebfa70552351215a5ff6896a98980713dc67bd0fb'
PATCH=Path('ci/a03-rtl-logical-offset-draft/a03-rtl-logical-offset.patch')
PATCH_SHA='54541e0fc8543b8a031f0845a4670dfa4888b3d7607b4e8940703d688c92c5f2'
BEFORE={'DuoReader/ReaderLayout.swift':'833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06','DuoReader/ReaderScreen.swift':'c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832','DuoReader/ContinuousReader.swift':'7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea'}
AFTER={'DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06','DuoReader/ReaderScreen.swift':'27538236e889cbedc3989f5ebf733b52494023aaf6ca956208edf3ac6275153e','DuoReader/ContinuousReader.swift':'fe7985d2c9726eaa1475b620423ee027bd41e8c10036a817ad0c97b8c8c56a71'}
GENERATED='7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde'
TEST=Path('DuoReaderUITests/A03GeometryTests.swift')
MARKER='A03_RTL_LOGICAL_OFFSET_BINDING '
EXPERIMENT='A03_CAPTURE_EXPERIMENT actual-a03-rtl-geometry-v1 '+GENERATED
POST_RUNNER='df07ffa2ba7fe0bc1931b50d5fce22acb37d8cf7304aac8e52daa0bf3ca49e5f'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def regular(path):
    need(path.is_file() and not path.is_symlink(),'unsafe exact source '+str(path))
    return path.read_bytes()
def pinned(root,path,digest):
    raw=regular(root/path);need(sha(raw)==digest,'source pin drift '+str(path));return raw
def old(root):
    pinned(root,PRE,PRE_SHA)
    spec=importlib.util.spec_from_file_location('a03_preflight_exact',root/PRE)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transform(root,raw):
    original=old(root);s=original.transform(raw).decode()
    s=original.replace(s,'python3 -I -B "$adapter" prepare\n',f'python3 -I -B "$adapter" prepare\npython3 -I -B {HERE}/runner.py apply\n')
    s=original.replace(s,'python3 -I -B "$adapter" gate "$mode"\n',f'python3 -I -B {HERE}/runner.py verify-log\npython3 -I -B "$adapter" gate "$mode"\n')
    result=s.encode();need(sha(result)==POST_RUNNER,'exact derived runner drift');return result
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=60)
def binding(root):
    for name,digest in AFTER.items():pinned(root,Path(name),digest)
    pinned(root,TEST,GENERATED);pinned(root,PATCH,PATCH_SHA)
    return expected_marker(git(root,'rev-parse','HEAD').decode().strip())
def expected_marker(head):
    need(len(head)==40 and all(c in '0123456789abcdef' for c in head),'exact commit required')
    return MARKER+json.dumps(dict(commit=head,patchSHA256=PATCH_SHA,productSHA256=AFTER,testSHA256=GENERATED),sort_keys=True)
def apply(root):
    pinned(root,PATCH,PATCH_SHA);pinned(root,TEST,GENERATED)
    for name,digest in BEFORE.items():pinned(root,Path(name),digest)
    # Compare complete tracked formal scope against its prepared snapshot; only three reviewed paths may change here.
    files=git(root,'ls-files','-z','--','DuoReader','Config','Share','DuoReaderUITests','project.yml').decode().split('\0')
    snapshot={name:sha(regular(root/name)) for name in files if name}
    git(root,'apply','--check','--whitespace=error',str(root/PATCH));git(root,'apply','--whitespace=error',str(root/PATCH));git(root,'diff','--check')
    need({n for n,h in snapshot.items() if sha(regular(root/n))!=h}==set(AFTER),'wrong isolated product delta')
    print(binding(root),flush=True)
def check_log(path,expected,complete=False):
    need(path.stat().st_size<=8<<20,'log size')
    lines=regular(path).decode('utf8','strict').splitlines()
    def exact(prefix,content=None):
        rows=[(i,x) for i,x in enumerate(lines) if x.startswith(prefix)]
        need(len(rows)==1,'missing/repeated marker '+prefix)
        if content is not None:need(rows[0][1]==content,'wrong marker '+prefix)
        return rows[0][0]
    order=[exact('A03_CAPTURE_EXPERIMENT ',EXPERIMENT),exact(MARKER,expected),exact('D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_BEGIN'),exact('A03_CREATED '),exact('A03_CAPTURE_CASE '),exact('A03_CLEANUP '),exact('A03 DECODER_PREFLIGHT_ORDER_AND_BINDING_OK','A03 DECODER_PREFLIGHT_ORDER_AND_BINDING_OK')]
    need(order==sorted(set(order)),'wrong product-binding order')
    if complete:
        gate=exact('A03 ORIGINAL SAMPLE GATE ');need(lines[gate].startswith('A03 ORIGINAL SAMPLE GATE OK '),'strict original sample gate not OK')
        order.extend([exact('A03_RTL_LOGICAL_OFFSET_BINDING_OK','A03_RTL_LOGICAL_OFFSET_BINDING_OK'),gate])
        need(order==sorted(set(order)),'wrong final product/strict gate order')
    else:
        need(not any(x.startswith(('A03 ORIGINAL SAMPLE GATE ','A03_RTL_LOGICAL_OFFSET_BINDING_OK')) for x in lines),'original gate or binding already attempted')
def verify_log(root):
    check_log(root/'citation-proof/run.log',binding(root))
    print('A03_RTL_LOGICAL_OFFSET_BINDING_OK',flush=True)
def run(root):
    original=old(root);d=original.helper(root)
    evidence=root/'citation-proof';need(not evidence.exists() and not evidence.is_symlink(),'existing evidence prohibited')
    need(not git(root,'status','--short','--untracked-files=all'),'need clean disposable checkout')
    pinned(root,original.CAPTURE,original.CAPTURE_SHA)
    raw=transform(root,d.regular(root/original.RUNNER))
    with tempfile.TemporaryDirectory(prefix='a03-rtl-fix-run-') as tmp:
        parent=Path(tmp).resolve();bound=parent/'bound';bound.mkdir(mode=0o700)
        script=parent/'run.sh';script.write_bytes(raw);pinned(parent,Path('run.sh'),POST_RUNNER)
        sp.run(['bash',str(script),'phone'],cwd=root,env=dict(os.environ,**{d.ENV:str(bound)}),check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('run-disposable','apply','verify-log','check-authenticated-log'));p.add_argument('--log',type=Path);p.add_argument('--commit');a=p.parse_args()
    if a.mode=='check-authenticated-log':
        need(a.log is not None and a.commit is not None,'verified receipt log and commit required')
        check_log(a.log,expected_marker(a.commit),complete=True);print('A03_RTL_FIX_AUTHENTICATED_LOG_BINDING_OK')
    else:
        need(a.log is None and a.commit is None,'unexpected argument')
        {'run-disposable':run,'apply':apply,'verify-log':verify_log}[a.mode](Path.cwd())
