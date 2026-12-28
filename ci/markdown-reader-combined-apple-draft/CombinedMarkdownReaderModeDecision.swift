import Foundation

enum MarkdownReaderModeDecision {
    struct Selection {
        let content: MarkdownPreview.ViewData
        let key: String
        let adaptive: Bool
    }
    static func preferenceKey(_ id: String) -> String {
        "owned." + id + ".md-adaptive-v1"
    }
    // Loads return a view only. They have no preference-write result.
    static func initial(bytes: Data, completedID: String, activeID: String,
                        cancelled: Bool, preference: Bool?) throws -> MarkdownPreview.ViewData? {
        guard !cancelled, completedID == activeID else { return nil }
        let source = try MarkdownPreview.prepare(bytes, mode: .source)
        guard preference == true else { return source }
        return (try? MarkdownPreview.prepare(bytes, mode: .adaptive)) ?? source
    }
    // A caller gets a preference effect only for a successful explicit selection.
    static func choose(_ mode: MarkdownPreview.Mode, bytes: Data?, loadedID: String?,
                       activeID: String, cancelled: Bool) throws -> Selection? {
        guard !cancelled, loadedID == activeID, let bytes else { return nil }
        let content = try MarkdownPreview.prepare(bytes, mode: mode)
        return Selection(content: content, key: preferenceKey(activeID), adaptive: mode == .adaptive)
    }
}

/// A new value for each load, even on A → B → A in the same retained view.
struct MarkdownReaderRequest: Equatable {
    let bookID: String
    let token: UUID

    static func admits(_ candidate: Self?, current: Self?, activeID: String, cancelled: Bool) -> Bool {
        guard !cancelled, let candidate else { return false }
        return candidate.bookID == activeID && candidate == current
    }
}
