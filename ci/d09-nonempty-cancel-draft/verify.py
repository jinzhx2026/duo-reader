"""Exact source-only D09 nonempty cancel review, not a native test runner."""
import ast, hashlib, subprocess as sp, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='20bddffb0c16ac467b024e99afc4627a7adc2e8c'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError("nonempty cancellation exact source")
def fetch(repo,path):
    return sp.check_output(["git","--no-replace-objects","-C",str(repo),"show",REF+":"+path],timeout=30)
def literal_payload(source,name):
    rows=[n.value for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(rows)==1)
    n=rows[0]
    need(isinstance(n,ast.Call) and not n.args and not n.keywords and isinstance(n.func,ast.Attribute) and n.func.attr=="encode" and isinstance(n.func.value,ast.Constant) and type(n.func.value.value) is str)
    return n.func.value.value.encode()
def main(repo):
    old=fetch(repo,"ci/d09/FilesCancelTests.swift")
    need(sha(old)=="89838afd9b2c2aa3f9b7bf560aa0a97ffd6ff98f65cf27e006960f0bb0beefba")
    new=(HERE/"FilesNonemptyCancelTests.swift").read_bytes()
    need(sha(new)=="53a4faf56a968a9bfb67fc6a908825b75b26c7ffc30ee0d32322f24d8d98efdf")
    # Preserve all old picker helpers, excluding just diagnostic marker and class.
    prefix=old.split(b"    func testExportCancelTwice()",1)[0].replace(b"final class FilesRootTests:",b"final class FilesNonemptyCancelTests:",1).replace(b'print("D09", stage',b'print("D09-NONEMPTY-CANCEL", stage',1)
    need(new.split(b"    func testExportThenCancelTwicePreservesCatalog()",1)[0]==prefix)
    checker=(HERE/"test_nonempty.py").read_bytes()
    need(sha(checker)=="699eebd04a04ccfe92bdd99b3bfcc89753117674b5a6e27d84bede34fe6581e0")
    expected=literal_payload(fetch(repo,"ci/d09/d09.py"),"EXPECTED")
    need(len(expected)==80 and expected==literal_payload(checker,"PAYLOAD"))
    print("D09 NONEMPTY CANCEL EXACT HELPERS AND DONOR SOURCE VERIFIED; NO SWIFT OR APP")
if __name__=="__main__":main(Path(sys.argv[1]).resolve(strict=True))
