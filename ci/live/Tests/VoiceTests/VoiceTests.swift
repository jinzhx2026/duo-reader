import XCTest
#if SWIFT_PACKAGE
import LiveCheck
#endif

final class VoiceTests: XCTestCase {
    func testOfflineBook() async throws {
        #if os(iOS) && !targetEnvironment(simulator)
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let fs = FileManager.default
        try fs.createDirectory(at: root.appendingPathComponent("audition"), withIntermediateDirectories: true)
        defer { try? fs.removeItem(at: root) }
        let inputs = try XCTUnwrap(Bundle(for: VoiceTests.self).url(forResource: "VoiceInputs", withExtension: nil))
        for component in ["models", "DuoReader"] {
            try fs.createSymbolicLink(at: root.appendingPathComponent(component),
                                      withDestinationURL: inputs.appendingPathComponent(component))
        }
        if fs.fileExists(atPath: inputs.appendingPathComponent("trial-mode").path) {
            try Data().write(to: root.appendingPathComponent("trial-mode"))
        }
        print("VOICE_ENV physical")
        #else
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { root.deleteLastPathComponent() }
        print("VOICE_ENV simulator-or-host")
        #endif
        try await Check.run(root: root)
        #if os(iOS) && !targetEnvironment(simulator)
        let results = root.appendingPathComponent("audition")
        for file in try fs.contentsOfDirectory(at: results, includingPropertiesForKeys: nil) {
            let attachment = XCTAttachment(contentsOfFile: file)
            attachment.lifetime = .keepAlways
            add(attachment)
        }
        #endif
    }
}
