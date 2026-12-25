import SwiftUI
import UIKit
import UniformTypeIdentifiers

// No shared containers, Files-visible Documents, app groups or URL forwarding.
private let payload = Data("落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".utf8)
private let filename = "OrbitHarbor.txt"

@main
struct Courier: App {
    var body: some Scene { WindowGroup { ExportView() } }
}

private struct Operation: Identifiable {
    let id = UUID()
    let source: URL? // nil presents a fresh import picker
}

private struct ExportView: View {
    @State private var operation: Operation?
    @State private var status = "ready"

    var body: some View {
        VStack(spacing: 30) {
            Text(status).accessibilityIdentifier("courier-status")
            Button("存储到文件") {
                let url = FileManager.default.temporaryDirectory.appendingPathComponent(filename)
                do {
                    try payload.write(to: url, options: .atomic)
                    operation = Operation(source: url)
                } catch { status = "write-failed" }
            }.accessibilityIdentifier("courier-export").disabled(status != "ready")
            Button("从文件核对原文") {
                operation = Operation(source: nil)
            }.accessibilityIdentifier("courier-check").disabled(status != "saved")
        }.sheet(item: $operation) { op in
            SystemPicker(source: op.source) { result in
                status = result
                operation = nil
            }
        }
    }
}

private struct SystemPicker: UIViewControllerRepresentable {
    let source: URL?
    let finish: (String) -> Void

    func makeCoordinator() -> Delegate { Delegate(self) }
    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let picker: UIDocumentPickerViewController
        if let source {
            picker = UIDocumentPickerViewController(forExporting: [source], asCopy: true)
        } else {
            picker = UIDocumentPickerViewController(forOpeningContentTypes: [.plainText], asCopy: true)
        }
        picker.delegate = context.coordinator
        return picker
    }
    func updateUIViewController(_ picker: UIDocumentPickerViewController, context: Context) {}

    @MainActor final class Delegate: NSObject, UIDocumentPickerDelegate {
        let parent: SystemPicker
        init(_ parent: SystemPicker) { self.parent = parent }
        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
            parent.finish("cancelled")
        }
        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            guard urls.count == 1, let url = urls.first, url.isFileURL,
                  url.lastPathComponent == filename else { parent.finish("wrong-selection"); return }
            if let source = parent.source {
                parent.finish(url.standardizedFileURL != source.standardizedFileURL ? "saved" : "not-exported")
                return
            }
            let scope = url.startAccessingSecurityScopedResource()
            defer { if scope { url.stopAccessingSecurityScopedResource() } }
            parent.finish((try? Data(contentsOf: url)) == payload ? "bytes-confirmed" : "mismatch")
        }
    }
}
