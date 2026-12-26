"""Dormant TXT passage test-only semantic Files readiness preparation."""
import ast,hashlib,re,sys
from pathlib import Path

CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/"txt-passage-d09"),str(CI/"d09")]
import passage
import d09
SOURCE_SHA="93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac"
RUN_SHA="4cf6a4c7d129c98c53e814a8b93c77c9baae2f044ed892931fb0115792633fbb"
PINS={
"txt-passage-d09/FilesPassageTests.swift":SOURCE_SHA,
"txt-passage-d09/passage.py":"f5c1deb041365cd625f613692745abed25b72287b9018afc84d7a217fb997a82",
"txt-passage-d09/run.sh":RUN_SHA,
"duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
"share-persistence-draft/save_root.swift.txt":"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
}
EXPERIMENT="txt-passage-semantic-root-v1"
GENERATED_SHA="f031e402c6e404ec8f9aa8f7b46d3e7c589853d51950c7a6ff05afa086c5a48e"
TEST=Path("DuoReaderUITests/FilesRootTests.swift")
def need(ok,msg):d09.require(ok,msg)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def pin_inputs():
    for name,expected in PINS.items():
        f=CI/name
        need(f.is_file() and not f.is_symlink() and digest(f.read_bytes())==expected,"reviewed readiness input drift: "+name)
def once(text,old,new):
    need(text.count(old)==1,"unexpected generated test or runner anchor")
    return text.replace(old,new,1)
def semantic_root():
    tree=ast.parse((CI/"duo-files-picker-draft/picker_prepare.py").read_text())
    nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="READER_ROOT" for x in n.targets)]
    need(len(nodes)==1,"reviewed semantic reader root drift")
    return ast.literal_eval(nodes[0].value)
def donor_save():
    raw=(CI/"share-persistence-draft/save_root.swift.txt").read_text()
    marker="    private func verifyOriginalSource("
    need(raw.count(marker)==1,"reviewed save-only helper drift")
    return raw.split(marker,1)[0]
def mutate(source):
    need(digest(source.encode())==SOURCE_SHA,"exact passage first-prepared source required")
    start="    private func atRoot(";end="    private func document("
    need(source.count(start)==source.count(end)==1,"old ambiguous root helper drift")
    a,tail=source.split(start,1)
    _,b=tail.split(end,1)
    changed=a+semantic_root()+donor_save()+end+b
    changed=once(changed,'        root(host, stage)','        guard readerRoot(host, stage) else { return }')
    changed=once(changed,'        root(donor, "save")','        guard saveRoot(donor) else { return }')
    need("private func atRoot(" not in changed and "root(host, stage)" not in changed and "root(donor," not in changed,"old ambiguous root still reachable")
    return changed
def prepare():
    pin_inputs()
    passage.prepare()
    new=mutate(TEST.read_text())
    need(digest(new.encode())==GENERATED_SHA,"generated readiness postimage drift")
    TEST.write_text(new)
    print("TXT_PASSAGE_ROOT_READY",EXPERIMENT,GENERATED_SHA,flush=True)
def validate_log(log):
    line="TXT_PASSAGE_ROOT_READY "+EXPERIMENT+" "+GENERATED_SHA
    need(log.splitlines().count(line)==1,"missing/duplicate exact readiness preparation identity")
    need(log.count("D09 save-root ")==1 and log.count("D09 reader-root ")==1,"missing/duplicate actual root readiness")
    # All original semantic assertions still live in the unchanged native
    # case and passage.validate. This new gate binds genuine root readiness
    # to its proper location before actual Save and selection.
    order=("D09 export ","D09 save-root ","D09 save ","D09 inventory-dismissed ",
           "D09 reader-root ","D09 reader-select ","D09 reader-returned ",
           "D09 inventory-restored ","D09 search-open ","D09 negative-verified ",
           "D09 unique-second-paragraph ","D09 context-verified ",
           "D09 source-reader-verified ","D09 note-save ","D09 note-and-reader-verified ")
    cursor=0
    for key in order:
        pos=log.find(key,cursor)
        need(pos>=cursor,"missing or reordered actual readiness: "+key)
        cursor=pos+len(key)
def validate():
    passage.validate()
    validate_log(d09.evidence_file(d09.OUT/"run.log",8<<20).decode(errors="replace"))
def emit_run():
    pin_inputs()
    raw=(CI/"txt-passage-d09/run.sh").read_text()
    for mode in ("prepare","validate"):
        raw=once(raw,"ci/txt-passage-d09/passage.py "+mode,"ci/txt-passage-root-draft/root_ready.py "+mode)
    return raw
if __name__=="__main__":
    mode,*rest=sys.argv[1:]
    need(not rest,"unexpected args")
    if mode=="emit-run":sys.stdout.write(emit_run())
    else:{"prepare":prepare,"validate":validate}[mode]()
