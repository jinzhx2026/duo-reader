"""Dormant shared VolumeText TXT semantic nonzero anchor regression."""
from pathlib import Path
import difflib,hashlib,json,math,os,shutil,subprocess as sp,sys,tempfile
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/x) for x in ("txt-passage-root-draft","txt-passage-d09","d09","epub-d09","share-route-draft")]+[str(CI)]
import root_ready as root_ready
import passage,d09,epub_d09,share_native
EXPERIMENT="txt-shared-volume-nonzero-anchor-v1"
TEST=Path("DuoReaderUITests/FilesRootTests.swift")
SHELF=Path("DuoReader/PersonalShelf.swift")
PINS={"txt-passage-root-draft/root_ready.py":"caa804e501ce975295b310ba222dd6cd87d0d7602e519d52fee6c74addf2a038",
"epub-d09/epub_d09.py":"ca12651d0c0934c5a1f2e2f677968c140d72cfc31134e41212ea06212e7de62a",
"epub-resume/position.patch":"63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2"}
TEST_SHA="3f4f0a3ac8485c70c52195f3d744309486637e584c36b2aff6805981a8118f86"
SHELF_SHA="b625932bc784665a1ea72fc5dd8d8f7f422bc1fe3dfb68077a04ef836d74e190"
def need(ok,msg):d09.require(ok,msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def verify_inputs():
    root_ready.pin_inputs()
    for name,expected in PINS.items():
        f=CI/name
        need(f.is_file() and not f.is_symlink() and sha(f.read_bytes())==expected,"reviewed input drift "+name)
def candidate_bytes(clean):
    # Run the existing exact EPUB position candidate and passive observers on
    # a separate clean preimage. Then combine only its disjoint source diff
    # with real TXT passage's preexisting passive picker observations.
    need(sha(clean)==epub_d09.RESUME_PRE,"formal shelf drift")
    old=Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        target=Path(folder)
        (target/SHELF).parent.mkdir(parents=True)
        (target/SHELF).write_bytes(clean)
        patch=target/"ci/epub-resume/position.patch";patch.parent.mkdir(parents=True)
        shutil.copyfile(CI/"epub-resume/position.patch",patch)
        try:
            os.chdir(target);epub_d09.resume_candidate()
            return (target/SHELF).read_bytes()
        finally:os.chdir(old)
def mutate(source):
    need(sha(source.encode())==root_ready.GENERATED_SHA,"exact semantic TXT test required")
    old='        try signal("02-import", "end")'
    new=Path(__file__).with_name("reopen.swift.txt").read_text()+old
    return root_ready.once(source,old,new)
def prepare():
    verify_inputs()
    clean=SHELF.read_bytes()
    patched=candidate_bytes(clean)
    root_ready.prepare()
    original=TEST.read_text();TEST.write_text(mutate(original))
    delta="".join(difflib.unified_diff(clean.decode().splitlines(True),patched.decode().splitlines(True),"a/"+str(SHELF),"b/"+str(SHELF))).encode()
    sp.run(["git","apply","--check","--whitespace=error","-"],input=delta,check=True)
    sp.run(["git","apply","--whitespace=error","-"],input=delta,check=True)
    need(sha(TEST.read_bytes())==TEST_SHA and sha(SHELF.read_bytes())==SHELF_SHA,"prepared exact postimage")
    print("TXT_RESUME_EXPERIMENT",EXPERIMENT,TEST_SHA,SHELF_SHA,flush=True)
def check_state(data,closed):
    flags=passage.library(data)
    need(set(flags)=={"callback","byte_match","catalog"}|passage.EXTRA and all(v is True for v in flags.values()),"actual source/revision/annotation storage")
    a=data/"tmp/d09-epub-close-anchor";b=data/"tmp/d09-epub-restored-anchor"
    need(d09.evidence_file(a,1)==b"\x01","saved close anchor not second paragraph")
    if closed:need(d09.absent(b),"restored marker before genuine reopen")
    else:need(d09.evidence_file(b,1)==b"\x01","actual observed restored anchor not second")
def record(bundle):
    import record_shelf76 as recorder
    original=recorder.wait_for
    d09.CASE=passage.CASE
    def wait(test,folder,pattern,since):
        if pattern=="02-import.end":
            midpoint=original(test,folder,"02-import.closed",since)
            stamp=float(d09.evidence_file(midpoint,64))
            need(math.isfinite(stamp) and stamp>=since,"stale close checkpoint")
            check_state(share_native.container("data"),True)
            print("TXT_RESUME_CLOSE_RECEIPT 1 no-restored-marker",flush=True)
            recorder.ack(midpoint)
            return original(test,folder,pattern,stamp)
        return original(test,folder,pattern,since)
    recorder.wait_for=wait
    try:d09.record(bundle)
    finally:recorder.wait_for=original
def collect():
    passage.collect()
    check_state(share_native.container("data"),False)
    print("TXT_RESUME_FINAL_RECEIPT 1 1",flush=True)
def validate_log(log):
    need(log.splitlines().count("TXT_RESUME_EXPERIMENT "+EXPERIMENT+" "+TEST_SHA+" "+SHELF_SHA)==1,"wrong exact experiment")
    ordered=("D09 note-and-reader-verified ","D09 resume-close ","D09 resume-closed ","TXT_RESUME_CLOSE_RECEIPT 1 no-restored-marker","D09 resume-inventory ","D09 resume-reopen ","D09 resume-second-original-no-scroll ","TXT_RESUME_FINAL_RECEIPT 1 1")
    cursor=0
    for key in ordered:
        pos=log.find(key,cursor)
        need(pos>=cursor and log.count(key)==1,"missing/duplicate/reordered "+key)
        cursor=pos+len(key)
def validate():
    root_ready.validate()
    validate_log(d09.evidence_file(d09.OUT/"run.log",8<<20).decode(errors="replace"))
def emit_run():
    verify_inputs()
    raw=root_ready.emit_run()
    for old,mode in (("ci/txt-passage-root-draft/root_ready.py","prepare"),("ci/txt-passage-d09/passage.py","record"),("ci/txt-passage-d09/passage.py","collect"),("ci/txt-passage-root-draft/root_ready.py","validate")):
        raw=root_ready.once(raw,old+" "+mode,"ci/txt-shared-resume-draft/resume.py "+mode)
    return raw
if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="record":need(len(args)==1,"bundle");record(args[0])
    elif mode=="emit-run":need(not args,"args");sys.stdout.write(emit_run())
    else:need(not args,"args");{"prepare":prepare,"collect":collect,"validate":validate}[mode]()
