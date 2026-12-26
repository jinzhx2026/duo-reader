"""Exact A07 source/ordered scope regression. Never launches SwiftUI or simulator."""
import argparse,hashlib,importlib.util,os,pathlib,shutil,subprocess as sp,tempfile
P=pathlib.Path
HERE=P(__file__).resolve().parent
BASE='5b10b7f0379fd83638dfc2634f7be90ba3a787a6'
RUN='ci/third-batch-compile-draft/run.py'
CHECK='ci/third-batch-compile-draft/check.py'
READER='DuoReader/ReaderScreen.swift'
LAYOUT='DuoReader/ReaderLayout.swift'
NEW='DuoReader/ProgressPreviewDisplay.swift'
PATCH=HERE/'progress-preview-after-third-batch.patch'
PROGRESS=HERE/'ProgressPreviewDisplayTests.swift'
NATIVE=HERE/'ProgressRotationTests.swift'
PRE='c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832'
POST={READER:'1b17f6ad410d28d03eb9f6eba44baffabd517b3416500bae206312754170ce6b',NEW:'f64a4c31281886d0b8eec8c97f3110bafb7cde2c6ec649d8c3378b7a3e57a5ac'}
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(repo):
    def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a])
    assert git('rev-parse','HEAD').decode().strip()==BASE and not git('status','--short','--untracked-files=all')
    for mode in ('check','prepare'):
        sp.run(['python3','-I','-B',RUN,mode,'--ref',BASE],cwd=repo,check=True)
    os.chdir(repo)
    spec=importlib.util.spec_from_file_location('third_actual_source',repo/CHECK);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    prior,old,follow,manifest,g,first=mod.load(repo,BASE)
    previous=old.verify_prepared(repo,BASE,follow,g)
    assert len(previous)==34 and NEW not in previous and sha(previous[READER])==PRE
    assert sha(previous[LAYOUT])=='833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06'
    old_reader=previous[READER].decode()
    # Old implementation watches spread only; both native layout orientation
    # and stacked axis exist independently of spread in actual code.
    assert 'onChange(of: layout.spread)' in old_reader and 'onChange(of: previewDisplay)' not in old_reader
    assert 'record.page = pendingPage' in old_reader
    layout=previous[LAYOUT].decode()
    assert 'min(size.width, size.height) >= 600' in layout and 'stacked = spread &&' in layout
    assert sha(PATCH.read_bytes())=='06765d19eeea39b638b7a0aadf250cd96d0cb93c17e3984ba9d8a2449ccef647'
    assert set(r.split(b'\t',2)[2].decode() for r in git('apply','--numstat','-z',str(PATCH)).split(b'\0') if r)==set(POST)
    git('apply','--check','--whitespace=error',str(PATCH));git('apply','--whitespace=error',str(PATCH));git('diff','--check')
    assert all(sha((repo/n).read_bytes())==h for n,h in POST.items())
    assert all((repo/n).read_bytes()==raw for n,raw in previous.items() if n!=READER)
    after=(repo/READER).read_text()
    # All changed behavior stays at directory-preview state and presentation.
    # The folded comparison/exit/atlas reset keeps its original contract.
    a=old_reader.split('.onChange(of: layout.spread) {',1)[1].split('#if targetEnvironment(simulator)',1)[0]
    b=after.split('.onChange(of: layout.spread) {',1)[1].split('#if targetEnvironment(simulator)',1)[0]
    assert a.replace('panel = nil\n            pendingPage = record.page','cancelProgressPreview()')==b
    assert 'pendingDisplay = previewDisplay\n                panel = .contents' in after
    assert 'if panel == .contents { cancelProgressPreview() }' in after
    assert 'let target = previewDisplay.confirmedPage(pendingPage, opened: pendingDisplay,' in after
    assert 'Button("取消") { cancelProgressPreview() }' in after
    assert 'onDismiss: {\n            pendingDisplay = nil\n            pendingPage = record.page' in after
    assert 'set: { pendingPage = Int($0.rounded()) }' in after and 'record.page = pendingPage' not in after
    raw=NATIVE.read_text()
    assert all(x in raw for x in ['device.orientation = .landscapeLeft','device.orientation = .portrait','axis=none','app.buttons["volume-2"]','app.buttons["取消"]','app.buttons["完成"]','atlas(1)','atlas(2)','app.terminate()'])
    assert all(x not in raw for x in ['-folioLab','-switchLab','-reader"','UserDefaults','coordinate(withNormalizedOffset'])
    # Reverse reconstructs every exact previous path, not merely selected lines.
    git('apply','--reverse',str(PATCH));assert not (repo/NEW).exists()
    assert all((repo/n).read_bytes()==raw for n,raw in previous.items())
    git('apply','--whitespace=error',str(PATCH));git('diff','--check')
    tracked=set(git('diff','--name-only',BASE,'--',*SCOPE).decode().splitlines())
    untracked=set(git('ls-files','--others','--',*SCOPE).decode().splitlines())
    assert len(tracked|untracked)==35 and tracked|untracked==set(previous)|{NEW}
    print('A07_ORDERED_35_SOURCE_ONLY PASS: exact final34 + two-path patch, 33 unchanged, one new')
    if shutil.which('swiftc'):
        with tempfile.TemporaryDirectory() as tmp:
            binary=P(tmp)/'progress'
            sp.run(['swiftc','-swift-version','5',LAYOUT,'DuoReader/ReadingWindow.swift','DuoReader/ReadingRecord.swift',NEW,str(PROGRESS),'-o',str(binary)],cwd=repo,check=True,timeout=120)
            sp.run([str(binary)],check=True,timeout=20)
    else: print('A07_SWIFT_HOST SKIPPED: compiler unavailable; no native claim')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('repo',type=P);a=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        folder=P(temp);repo=folder/'repo'
        sp.run(['git','clone','--shared','--no-checkout',str(a.repo.resolve()),str(repo)],check=True,stdout=sp.DEVNULL)
        sp.run(['git','-C',str(repo),'checkout','--detach',BASE],check=True,stdout=sp.DEVNULL)
        verify(repo);os.chdir(folder)
