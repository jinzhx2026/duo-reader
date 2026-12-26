import Foundation
import SwiftUI
import CryptoKit

struct BookSource: Identifiable, Codable, Hashable {
    let title: String
    let author: String
    let site: String
    let page: URL
    let download: URL
    let rights: String
    var id: String { download.absoluteString }
    var language: CatalogLanguage { (site == "中文维基文库" || site == "Pro Git 中文版") ? .chinese : .english }

    static func wiki(_ title: String, _ author: String) -> Self {
        let path = title.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? title
        return Self(title: title, author: author, site: "中文维基文库",
                    page: URL(string: "https://zh.wikisource.org/wiki/" + path)!,
                    download: URL(string: "https://ws-export.wmcloud.org/?format=epub&lang=zh&page=" + path)!,
                    rights: "原作公版 · 导出版本及校注许可请查来源页")
    }
    static let catalog: [Self] = [
        .wiki("桃花源記", "陶淵明"), .wiki("陋室銘", "劉禹錫"),
        .wiki("岳陽樓記", "范仲淹"),
        Self(title: "Pro Git 中文版", author: "Scott Chacon · Ben Straub", site: "Pro Git 中文版",
             page: URL(string: "https://git-scm.com/book/zh/v2")!,
             download: URL(string: "https://github.com/progit/progit2-zh/releases/download/2.1.81/progit.epub")!,
             rights: "第二版 · 中文发布 2.1.81 · CC BY-NC-SA 3.0 · 署名、非商业、相同方式共享"),
        Self(title: "Python for Everybody", author: "Charles R. Severance", site: "PY4E",
             page: URL(string: "https://www.py4e.com/book.php")!,
             download: URL(string: "https://do1.dr-chuck.com/pythonlearn/EN_us/pythonlearn.epub")!,
             rights: "英文版 · 作者提供免费 EPUB，转载前请核对书内许可"),
        Self(title: "Eloquent JavaScript", author: "Marijn Haverbeke", site: "Eloquent JavaScript",
             page: URL(string: "https://eloquentjavascript.net/")!,
             download: URL(string: "https://eloquentjavascript.net/Eloquent_JavaScript.epub")!,
             rights: "英文官网第四版 · 正文 CC BY-NC，非商业使用须署名")
    ]
}

struct StackGroup: Identifiable, Codable, Hashable {
    var id: String
    var name: String
    var words: [String]
    static let defaults = [
        StackGroup(id: "literature", name: "文学", words: ["文学","小说","散文","诗词","桃花源","陋室","岳陽樓","登鹳雀楼","静夜思","novel","fiction","poetry"]),
        StackGroup(id: "geography", name: "地理", words: ["河流","地理","地貌","geography"]),
        StackGroup(id: "astronomy", name: "天文", words: ["星系","星空","天文","astronomy"]),
        StackGroup(id: "maps", name: "地图", words: ["地图","航海图","测绘","cartography"]),
        StackGroup(id: "history", name: "历史", words: ["历史","史记","朝代","传记","history","biography"]),
        StackGroup(id: "science", name: "自然科学", words: ["科学","生物","物理","science"]),
        StackGroup(id: "tech", name: "技术", words: ["编程","程序设计","算法","计算机","pro git","programming","javascript","python"]),
        StackGroup(id: "inbox", name: "待整理", words: [])
    ]
}

struct OwnedVolume: Identifiable, Codable, Hashable {
    let id: String
    var title: String
    let author: String
    let file: String
    let source: BookSource?
    var hints: String
    var group: String
    var manual: Bool
    var storageKey: String { "owned." + id }
    var jacketColor: Color {
        let hue = UInt32(id.prefix(6), radix: 16) ?? 0
        return Color(hue: Double(hue % 360) / 360, saturation: 0.58, brightness: 0.36)
    }
    var jacketURL: URL {
        URL.cachesDirectory.appendingPathComponent("duo-board-v1-" + String(id.prefix(64).filter(\.isHexDigit)) + ".jpg")
    }
}

struct RemovedVolume: Identifiable, Codable {
    let book: OwnedVolume
    let position: Int
    let batch: UUID
    var id: String { book.id }
}

struct CollectionIndex: Codable {
    var groups = StackGroup.defaults
    var volumes: [OwnedVolume] = []
    var automatic = true
    // Optional so manifests written before the recycle bin still decode.
    var removed: [RemovedVolume]?
    var bin: [RemovedVolume] { removed ?? [] }

    mutating func archive(_ ids: Set<String>) {
        let batch = UUID()
        let entries = volumes.enumerated().compactMap { offset, book in
            ids.contains(book.id) ? RemovedVolume(book: book, position: offset, batch: batch) : nil
        }
        guard !entries.isEmpty else { return }
        removed = entries + bin
        volumes.removeAll { ids.contains($0.id) }
    }

    mutating func recover(_ ids: Set<String>) {
        var live = Set(volumes.map(\.id))
        for entry in bin where ids.contains(entry.id) && live.insert(entry.id).inserted {
            var book = entry.book
            if !groups.contains(where: { $0.id == book.group }) {
                book.group = "inbox"
                book.manual = false
            }
            volumes.insert(book, at: min(volumes.count, max(0, entry.position)))
        }
        removed = bin.filter { !ids.contains($0.id) }
    }

    func suggest(_ hints: String) -> String {
        let lines = hints.components(separatedBy: "\n")
        var best = "inbox", score = 0
        for group in groups where group.id != "inbox" {
            let points = group.words.reduce(0) { total, word in
                total + (lines.first?.localizedCaseInsensitiveContains(word) == true ? 5 :
                            (hints.localizedCaseInsensitiveContains(word) ? 1 : 0))
            }
            if points > score { score = points; best = group.id }
        }
        return best
    }

