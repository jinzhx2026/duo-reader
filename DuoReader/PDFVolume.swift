import SwiftUI
import Combine
import CoreGraphics
import PDFKit
import CryptoKit

// The catalog owns a byte-for-byte copy. Neither reader mode writes a PDF.
enum VolumePDF {
    enum Failure: Error { case protectedDocument, malformed, changed }

    static func checked(_ bytes: Data) throws -> PDFDocument {
        guard !bytes.isEmpty, bytes.count <= 128 << 20,
              bytes.prefix(1024).range(of: Data("%PDF-".utf8)) != nil,
              let pdf = PDFDocument(data: bytes) else { throw Failure.malformed }
        guard !pdf.isEncrypted, !pdf.isLocked else { throw Failure.protectedDocument }
        guard pdf.pageCount > 0, pdf.page(at: 0) != nil else { throw Failure.malformed }
        return pdf
    }

    static func read(_ url: URL, id: String) throws -> Data {
        let info = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true, let size = info.fileSize,
              size > 0, size <= 128 << 20 else { throw Failure.malformed }
        let data = try Data(contentsOf: url)
        guard data.count == size,
              SHA256.hash(data: data).map({ String(format: "%02x", $0) }).joined() == id
        else { throw Failure.changed }
        return data
    }

    // Never infer text from a rendered image. Require text-showing operators
    // in the original page stream before asking PDFKit for searchable text.
    // Nested form-only pages deliberately fall back to the original.
    private static func showsText(_ page: CGPDFPage) -> Bool {
        guard let table = CGPDFOperatorTableCreate() else { return false }
        defer { CGPDFOperatorTableRelease(table) }
        let found: CGPDFOperatorCallback = { _, info in
            info?.assumingMemoryBound(to: Bool.self).pointee = true
        }
        for op in ["Tj", "TJ", "'", "\""] {
            op.withCString { CGPDFOperatorTableSetCallback(table, $0, found) }
        }
        let stream = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(stream) }
        var present = false
        let scanned = withUnsafeMutablePointer(to: &present) { ptr -> Bool in
            let scanner = CGPDFScannerCreate(stream, table, UnsafeMutableRawPointer(ptr))
            defer { CGPDFScannerRelease(scanner) }
            return CGPDFScannerScan(scanner)
        }
        return scanned && present
    }

    static func blocks(_ pdf: PDFDocument, page index: Int) -> [String] {
        guard pdf.allowsCopying, let page = pdf.page(at: index), let ref = page.pageRef,
              showsText(ref), let raw = page.string, raw.utf16.count <= 80_000,
              !raw.unicodeScalars.contains(where: {
                  $0.value == 0xFFFD || $0.value == 0xFFFC || $0.properties.generalCategory == .privateUse ||
                  (CharacterSet.controlCharacters.contains($0) && !CharacterSet.whitespacesAndNewlines.contains($0))
              }) else { return [] }
        let lines = raw.components(separatedBy: .newlines).map {
            $0.trimmingCharacters(in: .whitespaces)
        }.filter { !$0.isEmpty }
        // Avoid enabling reflow on a page with only a folio or a short watermark.
        let letters = lines.map { $0.unicodeScalars.filter { CharacterSet.letters.contains($0) }.count }
        let distinct = Set(raw.unicodeScalars.filter { CharacterSet.letters.contains($0) })
        guard distinct.count >= 6, letters.reduce(0, +) >= 32, (letters.max() ?? 0) >= 12 else { return [] }
        return lines
    }
}

private struct PDFOriginal: UIViewRepresentable {
    let pdf: PDFDocument
    let index: Int
    func makeUIView(context: Context) -> PDFView {
        let view = PDFView()
        view.displayMode = .singlePage
        view.displayBox = .cropBox
        view.autoScales = true
        view.document = pdf
        if let page = pdf.page(at: index) { view.go(to: page) }
        view.accessibilityIdentifier = "pdf-original"
        return view
    }
    func updateUIView(_ view: PDFView, context: Context) {
        if let page = pdf.page(at: index), view.currentPage !== page { view.go(to: page) }
    }
}

struct PDFVolume: View {
    let volume: OwnedVolume
    let insets: EdgeInsets
    let close: () -> Void

    @EnvironmentObject private var store: CollectionStore
    @State private var document: PDFDocument?
    @State private var error: String?
    @State private var anchor = Anchor()
    @State private var lines: [String] = []
    private struct Anchor: Codable, Equatable {
        var page = 0
        var reflow = false
        var line: Int?
        var points = 20
    }
    private var key: String { volume.storageKey + ".pdf-v1" }
    private var flowing: Bool { anchor.reflow && !lines.isEmpty }

    private func select(_ page: Int, in pdf: PDFDocument) {
        guard (0..<pdf.pageCount).contains(page) else { return }
        if page != anchor.page { anchor.line = nil }
        anchor.page = page
        lines = VolumePDF.blocks(pdf, page: page)
        if let line = anchor.line, !lines.indices.contains(line) { anchor.line = nil }
        var record = ReadingRecord.load(key: volume.storageKey, count: pdf.pageCount, store: .standard)
        record.page = page
        record.visit(ReadingWindow(count: pdf.pageCount, spread: false, anchor: page))
        record.save(key: volume.storageKey, store: .standard)
        save()
    }

