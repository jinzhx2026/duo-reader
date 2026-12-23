import SwiftUI

// In-memory only. A topic label or its slot among seven is not a source address.
struct AtlasFocus {
    let root: String?
    let topic: String
    let address: PageAddress
}

// Imported source rows are snapshots. Check the current file and the exact
// visited capture before presenting either a single quotation or a comparison.
struct AtlasTopicCheck<Content: View>: View {
    @ObservedObject var store: CollectionStore
    let sources: [ReadingSource]
    let hits: [KnowledgeMap.Passage]
    let topic: String
    let root: String?
    let leavePair: (() -> Void)?
    @ViewBuilder let content: () -> Content
    @Environment(\.scenePhase) private var phase
    private struct Request: Equatable {
        let topic: String
        let root: String?
        let addresses: [PageAddress]
        // Removing a note can leave the same quote at the same in-memory address.
        let annotations: [ReadingAnnotation?]
        let volumes: [OwnedVolume]
        let active: Bool
    }
    @State private var checked: Request?
    @State private var accepted = false

    var body: some View {
        let request = Request(topic: topic, root: root, addresses: hits.map(\.address),
                              annotations: hits.map(\.annotation),
                              volumes: store.index.volumes, active: phase == .active)
        Group {
            if !request.active || checked != request {
                ProgressView("正在核对主题出处")
            } else if accepted {
                content()
            } else {
                VStack(spacing: 8) {
                    Text("此处暂无可核对的原文").accessibilityIdentifier("topic-unavailable")
                    if let leavePair { Button("返回星图", action: leavePair).accessibilityIdentifier("end-pair") }
                }
            }
        }
        .task(id: request) {
            checked = nil
            guard request.active else { return }
            let valid = await matches(request)
            guard !Task.isCancelled else { return }
            accepted = valid
            checked = request
        }
    }

    @MainActor private func matches(_ request: Request) async -> Bool {
        for hit in hits where hit.address.book.hasPrefix("owned.") {
            let id = hit.address
            guard let volume = request.volumes.first(where: { $0.storageKey == id.book }),
                  volume.title == hit.book,
                  let source = sources.first(where: { $0.key == id.book }),
                  let slot = source.paragraphIDs?.firstIndex(of: id.page),
                  source.text.pages.indices.contains(slot),
                  let rows = await AtlasSourceCheck.load(volume, in: store),
                  let row = rows.first(where: { $0.paragraph == id.page }),
                  row.sentence.utf8.elementsEqual(source.text.pages[slot].utf8),
                  row.sentence.contains(topic), !Task.isCancelled else { return false }
            if let note = hit.annotation {
                guard note.capturedRevision == row.revision, note.quote.utf8.elementsEqual(row.sentence.utf8),
                      ReadingRecord.load(key: id.book, count: Int.max, store: .standard).notes[id.page] == note
                else { return false }
            }
        }
        return !hits.isEmpty && store.index.volumes == request.volumes
    }
}