    mutating func assign(_ ids: Set<String>, to target: String?) {
        if let target, !groups.contains(where: { $0.id == target }) { return }
        for i in volumes.indices where ids.contains(volumes[i].id) {
            let destination = target ?? suggest(volumes[i].hints)
            volumes[i].group = destination
            volumes[i].manual = target != nil
        }
    }

    mutating func shiftGroup(_ id: String, by step: Int) {
        guard step == -1 || step == 1, let i = groups.firstIndex(where: { $0.id == id }),
              groups.indices.contains(i + step) else { return }
        groups.swapAt(i, i + step)
    }

    mutating func deleteGroup(_ id: String) {
        guard id != "inbox", groups.contains(where: { $0.id == id }) else { return }
        groups.removeAll { $0.id == id }
        for i in volumes.indices where volumes[i].group == id {
            volumes[i].group = "inbox"
            volumes[i].manual = false
        }
    }

    mutating func organize() {
        for i in volumes.indices where !volumes[i].manual {
            let target = suggest(volumes[i].hints)
            volumes[i].group = target
        }
    }
}

@MainActor
final class CollectionStore: ObservableObject {
    @Published private(set) var index = CollectionIndex()
    @Published private(set) var racks = [HallRack]()
    private(set) var directory = RackDirectory([])
    private(set) var beaconKey: String?
    @Published private(set) var floor = 0
    @Published private(set) var revision = 0
    func recentBooks(_ history: [String]) -> [Book] {
        var seen = Set<String>()
        var result: [Book] = []
        for key in history where seen.insert(key).inserted {
            if let item = directory.byBook[key]?.book ?? sampleBooks.first(where: { $0.storageKey == key }) {
                result.append(item)
                if result.count == 4 { break }
            }
        }
        return result
    }

    var display: [Book] {
        let range = racks.dropFirst(floor * 4).prefix(4)
        return (floor == 0 ? sampleBooks : []) + range.flatMap(\.books)
    }
    func label(_ section: LibrarySection) -> String {
        let i = floor * 4 + section.rawValue
        return racks.indices.contains(i) ? racks[i].title : "空位"
    }
    func edition(for key: String) -> Book? {
        if let sample = sampleBooks.first(where: { $0.storageKey == key }) {
            showFloor(0)
            return sample
        }
        guard let place = directory.byBook[key] else { return nil }
        showFloor(place.floor)
        return place.book
    }

    func locate(_ book: OwnedVolume) {
        guard let place = directory.byBook[book.storageKey] else { return }
        showFloor(place.floor)
        beaconKey = book.storageKey
        focus = place.book.address.section
        cue = place.code + " · " + racks[place.rack].title + " · " + book.title
        revision += 1
    }

    func showFloor(_ n: Int) {
        let next = max(0, min(n, max(0, racks.count - 1) / 4))
        if next != floor {
            beaconKey = nil
            focus = nil
            cue = ""
            floor = next
            revision += 1
        }
    }
    private func arrange() {
        beaconKey = nil
        racks = HallRack.layout(index)
        directory = RackDirectory(racks)
        showFloor(floor)
        revision += 1
    }
    @Published private(set) var focus: LibrarySection?
    @Published private(set) var cue = ""
    @Published var message: String?
    @Published var busy = false
    @Published var arrival: String?
    @Published private(set) var jacketRevision = 0
    private let root: URL = {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-orbitPicker") || ProcessInfo.processInfo.arguments.contains("-passageUI") { return FileManager.default.temporaryDirectory.appendingPathComponent("Orbit-" + UUID().uuidString) }
        if let run = PersonalShelf.orderRun {
            return FileManager.default.temporaryDirectory.appendingPathComponent("FiveRacks-" + run)
        }
        if CollectionStore.fiveRackTest {
            return FileManager.default.temporaryDirectory.appendingPathComponent("FiveRacks-" + UUID().uuidString)
        }
        #endif
        return URL.applicationSupportDirectory.appendingPathComponent("Collection", isDirectory: true)
    }()

    #if targetEnvironment(simulator)
    private static var fiveRackTest: Bool {
        ProcessInfo.processInfo.arguments.contains("-fiveRackTest") || ProcessInfo.processInfo.arguments.contains("-ninthFloorTest") || ProcessInfo.processInfo.arguments.contains("-shelfCycleTest")
    }

