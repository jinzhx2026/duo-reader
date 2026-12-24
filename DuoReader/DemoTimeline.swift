import SwiftUI
#if targetEnvironment(simulator)
import UIKit
#endif

/// Drive the same animation with elapsed time or named simulator samples.
/// Samples check geometry and sequencing only. Live tests measure gestures.
struct DemoTimeline<Content: View>: View {
    var protectOpeningTurn = false
    @ViewBuilder let content: (TimeInterval) -> Content
    @State private var openingClock = OpeningFrameClock()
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
            if protectOpeningTurn {
                let next = openingClock.at(tick.date)
                content(next.elapsed)
                    .onChange(of: tick.date, initial: true) { _, date in
                        openingClock = openingClock.at(date)
                    }
            } else {
                content(max(0, tick.date.timeIntervalSince(start)))
            }
        }
    }

    #if targetEnvironment(simulator)
    @MainActor
    private func receiveSamples() async {
        let tmp = FileManager.default.temporaryDirectory
        let request = tmp.appendingPathComponent("sample-time")
        let ready = tmp.appendingPathComponent("sample-ready")
        var previous: String?
        var confirmed: String?
        while !Task.isCancelled {
            if let raw = try? String(contentsOf: request, encoding: .utf8), raw != previous {
                if let value = Double(raw), value.isFinite, value >= 0 {
                    previous = raw
                    confirmed = nil
                    sample = value
                    // Allow the render transaction to run before simctl reads the display.
                    do { try await Task.sleep(for: .milliseconds(400)) } catch { return }
                    try? raw.write(to: ready, atomically: true, encoding: .utf8)
                } else if let previous, raw == "foreground:" + previous, confirmed != raw {
                    // Only the host can issue this request, after screenshot returns.
                    // Do not advance the clock or accept an inactive app's last frame.
                    let reply = UIApplication.shared.applicationState == .active
                        ? raw : "inactive:" + previous
                    do {
                        try reply.write(to: ready, atomically: true, encoding: .utf8)
                        confirmed = raw
                    } catch { /* Retry the reply, never the screenshot. */ }
                }
            }
            do { try await Task.sleep(for: .milliseconds(80)) } catch { return }
        }
    }
    #endif
}
