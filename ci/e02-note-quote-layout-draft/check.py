"""Source-only curated quote display admission; editor actions remain exact V2."""
import hashlib,importlib.util,subprocess as sp
from pathlib import Path
BASE='814e391126fb31d050134b6faa086310ff0cb45e';TREE='357e15c91bab892ec3e525fc48cb1b64fa233d85'
OLD='ci/e02-note-ax-diagnostic-draft/check.py';OLD_SHA='a58fc218ad7dd6b9214658ccfffee594251b4cfe33bfec5620706cd12178403e'
PRE='38704c5cc8e8ef334c21d91757a115b5af97989aeae72205a5e360333b9fe43e'
POST='045a3fd40975cdabdb02d666720b66080feb6b2cb5e6d72c45d19ceda208780f'
ANCHOR='        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", quote)), "actual exact paragraph")\n'
CHANGE='''        // The original quote is passive text, not a tap target. This is
        // preliminary AX/layout evidence, never proof of optical readability.
        let quotes = app.staticTexts.matching(NSPredicate(format: "label == %@", quote))
        let originalQuote = quotes.firstMatch
        guard originalQuote.waitForExistence(timeout: 40) else {
            throw failure("actual exact paragraph missing")
        }
        func finitePositive(_ f: CGRect) -> Bool {
            [f.minX, f.minY, f.maxX, f.maxY, f.width, f.height].allSatisfy { $0.isFinite }
                && !f.isNull && !f.isInfinite && f.width > 0 && f.height > 0
        }
        func preliminaryQuoteLayout() -> Bool {
            let scrolls = app.scrollViews
            guard quotes.count == 1, originalQuote.exists, originalQuote.label == quote,
                  scrolls.count == 1, scrolls.firstMatch.exists else { return false }
            let q = originalQuote.frame
            let viewport = scrolls.firstMatch.frame
            let bounds = app.frame
            return finitePositive(q) && finitePositive(viewport) && finitePositive(bounds)
                && bounds.contains(q) && viewport.contains(q)
        }
        let quoteDeadline = Date().addingTimeInterval(12)
        var layoutReady = preliminaryQuoteLayout()
        while !layoutReady && Date() < quoteDeadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
            layoutReady = preliminaryQuoteLayout()
        }
        guard layoutReady else { throw failure("actual exact paragraph layout unavailable") }
        print("E02_NOTE_QUOTE_LAYOUT_OK preliminaryAXOnly=true exact=1 contained=1")
'''
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def existing(repo):
    repo=Path(repo).resolve();p=repo/OLD
    git=lambda *a:sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
    git('merge-base','--is-ancestor',BASE,'HEAD')
    need(git('rev-parse',BASE+'^{tree}').decode().strip()==TREE,'exact quote boundary source tree')
    need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular source')
    raw=p.read_bytes();need(sha(raw)==OLD_SHA and raw==git('show',BASE+':'+OLD)==git('show','HEAD:'+OLD),'exact preceding diagnostic generator')
    spec=importlib.util.spec_from_file_location('prior_exact_ax_source',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m.existing(repo)
def transform(raw,check=True):
    need(sha(raw)==PRE,'exact previous ordinary-phone source')
    text=raw.decode();need(text.count(ANCHOR)==1 and CHANGE not in text,'exact single passive quote check')
    out=text.replace(ANCHOR,CHANGE,1)
    need(out.replace(CHANGE,ANCHOR,1)==text,'exact reversible source modification')
    if check:need(sha(out.encode())==POST,'exact candidate postimage')
    return out.encode()