    // Exercise the real index, rack layout, directory and floor clamping before
    // constructing the independent one-book UI fixture. No external imports.
    private func prepareFiveRacks() throws {
        func book(_ n: Int, _ group: String) -> OwnedVolume {
            OwnedVolume(id: String(format: "%064x", n), title: group == "tech" ? "第五架校验册" : "文学\(n)",
                        author: "目录测试", file: "sample\(n).txt", source: nil,
                        hints: "样本\n仅供楼层定位", group: group, manual: true)
        }
        func checkCycle(_ group: String, base: Int) {
            index = CollectionIndex()
            index.volumes = (0..<base).map { book($0 + 1, group) }
            arrange()
            precondition(racks.count == 4 && racks[0].books.count == base && floor == 0)
            let added = book(base + 1, group)
            index.volumes.append(added)
            arrange()
            precondition(racks.count == 5 && racks[4].groupID == group && racks[4].books.count == 1)
            precondition(directory.lookup(" 2-a01 ")?.book.storageKey == added.storageKey)
            precondition(directory.lookup("2-B01") == nil)
            let hits = HallLevel.matching(racks, query: "2-a01")
            precondition(hits.count == 1 && hits[0].id == 1 && hits[0].racks == [4])
            showFloor(1)
            precondition(floor == 1 && display.map(\.storageKey) == [added.storageKey])
            index.archive([added.id])
            arrange()
            precondition(floor == 0 && racks.count == 4 && racks[0].books.count == base)
            precondition(directory.byBook.count == base && directory.lookup("2-A01") == nil)
            precondition(HallLevel.matching(racks, query: "").count == 1)
            precondition(HallLevel.matching(racks, query: "2-a01").isEmpty)
        }
        if ProcessInfo.processInfo.arguments.contains("-twinProof") {
            let pair = [StackGroup(id: "orbit-d05", name: "星港深空观测与航行档案甲", words: []),
                        StackGroup(id: "orbit-d14", name: "星港深空观测与航行档案乙", words: [])]
            index.groups.insert(contentsOf: pair, at: 0)
            index.volumes = [book(1, pair[0].id), book(2, pair[1].id)]
            for i in 0..<2 {
                index.volumes[i].title = "Orbit" + String(i+1)
                let item = index.volumes[i]
                try item.hints.write(to: root.appendingPathComponent(item.file), atomically: true, encoding: .utf8)
            }
            try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
            return
        }
        if ProcessInfo.processInfo.arguments.contains("-plaqueProof") {
            let id = "orbit-d05"
            index.groups.insert(StackGroup(id: id, name: "星港", words: []), at: 0)
            let item = book(2, id)
            index.volumes = [item]
            // Reorder across a floor boundary in a separate model only.
            var copy = index
            for n in 3...6 {
                let other = "other-\(n)"
                copy.groups.insert(StackGroup(id: other, name: other, words: []), at: 0)
                copy.volumes.append(book(n, other))
            }
            for (slot, step) in [(8,-1), (7,1), (8,0)] {
                let rows = HallRack.layout(copy)
                precondition(rows[slot].groupID == id && rows[slot].books.first?.storageKey == item.storageKey)
                if step != 0 { copy.shiftGroup(id, by: step) }
            }
            try item.hints.write(to: root.appendingPathComponent(item.file), atomically: true, encoding: .utf8)
            try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
            try "D05 model 8-7-8".write(to: root.appendingPathComponent("cycles.txt"), atomically: true, encoding: .utf8)
            return
        }
        if ProcessInfo.processInfo.arguments.contains("-lensProof") {
            for vertical in [false, true] {
                let pitch: CGFloat = vertical ? 46 : 44
                func index(_ a: CGFloat, _ b: CGFloat) -> Int? {
                    CategoryStrip.index(at: vertical ? CGPoint(x: b, y: a) : CGPoint(x: a, y: b), vertical: vertical)
                }
                for n in 0..<4 {
                    let pos = CGFloat(n) * pitch + 22
                    precondition(index(pos, 22) == n && index(pos, -1) == nil && index(pos, 44) == nil)
                }
                precondition(index(-1,22) == nil && index(3 * pitch + 44,22) == nil)
                let path = [index(22,22), index(-8,22), index(2*pitch+22,22), index(2*pitch+22,60), index(pitch+22,22)]
                precondition(path == [0,nil,2,nil,1])
                precondition(index(0,0) == 0 && index(3 * pitch + 43,43) == 3)
            }
            index.groups[1].name = "地理与世界山川河流图鉴"
            ArchiveAudit.record("D03-model-ok")
            return
        }
        if PersonalShelf.orderRun != nil {
            if ProcessInfo.processInfo.arguments.contains("-orderReload") {
                index = try JSONDecoder().decode(CollectionIndex.self, from: Data(contentsOf: manifest))
                let saved = PersonalShelf.decode(UserDefaults.standard.data(forKey: PersonalShelf.key) ?? Data())
                let keys = index.volumes.map(\.storageKey)
                precondition(keys.count == 5 && saved.recent == [keys[4],keys[3],keys[2],keys[1],keys[0]])
                ArchiveAudit.record("D01-reloaded-54321")
                return
            }
            var items = (1...5).map { book($0, $0 == 5 ? "tech" : "literature") }
            items[4].title = "星河观测日志与远方灯塔的漫长冬夜"
            index.volumes = items
            arrange()
            var shelf = PersonalShelf()
            let keys = items.map(\.storageKey)
            func check(_ order: [Int]) {
                let actual = self.recentBooks(shelf.recent).map(\.storageKey)
                precondition(actual == order.map { keys[$0 - 1] })
            }
            check([])
            for n in 1...5 {
                shelf.opened(keys[n-1])
                check(Array((1...n).reversed().prefix(4)))
            }
            shelf.opened(keys[3])
            check([4,5,3,2])
            precondition(shelf.recent.count == 5)
            index.archive([items[4].id, items[2].id])
            arrange()
            check([4,2,1])
            index.recover([items[4].id, items[2].id])
            arrange()
            check([4,5,3,2])
            precondition(directory.byBook[keys[4]]?.floor == 1)
            for item in items {
                try (item.title + "\n夜深了，灯塔的光扫过海面。").write(to: url(item), atomically: true, encoding: .utf8)
            }
            try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
            UserDefaults.standard.set(try JSONEncoder().encode(shelf), forKey: PersonalShelf.key)
            try "D01 model 0-5 repeat 4532 archive 421 recover 4532".write(to: root.appendingPathComponent("cycles.txt"), atomically: true, encoding: .utf8)
            return
        }
        if ProcessInfo.processInfo.arguments.contains("-shelfCycleTest") {
            index = CollectionIndex()
            index.volumes = [book(1, "literature"), book(2, "literature")]
            for item in index.volumes {
                try item.hints.write(to: root.appendingPathComponent(item.file), atomically: true, encoding: .utf8)
            }
            try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
            try "seed=two-literature".write(to: root.appendingPathComponent("cycles.txt"), atomically: true, encoding: .utf8)
            return
        }
        if ProcessInfo.processInfo.arguments.contains("-ninthFloorTest") {
            index = CollectionIndex()
            for n in 1...169 {
                let item = OwnedVolume(id: String(format: "%064x", n),
                    title: n == 169 ? "九层定位校验册" : "技术样本\(n)",
                    author: "目录测试", file: "sample\(n).txt", source: nil,
                    hints: "样本\n第\(n)册", group: "tech", manual: true)
                index.volumes.append(item)
                try item.hints.write(to: root.appendingPathComponent(item.file), atomically: true, encoding: .utf8)
            }
            arrange()
            precondition(racks.count == 33 && directory.byBook.count == 169)
            precondition(HallLevel.matching(racks, query: "").map(\.id) == Array(0...8))
            let hits = HallLevel.matching(racks, query: "9-a01")
            precondition(hits.count == 1 && hits[0].id == 8 && hits[0].racks == [32])
            precondition(directory.lookup("9-A01")?.book.storageKey == index.volumes[168].storageKey)
            precondition(directory.lookup("9-B01") == nil && directory.lookup("10-A01") == nil)
            try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
            try "books=169 racks=33 floors=9 target=9-A01".write(
                to: root.appendingPathComponent("cycles.txt"), atomically: true, encoding: .utf8)
            return
        }
        checkCycle("literature", base: 6)
        checkCycle("tech", base: 0)
        index = CollectionIndex()
        let sample = book(99, "tech")
        index.volumes = [sample]
        try sample.hints.write(to: root.appendingPathComponent(sample.file), atomically: true, encoding: .utf8)
        try JSONEncoder().encode(index).write(to: manifest, options: .atomic)
        if ProcessInfo.processInfo.arguments.contains("-emptyRecents") {
            arrange()
            showFloor(1)
            precondition(floor == 1 && display.map(\.storageKey) == [sample.storageKey])
            precondition(sampleBooks.count == 4 && !sampleBooks.contains { $0.storageKey == sample.storageKey })
            showFloor(0)
            ArchiveAudit.record("D01-model-old-upper-unread-1-samples-4")
        }
        try "literature=6-7-6 tech=0-1-0 floor=0 directory=removed".write(
            to: root.appendingPathComponent("cycles.txt"), atomically: true, encoding: .utf8)
    }
    #endif

