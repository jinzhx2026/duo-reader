import Foundation

enum BookInbox {
    static let types = ["org.idpf.epub-container", "public.plain-text"]
    static var folder: URL? {
        FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: "group.com.jin.duoreader")?
            .appendingPathComponent("BookInbox", isDirectory: true)
    }

    // Copy while the provider's temporary URL is still valid. Publish only complete files.
    static func stage(_ source: URL, into folder: URL, fallback: String? = nil) throws -> URL {
        let ext = source.pathExtension.isEmpty ? (fallback ?? "") : source.pathExtension.lowercased()
        guard source.isFileURL, ["txt", "epub", "pdf", "docx"].contains(ext) else { throw CocoaError(.fileReadUnsupportedScheme) }
        let scope = source.startAccessingSecurityScopedResource()
        defer { if scope { source.stopAccessingSecurityScopedResource() } }
        let values = try source.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
        guard values.isRegularFile == true, values.isSymbolicLink != true,
              let size = values.fileSize, size > 0, size <= (["epub", "pdf"].contains(ext) ? 128 : 8) << 20
        else { throw CocoaError(.fileReadTooLarge) }
        let fm = FileManager.default
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)
        let id = UUID().uuidString
        let temp = folder.appendingPathComponent("." + id)
        defer { try? fm.removeItem(at: temp) }
        let name = String(source.deletingPathExtension().lastPathComponent.prefix(42))
        let dest = folder.appendingPathComponent(id + "-" + name).appendingPathExtension(ext)
        try fm.copyItem(at: source, to: temp)
        if ext == "docx" {
            let copy = try temp.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
            guard copy.isRegularFile == true, copy.isSymbolicLink != true, copy.fileSize == size,
                  fm.contentsEqual(atPath: source.path, andPath: temp.path) else {
                throw CocoaError(.fileReadCorruptFile)
            }
        }
        try fm.moveItem(at: temp, to: dest)
        return dest
    }
}
