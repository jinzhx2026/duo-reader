import SwiftUI
#if targetEnvironment(simulator)
import Darwin
#endif

/// Low-frequency milestones survive an app termination. A scene update
/// reports CPU progress only. XCUIScreen samples establish visible content.
@MainActor
enum ArchiveAudit {
    #if targetEnvironment(simulator)
    static let enabled = ProcessInfo.processInfo.arguments.contains("-shelfAudit")
    private static var events = [String]()
    private static let file = FileManager.default.temporaryDirectory.appendingPathComponent("shelf-events.tsv")
    #endif

    #if targetEnvironment(simulator)
    private static let probing = enabled && ProcessInfo.processInfo.arguments.contains("-earlyEntryProbe")
    private static var stateProbe: Task<Void, Never>?

    // Observe this simulator process only. No suspension, stack unwinding or per-tick I/O.
    private static func startStates() {
        guard Thread.isMainThread, stateProbe == nil else { return }
        let port = mach_thread_self()
        let pid = ProcessInfo.processInfo.processIdentifier
        let output = FileManager.default.temporaryDirectory.appendingPathComponent("entry-states.tsv")
        stateProbe = Task.detached(priority: .utility) {
            defer { mach_port_deallocate(mach_task_self_, port) }
            let process = ProcessInfo.processInfo
            var rows = [String]()
            let limit = process.systemUptime + 65
            let capacity = MemoryLayout<thread_basic_info_data_t>.size / MemoryLayout<integer_t>.size
            while !Task.isCancelled && process.systemUptime < limit {
                var info = thread_basic_info_data_t()
                var count = mach_msg_type_number_t(capacity)
                let before = process.systemUptime
                let result = withUnsafeMutablePointer(to: &info) { ptr in
                    ptr.withMemoryRebound(to: integer_t.self, capacity: capacity) {
                        thread_info(port, thread_flavor_t(THREAD_BASIC_INFO), $0, &count)
                    }
                }
                let after = process.systemUptime
                rows.append("\(pid)\t\(before)\t\(after)\t\(result)\t\(info.run_state)")
                do { try await Task.sleep(for: .milliseconds(10)) } catch { break }
            }
            try? rows.joined(separator: "\n").write(to: output, atomically: true, encoding: .utf8)
        }
    }

    private static func sampleCPU(_ label: String) {
        guard probing, Thread.isMainThread else { return }
        var value = timespec()
        guard clock_gettime(CLOCK_THREAD_CPUTIME_ID, &value) == 0 else { return }
        let cpu = Double(value.tv_sec) + Double(value.tv_nsec) / 1e9
        let p = ProcessInfo.processInfo
        events.append("\(p.processIdentifier)\t\(p.systemUptime)\t\(Date().timeIntervalSince1970)\tprobe-cpu=\(cpu):\(label)")
    }

    // Add to the next normal audit write. Do not add a file write per probe.
    static func mark(_ name: String) {
        guard probing else { return }
        sampleCPU(name)
        let p = ProcessInfo.processInfo
        events.append("\(p.processIdentifier)\t\(p.systemUptime)\t\(Date().timeIntervalSince1970)\tprobe-\(name)")
    }

    // Keep transition probes off disk until the next ordinary milestone.
    static let openingTimelineEnabled = enabled &&
        ProcessInfo.processInfo.arguments.contains("-openingTimelineAudit")

    static func bufferOpening(_ stage: String) {
        guard openingTimelineEnabled else { return }
        let p = ProcessInfo.processInfo
        events.append("\(p.processIdentifier)\t\(p.systemUptime)\t\(Date().timeIntervalSince1970)\t\(stage)")
    }

    private static func sampleQueue(_ stage: String) {
        let start = ProcessInfo.processInfo.systemUptime
        DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + .milliseconds(100)) {
            let fired = ProcessInfo.processInfo.systemUptime
            DispatchQueue.main.async {
                let main = ProcessInfo.processInfo.systemUptime
                mark("\(stage)-queue-start=\(start)-worker=\(fired)-main=\(main)")
            }
        }
    }
    #endif

    static func record(_ stage: String) {
        #if targetEnvironment(simulator)
        guard enabled else { return }
        if probing && stage == "threshold-tap" { startStates() }
        if probing && stage == "controls-enabled" { stateProbe?.cancel() }
        sampleCPU(stage)
        let process = ProcessInfo.processInfo
        events.append("\(process.processIdentifier)\t\(process.systemUptime)\t\(Date().timeIntervalSince1970)\t\(stage)")
        if probing && (stage == "threshold-tap" || stage == "threshold-ready") {
            sampleQueue(stage)
        }
        try? events.joined(separator: "\n").write(to: file, atomically: true, encoding: .utf8)
        if stage == "threshold-tap" || stage == "threshold-ready" { mark(stage + "-write-return") }
        #endif
    }
}

struct LibraryView: View {
    @EnvironmentObject private var collection: CollectionStore
    var arriving: Bool
    @Binding var hallReady: Date?
    var reading: Bool
    @Binding var returning: Book?
    @State private var returningSince: Date?
    @State private var returnFromCruise: ArchiveCourse?
    @State private var bookSeated = false
    @State private var held = false
    @Environment(\.accessibilityReduceMotion) private var deviceReduced
    @AppStorage("desk.quiet") private var quietDesk = false
    private var reduceMotion: Bool { deviceReduced || quietDesk }
    var onPick: (Book, ReadingDestination?) -> Void
    @AppStorage("desk.autoTour") private var autoTour = true
    @AppStorage(PersonalShelf.key) private var shelfData = Data()
    @State private var levelsOpen = false
    @State private var resumeLevelsTour = false
    @State private var personalOpen = false
    @State private var importAfterShelf = false
    @State private var localPickerOpen = false
    @State private var personalGroup = ""
    @State private var personalSearch = ""
    @State private var holdingRacks = false
    @State private var beforeEdit = 0
    @State private var plaqueCue = ""
    @State private var personalSelection: Book?
    @State private var resumePersonalTour = false
    @State private var deskOpen = false
    @State private var categoriesOpen = false
    @State private var bookstoreOpen = false
    @State private var resumeDeskTour = false
    @State private var showAtlas = false
    @State private var records: [String: ReadingRecord] = [:]
    @State private var atlasSources: [ReadingSource] = []
    @State private var destination: ReadingDestination?
    @State private var resumeTour = false
    @State private var query = ""
    @State private var browsingOnly = false
    @State private var searchMessage: String?
    @FocusState private var editing: Bool
    @State private var flying: Book? = nil
    @State private var launchTime = Date()
    private var retrieveDemo: Bool { ProcessInfo.processInfo.arguments.contains("-retrievedemo") }
    private var entranceDemo: Bool { ProcessInfo.processInfo.arguments.contains("-entrance") }
    private var selected: Book? { returning ?? flying }
    private var controlsReady: Bool { !arriving && hallReady != nil && selected == nil }
    private var inMotion: Bool { returning != nil || (flying != nil && !held) }