    var citationDecisionFile: URL { root.appendingPathComponent("citation-decisions-v1.json") }
    private var manifest: URL { root.appendingPathComponent("index.json") }
    private var locked = false
    private let passageWorker = CollectionPassages()
    private var passageTask: Task<Int, Never>?
    private var passageSources: [String: CollectionPassages.Source]?

    func searchPassages(_ phrase: String) async throws -> ([CollectionPassages.Match], Int) {
        guard !locked, let sources = passageSources, let task = passageTask else { throw PassageIndex.Failure.invalidInput }
        let failures = await task.value
        try Task.checkCancellation()
        guard failures >= 0, !task.isCancelled else { throw PassageIndex.Failure.invalidInput }
        let matches = try await passageWorker.search(phrase, root: root, sources: sources)
        guard !task.isCancelled, passageSources == sources else { throw PassageIndex.Failure.invalidInput }
        return matches
    }

    func originalPassage(_ match: CollectionPassages.Match) async throws -> [Int: String] {
        guard let source = passageSources?[match.hit.book], let task = passageTask else { throw PassageIndex.Failure.invalidInput }
        let lines = try await passageWorker.original(match, source: source)
        guard !task.isCancelled, passageSources?[match.hit.book] == source else { throw PassageIndex.Failure.invalidInput }
        return lines
    }

    func retryPassages() {
        passageSources = nil
        syncPassages(force: true)
    }

    // Only call with a successfully loaded or committed manifest. A newer
    // snapshot cancels obsolete parses; the actor drains writes in order.
    private func syncPassages(force: Bool = false) {
        guard !locked else { return }
        var next: [String: CollectionPassages.Source] = [:]
        for item in index.volumes where item.id.utf8.count == 64 &&
            (item.file == item.id + ".txt" || item.file == item.id + ".epub") {
            let source = CollectionPassages.Source(digest: item.id, file: url(item))
            next[source.key] = source
        }
        guard next != passageSources else { return }
        passageTask?.cancel()
        passageSources = next
        passageTask = Task.detached(priority: .utility) { [passageWorker, root, next] in
            do { return try await passageWorker.reconcile(root: root, books: next, force: force) }
            catch is CancellationError { return 0 }
            catch { return -1 } // Derived state is retried on next launch.
        }
    }
    private var pending = [(URL, BookSource?)]()
    private var active = Set<URL>()

    init() {
        defer { arrange(); syncPassages() }
        do {
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("-passageUI") {
                Task { try await preparePassageEPUB() }
                return
            }
            if Self.fiveRackTest {
                try prepareFiveRacks()
                return
            }
            #endif
            if FileManager.default.fileExists(atPath: manifest.path) {
                index = try JSONDecoder().decode(CollectionIndex.self, from: Data(contentsOf: manifest))
                let existing = index.volumes + index.bin.map(\.book)
                Task(priority: .utility) { [weak self] in
                    var updated = false
                    for item in existing where item.file.hasSuffix(".epub") {
                        guard let source = self?.url(item) else { return }
                        let added = await Task.detached(priority: .utility) {
                            Self.prepareJacket(item, from: source)
                        }.value
                        if added {
                            guard let self else { return }
                            if self.index.volumes.contains(where: { $0.id == item.id }) || self.index.bin.contains(where: { $0.id == item.id }) {
                                updated = true
                            } else { try? FileManager.default.removeItem(at: item.jacketURL) }
                        }
                    }
                    if updated {
                        self?.jacketRevision += 1
                        self?.revision += 1
                    }
                }
            }
        } catch { locked = true; message = "无法读取书目，已停止写入以保护原文件。" }
    }

