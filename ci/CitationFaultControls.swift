import SwiftUI
import CryptoKit

// Injected only into the disposable stale-citation target. These buttons change
// the two known fixtures, never the review's navigation, rows or decision.
struct CitationFaultControls: View {
    let store: CollectionStore
    @State private var changed: String?
    @State private var removed: String?

    private static let left = Data(base64Encoded: "__ORIGINAL__")!
    private static let right = Data(base64Encoded: "__OTHER__")!
    private static let alternateLeft = Data(base64Encoded: "__REPLACEMENT__")!
    private static let alternateRight = Data(base64Encoded: "__OTHER_CHANGED__")!

    private static func id(_ bytes: Data) -> String {
        SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }

    @MainActor static func seed(_ collection: CollectionStore) throws {
        precondition(collection.index.volumes.isEmpty)
        var volumes = [OwnedVolume]()
        for (title, data) in [("菜园", left), ("词典", right)] {
            let digest = id(data)
            let volume = OwnedVolume(id: digest, title: title, author: "自编", file: digest + ".epub",
                                     source: nil, hints: "", group: "inbox", manual: false)
            let url = collection.url(volume)
            precondition(url.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
            try data.write(to: url, options: .withoutOverwriting)
            let source = CollectionPassages.Source(digest: digest, file: url)
            let opened = try VolumeSnapshot.open(source)
            var record = ReadingRecord()
            record.paragraphCount = opened.paragraphs.count
            record.page = 1
            record.bookmarks = [1]
            if ProcessInfo.processInfo.arguments.contains("-f04Groups") {
                let terms = title == "菜园" ? ["番茄", "光合作用", "苹果"] : ["西红柿", "Photosynthesis", "苹果"]
                precondition(opened.paragraphs.count == 3)
                for i in terms.indices {
                    opened.capture(i, key: source.key, quote: opened.paragraphs[i], terms: [terms[i]], into: &record)
                }
            } else {
                opened.capture(0, key: source.key, quote: opened.paragraphs[0], terms: [], into: &record)
            }
            record.save(key: source.key, store: .standard)
            UserDefaults.standard.set(1, forKey: source.key + ".paragraph")
            volumes.append(volume)
        }
        precondition(collection.change { $0.volumes.append(contentsOf: volumes) })
    }

    private func replace(_ side: String, restore: Bool) throws {
        let original = side == "left" ? Self.left : Self.right
        let replacement = side == "left" ? Self.alternateLeft : Self.alternateRight
        let volume = store.index.volumes.first { $0.id == Self.id(original) }!
        let file = store.url(volume)
        precondition(file.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
        let prior = try Data(contentsOf: file)
        precondition(prior == (restore ? replacement : original) && original.count == replacement.count)
        let next = restore ? original : replacement
        try next.write(to: file, options: .atomic)
        let installed = try Data(contentsOf: file)
        let paragraphs = try ImportedBook.open(file).paragraphs
        let baseline = try ImportedBook.openSnapshot(original, named: file).paragraphs
        precondition(installed == next && paragraphs[0] == baseline[0])
        precondition((paragraphs[1] == baseline[1]) == restore)
        changed = restore ? nil : side
    }

    var body: some View {
        HStack {
            if let changed {
                Button("还原原件") { try! replace(changed, restore: true) }
                    .accessibilityIdentifier("fixture-restore")
            } else if let removed {
                Button("恢复在馆") {
                    precondition(store.recover([removed]))
                    self.removed = nil
                }.accessibilityIdentifier("fixture-recover")
            } else {
                Button("替换左册") { try! replace("left", restore: false) }
                    .accessibilityIdentifier("fixture-left")
                Button("替换右册") { try! replace("right", restore: false) }
                    .accessibilityIdentifier("fixture-right")
                Button("右册退馆") {
                    let digest = Self.id(Self.right)
                    precondition(store.archive([digest]))
                    removed = digest
                }.accessibilityIdentifier("fixture-archive")
            }
        }.buttonStyle(.bordered).font(.caption).padding(4).background(.regularMaterial)
    }
}
