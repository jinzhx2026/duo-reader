import SwiftUI
import Foundation

// Separate synthetic transport diagnostic only. No product, Files, source
// documents, persistence, networking, audio, Metal renderer or user data.
@main struct RecorderTransportApp: App {
    var body: some Scene { WindowGroup { TransportSurface() } }
}

struct TransportSurface: View {
    @State private var phase = "static-a"
    @State private var right = false
    var body: some View {
        VStack(spacing: 28) {
            Text("RECORDER TRANSPORT CONTROL")
                .font(.headline).accessibilityHidden(true)
            Text(phase).font(.title.monospaced())
                .accessibilityIdentifier("transport-phase")
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    Rectangle().fill(Color.white)
                    Rectangle().fill(Color.blue)
                        .frame(width: 50, height: 110)
                        .offset(x: right ? max(0, geometry.size.width - 50) : 0)
                }
                .clipped().border(Color.black, width: 2)
            }
            .frame(height: 160).accessibilityHidden(true)
            Button("Motion A") { animate(from: "static-a", moving: "moving-a", to: "static-b", rightward: true) }
                .accessibilityIdentifier("transport-motion-a")
                .disabled(phase != "static-a")
            Button("Motion B") { animate(from: "static-b", moving: "moving-b", to: "static-c", rightward: false) }
                .accessibilityIdentifier("transport-motion-b")
                .disabled(phase != "static-b")
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(white: 0.91))
        .environment(\.colorScheme, .light)
        .preferredColorScheme(.light)
    }
    private func animate(from: String, moving: String, to: String, rightward: Bool) {
        guard phase == from else { return }
        guard mark(moving + "-start") else { phase = "diagnostic-log-error"; return }
        phase = moving
        // The two 10-second real UI animations exist ONLY on the diagnostic
        // surface. No synthetic media frames or product acceptance timing.
        withAnimation(.linear(duration: 10), completionCriteria: .removed) {
            right = rightward
        } completion: {
            phase = mark(moving + "-removed") ? to : "diagnostic-log-error"
        }
    }
    private func mark(_ event: String) -> Bool {
        // Four append-only numeric events from this synthetic app only. The
        // host reads the exact current app container before cleanup.
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("transport-motion.jsonl")
        let row: [String: Any] = ["event": event, "epoch": Date().timeIntervalSince1970,
                                  "uptime": ProcessInfo.processInfo.systemUptime]
        do {
            var bytes = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
            bytes.append(10)
            if !FileManager.default.fileExists(atPath: url.path) {
                guard FileManager.default.createFile(atPath: url.path, contents: nil) else { return false }
            }
            let handle = try FileHandle(forWritingTo: url)
            defer { try? handle.close() }
            guard try handle.seekToEnd() < 4096 else { return false }
            try handle.write(contentsOf: bytes)
            try handle.synchronize()
            return true
        } catch { return false }
    }
}
