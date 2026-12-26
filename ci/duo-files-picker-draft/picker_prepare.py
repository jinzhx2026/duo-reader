"""Dormant test-only native Duo reader Files readiness candidate.

Apply only AFTER exact hardened closed.prepare() in disposable checkout.
Does not change donor export, product picker, selection/confirmation logic,
native hinge/viewport assertions, media capture or evidence validation.
"""
import hashlib
from pathlib import Path
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"duo-files-d09"))
import duo_files as closed

PREPARED_TEST_SHA="4d31cb57f99cbf4806279effbd115e78b7495b4223b54adb05e2146061f5d995"
ANCHOR='    private func document(_ host: XCUIApplication) -> XCUIElementQuery {'
OLD_PICK='''    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        root(host, stage)
'''
NEW_PICK='''    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        guard readerRoot(host, stage) else { return }
'''
READER_ROOT=r'''    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                               labels as NSArray, labels as NSArray)).firstMatch
        return title.exists || named(bars.staticTexts, labels).exists
    }

    // The actual 27.3 Duo remote Files modal can draw before its controls
    // enter the accessibility tree. Poll actionable semantic controls, not a
    // fixed delay or a coordinate. Do not treat Recents or Browse location
    // text as the real local root, and never infer a document selection.
    private func readerRoot(_ host: XCUIApplication, _ stage: String) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hardDeadline = began + 225
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        var beganFileWait = false
        var lastLocalTitle = false
        var lastForeignTitle = false
        var lastFileExists = false
        var lastLocationExists = false

        let items = document(host)
        let item = items.firstMatch
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let browseLabels = ["Browse", "浏览"]
        let foreignLabels = browseLabels + ["Recents", "最近项目", "Shared", "共享"]
        let browse = named(host.buttons, browseLabels)
        let tab = named(host.tabBars.buttons, browseLabels)

        func actionable(_ element: XCUIElement) -> Bool {
            element.exists && element.isHittable && element.isEnabled
        }
        func withinDeadline() -> Bool {
            ProcessInfo.processInfo.systemUptime < min(deadline, hardDeadline)
        }

        while withinDeadline() {
            let localNavigation = hasNavigationTitle(host, local)
            let foreignNavigation = hasNavigationTitle(host, foreignLabels)
            let locationExists = location.exists || locationButton.exists
            // Static-text fallback is allowed only if no foreign navigation
            // title or location-row/control exists, and still requires the
            // exact unique actionable OrbitHarbor file below. A standalone
            // "On My iPhone" location row is never evidence of the root.
            let localStatic = named(host.staticTexts, local).exists
            let localTitle = !foreignNavigation &&
                (localNavigation || (localStatic && !locationExists))
            let fileExists = localTitle && item.exists
            lastLocalTitle = localTitle
            lastForeignTitle = foreignNavigation
            lastFileExists = fileExists
            lastLocationExists = locationExists
            if fileExists {
                let matches = items.count
                guard matches == 1 else {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-duplicate-document: " + String(matches))
                    return false
                }
                if actionable(item) && withinDeadline() {
                    print("D09 picker root and exact file readiness", stage, phase,
                          ProcessInfo.processInfo.systemUptime - began)
                    mark(stage + "-root")
                    return true
                }
            }
            guard withinDeadline() else { break }

            // A real local navigation title grants one bounded file-loading
            // phase. Never navigate away from that title while it settles.
            if localNavigation && !foreignNavigation && !beganFileWait {
                beganFileWait = true
                phase = "local-file"
                deadline = ProcessInfo.processInfo.systemUptime + 60
                mark(stage + "-local-title")
            }

            // At most one actual location tap and one actual Browse tap.
            // Never use the generic descendants fallback for navigation.
            let mayNavigate = !localTitle
            if mayNavigate && !enteredLocation && actionable(location) && withinDeadline() {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !enteredLocation && actionable(locationButton) && withinDeadline() {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !browsed && !enteredLocation {
                if actionable(tab) && withinDeadline() {
                    mark(stage + "-browse-tab")
                    tab.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if actionable(browse) && withinDeadline() {
                    mark(stage + "-browse")
                    browse.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            if withinDeadline() {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            }
        }
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began,
              "local-title", lastLocalTitle, "foreign-navigation", lastForeignTitle,
              "location-row", lastLocationExists, "exact-file", lastFileExists,
              "browsed", browsed, "entered-location", enteredLocation)
        XCTFail(stage + "-system-picker exact file not ready: " + phase)
        return false
    }

'''


def mutate(body):
    if body.count(ANCHOR)!=1 or body.count(OLD_PICK)!=1 or "private func readerRoot(" in body:
        raise RuntimeError("unexpected prepared Duo Files test source")
    # Exact insertion and one call-site substitution; all donor, selection,
    # callback, original text, audio-entry and hinge code remains identical.
    return body.replace(ANCHOR,READER_ROOT+ANCHOR).replace(OLD_PICK,NEW_PICK)


def apply(root=Path(".")):
    target=root/"DuoReaderUITests/FilesRootTests.swift"
    raw=target.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PREPARED_TEST_SHA:
        raise RuntimeError("exact prepared Duo Files test bytes required")
    changed=mutate(raw.decode("utf8"))
    target.write_text(changed)


def main():
    if sys.argv[1:]==["prepare"]:
        closed.prepare()
        apply()
    elif sys.argv[1:]==["apply"]:
        apply()
    else:
        raise RuntimeError("use prepare or apply in disposable native source checkout")


if __name__=="__main__":
    main()
