"""Dormant exact TXT note sheet quote selector correction; generated test only."""
from pathlib import Path
import hashlib,sys
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/"txt-passage-root-draft"),str(CI/"txt-passage-d09"),str(CI/"d09")]
import root_ready,d09
TEST=Path("DuoReaderUITests/FilesRootTests.swift")
EXPERIMENT="txt-passage-modal-quote-v1"
PRE="f031e402c6e404ec8f9aa8f7b46d3e7c589853d51950c7a6ff05afa086c5a48e"
POST="79b1ae16e72ecf6cdfcb6a997477831e301a544c3917e8b31d4556d19ee9a12a"
PINS={
 "txt-passage-root-draft/root_ready.py":"caa804e501ce975295b310ba222dd6cd87d0d7602e519d52fee6c74addf2a038",
 "txt-passage-d09/FilesPassageTests.swift":"93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac",
}
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,msg):d09.require(ok,msg)
def verify_inputs():
    root_ready.pin_inputs()
    for name,digest in PINS.items():
        p=CI/name
        need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==digest,"reviewed source drift "+name)
def mutate(source):
    need(sha(source.encode())==PRE,"exact prepared semantic-root test required")
    anchor="    func testExportPickSearchAndRead() throws {"
    source=root_ready.once(source,anchor,Path(__file__).with_name("modal_quote.swift.txt").read_text()+anchor)
    old='        let quote = reader.staticTexts.matching(NSPredicate(format: "label == %@", source))\n        ready(quote.firstMatch, "note-exact-quote")'
    source=root_ready.once(source,old,'        verifyModalQuote(reader, source, "note-modal-quote-verified")')
    source=root_ready.once(source,'        ready(quote.firstMatch, "note-exact-quote")','        verifyModalQuote(reader, source, "note-modal-quote-reopened")')
    return source
def prepare():
    verify_inputs();root_ready.prepare()
    code=mutate(TEST.read_text());need(sha(code.encode())==POST,"exact corrected test postimage drift")
    TEST.write_text(code)
    print("TXT_NOTE_MODAL_EXPERIMENT",EXPERIMENT,POST,flush=True)
def validate_log(log):
    line="TXT_NOTE_MODAL_EXPERIMENT "+EXPERIMENT+" "+POST
    need(log.splitlines().count(line)==1,"missing/duplicate exact note-modal experiment")
    marks=("source-reader-verified","note-modal-quote-verified","note-type","note-save","note-modal-quote-reopened","note-close","note-and-reader-verified")
    cursor=0
    for name in marks:
        key="D09 "+name+" ";pos=log.find(key,cursor)
        need(pos>=cursor and log.count(key)==1,"missing/duplicate/reordered actual note-modal event: "+name)
        cursor=pos+len(key)
def validate():
    root_ready.validate()
    validate_log(d09.evidence_file(d09.OUT/"run.log",8<<20).decode(errors="replace"))
def emit_run():
    verify_inputs();code=root_ready.emit_run()
    for mode in ("prepare","validate"):
        code=root_ready.once(code,"ci/txt-passage-root-draft/root_ready.py "+mode,"ci/txt-note-modal-draft/modal_note.py "+mode)
    return code
if __name__=="__main__":
    mode,*args=sys.argv[1:];need(not args,"extra arguments")
    if mode=="emit-run":sys.stdout.write(emit_run())
    else:{"prepare":prepare,"validate":validate}[mode]()
