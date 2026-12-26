import SwiftUI
import UIKit
import UniformTypeIdentifiers

// Two independent files, via the real export picker only. No shared container.
private let names = ["HarborMixed", "Harbor-text"]

@main
struct Courier: App {
    var body: some Scene { WindowGroup { ExportView() } }
}

private struct Operation: Identifiable {
    let id = UUID()
    let source: URL
    let name: String
}

private struct ExportView: View {
    @State private var operation: Operation?
    @State private var status = "ready"
    @State private var saved: Set<String> = []

    var body: some View {
        VStack(spacing: 30) {
            Text(status).accessibilityIdentifier("courier-status")
            ForEach(names, id: \.self) { name in
                Button("存储 " + name + " 到文件") {
                    let dest = FileManager.default.temporaryDirectory.appendingPathComponent(name + ".pdf")
                    do {
                        guard let url = Bundle.main.url(forResource: name, withExtension: "pdf") else {
                            status = "missing-fixture"; return
                        }
                        let data = try Data(contentsOf: url)
                        guard !data.isEmpty else { status = "missing-fixture"; return }
                        try data.write(to: dest, options: .atomic)
                        operation = Operation(source: dest, name: name)
                    } catch { status = "write-failed" }
                }
                .accessibilityIdentifier("courier-export-" + name)
                .disabled(saved.contains(name) || operation != nil)
            }
        }
        .sheet(item: $operation) { op in
            SystemPicker(source: op.source) { result in
                if result { saved.insert(op.name); status = "saved-" + op.name }
                else { status = "export-failed-" + op.name }
                operation = nil
            }
        }
    }
}

private struct SystemPicker: UIViewControllerRepresentable {
    let source: URL
    let finish: (Bool) -> Void

    func makeCoordinator() -> Delegate { Delegate(self) }
    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let picker = UIDocumentPickerViewController(forExporting: [source], asCopy: true)
        picker.delegate = context.coordinator
        return picker
    }
    func updateUIViewController(_ picker: UIDocumentPickerViewController, context: Context) {}

    @MainActor final class Delegate: NSObject, UIDocumentPickerDelegate {
        let parent: SystemPicker
        init(_ parent: SystemPicker) { self.parent = parent }
        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { parent.finish(false) }
        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            guard urls.count == 1, let url = urls.first, url.isFileURL,
                  url.lastPathComponent == parent.source.lastPathComponent else { parent.finish(false); return }
            parent.finish(url.standardizedFileURL != parent.source.standardizedFileURL)
        }
    }
}