    private func save() {
        guard document != nil, let data = try? JSONEncoder().encode(anchor) else { return }
        UserDefaults.standard.set(data, forKey: key)
    }

    private func load() async {
        do {
            let url = store.url(volume)
            let digest = volume.id
            let data = try await Task.detached(priority: .userInitiated) {
                try VolumePDF.read(url, id: digest)
            }.value
            try Task.checkCancellation()
            let pdf = try VolumePDF.checked(data)
            if let saved = UserDefaults.standard.data(forKey: key),
               let prior = try? JSONDecoder().decode(Anchor.self, from: saved) {
                anchor = prior
                anchor.points = min(34, max(16, anchor.points))
            }
            document = pdf
            select(min(max(0, anchor.page), pdf.pageCount - 1), in: pdf)
        } catch is CancellationError {
            return
        } catch VolumePDF.Failure.changed {
            error = "馆内文件已变化，请重新导入。"
        } catch {
            self.error = "无法打开这份 PDF，请检查文件是否损坏或受保护。"
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Button { save(); close() } label: {
                    Label("书架", systemImage: "chevron.backward").frame(minHeight: 44)
                }.accessibilityIdentifier("owned-close")
                Spacer()
                if document != nil {
                    Button("原版") { anchor.reflow = false }
                        .disabled(!anchor.reflow).accessibilityIdentifier("pdf-fixed")
                    Button("重排") { anchor.reflow = true }
                        .disabled(lines.isEmpty || flowing).accessibilityIdentifier("pdf-reflow")
                }
            }.buttonStyle(.bordered).padding(.horizontal, 12)
            if let pdf = document {
                if flowing {
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 12) {
                            ForEach(lines.indices, id: \.self) { i in
                                Text(lines[i]).font(.system(size: CGFloat(anchor.points), design: .serif))
                                    .lineSpacing(6).frame(maxWidth: .infinity, alignment: .leading)
                                    .accessibilityIdentifier("pdf-line-\(i)").id(i)
                            }
                        }.scrollTargetLayout().padding(20)
                    }
                    .scrollPosition(id: $anchor.line, anchor: .top)
                    .id(anchor.page)
                } else {
                    PDFOriginal(pdf: pdf, index: anchor.page)
                        .onReceive(NotificationCenter.default.publisher(for: .PDFViewPageChanged).receive(on: RunLoop.main)) { note in
                            guard let view = note.object as? PDFView, view.document === pdf,
                                  let current = view.currentPage else { return }
                            let target = pdf.index(for: current)
                            if target != anchor.page { select(target, in: pdf) }
                        }
                }
                if lines.isEmpty {
                    Text("本页无可靠文字层，仅可查看原版，未进行 OCR。")
                        .font(.footnote).padding(6).accessibilityIdentifier("pdf-original-only")
                } else if flowing {
                    HStack {
                        Text("仅重排文字，图表请看原版").font(.footnote)
                        Spacer()
                        Text("\(anchor.points) 磅")
                            .font(.subheadline).monospacedDigit()
                            .accessibilityIdentifier("pdf-size")
                        HStack(spacing: 0) {
                            Button { anchor.points = max(16, anchor.points - 2) } label: {
                                Image(systemName: "minus").frame(minWidth: 44, minHeight: 44)
                            }
                            .accessibilityLabel("减小字号").accessibilityIdentifier("pdf-decrease")
                            .disabled(anchor.points <= 16)
                            Divider().frame(height: 20)
                            Button { anchor.points = min(34, anchor.points + 2) } label: {
                                Image(systemName: "plus").frame(minWidth: 44, minHeight: 44)
                            }
                            .accessibilityLabel("增大字号").accessibilityIdentifier("pdf-increase")
                            .disabled(anchor.points >= 34)
                        }
                        .buttonStyle(.plain)
                        .background(.quaternary, in: Capsule())
                    }.padding(.horizontal, 12)
                }
                HStack {
                    Button("上一页") { select(anchor.page - 1, in: pdf) }
                        .disabled(anchor.page == 0).accessibilityIdentifier("pdf-back")
                    Spacer()
                    Text("第 \(anchor.page + 1) / \(pdf.pageCount) 页")
                        .monospacedDigit().accessibilityIdentifier("pdf-page")
                    Spacer()
                    Button("下一页") { select(anchor.page + 1, in: pdf) }
                        .disabled(anchor.page + 1 >= pdf.pageCount).accessibilityIdentifier("pdf-next")
                }.frame(minHeight: 48).padding(.horizontal, 20)
            } else if let error {
                ContentUnavailableView(error, systemImage: "doc.badge.ellipsis")
            } else {
                Spacer()
                ProgressView("正在校验原件")
                Spacer()
            }
        }
        .padding(insets)
        .background(Color(uiColor: .systemBackground))
        .task(id: volume.id) { await load() }
        .onChange(of: anchor) { save() }
    }
}
