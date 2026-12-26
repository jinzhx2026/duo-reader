#if targetEnvironment(simulator)
import SwiftUI

// Passive native layout observation. No view size, offset, padding,
// accessibility exposure, hit targets, preference, or reader state changes.
private struct A01Sample: Equatable {
    let frame: CGRect
    let extent: CGSize
    let safe: EdgeInsets
    let kind: String
    let key: String
    let page: Int
    let spread: Bool
    let stacked: Bool
}
private enum A01GeometryAudit {
    static func rect(_ r: CGRect) -> [Double] {
        [Double(r.minX), Double(r.minY), Double(r.width), Double(r.height)]
    }
    @MainActor static func observe(_ row: A01Sample) {
        let values: [String: Any] = [
            "kind": row.kind, "key": row.key, "page": row.page,
            "frame": rect(row.frame), "extent": [Double(row.extent.width), Double(row.extent.height)],
            "safe": [Double(row.safe.top), Double(row.safe.leading), Double(row.safe.bottom), Double(row.safe.trailing)],
            "spread": row.spread, "stacked": row.stacked,
            "epoch": Date().timeIntervalSince1970, "pid": Int(ProcessInfo.processInfo.processIdentifier)
        ]
        guard JSONSerialization.isValidJSONObject(values),
              var data = try? JSONSerialization.data(withJSONObject: values, options: [.sortedKeys]) else { return }
        data.append(10)
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("a01-geometry.jsonl")
        if let handle = try? FileHandle(forWritingTo: file) {
            defer { try? handle.close() }
            guard let end = try? handle.seekToEnd(), end + UInt64(data.count) <= 65536 else { return }
            try? handle.write(contentsOf: data)
        } else {
            try? data.write(to: file, options: .atomic)
        }
    }
}
extension View {
    @ViewBuilder func a01Geometry(kind: String, key: String, page: Int,
                                  layout: ReaderLayout, insets: EdgeInsets, active: Bool = true) -> some View {
        if active && ProcessInfo.processInfo.arguments.contains("-a01StandardPaperAudit") {
            self.onGeometryChange(for: A01Sample.self) { proxy in
                A01Sample(frame: proxy.frame(in: .global), extent: layout.size, safe: insets,
                          kind: kind, key: key, page: page, spread: layout.spread, stacked: layout.stacked)
            } action: { row in
                A01GeometryAudit.observe(row)
            }
        } else {
            self
        }
    }
}
#endif
