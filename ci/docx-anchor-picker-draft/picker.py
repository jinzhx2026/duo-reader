"""Dormant single-test semantic reader picker transform; no product or donor change."""
import ast,hashlib,os,subprocess as sp
from pathlib import Path
PDF='ci/pdf-dual-picker-draft/root_ready.py'
PDF_SHA='21d64d628ce2ad4b530926bf834949c0c717cd4fee8ec820b1d649f4bdead877'
TEST='DuoReaderUITests/DOCXRootTests.swift'
PRE='00ee96167b7fc81157d36001e435b03fa5fb2218e94de9192dc5ff8492ee6eab'
POST='919e18716556ab394b2c44877c71bdec8c6d5d6b589d39d892c00b23f999fb19'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,why):
    if not ok:raise RuntimeError(why)
def once(text,old,new):
    require(text.count(old)==1,'exact picker anchor drift')
    return text.replace(old,new)
def prior_helper(root):
    raw=(root/PDF).read_bytes()
    require(sha(raw)==PDF_SHA,'reviewed PDF helper drift')
    assignments=[item for item in ast.parse(raw).body if isinstance(item,ast.Assign) and len(item.targets)==1 and isinstance(item.targets[0],ast.Name) and item.targets[0].id=='READER_ROOT']
    require(len(assignments)==1,'reviewed helper constant drift')
    text=ast.literal_eval(assignments[0].value)
    text=once(text,'    // The second picker may already be at the true local root. Browse is','    // The long document picker may already be at the true local root. Browse is')
    text=once(text,'_ stage: String, _ name: String) -> Bool {\n        guard ["HarborMixed", "Harbor-text"].contains(name) else {\n            XCTFail(stage + "-unexpected-document")\n            return false\n        }','_ stage: String) -> Bool {')
    text=once(text,'document(host, name)','document(host)')
    return text

def transform(raw,root):
    require(sha(raw)==PRE,'exact long DOCX preparation preimage required')
    text=raw.decode(); begin='    // The remote Files sheet can draw white before'; end='    private func document('
    require(text.count(begin)==text.count(end)==1,'reader-only scope drift')
    head,rest=text.split(begin,1);old,tail=rest.split(end,1)
    require('private func readerRoot(' in old and 'if atRoot(host, timeout: 0)' in old,'reader false-positive mechanism unavailable')
    out=head+prior_helper(root)+end+tail
    out=once(out,'        readerRoot(host, stage)','        guard readerRoot(host, stage) else { return }')
    out=once(out,'        XCTAssertEqual(items.count, 1, "Duplicate file candidates")\n        mark(stage + "-select")','''        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        // The remote picker may transition while resolving a cell. Recheck
        // local semantic root immediately before the unchanged native tap.
        XCTAssertFalse(hasNavigationTitle(host, browseLabels + otherRoots))
        XCTAssertFalse(hasLocationOffer(host))
        XCTAssertTrue(hasNavigationTitle(host, local) || named(host.staticTexts, local).exists)
        mark(stage + "-select")''')
    return out.encode()

def prepare(root):
    root=Path(root).resolve();p=root/TEST
    require(sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==1,'need detached disposable checkout')
    require(p.is_file() and not p.is_symlink() and not p.parent.is_symlink(),'unsafe test path')
    raw=transform(p.read_bytes(),root)
    require(sha(raw)==POST,'exact picker postimage drift')
    p.write_bytes(raw)
    require(sha(p.read_bytes())==POST,'exact picker write drift')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--disposable',required=True,action='store_true');parser.parse_args();prepare(Path.cwd())
