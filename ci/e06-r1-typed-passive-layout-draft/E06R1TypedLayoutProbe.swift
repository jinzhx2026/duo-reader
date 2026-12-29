#if targetEnvironment(simulator)
import Foundation
import SwiftUI

/// Diagnostic only. These are actual layout typographic rectangles, NOT
/// source ranges, ink/pixels, visibility, reading, or a chapter-end event.
private struct E06R1TypedParagraphTag: TextAttribute {
    let paragraph: Int
}
struct E06R1TypedRect: Codable, Equatable {
    let x, y, width, height: Double
    init?(_ r: CGRect) {
        let a = [Double(r.minX), Double(r.minY), Double(r.width), Double(r.height)]
        guard !r.isNull, !r.isInfinite, a.allSatisfy({ $0.isFinite && abs($0) <= 1_000_000 }),
              r.width >= 0, r.height >= 0 else { return nil }
        (x, y, width, height) = (a[0], a[1], a[2], a[3])
    }
}
struct E06R1TypedContext: Codable, Equatable {
    let readerGlobal: E06R1TypedRect?
    // These are actual typed reader lifecycle flags, not effective occlusion.
    let active, idle, closing, tools, noteBlocked, notePresented, lamp, lampOpening: Bool
    let historical, failed, leasePresent, progressPresent: Bool
    let requestedParagraph: Int?
    let viewportWidth, viewportHeight: Double
    let foldInset: Double
    let revision: Int
}
struct E06R1TypedRow: Codable, Equatable {
    let paragraph: Int
    let truncated: Bool
    let originX, originY: Double
    let lineRects, runRects: [E06R1TypedRect]
    let slices: Int
}
struct E06R1TypedSample: Codable, Equatable {
    let context: E06R1TypedContext
    let observerGlobal: E06R1TypedRect?
    let rows: [E06R1TypedRow]
    let issues: [String]
}
private struct E06R1TypedEvent: Codable {
    let sequence: Int
    let uptime, epoch: Double
    let type: String
    let sample: E06R1TypedSample?
    let oldPhase, newPhase: String?
    let offsetX, offsetY: Double?
}
private struct E06R1TypedReport: Codable {
    let schema, nonce, fixture: String
    let pid: Int32
    let capped: Bool
    let completedOnDisappear: Bool
    let events: [E06R1TypedEvent]
}
@MainActor enum E06R1TypedLayoutProbe {
    // Only pre-existing exact generated valid.epub; never a user-owned other book.
    static let fixture = "f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e"
    private static let prefix = "-e06TypedLayoutObserve="
    private static let nonce: String? = {
        let args = ProcessInfo.processInfo.arguments.filter { $0.hasPrefix(prefix) }
        guard args.count == 1 else { return nil }
        let value = String(args[0].dropFirst(prefix.count))
        guard let u = UUID(uuidString: value), u.uuidString.lowercased() == value else { return nil }
        return value
    }()
    private static var events: [E06R1TypedEvent] = []
    private static var capped = false
    private static var finished = false
    private static let maxEvents = 96
    private static let maxReportBytes = 2 << 20

    static func enabled(digest: String, count: Int) -> Bool {
        nonce != nil && digest.utf8.elementsEqual(fixture.utf8) && count == 7 && !finished
    }
    static func text(_ value: String, paragraph: Int, enabled: Bool) -> Text {
        let original = Text(value)
        // Exact Text initializer/style remain the normal reading path.
        return enabled ? original.customAttribute(E06R1TypedParagraphTag(paragraph: paragraph)) : original
    }

