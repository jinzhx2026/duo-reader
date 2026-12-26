import SwiftUI

// Diagnostic copy only, in the historical isolated F04 fixture. Never add to production.
struct DecisionFileFaultControls: View {
    let store: CollectionStore
    @State private var prior: Data?
    @State private var broken: Data?

    private func damage(duplicate: Bool) {
        precondition(ProcessInfo.processInfo.arguments.contains("-f04DecisionFault"))
        let file = store.citationDecisionFile
        precondition(file.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
        precondition(prior == nil && broken == nil)
        let original = try! Data(contentsOf: file)
        let records = try! JSONSerialization.jsonObject(with: original) as! [[String: Any]]
        precondition(records.count == 1 && records[0]["display"] != nil)
        let damaged: Data
        if duplicate { damaged = try! JSONSerialization.data(withJSONObject: records + records) }
        else { damaged = Data("broken".utf8) }
        try! damaged.write(to: file, options: .atomic)
        precondition(try! Data(contentsOf: file) == damaged)
        prior = original
        broken = damaged
    }
    private func restore() {
        let file = store.citationDecisionFile
        precondition(file.deletingLastPathComponent().lastPathComponent == "IsolatedF04Invalid")
        let original = prior!, damaged = broken!
        // Prove the real product did not overwrite corrupt state on failed undo.
        precondition(try! Data(contentsOf: file) == damaged)
        try! original.write(to: file, options: .atomic)
        precondition(try! Data(contentsOf: file) == original)
        prior = nil; broken = nil
    }
    var body: some View {
        HStack {
            if prior != nil {
                Button("还原决定", action: restore).accessibilityIdentifier("fixture-decision-restore")
            } else {
                Button("损坏决定") { damage(duplicate: false) }.accessibilityIdentifier("fixture-decision-malformed")
                Button("重复决定") { damage(duplicate: true) }.accessibilityIdentifier("fixture-decision-duplicate")
            }
        }.buttonStyle(.bordered).font(.caption).padding(4).background(.regularMaterial)
    }
}
