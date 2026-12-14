import SwiftUI

/// Drive the same animation with elapsed time or named simulator samples.
/// Samples check geometry and sequencing only. Live tests measure gestures.
struct DemoTimeline<Content: View>: View {
    @ViewBuilder let content: (TimeInterval) -> Content
    @State private var start = Date()
    @State private var sample: TimeInterval = 0

    var body: some View {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-sampleClock") {
            content(sample)
                .task { await receiveSamples() }
        } else {
            live
        }
        #else
        live
        #endif
    }

    private var live: some View {
        TimelineView(.animation) { tick in
            content(max(0, tick.date.timeIntervalSince(start)))
        }
    }

    #if targetEnvironment(simulator)
    @MainActor
    private func receiveSamples() async {
        let tmp = FileManager.default.temporaryDirectory
        let request = tmp.appendingPathComponent("sample-time")
        let ready = tmp.appendingPathComponent("sample-ready")
        var previous: String?
        while !Task.isCancelled {
            if let raw = try? String(contentsOf: request, encoding: .utf8),
               raw != previous, let value = Double(raw), value.isFinite, value >= 0 {
                previous = raw
                sample = value
                // Allow the render transaction to run before simctl reads the display.
                do { try await Task.sleep(for: .milliseconds(400)) } catch { return }
                try? raw.write(to: ready, atomically: true, encoding: .utf8)
            }
            do { try await Task.sleep(for: .milliseconds(80)) } catch { return }
        }
    }
    #endif
}
