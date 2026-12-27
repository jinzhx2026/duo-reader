"""Passive failure-only note quote AX geometry diagnostic on exact ordinary E02 test."""
import hashlib,importlib.util,subprocess as sp
from pathlib import Path
BASE='3473de49d66dba3769b6a826b4fce01ed7c0a1c6'
OLD='ci/e02-unscaled-phone-draft/check.py';OLD_SHA='49a9422f25d86a386a77832710e6f3c82f386fc0f90fbaf8a262889b6f5dabe1'
PRE='38704c5cc8e8ef334c21d91757a115b5af97989aeae72205a5e360333b9fe43e'
POST='1fdfcff03180b9f9cfb32db5cf0a03516e04d94492b4c4ef3202c5cc43cffd6a'
ANCHOR='        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", quote)), "actual exact paragraph")\n'
CHANGE='''        do {
            _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", quote)), "actual exact paragraph")
        } catch {
            // Failure-only passive snapshots. No alternate tap/scroll/wait.
            func frameNumbers(_ f: CGRect) -> String {
                [f.minX, f.minY, f.width, f.height].map { $0.isFinite ? String(Double($0)) : "nonfinite" }.joined(separator: ",")
            }
            let appFrame = app.frame
            print("E02_NOTE_AX_REJECT_BEGIN")
            func observe(_ role: String, _ e: XCUIElement, count: Int, exactQuote: Bool = false) {
                let exists = e.exists
                if !exists {
                    print("E02_NOTE_AX_REJECT role=\\(role) count=\\(count) exists=false")
                    return
                }
                let frame = e.frame
                let exact = exactQuote && e.label == quote
                print("E02_NOTE_AX_REJECT role=\\(role) count=\\(count) exists=true hittable=\\(e.isHittable) enabled=\\(e.isEnabled) exactQuote=\\(exact) frame=\\(frameNumbers(frame)) app=\\(frameNumbers(appFrame))")
            }
            let quotes = app.staticTexts.matching(NSPredicate(format: "label == %@", quote))
            observe("quote", quotes.firstMatch, count: quotes.count, exactQuote: true)
            observe("heading", heading.firstMatch, count: heading.count)
            let editors = app.textViews.matching(identifier: "note-text")
            observe("editor", editors.firstMatch, count: editors.count)
            let scrolls = app.scrollViews
            let scrollCount = scrolls.count
            for i in 0..<min(scrollCount, 8) {
                observe("scroll-\\(i)", scrolls.element(boundBy: i), count: scrollCount)
            }
            print("E02_NOTE_AX_REJECT_END")
            throw error
        }
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def transform(raw,check=True):
    need(sha(raw)==PRE,"exact actual generated ordinary source");text=raw.decode()
    need(text.count(ANCHOR)==1,"exact quote gate");result=text.replace(ANCHOR,CHANGE,1)
    need(result.replace(CHANGE,ANCHOR,1)==text,"exact reversible failure-only diagnostic")
    if check:need(sha(result.encode())==POST,"exact diagnostic postimage")
    return result.encode()
def existing(repo):
    repo=Path(repo).resolve();p=repo/OLD;raw=p.read_bytes()
    git=lambda *a:sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
    git("merge-base","--is-ancestor",BASE,"HEAD")
    need(sha(raw)==OLD_SHA and raw==git("show",BASE+":"+OLD)==git("show","HEAD:"+OLD),"exact old source generator")
    s=importlib.util.spec_from_file_location("ordinary_old_check",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    _,generated=m.source(repo);return m.transform(generated,generated=True)