    static func sample(_ layouts: [Text.LayoutKey.AnchoredLayout], proxy: GeometryProxy,
                       context: E06R1TypedContext) -> E06R1TypedSample {
        var rows: [E06R1TypedRow] = [], issues: [String] = []
        var seen = Set<Int>()
        let frame = E06R1TypedRect(proxy.frame(in: .global))
        guard layouts.count <= 64 else {
            return E06R1TypedSample(context: context, observerGlobal: frame, rows: [], issues: ["layout-cap"])
        }
        if frame == nil || context.readerGlobal == nil { issues.append("invalid-viewport") }
        if ![context.viewportWidth, context.viewportHeight, context.foldInset].allSatisfy({ $0.isFinite && abs($0) <= 1_000_000 }) {
            issues.append("invalid-context")
        }
        for anchored in layouts {
            let layout = anchored.layout
            let origin = proxy[anchored.origin]
            var tags = Set<Int>(), missing = false
            var lineRects: [E06R1TypedRect] = [], runRects: [E06R1TypedRect] = []
            var slices = 0, invalid = false
            // A layout may belong to a non-paragraph Text. Do not match by
            // order, opaque CharacterIndex, or source string.
            if layout.count > 128 { issues.append("line-cap"); continue }
            for line in layout {
                if let bounds = E06R1TypedRect(line.typographicBounds.rect.offsetBy(dx: origin.x, dy: origin.y)) {
                    lineRects.append(bounds)
                } else { invalid = true }
                if line.count > 128 { invalid = true; break }
                for run in line {
                    if let tag = run[E06R1TypedParagraphTag.self] { tags.insert(tag.paragraph) }
                    else { missing = true }
                    if let bounds = E06R1TypedRect(run.typographicBounds.rect.offsetBy(dx: origin.x, dy: origin.y)) {
                        runRects.append(bounds)
                    } else { invalid = true }
                    if run.count > 2048 || slices > 2048 - run.count || runRects.count > 512 {
                        invalid = true; break
                    }
                    slices += run.count
                }
                if invalid { break }
            }
            guard !tags.isEmpty else { continue }
            guard tags.count == 1, let id = tags.first, (0..<7).contains(id),
                  seen.insert(id).inserted, !missing, !invalid,
                  origin.x.isFinite, origin.y.isFinite,
                  abs(origin.x) <= 1_000_000, abs(origin.y) <= 1_000_000,
                  !lineRects.isEmpty, !runRects.isEmpty, slices > 0 else {
                issues.append("invalid-tagged-layout"); continue
            }
            rows.append(E06R1TypedRow(paragraph: id, truncated: layout.isTruncated,
                                 originX: Double(origin.x), originY: Double(origin.y),
                                 lineRects: lineRects, runRects: runRects, slices: slices))
        }
        if rows.isEmpty { issues.append("no-tagged-layout") }
        return E06R1TypedSample(context: context, observerGlobal: frame,
                           rows: rows.sorted { $0.paragraph < $1.paragraph }, issues: issues.sorted())
    }

    private static func push(type: String, sample: E06R1TypedSample? = nil,
                             old: String? = nil, new: String? = nil, offset: CGPoint? = nil) {
        guard nonce != nil, !finished, !capped else { return }
        guard events.count < maxEvents else { capped = true; return }
        let validOffset = offset.map { $0.x.isFinite && $0.y.isFinite && abs($0.x) <= 1_000_000 && abs($0.y) <= 1_000_000 } ?? true
        events.append(E06R1TypedEvent(sequence: events.count, uptime: ProcessInfo.processInfo.systemUptime,
                                epoch: Date().timeIntervalSince1970, type: validOffset ? type : "invalid-scroll-offset",
                                sample: sample, oldPhase: old, newPhase: new,
                                offsetX: validOffset ? offset.map { Double($0.x) } : nil,
                                offsetY: validOffset ? offset.map { Double($0.y) } : nil))
    }
    static func receive(_ sample: E06R1TypedSample) { push(type: "layout", sample: sample) }
    private static func phase(_ value: ScrollPhase) -> String {
        switch value {
        case .idle: return "idle"
        case .tracking: return "tracking"
        case .interacting: return "interacting"
        case .decelerating: return "decelerating"
        case .animating: return "animating"
        @unknown default: return "unknown"
        }
    }
    static func scroll(old: ScrollPhase, new: ScrollPhase, offset: CGPoint, enabled: Bool) {
        guard enabled else { return }
        push(type: "scroll", old: phase(old), new: phase(new), offset: offset)
    }
    static func finish(enabled: Bool) {
        guard enabled, !finished, let nonce else { return }
        finished = true
        let report = E06R1TypedReport(schema: "E06-R1-TYPED-LAYOUT-OBSERVATION-1", nonce: nonce,
                                 fixture: fixture, pid: ProcessInfo.processInfo.processIdentifier,
                                 capped: capped, completedOnDisappear: true, events: events)
        let coder = JSONEncoder(); coder.outputFormatting = [.sortedKeys]
        guard let data = try? coder.encode(report), data.count <= maxReportBytes else { return }
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("e06-r1-typed-" + nonce + ".json")
        // One private bounded write on actual disappearance; no per-frame I/O.
        // Existing file or process death never synthesizes a positive report.
        try? data.write(to: file, options: .withoutOverwriting)
    }
}

/// Isolated diagnostic modifier: no drawing, hit region, controls or source
/// admission. onChange receives the actual immutable resolved layout snapshot.
struct E06R1TypedLayoutModifier: ViewModifier {
    let enabled: Bool
    let context: E06R1TypedContext
    @ViewBuilder func body(content: Content) -> some View {
        if enabled {
            content.overlayPreferenceValue(Text.LayoutKey.self) { layouts in
                GeometryReader { proxy in
                    let value = E06R1TypedLayoutProbe.sample(layouts, proxy: proxy, context: context)
                    Color.clear.onChange(of: value, initial: true) { _, current in
                        E06R1TypedLayoutProbe.receive(current)
                    }
                }
                .allowsHitTesting(false)
                .accessibilityHidden(true)
            }
            .onDisappear { E06R1TypedLayoutProbe.finish(enabled: enabled) }
        } else {
            content
        }
    }
}
#endif
