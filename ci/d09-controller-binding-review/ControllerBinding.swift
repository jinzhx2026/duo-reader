import Foundation

// Inert test-only structural guard. Neither possession of a token nor an
// accepted diagnostic row authenticates a native event to a host.
@MainActor
final class D09ControllerBinding {
    enum Kind: Equatable { case selected, cancelled }
    struct Row: Equatable {
        let presentation: UUID
        let ordinal: Int
        let kind: Kind
    }
    enum Outcome: Equatable { case blocked, observed(Row) }

    private struct Binding {
        weak var controller: AnyObject?
        let presentation: UUID
    }
    private var binding: Binding?
    private var seen: Set<UUID> = []
    private var ordinal = 0
    private var failed = false

    @discardableResult
    func bind(controller: AnyObject, presentation: UUID) -> Bool {
        guard !failed, binding == nil, seen.count < 3,
              seen.insert(presentation).inserted else {
            failed = true
            return false
        }
        binding = Binding(controller: controller, presentation: presentation)
        return true
    }

    func observe(controller: AnyObject, presentation: UUID,
                 kind: Kind, completionAvailable: Bool) -> Outcome {
        let expected: [Kind] = [.selected, .cancelled, .cancelled]
        guard !failed, ordinal < expected.count,
              let active = binding, let original = active.controller,
              original === controller, active.presentation == presentation,
              completionAvailable, kind == expected[ordinal] else {
            failed = true
            return .blocked
        }
        binding = nil
        ordinal += 1
        return .observed(Row(presentation: presentation, ordinal: ordinal, kind: kind))
    }

    // Invoke only when the independent host has reconciled terminal evidence.
    var structuralPrefixComplete: Bool {
        !failed && binding == nil && ordinal == 3 && seen.count == 3
    }
}