    @State private var course = ArchiveCourse()
    @State private var cruiseStart: Date?
    @State private var section: LibrarySection?
    @GestureState private var lensZone: LibrarySection?
    @State private var history: [String] = []
    @State private var steering: Date?
    private let turnDuration: TimeInterval = 1.58
    @State private var dragStart: ArchiveCourse?
    @State private var zoomStart: Float?
    @State private var rollStart: Float?
    private var shelfDemo: Bool { ProcessInfo.processInfo.arguments.contains("-shelfdemo") }
    private var cruising: Bool { cruiseStart != nil && !reduceMotion && !inMotion && selected == nil }

    private func visit(_ target: LibrarySection) {
        stopRotation()
        editing = false
        query = ""
        searchMessage = nil
        section = target
        if reduceMotion {
            course = course.browsing(target, fraction: 1)
        } else {
            steering = Date()
        }
    }

    private func stopRotation() {
        if steering != nil {
            course = navigation(at: Date())
            steering = nil
        }
        section = nil
        if let start = cruiseStart, cruising {
            course = course.rotating(for: Date().timeIntervalSince(start))
        }
        cruiseStart = nil
    }

    private func liveTransit(at date: Date) -> BookTransit {
        if returning != nil {
            let time = date.timeIntervalSince(returningSince ?? date) - BookTransit.handoff
            return BookTransit(elapsed: time, returning: true)
        }
        let time = held ? BookTransit.duration : (flying == nil ? 0 : date.timeIntervalSince(launchTime))
        return BookTransit(elapsed: time, returning: false)
    }

    private func navigation(at date: Date) -> ArchiveCourse {
        if arriving { return course }
        if let steering, let section {
            let t = Float(date.timeIntervalSince(steering) / turnDuration)
            return course.browsing(section, fraction: t)
        }
        guard let start = cruiseStart, cruising else { return course }
        return course.rotating(for: date.timeIntervalSince(start))
    }

    private func revealHall() {
        if hallReady == nil {
            ArchiveAudit.record("controls-ready")
            hallReady = Date()
            if autoTour && !arriving && selected == nil { cruiseStart = Date() }
        }
    }

    private func scene(_ size: CGSize, from view: ArchiveCourse, transit: BookTransit,
                       checkpoint: TimeInterval? = nil) -> some View {
        let index = selected?.address.section.rawValue ?? 0
        let viewpoint = view.aimed(at: index, fraction: transit.focus)
        return Shelf3DView(managing: holdingRacks, reduced: reduceMotion, onPick: fly, onInstalled: revealHall, course: viewpoint, selected: selected,
                           flight: transit.progress, resting: reading || showAtlas, marks: shelfBookmarks,
                           checkpoint: checkpoint)
            .frame(width: size.width, height: size.height)
    }

    private func liveScene(_ size: CGSize) -> some View {
        TimelineView(.animation(paused: !inMotion && !cruising && steering == nil)) { tick in
            scene(size, from: navigation(at: tick.date), transit: liveTransit(at: tick.date))
        }
        .simultaneousGesture(DragGesture(minimumDistance: 5)
            .onChanged { value in
                if dragStart == nil {
                    stopRotation()
                    dragStart = course
                }
                guard let start = dragStart else { return }
                let length = max(1, min(size.width, size.height))
                let step = (1.72 - start.zoom) / Float(length)
                let distance = hypot(value.translation.width, value.translation.height)
                let pull = min(1, Float(distance / length) * 6)
                course.inspection = start.inspection * (1 - pull * pull * (3 - 2 * pull))
                course.yaw = start.yaw - Float(value.translation.width) * step
                course.pitch = min(1.55, max(-1.55, start.pitch - Float(value.translation.height) * step))
            }
            .onEnded { _ in dragStart = nil })
        .simultaneousGesture(MagnificationGesture()
            .onChanged { value in
                if zoomStart == nil {
                    stopRotation()
                    zoomStart = course.zoom
                }
                course.zoom = min(1, max(0, (zoomStart ?? 0) + Float(log2(max(0.01, value)))))
            }
            .onEnded { _ in zoomStart = nil })
        .simultaneousGesture(RotationGesture()
            .onChanged { value in
                if rollStart == nil {
                    stopRotation()
                    rollStart = course.roll
                }
                course.inspection = min(course.inspection, max(0, 1 - abs(Float(value.radians)) * 3))
                course.roll = (rollStart ?? 0) - Float(value.radians)
            }
            .onEnded { _ in rollStart = nil })
    }

    var body: some View {
        NavigationStack { gallery }
            .sheet(isPresented: $levelsOpen, onDismiss: {
                if resumeLevelsTour && autoTour && !reduceMotion { cruiseStart = Date() }
            }) {
                HallNavigator(reduced: reduceMotion, locate: { book in
                    resumeLevelsTour = false
                    levelsOpen = false
                    stopRotation()
                    locateBook(book)
                }) { floor, direction in
                    resumeLevelsTour = false
                    levelsOpen = false
                    stopRotation()
                    collection.showFloor(floor)
                    if let direction { visit(direction) }
                    let title = direction.map { collection.label($0) } ?? "全层"
                    plaqueCue = "第 " + String(collection.floor + 1) + " 层 · " + title
                    ArchiveAudit.record("navigate-" + String(collection.floor + 1) + "-" + (direction?.code ?? "all"))
                }
            }
    }

