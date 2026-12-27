import XCTest

/// Actual visible paper-brightness feedback. The owned slider covers
/// 64...100%, one-percent steps; positions are normal XCUI adjustments.
struct OwnedBrightnessFeedback {
    enum Decision: Equatable { case adjust(Double), reached, rejected }
    private(set) var attempts = 0
    private let target = 82
    private let limit = 4
    private var previousPosition = 1.0
    private var previousPercent = 100
    private var requested: Double?
    private var low: Double?
    private var high: Double?
    private var tried: [Double] = []

    private mutating func request(_ position: Double) -> Decision {
        guard attempts < limit, position.isFinite, (0...1).contains(position),
              !tried.contains(where: { abs($0 - position) < 1e-9 }) else {
            requested = nil
            return .rejected
        }
        attempts += 1
        tried.append(position)
        requested = position
        return .adjust(position)
    }

    mutating func begin(observed: Int) -> Decision {
        guard attempts == 0, observed == 100 else { requested = nil; return .rejected }
        return request(0.5)
    }

    mutating func observe(_ percent: Int) -> Decision {
        guard let position = requested, (64...100).contains(percent),
              percent != previousPercent,
              (position - previousPosition) * Double(percent - previousPercent) > 0 else {
            requested = nil
            return .rejected
        }
        requested = nil
        if percent == target { return .reached }
        if percent < target { low = max(low ?? position, position) }
        else { high = min(high ?? position, position) }
        let next: Double
        if let low, let high {
            guard low < high else { return .rejected }
            next = (low + high) / 2
        } else {
            next = min(1, max(0, position + Double(target - percent) / 36))
        }
        previousPosition = position
        previousPercent = percent
        return request(next)
    }
}

