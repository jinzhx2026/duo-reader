import Foundation

@main struct PaperHintChecks {
    static func main() {
        for introduced in [false, true] {
            for seen in [false, true] {
                precondition(PaperHintAdmission.canStart(introduced: introduced, seen: seen) == (!introduced && !seen))
            }
        }

        // Dedicated random test suite only; no actual app preferences changed.
        let suiteName = "duo.a02.hint.fixture." + UUID().uuidString
        guard let first = UserDefaults(suiteName: suiteName) else { fatalError("isolated preferences unavailable") }
        defer { first.removePersistentDomain(forName: suiteName) }
        let legacyKey = "reader.marginHint.v1"
        let seenKey = "reader.marginHintSeen.v1"
        precondition(PaperHintAdmission.canStart(introduced: first.bool(forKey: legacyKey), seen: first.bool(forKey: seenKey)))
        first.set(true, forKey: seenKey)
        // Deliberately leave legacy dismissal false, modeling a mounted hint
        // before timer completion. A new preference instance rejects repeat.
        guard let next = UserDefaults(suiteName: suiteName) else { fatalError("isolated preferences unavailable") }
        precondition(!next.bool(forKey: legacyKey) && next.bool(forKey: seenKey))
        precondition(!PaperHintAdmission.canStart(introduced: next.bool(forKey: legacyKey), seen: next.bool(forKey: seenKey)))
        next.removeObject(forKey: seenKey)
        next.set(true, forKey: legacyKey)
        precondition(!PaperHintAdmission.canStart(introduced: next.bool(forKey: legacyKey), seen: next.bool(forKey: seenKey)))
        print("A02_FIRST_HINT_ADMISSION_HOST_OK")
    }
}