    private var gallery: some View {
        HingeBookWindow { viewport, insets in
            let native = viewport.barEdge != nil && !viewport.layout.stacked
            let shown = native && controlsReady && !reading
            let geo = viewport.layout
            ZStack {
                Color(red: 0.004, green: 0.008, blue: 0.015)
                if retrieveDemo || entranceDemo || shelfDemo {
                    DemoTimeline { t in
                        let view: ArchiveCourse = shelfDemo ? .demonstration(t)
                            : (entranceDemo ? .entrance(t) : ArchiveCourse())
                        let transit = BookTransit.demonstration(retrieveDemo ? t : 0)
                        scene(geo.size, from: view, transit: transit, checkpoint: (retrieveDemo || shelfDemo) ? t : nil)
                    }
                } else {
                    liveScene(geo.size)
                }
                LinearGradient(colors: [.black.opacity(0.45), .clear, .clear, .clear, .black.opacity(0.55)],
                               startPoint: .top, endPoint: .bottom)
                    .ignoresSafeArea().allowsHitTesting(false)
                // Prewarm the 3D scene only. A transparent phone console can still
                // expose its buttons to accessibility while the threshold is up.
                if !arriving {
                    console(viewport, insets: insets)
                        #if targetEnvironment(simulator)
                        .onAppear { ArchiveAudit.mark("console-appear") }
                        #endif
                        .opacity(hallReady != nil && (selected == nil || retrieveDemo || bookSeated) ? 1 : 0)
                }
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar(shown ? .visible : .hidden, for: .navigationBar, .bottomBar)
            .toolbar {
                if shown {
                    DuoBarItem(placement: .topBarLeading) { focusButton }
                    if !browsingOnly {
                        DuoBarItem(placement: .topBarTrailing) { rotationButton }
                        DuoBarItem(placement: .bottomBar) {
                            Button {
                                withAnimation(reduceMotion ? nil : .spring(duration: 0.32)) { categoriesOpen.toggle() }
                            } label: { Image(systemName: "books.vertical").frame(width: 44, height: 44).contentShape(Rectangle()) }
                            .accessibilityLabel("分馆").accessibilityIdentifier("library-categories")
                        }
                        DuoBarItem(placement: .bottomBar) { bookstoreButton(native: true) }
                        DuoBarItem(placement: .bottomBar) {
                            Button { editing = true; categoriesOpen = false; stopRotation() } label: {
                                Image(systemName: "magnifyingglass").frame(width: 44, height: 44).contentShape(Rectangle())
                            }.accessibilityLabel("搜索").accessibilityIdentifier("library-search")
                        }
                        DuoBarItem(placement: .bottomBar) { settingsButton }
                        DuoBarItem(placement: .bottomBar) {
                            Button(action: visitAtlas) {
                                Image(systemName: "sparkles").frame(width: 44, height: 44).contentShape(Rectangle())
                            }
                            .accessibilityLabel("知识星图").accessibilityIdentifier("library-atlas")
                        }
                    }
                }
            }
            .onChange(of: shelfData, initial: true) {
                history = PersonalShelf.decode(shelfData).recent
                refreshShelf()
            }
            .onChange(of: collection.revision) { refreshShelf() }
            // shelfData already populates records on first appearance.
            .onChange(of: reading, initial: true) { wasReading, reading in
                if reading {
                    ArchiveAudit.record("reading")
                    if let flying {
                        var saved = PersonalShelf.decode(shelfData)
                        #if targetEnvironment(simulator)
                        if PersonalShelf.orderRun != nil {
                            ArchiveAudit.record("D01-order-\(collection.floor + 1)-\(flying.title)-prior-\(saved.recent.count)")
                            try? FileManager.default.copyItem(at: FileManager.default.temporaryDirectory.appendingPathComponent("shelf-events.tsv"),
                                to: FileManager.default.temporaryDirectory.appendingPathComponent("order-first-" + (PersonalShelf.orderRun ?? "") + ".tsv"))
                        }
                        if ProcessInfo.processInfo.arguments.contains("-emptyRecents") {
                            ArchiveAudit.record("D01-read-\(flying.storageKey)-floor-\(collection.floor + 1)-prior-\(saved.recent.count)")
                        }
                        #endif
                        saved.opened(flying.storageKey)
                        if let data = try? JSONEncoder().encode(saved) { shelfData = data }
                    }
                }
                if wasReading && !reading { refreshShelf() }
            }
            .onChange(of: arriving) {
                if autoTour && !arriving { cruiseStart = Date() }
            }
            .onChange(of: collection.arrival) {
                if !holdingRacks, selected == nil, let id = collection.arrival,
                   let edition = collection.edition(for: "owned." + id) {
                    visit(edition.address.section)
                }
            }
            .onChange(of: editing) {
                if editing { stopRotation() }
            }
            .onAppear {
                if retrieveDemo {
                    query = "夜行手记"
                    retrieve()
                }
            }
            .allowsHitTesting(controlsReady)
            .accessibilityHidden(!controlsReady)
            .onChange(of: controlsReady) { _, enabled in
                if enabled { ArchiveAudit.record("controls-enabled") }
            }
            .task(id: steering) {
                guard let steering, let section else { return }
                do { try await Task.sleep(for: .seconds(turnDuration)) } catch { return }
                guard self.steering == steering else { return }
                course = course.browsing(section, fraction: 1)
                self.steering = nil
            }
            .task(id: returning?.id) {
                guard returning != nil else { return }
                cruiseStart = nil
                ArchiveAudit.record("returning")
                if let landing = returnFromCruise {
                    // At full focus both courses aim at the same rack. Use the
                    // level rack overview as the reverse transit endpoint,
                    // not the incidental frame where the auto-tour was stopped.
                    course = landing
                    returnFromCruise = nil
                    ArchiveAudit.record("return-course-centered")
                }
                let clock = ContinuousClock()
                let start = clock.now
                returningSince = Date()
                defer { bookSeated = false }
                do {
                    // The spine is back in its slot. Draw the console while the
                    // camera returns, keeping taps disabled until navigation ends.
                    try await clock.sleep(until: start + .seconds(BookTransit.handoff + BookTransit.extraction))
                    bookSeated = true
                    try await clock.sleep(until: start + .seconds(BookTransit.handoff + BookTransit.duration))
                } catch { return }
                // Release hit targets without a second opacity animation.
                var transaction = Transaction(animation: nil)
                transaction.disablesAnimations = true
                withTransaction(transaction) {
                    returningSince = nil
                    held = false
                    flying = nil
                    returning = nil
                }
                ArchiveAudit.record("returned")
            }
            .task(id: flying?.id) {
                guard let flying, !retrieveDemo else { return }
                // Parse once during extraction. Both the opening leaves and the reader
                // use this same immutable snapshot of the imported paragraphs.
                let source = flying.owned.map { CollectionPassages.Source(digest: $0.id, file: collection.url($0)) }
                let load = Task.detached(priority: .userInitiated) { () -> VolumeSnapshot? in
                    guard let source else { return nil }
                    return try? VolumeSnapshot.open(source)
                }
                do { try await Task.sleep(for: .seconds(BookTransit.duration)) }
                catch { load.cancel(); return }
                var copy = flying
                if let snapshot = await load.value, !snapshot.paragraphs.isEmpty {
                    let paragraphs = snapshot.paragraphs
                    copy.text = LibraryText(subjects: [], pages: paragraphs)
                    copy.preparedSnapshot = snapshot
                }
                guard !Task.isCancelled, self.flying?.id == flying.id else { return }
                held = true
                ArchiveAudit.record("opening")
                onPick(copy, destination)
                destination = nil
            }
        }
        .sheet(isPresented: $personalOpen, onDismiss: {
            // Keep the current editing session alive across the picker round trip.
            if importAfterShelf {
                importAfterShelf = false
                localPickerOpen = true
                return
            }
            holdingRacks = false
            if let book = personalSelection {
                personalSelection = nil
                if let edition = collection.edition(for: book.storageKey) { fly(edition) }
                else { destination = nil }
            } else if beforeEdit != collection.revision && !collection.cue.isEmpty {
                if let direction = collection.focus { visit(direction) }
                plaqueCue = collection.cue
            } else if resumePersonalTour && autoTour && !reduceMotion {
                cruiseStart = Date()
            }
        }) {
            PersonalShelfView(readPassage: { link in
                guard let book = collection.edition(for: link.address.book) else { return }
                destination = link
                personalSelection = book
                personalOpen = false
            }, records: records, open: { book in
                destination = nil
                personalSelection = book
                personalOpen = false
            }, data: $shelfData, requestLocal: {
                guard personalOpen, !importAfterShelf, !localPickerOpen else { return }
                importAfterShelf = true
                personalOpen = false
            }, groupID: $personalGroup, search: $personalSearch)
        }
        .sheet(isPresented: $localPickerOpen, onDismiss: {
            // Includes a swipe dismissal without a document-picker delegate call.
            personalOpen = true
        }) {
            ShelfDocumentPicker { urls in
                defer { localPickerOpen = false }
                guard let urls, !urls.isEmpty else { return }
                personalGroup = ""
                personalSearch = ""
                collection.receive(urls)
            }
        }
        .onChange(of: bookstoreOpen) { _, open in
            ArchiveAudit.record("D06-presented-\(open)")
        }
        .sheet(isPresented: $bookstoreOpen, onDismiss: {
            ArchiveAudit.record("D06-sheet-dismissed")
            holdingRacks = false
            if beforeEdit != collection.revision {
                if let direction = collection.focus { visit(direction) }
                plaqueCue = collection.cue
            } else if resumePersonalTour && autoTour && !reduceMotion { cruiseStart = Date() }
        }) {
            NavigationStack {
                SourceLibrary(closeStore: {
                    ArchiveAudit.record("D06-return-action-\(bookstoreOpen)")
                    bookstoreOpen = false
                })
            }
                .onAppear { ArchiveAudit.record("bookstore-visible") }
        }
        .sheet(isPresented: $deskOpen, onDismiss: {
            if resumeDeskTour && autoTour && !reduceMotion { cruiseStart = Date() }
        }) {
            ReaderServiceDesk(start: .hall)
        }
        .onChange(of: autoTour) { resumeDeskTour = autoTour }
        .fullScreenCover(isPresented: $showAtlas, onDismiss: {
            refreshShelf()
            if let destination, let book = collection.edition(for: destination.address.book) {
                fly(book)
            } else if resumeTour {
                cruiseStart = Date()
            }
        }) {
            StarAtlas(sources: atlasSources, graph: KnowledgeMap(atlasSources), citationStore: collection) { id, annotation in
                guard let source = atlasSources.first(where: { $0.key == id.book }) else { return }
                var record = ReadingRecord.load(key: id.book, count: source.record.paragraphCount ?? source.text.pages.count, store: .standard)
                record.annotate(id.page, annotation)
                record.save(key: id.book, store: .standard)
            } open: { link in
                destination = link
                showAtlas = false
            }
        }
    }

    private var shelfBookmarks: [String: ReadingRecord.ShelfBookmark] {
        Dictionary(uniqueKeysWithValues: collection.display.compactMap { book -> (String, ReadingRecord.ShelfBookmark)? in
            let key = book.storageKey
            guard let record = records[key] else { return nil }
            return (key, record.shelfBookmark(count: record.paragraphCount ?? book.pages.count))
        })
    }

    private func refreshShelf() {
        var next = [String: ReadingRecord]()
        for book in sampleBooks + collection.display + recentBooks where next[book.storageKey] == nil {
            let key = book.storageKey
            next[key] = ReadingRecord.load(key: key, count: book.owned == nil ? book.pages.count : Int.max, store: .standard)
        }
        records = next
    }

    private func visitAtlas() {
        resumeTour = cruising
        stopRotation()
        editing = false
        destination = nil
        atlasSources = sampleBooks.map { book in
            let saved = ReadingRecord.load(key: book.storageKey, count: book.pages.count, store: .standard)
            return ReadingSource(key: book.storageKey, title: book.title, text: book.text, record: saved)
        }
        let vocabulary = Array(Set(sampleBooks.flatMap { $0.text.subjects }))
        atlasSources += collection.index.volumes.compactMap { volume in
            let saved = ReadingRecord.load(key: volume.storageKey, count: Int.max, store: .standard)
            return ReadingSource.imported(key: volume.storageKey, title: volume.title,
                                          record: saved, vocabulary: vocabulary)
        }
        showAtlas = true
    }

    @ViewBuilder private var rotationButton: some View {
        if !reduceMotion {
            Button {
                let resume = !cruising
                stopRotation()
                if resume { cruiseStart = Date() }
            } label: {
                Image(systemName: cruising ? "pause.circle" : "rotate.3d")
                    .font(.title3).foregroundStyle(Color(red: 0.72, green: 0.91, blue: 1))
                    .frame(width: 44, height: 44).contentShape(Rectangle())
                    .contentShape(Rectangle())
            }
            .accessibilityLabel(cruising ? "暂停环游" : "旋转图书馆")
            .accessibilityIdentifier("archive-rotation")
        }
    }

    private var focusButton: some View {
        Button {
            editing = false
            withAnimation(reduceMotion ? nil : .easeOut(duration: 0.18)) {
                browsingOnly.toggle()
            }
        } label: {
            Image(systemName: browsingOnly ? "slider.horizontal.3" : "viewfinder")
                .font(.system(size: 18, weight: .medium)).foregroundStyle(.white)
                .frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .accessibilityLabel(browsingOnly ? "显示书馆控件" : "全屏浏览书架")
        .accessibilityIdentifier(browsingOnly ? "library-restore" : "library-focus")
    }

    private var settingsButton: some View {
            Button {
                editing = false
                resumeDeskTour = cruising
                stopRotation()
                deskOpen = true
            } label: {
                Image(systemName: "gearshape")
                    .font(.title3).foregroundStyle(Color(red: 1, green: 0.82, blue: 0.53))
                    .frame(width: 44, height: 44).contentShape(Rectangle())
            }
            .accessibilityLabel("读者服务台").accessibilityIdentifier("library-settings")
    }

    private func bookstoreButton(native: Bool) -> some View {
        Button {
            editing = false
            categoriesOpen = false
            resumePersonalTour = cruising
            stopRotation()
            beforeEdit = collection.revision
            holdingRacks = true
            ArchiveAudit.record("bookstore-tap")
            bookstoreOpen = true
        } label: {
            let icon = Image(systemName: "storefront").frame(width: 44, height: 44)
            if native {
                icon.contentShape(Rectangle())
            } else {
                // Keep the decorative glass inside the label, like the adjacent atlas.
                icon.glassPill(radius: 22).contentShape(Rectangle())
            }
        }.accessibilityLabel("书店").accessibilityIdentifier("library-store")
    }

    private func searchBar(side: Bool, compact: Bool, native: Bool) -> some View {
        HStack(spacing: compact ? 4 : 10) {
            if !side { rotationButton }
            TextField("", text:$query, prompt:Text("书名、作者、分馆或书位").foregroundColor(.white.opacity(0.65)))
                .foregroundColor(.white).autocorrectionDisabled()
                .focused($editing)
                .frame(minHeight: 44)
                .contentShape(Rectangle())
                .onTapGesture { editing = true }
                .accessibilityIdentifier("book-query")
                .submitLabel(.search)
                .onChange(of: query) { searchMessage = nil }
                .onSubmit { retrieve() }
            Button(action: retrieve) {
                Text(collection.directory.lookup(query) == nil ? "飞出" : "定位").foregroundColor(.cyan).bold()
                    .frame(width: 52, height: 44).contentShape(Rectangle())
            }
            if !native { settingsButton }
            if !side { focusButton }
        }
        .padding(.horizontal, compact ? 8 : 14).frame(height: 48).glassPill(radius: 14)
    }

    private func volumes(width: CGFloat) -> some View {
        let multiRecent = section == nil && collection.racks.count > 4 && recentBooks.count >= 3
        let compact = multiRecent || (section == nil && collection.racks.count <= 4 && visibleBooks.count >= 3)
        // Reserve 54 for management, 16 for margins, 24 for gaps and 64 for floors.
        let cardWidth = multiRecent ? max(48, min(104, floor((width - 158) / CGFloat(visibleBooks.count))))
                                    : max(60, min(104, floor((width - 88) / 4)))
        return HStack(spacing: 0) {
            Button {
                editing = false
                resumePersonalTour = cruising
                if cruising { stopRotation() }
                beforeEdit = collection.revision
                holdingRacks = true
                personalGroup = ""
                personalSearch = ""
                personalOpen = true
            } label: {
                Image(systemName: "plus.square.on.square")
                    .font(.title3).foregroundStyle(AtlasInk.gold)
                    .frame(width: 44, height: 44)
                    .glassPill(radius: 22)
                    .contentShape(Rectangle())
            }
            // The returning book previews the controls before interaction resumes.
            // Give the live target a fresh identity after that disabled preview.
            .id(controlsReady)
            .accessibilityLabel("馆藏管理与导入")
            .accessibilityIdentifier("personal-shelf")
            .padding(.leading, 10)
            ScrollView(.horizontal, showsIndicators:false) {
                HStack(spacing:6) {
                    if collection.racks.count > 4 {
                        Button {
                            editing = false
                            resumeLevelsTour = cruising
                            if cruising { stopRotation() }
                            levelsOpen = true
                        } label: {
                            Label("\(collection.floor + 1) / \((collection.racks.count + 3) / 4) 层", systemImage: "square.3.layers.3d")
                                .font(.caption).foregroundStyle(.cyan)
                                .lineLimit(1).minimumScaleFactor(0.75)
                                .padding(multiRecent ? 4 : 10)
                                .frame(width: multiRecent ? 64 : nil, height: multiRecent ? 44 : nil)
                                .glassPill(radius: 12)
                        }.accessibilityIdentifier("hall-levels")
                    }
                    ForEach(visibleBooks, id: \.element.storageKey) { index, book in
                        Button {
                            if let current = collection.edition(for: book.storageKey) { fly(current) }
                        } label: {
                            VStack(alignment:.leading,spacing:2){
                                shelfLabel(book).lineLimit(1).minimumScaleFactor(0.76)
                                Text(book.title).lineLimit(1).font(.system(size: compact ? 14 : 16, weight: .medium, design: .serif))
                                    .minimumScaleFactor(0.8).foregroundColor(.white)
                            }
                            .padding(.horizontal, compact ? 5 : 10)
                            .frame(width: compact ? cardWidth : nil, alignment: .leading)
                            .frame(maxWidth: 164, minHeight: 44, alignment: .leading)
                            .glassPill(radius: 10)
                        }
                        .accessibilityIdentifier("volume-\(index)")
                        .accessibilityLabel(book.title)
                    }
                }.padding(.horizontal, 8)
            }
            .clipped()
        }
    }

    private func console(_ viewport: BookViewport, insets: EdgeInsets) -> some View {
        let layout = viewport.layout
        let height = layout.size.height - insets.top - insets.bottom
        let width = layout.shelfWidth(leading: insets.leading, trailing: insets.trailing)
        let side = viewport.sideTools(insets)
        let compact = width < 395
        let short = height < 440
        return ZStack(alignment: .trailing) {
            if browsingOnly {
                if viewport.barEdge == nil {
                focusButton.glassOrb()
                    .padding(.trailing, 10)
                    .padding(.bottom, 10)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
                }
            } else {
                VStack(spacing: 8) {
                    searchBar(side: side, compact: compact, native: viewport.systemTools)
                        .frame(maxWidth: 540)
                        .padding(.horizontal, compact ? 10 : 16)
                        .padding(.top, short ? 4 : 12)
                    if !plaqueCue.isEmpty {
                        Label(plaqueCue, systemImage: "sparkles")
                            .font(.callout).lineLimit(1).foregroundStyle(AtlasInk.ice)
                            .padding(10).glassPill(radius: 18)
                            .allowsHitTesting(false)
                            .task(id: plaqueCue) {
                                do { try await Task.sleep(for: .seconds(2.3)) } catch { return }
                                plaqueCue = ""
                            }
                    }
                    if let message = searchMessage {
                        Text(message).font(.callout).foregroundStyle(.white)
                            .padding(10).background(.black.opacity(0.8), in: Capsule())
                            .accessibilityIdentifier("search-result")
                    }
                    Spacer(minLength: 0).allowsHitTesting(false)
                    if viewport.systemTools && categoriesOpen {
                        HStack(spacing: 0) {
                            ForEach(LibrarySection.allCases, id: \.rawValue) { zone in
                                zoneButton(zone, vertical: false).environment(\.colorScheme, .dark)
                            }
                        }
                        .coordinateSpace(name: "category-strip")
                        .padding(.horizontal, 12).padding(.vertical, 10).glassPill(radius: 30)
                        .frame(maxWidth: .infinity, alignment: viewport.leadingTools ? .leading : .trailing)
                        .padding(.horizontal, 14)
                        .transition(.move(edge: viewport.leadingTools ? .leading : .trailing).combined(with: .opacity))
                    }
                    if !editing || height >= 350 {
                        if short && width >= 540 && !side {
                            // Keep the central shelf inscription above a single bottom row.
                            HStack(spacing: 0) {
                                directory(side: false, compact: false)
                                    .fixedSize().padding(.leading, 12)
                                volumes(width: width - 338)
                            }
                        } else {
                            if !side { directory(side: false, compact: compact) }
                            volumes(width: width)
                        }
                        if !short {
                            Text(collection.index.volumes.isEmpty ? "四本样书 · 星图为空位 · 点书架导入" : "藏书 \(collection.index.volumes.count) 册 · 拖动环视 · 轻点书脊取书")
                                .font(.caption).foregroundColor(.white.opacity(0.85))
                                .lineLimit(1).minimumScaleFactor(0.8)
                                .opacity(section == nil && course.inspection < 0.1 ? 1 : 0)
                                .accessibilityHidden(section != nil || course.inspection >= 0.1)
                                .allowsHitTesting(false)
                        }
                    }
                }
                .frame(width: width)
                .padding(.bottom, short ? 4 : 12)
                .frame(maxWidth: .infinity, alignment: .leading)
                if side && viewport.barEdge == nil {
                    VStack(spacing: 10) {
                        if !reduceMotion { rotationButton.glassOrb() }
                        directory(side: true, compact: false)
                        focusButton.glassOrb()
                    }
                    .padding(.trailing, 10)
                    // End above the nameplate while keeping clear of search.
                    .offset(y: max(244 - height * 0.5, -height * 0.105))
                }
            }
        }
        .padding(insets)
    }

    private var recentBooks: [Book] { collection.recentBooks(history) }

    private var visibleBooks: [(offset: Int, element: Book)] {
        if let section {
            return collection.display.enumerated().filter { $0.element.address.section == section }
        }
        let recent = recentBooks
        let books = recent.isEmpty ? Array(sampleBooks.prefix(4)) : recent
        return books.enumerated().map { index, book in
            (sampleBooks.firstIndex(where: { $0.storageKey == book.storageKey }) ?? (4 + index), book)
        }
    }

    private func zoneButton(_ zone: LibrarySection, vertical: Bool = true) -> some View {
        let magnified = lensZone == zone
        let scale: CGFloat = reduceMotion ? 1 : (magnified ? 1.42 : section == zone ? 1.06 : 1)
        let shift: CGFloat = vertical && magnified && !reduceMotion ? -15 : 0
        let lensSpring: Animation? = reduceMotion ? nil : .spring(response: 0.25, dampingFraction: 0.8)
        let currentSpring: Animation? = reduceMotion ? nil : .spring(response: 0.29, dampingFraction: 0.68)
        let available = collection.racks.indices.contains(collection.floor * 4 + zone.rawValue)
        func nearest(_ point: CGPoint) -> LibrarySection? {
            guard let index = CategoryStrip.index(at: point, vertical: vertical),
                  collection.racks.indices.contains(collection.floor * 4 + index) else { return nil }
            return LibrarySection(rawValue: index)
        }
        let current = section == zone
        return Button {
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("-lensProof") {
                ArchiveAudit.record("D03-button-" + String(zone.rawValue))
            }
            #endif
            if lensZone == nil { if current { stopRotation() } else { visit(zone) } }
        } label: {
            Text(String(collection.label(zone).prefix(2))).font(.system(size: 14, weight: .medium))
                .foregroundStyle(current || magnified ? Color.black : Color.primary)
                .frame(width: 44, height: 44)
                .background {
                    // Reflect light behind the ink so magnification preserves contrast.
                    if magnified {
                        Circle().fill(LinearGradient(colors: [.white, AtlasInk.ice, .cyan],
                                                     startPoint: .topLeading, endPoint: .bottomTrailing))
                            .overlay(Circle().stroke(.white.opacity(0.85), lineWidth: 1))
                            .shadow(color: .black.opacity(0.35), radius: 4, y: 3)
                    } else {
                        Circle().fill(current ? AtlasInk.ice : Color.clear)
                    }
                }
                .contentShape(Rectangle())
        }
        .disabled(!available)
        .zIndex(magnified ? 1 : 0)
        .scaleEffect(scale)
        .offset(x: shift)
        .animation(lensSpring, value: magnified)
        .animation(currentSpring, value: current)
        #if targetEnvironment(simulator)
        .onChange(of: magnified) {
            if magnified && ProcessInfo.processInfo.arguments.contains("-quietLens") {
                ArchiveAudit.record("D03-style-\(zone.rawValue)-quiet=\(quietDesk)-system=\(deviceReduced)-vertical=\(vertical)-scale=\(scale)-offset=\(shift)-spring=\(lensSpring != nil || currentSpring != nil)")
            }
        }
        #endif
        .highPriorityGesture(DragGesture(minimumDistance: 7, coordinateSpace: .named("category-strip"))
            .updating($lensZone) { value, state, _ in state = nearest(value.location) }
            .onEnded { value in
                let target = nearest(value.location)
                #if targetEnvironment(simulator)
                if ProcessInfo.processInfo.arguments.contains("-lensProof") {
                    ArchiveAudit.record("D03-end-\(target?.rawValue ?? -1)-\(value.location)")
                }
                #endif
                if let target { visit(target) }
            })
        .accessibilityIdentifier("zone-\(zone.rawValue)")
        .accessibilityLabel(collection.label(zone))
        .accessibilityValue(current ? (steering == nil ? "已到馆" : "转向中") : "前往")
        .accessibilityHint(current ? "再次轻点显示全馆书目" : "转到该馆并筛选书目")
    }

    private func directory(side: Bool, compact: Bool) -> some View {
        let group = side ? AnyLayout(VStackLayout(spacing: 8)) : AnyLayout(HStackLayout(spacing: 6))
        let buttons = side ? AnyLayout(VStackLayout(spacing: 2)) : AnyLayout(HStackLayout(spacing: 0))
        return group {
            buttons {
                ForEach(LibrarySection.allCases, id: \.rawValue) { zone in
                    zoneButton(zone, vertical: side).environment(\.colorScheme, .dark)
                }
            }.coordinateSpace(name: "category-strip").glassPill(radius: 22)
            bookstoreButton(native: false)
            Button(action: visitAtlas) {
                HStack(spacing: 5) {
                    Image(systemName: "sparkles")
                    if !side && !compact { Text("知识星图") }
                }
                    .font(.system(size: 14, weight: .medium)).foregroundStyle(AtlasInk.gold)
                    .padding(.horizontal, side || compact ? 0 : 12)
                    .frame(minWidth: 44, minHeight: 44).contentShape(Rectangle())
                    .glassPill(radius: 22)
            }
            .accessibilityLabel("知识星图")
            .accessibilityIdentifier("library-atlas")
        }
    }

    private func shelfLabel(_ book: Book) -> some View {
        let record = records[book.storageKey] ?? ReadingRecord()
        return Group {
            switch record.shelfMark {
            case .unopened:
                let place = collection.directory.byBook[book.storageKey]
                let name = place.map { collection.racks[$0.rack].title } ?? "样书"
                Text((place?.code ?? book.address.number) + " · " + name)
                    .tracking(1).foregroundStyle(AtlasInk.silver)
            case .visited:
                Label(record.paragraphCount == nil ? "读至第 \(record.page + 1) 页" : "读至第 \(record.page + 1) 段", systemImage: "book").foregroundStyle(AtlasInk.ice)
            case .annotated:
                Label("笔记 \(record.notes.count)", systemImage: "pencil").foregroundStyle(AtlasInk.gold)
            case .starred:
                Label("重点 \(record.importantNotes.count)", systemImage: "star.fill").foregroundStyle(AtlasInk.gold)
            }
        }.font(.system(size: 10, weight: .semibold)).lineLimit(1)
    }

    private func locateBook(_ book: Book) {
        guard let place = collection.directory.byBook[book.storageKey],
              let item = place.book.owned else { return }
        collection.locate(item)
        visit(place.book.address.section)
        plaqueCue = collection.cue
    }

    private func retrieve() {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else {
            searchMessage = "请输入书名或作者"
            ArchiveAudit.record("empty-search")
            return
        }
        if let place = collection.directory.lookup(q) {
            locateBook(place.book)
            return
        }
        if let i = collection.racks.firstIndex(where: { $0.title == q }) {
            collection.showFloor(i / 4)
            visit(LibrarySection.allCases[i % 4])
            return
        }
        if let zone = LibrarySection.find(q) {
            collection.showFloor(0)
            visit(zone)
            return
        }
        let all = sampleBooks + collection.racks.flatMap(\.books)
        let matches = all.filter { $0.title.localizedCaseInsensitiveContains(q) || $0.author.localizedCaseInsensitiveContains(q) }
        guard let match = matches.first else { searchMessage = "没有找到这本书"; return }
        guard matches.count == 1 else { searchMessage = "找到多本书，请补充书名"; return }
        if let book = collection.edition(for: match.storageKey) { fly(book) }
    }

    private func fly(_ book: Book) {
        guard selected == nil else { return }
        browsingOnly = false
        let interruptedTour = cruising
        stopRotation()
        if interruptedTour {
            let delta = ArchiveCourse.bearing(book.address.section.rawValue) - course.yaw
            // Keep yaw on the same unbounded turn; manual viewpoints keep
            // their existing reversible return and never enter this branch.
            returnFromCruise = ArchiveCourse(yaw: course.yaw + atan2(sin(delta), cos(delta)),
                                             pitch: 0, roll: 0)
        } else {
            returnFromCruise = nil
        }
        editing = false
        searchMessage = nil
        ArchiveAudit.record("picked")
        launchTime = Date()
        flying = book
    }
}

private struct HallNavigator: View {
    @EnvironmentObject private var store: CollectionStore
    @Environment(\.dismiss) private var dismiss
    @State private var term = ""
    let reduced: Bool
    let locate: (Book) -> Void
    let go: (Int, LibrarySection?) -> Void

    var body: some View {
        let levels = HallLevel.matching(store.racks, query: term)
        VStack(spacing: 12) {
            HStack {
                Image(systemName: "square.3.layers.3d").foregroundStyle(AtlasInk.gold)
                Text("楼层导航").font(.headline)
                Spacer()
                Button("关闭") { dismiss() }.frame(minHeight: 44)
                    .accessibilityIdentifier("levels-close")
            }
            HStack {
                Image(systemName: "magnifyingglass")
                TextField("楼层、分类、书名、作者或书位", text: $term)
                    .autocorrectionDisabled().textInputAutocapitalization(.never)
                    .accessibilityIdentifier("levels-filter")
                if !term.isEmpty {
                    Button { term = "" } label: { Image(systemName: "xmark.circle.fill") }
                        .accessibilityLabel("清空筛选")
                }
            }.font(.subheadline).padding(.horizontal, 12).frame(minHeight: 44)
                .background(.white.opacity(0.08), in: RoundedRectangle(cornerRadius: 14))
            HStack {
                Button("下楼", systemImage: "arrow.down") { go(store.floor - 1, nil) }
                    .disabled(store.floor == 0)
                Spacer()
                Text("当前第 \(store.floor + 1) 层 · 共 \((store.racks.count + 3) / 4) 层")
                    .font(.caption).monospacedDigit()
                Spacer()
                Button("上楼", systemImage: "arrow.up") { go(store.floor + 1, nil) }
                    .disabled((store.floor + 1) * 4 >= store.racks.count)
            }.font(.subheadline).frame(minHeight: 44)
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 20) {
                        ForEach(levels) { level in
                            deck(level).id(level.id)
                        }
                    }.padding(.vertical, 10)
                }
                .scrollDismissesKeyboard(.interactively)
                .onAppear { proxy.scrollTo(store.floor, anchor: .center) }
                .onChange(of: term) {
                    if let first = levels.first { proxy.scrollTo(first.id, anchor: .top) }
                }
                .overlay {
                    if levels.isEmpty {
                        ContentUnavailableView("没有匹配的书架", systemImage: "books.vertical",
                                               description: Text("换个关键词，或清空筛选查看全部楼层"))
                    }
                }
            }
        }
        .padding(.horizontal, 16).padding(.top, 12)
        .background(LinearGradient(colors: [Color(red: 0.04, green: 0.13, blue: 0.19), .black],
                                   startPoint: .topLeading, endPoint: .bottomTrailing).ignoresSafeArea())
        .preferredColorScheme(.dark).tint(AtlasInk.ice)
        .presentationDragIndicator(.visible)
    }

    private func deck(_ level: HallLevel) -> some View {
        let current = store.floor == level.id
        let accent = current ? AtlasInk.gold : AtlasInk.ice
        let tilt = reduced ? 0.0 : -14.0
        return VStack(spacing: 10) {
            Button { go(level.id, nil) } label: {
                HStack {
                    Text(String(format: "%02d", level.id + 1)).font(.system(.title2, design: .monospaced).bold())
                    Text(current ? "层 · 当前" : "层").font(.subheadline)
                    Spacer()
                    Text("全层 \(level.count) 册").font(.caption)
                    Image(systemName: "chevron.right")
                }.foregroundStyle(accent).frame(minHeight: 44).contentShape(Rectangle())
            }.accessibilityIdentifier("floor-" + String(level.id))
            if !term.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                ForEach(results(in: level), id: \.storageKey) { book in
                    if let place = store.directory.byBook[book.storageKey] {
                        bookRow(book, code: place.code)
                    }
                }
            }
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 124), spacing: 10)], spacing: 10) {
                ForEach(level.racks, id: \.self) { index in
                    if store.racks.indices.contains(index) {
                        rackTile(store.racks[index], at: index)
                    }
                }
            }
            if level.id == 0 {
                Text("另有 4 册样书 · 每架最多 6 册个人藏书")
                    .font(.caption2).foregroundStyle(.secondary)
            }
        }
        .padding(12)
        .background(Color(red: 0.045, green: 0.10, blue: 0.15), in: RoundedRectangle(cornerRadius: 20))
        .overlay(RoundedRectangle(cornerRadius: 20).stroke(accent.opacity(current ? 0.75 : 0.24)))
        .background(RoundedRectangle(cornerRadius: 20).fill(accent.opacity(0.18)).offset(y: 5))
        .scrollTransition(.interactive, axis: .vertical) { view, phase in
            view.rotation3DEffect(.degrees(phase.value * tilt), axis: (x: 1, y: 0, z: 0))
        }
    }

    private func results(in level: HallLevel) -> [Book] {
        let key = term.trimmingCharacters(in: .whitespacesAndNewlines)
        let exact = store.directory.lookup(key)?.book.storageKey
        return level.racks.flatMap { index -> [Book] in
            guard store.racks.indices.contains(index) else { return [] }
            return store.racks[index].books.filter { book in
                book.storageKey == exact || book.title.localizedCaseInsensitiveContains(key)
                    || book.author.localizedCaseInsensitiveContains(key)
            }
        }
    }

    private func bookRow(_ book: Book, code: String) -> some View {
        Button { locate(book) } label: {
            HStack(spacing: 10) {
                Image(systemName: "scope").foregroundStyle(AtlasInk.ice)
                VStack(alignment: .leading, spacing: 3) {
                    Text(book.title).font(.subheadline.bold()).lineLimit(2)
                    Text(book.author).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                }
                Spacer(minLength: 2)
                Text(code).font(.system(.caption, design: .monospaced).bold())
                    .foregroundStyle(AtlasInk.gold).fixedSize()
            }
            .padding(.horizontal, 12).frame(minHeight: 52)
            .background(AtlasInk.ice.opacity(0.09), in: RoundedRectangle(cornerRadius: 12))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel("定位 " + book.title + "，" + book.author + "，" + code)
        .accessibilityIdentifier("level-book-" + code)
    }

    private func rackTile(_ rack: HallRack, at index: Int) -> some View {
        let direction = LibrarySection.allCases[index % 4]
        let count = rack.books.count
        return Button { go(index / 4, direction) } label: {
            VStack(alignment: .leading, spacing: 7) {
                HStack {
                    Text(direction.code).font(.system(.caption, design: .monospaced).bold()).foregroundStyle(AtlasInk.gold)
                    Spacer()
                    Text("\(count) / 6").font(.caption2.monospacedDigit()).foregroundStyle(AtlasInk.ice)
                }
                Text(rack.title).lineLimit(2).font(.subheadline.bold()).foregroundStyle(.white)
                HStack(spacing: 3) {
                    ForEach(0..<6, id: \.self) { i in
                        Capsule().fill(i < count ? AtlasInk.ice : Color.white.opacity(0.15))
                            .frame(height: 4)
                    }
                }
            }.padding(10)
            .background(.white.opacity(0.065), in: RoundedRectangle(cornerRadius: 12))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(direction.code + " 架，" + rack.title + "，藏书 " + String(count) + " 册")
        .accessibilityIdentifier("level-rack-" + String(index))
    }
}

enum CategoryStrip {
    // Positions in the unscaled strip. The vertical stack has two-point gaps.
    static func index(at point: CGPoint, vertical: Bool) -> Int? {
        let along = vertical ? point.y : point.x
        let across = vertical ? point.x : point.y
        let step: CGFloat = vertical ? 46 : 44
        guard across >= 0, across < 44, along >= 0, along < 3 * step + 44 else { return nil }
        return Int((along + (vertical ? 1 : 0)) / step)
    }
}
