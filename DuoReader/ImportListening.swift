import SwiftUI
import UniformTypeIdentifiers

// One per settings presentation. A picker or a phase change is not an exit.
final class ImportLifetime {
    @MainActor var ended = false
}

struct ImportListening: View {
    let profile: LampProfile
    @ObservedObject var voice: LampVoice
    let importLifetime: ImportLifetime
    let silence: () -> Void
    @State private var choosing = false
    @State private var pendingStart = false
    #if targetEnvironment(simulator)
    @State private var nextFixture = "epub"
    @State private var requestedAt: TimeInterval?
    @State private var firstRange: Int?
    #endif
    @State private var loading = false
    @State private var book: ImportedBook?
    @State private var error = ""
    @Environment(\.scenePhase) private var phase

    var body: some View {
        Button {
            silence()
            voice.prepare()
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("-importProof"),
               let url = Bundle.main.url(forResource: "ImportProof", withExtension: nextFixture) {
                nextFixture = "txt"
                load(url)
                return
            }
            #endif
            choosing = true
        } label: {
            Label(loading ? "正在读取正文…" : "导入并听书 · EPUB / TXT", systemImage: "headphones")
        }
        .disabled(loading)
        .accessibilityIdentifier("listen-file")
        .fileImporter(isPresented: $choosing, allowedContentTypes: [UTType(filenameExtension: "epub") ?? .data, .plainText]) {
            switch $0 {
            case .success(let url): load(url)
            case .failure: error = "读取失败，请重新选择文件"
            }
        }
        .sheet(isPresented: Binding(get: { book != nil }, set: { if !$0 { close() } })) {
            if let book {
                NavigationStack {
                    VStack(spacing: 16) {
                        Text("第 \(voice.index + 1) / \(book.paragraphs.count) 段")
                            .font(.subheadline.monospacedDigit()).foregroundStyle(.secondary)
                            .accessibilityIdentifier("import-position")
                        if !voice.systemVoiceName.isEmpty {
                            Text(voice.systemVoiceName).font(.caption).foregroundStyle(.secondary)
                                .accessibilityIdentifier("import-voice")
                                #if targetEnvironment(simulator)
                                .accessibilityValue(firstRange.map { "\($0) ms" } ?? "")
                                #endif
                        }
                        ScrollView {
                            Text(book.paragraphs[voice.index]).font(.title2).lineSpacing(9)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .accessibilityIdentifier("import-text")
                        }.id(voice.index)
                        Text(voice.notice == "本页已读完" ? "全书已读完" :
                             (voice.notice.isEmpty ? (voice.playing ? "正在朗读" : "已暂停") : voice.notice))
                            .font(.callout).accessibilityIdentifier("import-status")
                            #if targetEnvironment(simulator)
                            .accessibilityValue("synth=\(voice.ready) catalog=\(voice.choices?.count ?? -1)")
                            #endif
                        HStack(spacing: 34) {
                            Button { voice.move(to: voice.index - 1) } label: {
                                Image(systemName: "backward.end.fill").frame(width: 44, height: 44)
                            }.disabled(voice.index == 0).accessibilityLabel("上一段")
                            Button { toggle(book) } label: {
                                Image(systemName: voice.playing ? "pause.circle.fill" : "play.circle.fill")
                                    .font(.system(size: 58))
                            }.accessibilityLabel(voice.playing ? "暂停" : "播放").accessibilityIdentifier("import-play")
                            Button { voice.move(to: voice.index + 1) } label: {
                                Image(systemName: "forward.end.fill").frame(width: 44, height: 44)
                            }.disabled(voice.index + 1 >= book.paragraphs.count).accessibilityLabel("下一段")
                        }
                    }
                    .padding(24)
                    .navigationTitle(book.name).navigationBarTitleDisplayMode(.inline)
                    .toolbar { Button("完成") { close() }.accessibilityIdentifier("import-done") }
                }
                #if targetEnvironment(simulator)
                .onChange(of: voice.highlight) {
                    if voice.highlight != nil, let start = requestedAt {
                        firstRange = Int((ProcessInfo.processInfo.systemUptime - start) * 1000)
                        requestedAt = nil
                    }
                }
                #endif
                .onAppear { startWhenVisible(book) }
                .onChange(of: phase) { startWhenVisible(book) }
                .onDisappear { voice.stop() }
            }
        }
        .onChange(of: phase) { if phase == .background { voice.stop() } }
        if !error.isEmpty { Text(error).font(.caption).foregroundStyle(.secondary) }
    }

    private func startWhenVisible(_ document: ImportedBook) {
        guard pendingStart, phase == .active else { return }
        pendingStart = false
        // The preview remains available while the selected file is being parsed.
        // Cancel its request before the file reader activates the shared session.
        silence()
        toggle(document)
    }

    private func toggle(_ book: ImportedBook) {
        var system = profile
        if StudioEdition.isStudio(system.identifier) { system.identifier = "" }
        voice.toggle(book.paragraphs, profile: system, imported: true, language: book.language)
    }

    private func close() {
        voice.stop()
        pendingStart = false
        book = nil
    }

    private func load(_ url: URL) {
        #if targetEnvironment(simulator)
        requestedAt = ProcessInfo.processInfo.systemUptime
        firstRange = nil
        #endif
        let lifetime = importLifetime
        guard !lifetime.ended else { return }
        loading = true
        error = ""
        Task {
            defer { loading = false }
            do {
                let parsed = await Task.detached(priority: .userInitiated) { try ImportedBook.open(url) }.result
                guard !lifetime.ended else { return }
                let result = try parsed.get()
                voice.stop()
                voice.move(to: 0)
                pendingStart = true
                book = result
            } catch ImportedBook.Failure.tooLarge {
                self.error = "文件过大，请分卷导入"
            } catch ImportedBook.Failure.empty {
                self.error = "未找到可朗读正文，暂不支持纯图片书"
            } catch {
                self.error = "请使用未加密的标准 EPUB 或 UTF-8、UTF-16 文本"
            }
        }
    }
}