    nonisolated private static func prepareJacket(_ item: OwnedVolume, from source: URL) -> Bool {
        let fm = FileManager.default
        guard item.file.hasSuffix(".epub"), !fm.fileExists(atPath: item.jacketURL.path),
              fm.isReadableFile(atPath: source.path) else { return false }
        let bytes = ImportedBook.coverJPEG(at: source) ?? Data()
        // Empty marker avoids reparsing books with no designated image on each launch.
        do {
            try bytes.write(to: item.jacketURL, options: .atomic)
            return !bytes.isEmpty
        } catch { return false }
    }

    @discardableResult func change(_ edit: (inout CollectionIndex) -> Void) -> Bool {
        guard !locked else { message = "书目暂时不可写"; return false }
        var next = index
        edit(&next)
        do {
            try JSONEncoder().encode(next).write(to: manifest, options: .atomic)
            let previous = index
            let prior = display
            index = next
            syncPassages()
            arrange()
            focus = nil
            cue = ""
            let old = Dictionary(uniqueKeysWithValues: previous.volumes.map { ($0.id, $0) })
            let changed = next.volumes.filter { old[$0.id] != $0 }
            if let item = changed.first {
                focus = edition(for: item.storageKey)?.address.section
                let action: String
                if let original = old[item.id] { action = original.title == item.title ? "移架" : "更新书名" }
                else { action = "入馆" }
                let name = next.groups.first(where: { $0.id == item.group })?.name ?? "待整理"
                if previous.bin.contains(where: { $0.id == item.id }) {
                    cue = "恢复上架 · " + (changed.count > 1 ? String(changed.count) + " 册" : item.title)
                } else if changed.count > 1 {
                    let same = changed.allSatisfy { $0.group == item.group }
                    cue = "重新归架 · " + String(changed.count) + " 册" + (same ? " → " + name : "")
                }
                else { cue = action + " · " + item.title + " → " + name }
            } else if previous.volumes.count > next.volumes.count {
                let left = Set(next.volumes.map(\.id))
                if let removed = previous.volumes.first(where: { !left.contains($0.id) }) {
                    focus = prior.first(where: { $0.storageKey == removed.storageKey })?.address.section
                    let count = previous.volumes.count - next.volumes.count
                    cue = "移出 · " + (count > 1 ? String(count) + " 册" : removed.title)
                }
            } else if let group = next.groups.first(where: { value in
                !previous.groups.contains(where: { $0.id == value.id && $0.name == value.name })
            }) {
                if let i = racks.firstIndex(where: { $0.groupID == group.id }) {
                    showFloor(i/4)
                    focus = LibrarySection.allCases[i%4]
                }
                cue = "馆牌 · " + group.name
            } else if let removed = previous.groups.first(where: { oldGroup in
                !next.groups.contains(where: { $0.id == oldGroup.id })
            }) {
                cue = "撤下馆牌 · " + removed.name
            } else if next.automatic != previous.automatic {
                cue = next.automatic ? "新书自动分类已开启" : "新书将进入待整理区"
            } else if next.groups.map(\.id) != previous.groups.map(\.id) {
                cue = "馆牌顺序已更新"
            } else if next.groups != previous.groups {
                cue = "分类关键词已更新"
            }
            return true
        } catch { message = "保存失败，请检查可用空间。"; return false }
    }

    func url(_ volume: OwnedVolume) -> URL { root.appendingPathComponent(volume.file) }

    func move(_ book: OwnedVolume, to target: String?) {
        change { $0.assign([book.id], to: target) }
    }

    func rename(_ book: OwnedVolume, to name: String) {
        let title = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty, title.count <= 120 else { return }
        change { data in
            guard let i = data.volumes.firstIndex(where: { $0.id == book.id }) else { return }
            let previous = data.volumes[i].title
            let hints = data.volumes[i].hints
            if hints.hasPrefix(previous) {
                data.volumes[i].hints = title + String(hints.dropFirst(previous.count))
            }
            data.volumes[i].title = title
        }
    }

    @Published private(set) var lastRemoval: UUID?

    func archive(_ ids: Set<String>) -> Bool {
        guard index.volumes.contains(where: { ids.contains($0.id) }),
              change({ $0.archive(ids) }) else { return false }
        lastRemoval = index.bin.first?.batch
        if let arrival, ids.contains(arrival) { self.arrival = nil }
        message = nil
        return true
    }

    @discardableResult func recover(_ ids: Set<String>) -> Bool {
        let entries = index.bin.filter { ids.contains($0.id) }
        guard !entries.isEmpty else { return false }
        guard entries.allSatisfy({ FileManager.default.fileExists(atPath: url($0.book).path) }) else {
            message = "部分文件缺失，请单独恢复其余图书。"
            return false
        }
        guard change({ $0.recover(ids) }) else { return false }
        message = nil
        return true
    }

    func purge(_ book: OwnedVolume) -> Bool {
        guard !busy, index.bin.contains(where: { $0.book == book }),
              !index.volumes.contains(where: { $0.id == book.id }),
              [".txt", ".epub", ".pdf", ".docx"].contains(where: { book.file == book.id + $0 }),
              book.file == url(book).lastPathComponent else { return false }
        let prior = index.bin
        guard change({ $0.removed = prior.filter { $0.id != book.id } }) else { return false }
        do {
            if FileManager.default.fileExists(atPath: url(book).path) {
                try FileManager.default.removeItem(at: url(book))
            }
        } catch {
            if change({ $0.removed = prior }) { message = "未能删除本机文件，请重试。" }
            return false
        }
        try? FileManager.default.removeItem(at: book.jacketURL)
        UserDefaults.standard.removeObject(forKey: book.storageKey + ".paragraph")
        UserDefaults.standard.removeObject(forKey: book.storageKey + ".pdf-v1")
        UserDefaults.standard.removeObject(forKey: book.storageKey)
        message = "已永久删除《" + book.title + "》的本机副本"
        return true
    }