@MainActor
final class OwnedReadingAppearanceTests: XCTestCase {
    private let local = ["On My iPhone", "我的 iPhone", "我的iPhone"]
    private func mark(_ stage: String) {
        print("D09", stage, Date().timeIntervalSince1970)
    }
    private func named(_ query: XCUIElementQuery, _ labels: [String]) -> XCUIElement {
        query.matching(NSPredicate(format: "label IN %@", labels as NSArray)).firstMatch
    }
    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {
        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage)
        XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), stage)
        XCTAssertTrue(item.isEnabled, stage)
    }
    private func tap(_ item: XCUIElement, _ stage: String) {
        ready(item, stage)
        mark(stage)
        item.tap()
    }
    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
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

    // Donor export is intentionally different from import readiness: an
    // empty local directory is valid only with actual Save and root evidence.
    private func saveRoot(_ host: XCUIApplication) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hard = began + 190
        var deadline = began + 80
        var browsed = false
        var enteredLocation = false
        var localWait = false
        let foreign = ["Browse", "浏览", "Recents", "最近项目", "Shared", "共享"]
        let empty = ["On My iPhone is Empty", "“我的 iPhone”为空", "我的 iPhone 为空"]
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
        let browse = named(host.buttons, ["Browse", "浏览"])
        let save = named(host.buttons, ["Save", "存储", "保存"])
        func active(_ item: XCUIElement) -> Bool {
            item.exists && item.isHittable && item.isEnabled
        }
        while ProcessInfo.processInfo.systemUptime < min(hard, deadline) {
            let localNav = hasNavigationTitle(host, local)
            let foreignNav = hasNavigationTitle(host, foreign)
            let locationHere = location.exists || locationButton.exists
            // A location row named On My iPhone is NOT a local root.
            // The genuine empty-state text is a separate fallback for export.
            let localTitle = !foreignNav &&
                (localNav || (named(host.staticTexts, empty).exists && !locationHere))
            if localTitle && active(save) {
                guard !document(host).firstMatch.exists else {
                    XCTFail("save-root refusal: existing exact source")
                    return false
                }
                mark("save-root")
                return true
            }
            if localTitle && !localWait {
                localWait = true
                deadline = ProcessInfo.processInfo.systemUptime + 45
            }
            if !localTitle && !enteredLocation && active(location) {
                tap(location, "save-device")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !enteredLocation && active(locationButton) {
                tap(locationButton, "save-location")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !browsed && !enteredLocation {
                if active(tab) {
                    tap(tab, "save-browse-tab")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if active(browse) {
                    tap(browse, "save-browse")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        print("D09 save-root hierarchy", String(host.debugDescription.prefix(18000)))
        XCTFail("save-root actionable empty/local export directory not ready")
        return false
    }

    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#))
    }
    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        guard readerRoot(host, stage) else { return }
        let items = document(host)
        let item = items.firstMatch
        ready(item, stage + "-document")
        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        mark(stage + "-select")
        item.tap()
        if !returned.waitForExistence(timeout: 3) && item.exists {
            let confirm = named(host.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
            if confirm.exists && confirm.isHittable && confirm.identifier != "personal-close" {
                tap(confirm, stage + "-confirm")
            }
        }
        XCTAssertTrue(returned.waitForExistence(timeout: 45), stage + "-no-return")
        XCTAssertTrue(item.waitForNonExistence(timeout: 10), stage + "-picker-still-open")
        mark(stage + "-returned")
    }

    // Read the actual visible percent, not a calculated slider position,
    // UserDefaults or an accessibility value representing normalized travel.
    private func visibleBrightness(_ reader: XCUIApplication) -> Int? {
        let matching = reader.staticTexts.matching(NSPredicate(
            format: "label MATCHES %@", #"^(6[4-9]|[7-9][0-9]|100)%$"#))
        let frame = reader.frame
        let visible = matching.allElementsBoundByIndex.filter {
            guard $0.exists else { return false }
            let rect = $0.frame
            return rect.width > 0 && rect.height > 0 && frame.contains(rect)
        }
        guard visible.count == 1 else { return nil }
        return Int(visible[0].label.dropLast())
    }

    // The actual normal adjustment can report intermediate readbacks as
    // the knob settles. Require repeated same visible value over a bounded
    // observation interval, and movement from the prior settled percent.
    private struct BrightnessObservation {
        let percent: Int
        let samples: Int
        let seconds: Double
    }

    private func settledBrightness(_ reader: XCUIApplication, after previous: Int?) -> BrightnessObservation? {
        let deadline = ProcessInfo.processInfo.systemUptime + 10
        var seen: Int?
        var since = 0.0
        var samples = 0
        for _ in 0..<12 {
            guard ProcessInfo.processInfo.systemUptime < deadline else { break }
            let value = visibleBrightness(reader)
            let now = ProcessInfo.processInfo.systemUptime
            guard now < deadline else { break }
            if let value, value != previous {
                if seen == value {
                    samples += 1
                    if now - since >= 0.6 {
                        return BrightnessObservation(percent: value, samples: samples, seconds: now - since)
                    }
                } else { seen = value; since = now; samples = 1 }
            } else { seen = nil; samples = 0 }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        return nil
    }

    private func adjustOwnedBrightness(_ reader: XCUIApplication, slider: XCUIElement) throws {
        let initial = try XCTUnwrap(settledBrightness(reader, after: nil), "Actual initial brightness unavailable")
        XCTAssertEqual(initial.percent, 100)
        print("A06_SLIDER_FEEDBACK_START", initial.percent, initial.samples, initial.seconds, Date().timeIntervalSince1970)
        var feedback = OwnedBrightnessFeedback()
        var decision = feedback.begin(observed: initial.percent)
        var previous = initial.percent
        while case .adjust(let position) = decision {
            ready(slider, "a06-feedback-slider")
            slider.adjust(toNormalizedSliderPosition: CGFloat(position))
            let observed = try XCTUnwrap(settledBrightness(reader, after: previous),
                                         "Actual brightness movement unavailable or stalled")
            print("A06_SLIDER_FEEDBACK_STEP", feedback.attempts, position, observed.percent,
                  observed.samples, observed.seconds, Date().timeIntervalSince1970)
            decision = feedback.observe(observed.percent)
            previous = observed.percent
        }
        XCTAssertEqual(decision, .reached, "Actual slider failed exact target within bounded feedback")
        XCTAssertEqual(previous, 82)
        XCTAssertEqual(visibleBrightness(reader), 82)
    }

    func testRealFilesTXTSharedAppearanceCold() throws {
        continueAfterFailure = false
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        func signal(_ clip: String, _ phase: String) throws {
            let file = dir.appendingPathComponent(clip + "." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: file, options: .atomic)
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "D09Recorder", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        XCUIDevice.shared.orientation = .portrait
        let donor = XCUIApplication(bundleIdentifier: "com.jin.orbitcourier")
        donor.launch()
        ready(donor.buttons["courier-export"], "donor")
        try signal("01-export", "start")
        tap(donor.buttons["courier-export"], "export")
        guard saveRoot(donor) else { return }
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        // Product selection and exact catalog bytes are checked separately.
        try signal("01-export", "end")

        let reader = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        try signal("02-import", "start")
        reader.launch()
        let gate = reader.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        mark("enter")
        reader.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(gate.waitForNonExistence(timeout: 95))
        XCTAssertEqual(reader.state, .runningForeground)
        ready(reader.buttons["volume-0"], "first-book", timeout: 60)
        // Insert only into a new reviewed real donor/Files route after this
        // actual reader reaches the library; no profile/defaults injection.
        tap(reader.buttons["library-settings"], "a06-home-desk")
        XCTAssertTrue(reader.staticTexts["desk-title"].waitForExistence(timeout: 15))
        XCTAssertEqual(reader.staticTexts["desk-title"].label, "读者服务台")
        XCTAssertTrue(reader.buttons["desk-阅读"].exists)
        XCTAssertTrue(reader.buttons["desk-听读"].exists)
        XCTAssertTrue(reader.buttons["desk-书馆"].exists)
        tap(reader.buttons["desk-阅读"], "a06-home-reading")
        let a06Font = reader.buttons["desk-font"]
        XCTAssertTrue(a06Font.waitForExistence(timeout: 15))
        for _ in 0..<4 where a06Font.value as? String != "24" {
            tap(a06Font, "a06-home-font-increase")
        }
        XCTAssertEqual(a06Font.value as? String, "24")
        tap(reader.buttons["desk-stock-暖白"], "a06-home-paper")
        XCTAssertTrue(reader.buttons["desk-stock-暖白"].isSelected)
        let a06HomeBrightness = reader.sliders["亮度"]
        ready(a06HomeBrightness, "a06-home-brightness")
        mark("a06-home-brightness")
        a06HomeBrightness.adjust(toNormalizedSliderPosition: 1)
        XCTAssertTrue(reader.staticTexts["100%"].waitForExistence(timeout: 10))
        tap(reader.buttons["appearance-done"], "a06-home-done")
        XCTAssertTrue(reader.buttons["library-settings"].waitForExistence(timeout: 30))
        tap(reader.buttons["personal-shelf"], "inventory")
        ready(reader.buttons["personal-close"], "inventory-open")
        let owned = reader.buttons["owned-OrbitHarbor"]
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        tap(owned, "read")
        for (i, text) in ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"].enumerated() {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            ready(ink, "paragraph-\(i)")
            XCTAssertEqual(ink.label, text)
            XCTAssertTrue(reader.frame.contains(ink.frame))
        }
        mark("original-text")
        tap(reader.buttons["owned-tools"], "tools")
        ready(reader.buttons["listen-now"], "listen")
        mark("listen-enabled")
        // Insert after actual imported original paragraphs and owned-tools
        // command are proved in the same real Files route, before end marker.
        let a06Settings = reader.buttons["owned-reading-appearance"]
        ready(a06Settings, "a06-owned-settings")
        XCTAssertEqual(a06Settings.value as? String, "24 磅 · 暖白 · 100%")
        tap(a06Settings, "a06-owned-desk")
        XCTAssertTrue(reader.staticTexts["desk-title"].waitForExistence(timeout: 15))
        XCTAssertEqual(reader.staticTexts["desk-title"].label, "阅读设置")
        XCTAssertTrue(reader.buttons["desk-阅读"].exists)
        XCTAssertFalse(reader.buttons["desk-听读"].exists)
        XCTAssertFalse(reader.buttons["desk-书馆"].exists)
        XCTAssertFalse(reader.buttons["desk-default-flow"].exists)
        XCTAssertFalse(reader.buttons["desk-current-flow"].exists)
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "24")
        XCTAssertTrue(reader.buttons["desk-stock-暖白"].isSelected)
        tap(reader.buttons["desk-smaller"], "a06-owned-font-decrease")
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "22")
        tap(reader.buttons["desk-stock-薄荷"], "a06-owned-paper")
        XCTAssertTrue(reader.buttons["desk-stock-薄荷"].isSelected)
        let a06Brightness = reader.sliders["亮度"]
        ready(a06Brightness, "a06-owned-brightness")
        mark("a06-brightness-adjust")
        try adjustOwnedBrightness(reader, slider: a06Brightness)
        XCTAssertTrue(reader.staticTexts["82%"].waitForExistence(timeout: 10), "Actual brightness control did not produce 82%")
        mark("a06-brightness-82")
        tap(reader.buttons["appearance-done"], "a06-owned-done")
        let a06Original = reader.staticTexts["owned-ink-0"]
        ready(a06Original, "a06-original-reader")
        XCTAssertEqual(a06Original.label, "落潮时分，白鹭停在石桥尽头。")
        XCTAssertTrue(reader.frame.contains(a06Original.frame))
        if !a06Settings.exists { tap(reader.buttons["owned-tools"], "a06-owned-tools-reopen") }
        ready(a06Settings, "a06-owned-values")
        XCTAssertEqual(a06Settings.value as? String, "22 磅 · 薄荷 · 82%")
        ready(reader.buttons["listen-now"], "a06-listen-separate")
        tap(reader.buttons["owned-close"], "a06-return-library")
        let a06Home = reader.buttons["library-settings"]
        if reader.buttons["personal-close"].waitForExistence(timeout: 4) {
            tap(reader.buttons["personal-close"], "a06-close-inventory")
        }
        // Historical phone reverse hit-test issue stays a genuine gate.
        ready(a06Home, "a06-reverse-home", timeout: 60)
        tap(a06Home, "a06-reverse-desk")
        tap(reader.buttons["desk-阅读"], "a06-reverse-reading")
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "22")
        XCTAssertTrue(reader.buttons["desk-stock-薄荷"].isSelected)
        XCTAssertTrue(reader.staticTexts["82%"].waitForExistence(timeout: 10))
        tap(reader.buttons["appearance-done"], "a06-reverse-done")
        mark("a06-settings-roundtrip")
        // Actual cold process boundary; no second import or defaults injection.
        mark("a06-before-restart")
        try signal("02-import", "before-restart")
        reader.terminate()
        XCTAssertTrue(reader.wait(for: .notRunning, timeout: 30))
        mark("a06-reader-terminated")
        try signal("02-import", "terminated")
        reader.launch()
        XCTAssertTrue(reader.wait(for: .runningForeground, timeout: 75))
        mark("a06-second-launch")
        let freshGate = reader.buttons["enter-library"]
        XCTAssertTrue(freshGate.waitForExistence(timeout: 60))
        mark("a06-second-enter")
        reader.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(freshGate.waitForNonExistence(timeout: 95))
        ready(reader.buttons["volume-0"], "a06-second-first-book", timeout: 60)
        tap(reader.buttons["personal-shelf"], "a06-second-inventory")
        ready(reader.buttons["personal-close"], "a06-second-inventory-open")
        let reopened = reader.buttons["owned-OrbitHarbor"]
        ready(reopened, "a06-second-owned", timeout: 45)
        XCTAssertEqual(reader.buttons.matching(identifier: "owned-OrbitHarbor").count, 1)
        tap(reopened, "a06-second-read")
        for (i, text) in ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"].enumerated() {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            ready(ink, "a06-second-paragraph-\(i)")
            XCTAssertEqual(ink.label, text)
            XCTAssertTrue(reader.frame.contains(ink.frame))
        }
        mark("a06-second-original-text")
        tap(reader.buttons["owned-tools"], "a06-second-tools")
        ready(a06Settings, "a06-second-values")
        XCTAssertEqual(a06Settings.value as? String, "22 磅 · 薄荷 · 82%")
        ready(reader.buttons["listen-now"], "a06-second-listen-separate")
        tap(a06Settings, "a06-second-desk")
        XCTAssertTrue(reader.staticTexts["desk-title"].waitForExistence(timeout: 15))
        XCTAssertEqual(reader.staticTexts["desk-title"].label, "阅读设置")
        XCTAssertTrue(reader.buttons["desk-阅读"].exists)
        XCTAssertFalse(reader.buttons["desk-听读"].exists)
        XCTAssertFalse(reader.buttons["desk-书馆"].exists)
        XCTAssertFalse(reader.buttons["desk-default-flow"].exists)
        XCTAssertFalse(reader.buttons["desk-current-flow"].exists)
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "22")
        XCTAssertTrue(reader.buttons["desk-stock-薄荷"].isSelected)
        XCTAssertTrue(reader.staticTexts["82%"].waitForExistence(timeout: 10))
        tap(reader.buttons["appearance-done"], "a06-second-done")
        ready(a06Original, "a06-second-return-reader")
        XCTAssertEqual(a06Original.label, "落潮时分，白鹭停在石桥尽头。")
        XCTAssertTrue(reader.frame.contains(a06Original.frame))
        mark("a06-cold-settings-verified")
        try signal("02-import", "after-restart")
        try signal("02-import", "end")
    }
}
