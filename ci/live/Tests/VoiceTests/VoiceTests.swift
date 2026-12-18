import XCTest
import LiveCheck

final class VoiceTests: XCTestCase {
    func testOfflineBook() async throws {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { root.deleteLastPathComponent() }
        print("Testing reader from", root.path)
        try await Check.run(root: root)
    }
}