    func receive(_ urls: [URL]) {
        #if targetEnvironment(simulator)
        if Self.fiveRackTest { return }
        #endif
        for url in urls where url.isFileURL {
            guard url.startAccessingSecurityScopedResource() else {
                copyLocal(url, scoped: false)
                continue
            }
            copyLocal(url, scoped: true)
        }
    }

    #if targetEnvironment(simulator)
    private func preparePassageEPUB() async throws {
        let file = Bundle.main.url(forResource: "ImportProof", withExtension: "epub")!
        let (digest, lines) = try await Task.detached {
            let digest = SHA256.hash(data: try Data(contentsOf: file)).map { String(format: "%02x", $0) }.joined()
            return (digest, try ImportedBook.open(file).paragraphs)
        }.value
        precondition(lines.count == 64)
        let volume = OwnedVolume(id: digest, title: "远方的钟声", author: "自编", file: digest + ".epub",
                                 source: nil, hints: "河畔", group: "inbox", manual: false)
        try FileManager.default.copyItem(at: file, to: url(volume))
        let key = volume.storageKey
        var record = ReadingRecord()
        record.paragraphCount = lines.count
        record.page = 7
        record.annotate(7, ReadingAnnotation(text: "旧批注", important: true, quote: lines[7], subject: nil))
        record.save(key: key, store: .standard)
        UserDefaults.standard.set(7, forKey: key + ".paragraph")
        guard change({ $0.volumes.append(volume) }) else { preconditionFailure("install") }
        let (rows, errors) = try await searchPassages("OrbitLantern")
        precondition(errors == 0 && rows.count == 1)
        let old = rows[0]
        guard archive([digest]) else { preconditionFailure("archive") }
        do { _ = try await originalPassage(old); preconditionFailure("archived") }
        catch PassageIndex.Failure.invalidInput {}
        guard recover([digest]) else { preconditionFailure("recover") }
        let (fresh, failures) = try await searchPassages("OrbitLantern")
        precondition(failures == 0 && fresh.count == 1 && fresh[0].hit == old.hit)
        let stale = PassageIndex.Hit(book: key, revision: "obsolete", paragraph: 40, selection: old.hit.selection)
        do {
            _ = try await originalPassage(.init(hit: stale, text: old.text, phrase: old.phrase))
            preconditionFailure("obsolete")
        } catch PassageIndex.Failure.invalidInput {}
        let context = try await originalPassage(fresh[0])
        precondition(context.count == 5 && (38...42).allSatisfy { context[$0] == lines[$0] })
        ArchiveAudit.record("F03-epub-archive-recover-stale-context")
    }
    #endif

    private func copyLocal(_ url: URL, scoped: Bool) {
        let folder = root.appendingPathComponent("Incoming")
        Task {
            defer { if scoped { url.stopAccessingSecurityScopedResource() } }
            do {
                let local = try await Task.detached {
                    try BookInbox.stage(url, into: folder)
                }.value
                enqueue(local)
            } catch { message = "导入失败。请选择有效的 TXT、DOCX（各 8 MB 内）或 EPUB、PDF（各 128 MB 内）。" }
        }
    }

