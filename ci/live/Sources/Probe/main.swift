import Foundation
import LiveCheck
try await Check.run(root: URL(fileURLWithPath: FileManager.default.currentDirectoryPath))