    func collect() {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-orbitPicker") || ProcessInfo.processInfo.arguments.contains("-passageUI") { return }
        if Self.fiveRackTest { return }
        #endif
        for folder in [BookInbox.folder, root.appendingPathComponent("Incoming")].compactMap({ $0 }) {
            let files = (try? FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil,
                                                                      options: .skipsHiddenFiles)) ?? []
            for url in files where ["epub","txt","pdf","docx"].contains(url.pathExtension) { enqueue(url) }
        }
    }

    private func enqueue(_ url: URL, source: BookSource? = nil) {
        guard active.insert(url).inserted else { return }
        pending.append((url, source))
        drain()
    }

    private func drain() {
        guard !busy, !pending.isEmpty, !locked else { return }
        let (url, source) = pending.removeFirst()
        busy = true
        Task {
            defer { active.remove(url); busy = false; drain() }
            do {
                let (id, book) = try await Task.detached(priority: .userInitiated) {
                    let book: ImportedBook
                    let bytes: Data
                    if url.pathExtension == "pdf" {
                        let info = try url.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
                        guard info.isRegularFile == true, info.isSymbolicLink != true,
                              let size = info.fileSize, size > 0, size <= 128 << 20
                        else { throw VolumePDF.Failure.malformed }
                        bytes = try Data(contentsOf: url)
                        _ = try VolumePDF.checked(bytes)
                        book = ImportedBook(name: url.deletingPathExtension().lastPathComponent,
                                            paragraphs: [], language: nil)
                    } else {
                        book = try ImportedBook.open(url)
                        bytes = try Data(contentsOf: url, options: .mappedIfSafe)
                    }
                    let hash = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                    return (hash, book)
                }.value
                if let old = index.volumes.first(where: { $0.id == id }) {
                    message = "《" + old.title + "》已在馆中"
                    arrival = id
                    try? FileManager.default.removeItem(at: url)
                    return
                }
                if let entry = index.bin.first(where: { $0.id == id }) {
                    let archived = self.url(entry.book)
                    if !FileManager.default.fileExists(atPath: archived.path) {
                        try FileManager.default.copyItem(at: url, to: archived)
                    }
                    if url.pathExtension == "pdf" {
                        _ = try await Task.detached { try VolumePDF.read(archived, id: id) }.value
                    }
                    if recover([id]) {
                        message = "已从回收站恢复《" + entry.book.title + "》"
                        arrival = id
                        try? FileManager.default.removeItem(at: url)
                    }
                    return
                }
                let fallback = String(book.name.dropFirst(37))
                let title = source?.title ?? book.publicationTitle ?? (fallback.isEmpty ? "未命名" : fallback)
                let hints = ([title] + book.subjects).joined(separator: " ") + "\n" +
                    String(book.paragraphs.prefix(10).joined(separator: " ").prefix(1200))
                let name = id + "." + url.pathExtension
                let volume = OwnedVolume(id: id, title: title, author: source?.author ?? book.creator ?? OfflineClassic.works.first(where: { $0.title == title && book.paragraphs.dropFirst().first == $0.author })?.author ?? "作者未标注",
                                         file: name, source: source, hints: hints,
                                         group: index.automatic ? index.suggest(hints) : "inbox", manual: false)
                let dest = root.appendingPathComponent(name)
                try await Task.detached {
                    if !FileManager.default.fileExists(atPath: dest.path) {
                        try FileManager.default.copyItem(at: url, to: dest)
                    }
                    if url.pathExtension == "pdf" {
                        _ = try VolumePDF.read(dest, id: id)
                    } else if dest.pathExtension == "docx" {
                        let bytes = try Data(contentsOf: dest, options: .mappedIfSafe)
                        guard SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == id
                        else { throw CocoaError(.fileReadCorruptFile) }
                    }
                    _ = Self.prepareJacket(volume, from: dest)
                }.value
                if change({ $0.volumes.insert(volume, at: 0) }) {
                    try? FileManager.default.removeItem(at: url)
                    arrival = id
                    message = "已入馆 · " + title
                }
            } catch {
                if let problem = error as? VolumePDF.Failure {
                    try? FileManager.default.removeItem(at: url)
                    switch problem {
                    case .protectedDocument: message = "这份 PDF 受密码或加密保护，暂时无法入馆。"
                    case .malformed: message = "无法读取 PDF，请检查文件是否损坏或超过 128 MB。"
                    case .changed: message = "PDF 副本与原件不一致，已停止入馆。"
                    }
                    return
                }
                if url.pathExtension == "docx", error is ImportedBook.Failure {
                    try? FileManager.default.removeItem(at: url)
                    message = "无法导入此 DOCX。请检查密码保护、文件损坏、文档大小或暂不支持的版式。"
                    return
                }
                if error is ImportedBook.Failure || url.pathExtension == "epub" {
                    try? FileManager.default.removeItem(at: url)
                }
                message = "无法入馆，请核对文件格式、可用空间及是否有加密保护。"
            }
        }
    }

    func install(_ work: OfflineClassic) {
        let target = root.appendingPathComponent("Incoming")
        do {
            try FileManager.default.createDirectory(at: target, withIntermediateDirectories: true)
            let url = target.appendingPathComponent(UUID().uuidString + "-" + work.title + ".txt")
            try (work.title + "\n" + work.author + "\n\n" + work.text).write(to: url, atomically: true, encoding: .utf8)
            enqueue(url)
        } catch { message = "请检查可用空间。" }
    }

    func download(_ source: BookSource) {
        guard !busy else { return }
        busy = true
        message = "正在从" + source.site + "下载…"
        let target = root.appendingPathComponent("Incoming").appendingPathComponent(UUID().uuidString + "-download.epub")
        Task {
            defer { busy = false; drain() }
            do {
                do {
                    try await Self.fetch(source, to: target)
                } catch let error as URLError where [.timedOut, .networkConnectionLost].contains(error.code) {
                    message = "连接中断，正在重试一次…"
                    try await Task.sleep(for: .seconds(1))
                    try await Self.fetch(source, to: target)
                }
                enqueue(target, source: source)
            } catch {
                message = "书源暂不可用或文件不符合要求。请稍后再点《\(source.title)》重试，或查看来源页。"
            }
        }
    }

    nonisolated private static func fetch(_ source: BookSource, to url: URL) async throws {
        let request = URLRequest(url: source.download, timeoutInterval: 75)
        let config = URLSessionConfiguration.ephemeral
        #if targetEnvironment(simulator)
        if DownloadProof.active { config.protocolClasses = [DownloadProof.self] }
        #endif
        config.timeoutIntervalForResource = 120
        let session = URLSession(configuration: config)
        defer { session.invalidateAndCancel() }
        let (stream, response) = try await session.bytes(for: request)
        let limit = 128 << 20
        guard let http = response as? HTTPURLResponse, http.statusCode == 200,
              http.url?.scheme == "https", http.expectedContentLength <= Int64(limit) else { throw URLError(.badServerResponse) }
        let fm = FileManager.default
        try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        let temp = url.deletingLastPathComponent().appendingPathComponent("." + UUID().uuidString)
        defer { try? fm.removeItem(at: temp) }
        guard fm.createFile(atPath: temp.path, contents: nil) else { throw CocoaError(.fileWriteUnknown) }
        let file = try FileHandle(forWritingTo: temp)
        var chunk = Data(), count = 0
        for try await byte in stream {
            count += 1
            guard count <= limit else { throw CocoaError(.fileReadTooLarge) }
            chunk.append(byte)
            if count == 4 && !chunk.starts(with: [80,75,3,4]) { throw URLError(.cannotDecodeContentData) }
            if chunk.count == 65536 { try file.write(contentsOf: chunk); chunk.removeAll(keepingCapacity: true) }
        }
        try file.write(contentsOf: chunk)
        try file.close()
        try fm.moveItem(at: temp, to: url)
    }
}

// Four physical directions per level. Leave the centre of each original bay for its sample.
struct HallRack {
    let groupID: String
    let title: String
    let books: [Book]
    static func layout(_ index: CollectionIndex) -> [HallRack] {
        let anchors = ["literature", "geography", "astronomy", "maps"]
        let grouped = Dictionary(grouping: index.volumes, by: \.group)
        var paths = [(String, String, Int)]()
        for (i, key) in anchors.enumerated() {
            paths.append((key, index.groups.first(where: { $0.id == key })?.name ?? LibrarySection.allCases[i].name, 0))
        }
        for group in index.groups {
            // Empty custom categories stay in the catalogue until their first book.
            let count = grouped[group.id]?.count ?? 0
            for offset in stride(from: anchors.contains(group.id) ? 6 : 0, to: count, by: 6) {
                paths.append((group.id, group.name, offset))
            }
        }
        return paths.enumerated().map { position, path in
            let (id, name, start) = path
            let section = LibrarySection.allCases[position % 4]
            let items = (grouped[id] ?? []).dropFirst(start).prefix(6)
            let books = items.enumerated().map { n, item -> Book in
                let color = item.jacketColor
                let preview = String(item.hints.drop(while: { $0 != "\n" }).dropFirst().prefix(90))
                return Book(storageKey: item.storageKey, title: item.title, author: item.author,
                            color: color, text: LibraryText(subjects: [], pages: [preview.isEmpty ? item.title : preview]),
                            owned: item, placement: ShelfAddress(section: section, ordinal: n + (position < 4 ? 1 : 0)))
            }
            let suffix = start == 0 ? "" : " · " + String(start / 6 + 1)
            return HallRack(groupID: id, title: name + suffix, books: books)
        }
    }
}

// Physical coordinates are valid only for this layout. Persist book IDs, never codes.
struct RackDirectory {
    struct Place {
        let rack: Int
        let book: Book
        var floor: Int { rack / 4 }
        var code: String { String(floor + 1) + "-" + book.address.number }
    }

    private(set) var byBook = [String: Place]()
    private var keys = [String: String]()
    init(_ racks: [HallRack]) {
        for (rack, row) in racks.enumerated() {
            for book in row.books {
                let place = Place(rack: rack, book: book)
                byBook[book.storageKey] = place
                keys[place.code] = book.storageKey
            }
        }
    }

    func lookup(_ input: String) -> Place? {
        let code = input.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        guard let key = keys[code] else { return nil }
        return byBook[key]
    }
}

/// A filtered view preserves absolute indices, including gaps in the last level.
struct HallLevel: Identifiable {
    let id: Int
    let racks: [Int]
    let count: Int

    static func matching(_ rows: [HallRack], query: String) -> [HallLevel] {
        let term = query.trimmingCharacters(in: .whitespacesAndNewlines)
        let requested = Int(term)
        var levels = [HallLevel]()
        for start in stride(from: 0, to: rows.count, by: 4) {
            let floor = start / 4
            let range = start..<min(start + 4, rows.count)
            let visible = range.filter { index in
                if term.isEmpty || requested == floor + 1 { return true }
                let rack = rows[index]
                if rack.title.localizedCaseInsensitiveContains(term) { return true }
                return rack.books.contains { book in
                    book.title.localizedCaseInsensitiveContains(term) ||
                    book.author.localizedCaseInsensitiveContains(term) ||
                    String(floor + 1) + "-" + book.address.number == term.uppercased()
                }
            }
            if !visible.isEmpty {
                let count = range.reduce(0) { $0 + rows[$1].books.count }
                levels.append(HallLevel(id: floor, racks: visible, count: count))
            }
        }
        return levels
    }
}

#if targetEnvironment(simulator)
// Private to the ephemeral download session. Never contact a provider in this proof.
final class DownloadProof: URLProtocol, @unchecked Sendable {
    static var active: Bool {
        let args = ProcessInfo.processInfo.arguments
        return ["-shelfCycleTest", "-sourceChanges", "-downloadProof"].allSatisfy { args.contains($0) }
    }
    static let url = URL(string: "https://fixture.invalid/clock.epub")!
    private final class SequenceCounter: @unchecked Sendable {
        private let lock = NSLock()
        private var value = 0
        func current() -> Int {
            lock.lock()
            defer { lock.unlock() }
            return value
        }
        func next() -> Int {
            lock.lock()
            defer { lock.unlock() }
            value += 1
            return value
        }
    }
    private static let counter = SequenceCounter()
    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() {}
    override func startLoading() {
        guard request.url == Self.url,
              let file = Bundle.main.url(forResource: "ImportProof", withExtension: "epub"),
              let bytes = try? Data(contentsOf: file) else {
            client?.urlProtocol(self, didFailWithError: URLError(.badURL))
            return
        }
        let attempt = Self.counter.next()
        if attempt == 2 {
            client?.urlProtocol(self, didFailWithError: URLError(.networkConnectionLost))
            return
        }
        let status = attempt == 1 ? 503 : 200
        let body = status == 200 ? bytes : Data()
        let response = HTTPURLResponse(url: Self.url, statusCode: status, httpVersion: "HTTP/1.1",
                                       headerFields: ["Content-Length": String(body.count), "Content-Type": "application/epub+zip"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        if !body.isEmpty { client?.urlProtocol(self, didLoad: body) }
        client?.urlProtocolDidFinishLoading(self)
    }
    static func count() -> Int { counter.current() }
}
#endif
