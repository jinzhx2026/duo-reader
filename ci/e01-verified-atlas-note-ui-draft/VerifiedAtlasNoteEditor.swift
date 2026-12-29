import SwiftUI

/// Dormant presentation contract for the direct VERIFIED imported-note editor.
/// Its caller must hold the opaque source/record ticket; displayed strings are
/// never sent back as proof. No existing ReadingNote or caller is changed.
@MainActor
struct VerifiedAtlasNoteEditor: View {
    enum Intent: Equatable {
        case save(text: String, important: Bool)
        case delete
    }

    enum Rejection: Equatable {
        case unavailable
        case conflict
        case persistence
    }

    enum Outcome: Equatable {
        // The mutation committed AND the authoritative bundle was reloaded.
        // This must also be returned if cancellation arrived after commit.
        case committed
        // The store guarantees no mutation occurred for this submission.
        case cancelledBeforeCommit
        // Rejection guarantees no write; uncertain persistence uses reconciliationRequired.
        case rejected(Rejection)
        // The write may have occurred; never describe this as no change.
        // Caller must reload authoritative state before accepting a new write.
        case reconciliationRequired
    }

    typealias Submit = @MainActor (Intent) async -> Outcome

    let bookTitle: String
    let paragraph: Int
    let fullRow: String
    let subject: String?
    let existing: Bool
    let submit: Submit
    let onClose: (() -> Void)?

    @State private var text: String
    @State private var important: Bool
    @State private var confirmRemoval = false
    @State private var confirmDiscard = false
    @State private var pending: Task<Void, Never>?
    @State private var cancellationRequested = false
    @State private var message: String?
    @State private var requiresRevalidation = false
    @State private var visible = false
    @Environment(\.dismiss) private var dismiss

    init(bookTitle: String, paragraph: Int, fullRow: String, subject: String?,
         initial: ReadingAnnotation?,
         onClose: (() -> Void)? = nil, submit: @escaping Submit) {
        self.bookTitle = bookTitle
        self.paragraph = paragraph
        self.fullRow = fullRow
        self.subject = subject
        self.existing = initial != nil
        self.onClose = onClose
        self.submit = submit
        _text = State(initialValue: initial?.text ?? "")
        _important = State(initialValue: initial?.important ?? false)
    }

    private var canWrite: Bool { pending == nil && !requiresRevalidation }
    private var validSave: Bool {
        important || !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    private func finish() {
        if let onClose { onClose() } else { dismiss() }
    }

    private func cancelOrLeave() {
        if let pending {
            guard !cancellationRequested else { return }
            cancellationRequested = true
            pending.cancel()
        } else if requiresRevalidation {
            confirmDiscard = true
        } else {
            finish()
        }
    }

    private func start(_ intent: Intent) {
        guard visible, canWrite else { return }
        switch intent {
        case .save(let draft, let starred):
            guard starred || !draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        case .delete:
            guard existing else { return }
        }
        message = nil
        cancellationRequested = false
        pending = Task { @MainActor in
            let outcome = await submit(intent)
            // Do not use Task.isCancelled as an outcome: a post-commit
            // cancellation must not turn a committed mutation into a failure.
            pending = nil
            cancellationRequested = false
            switch outcome {
            case .committed:
                if visible { finish() }
            case .cancelledBeforeCommit:
                // The same ticket is never resubmitted, even after cancellation.
                requiresRevalidation = true
                message = "本次操作在写入前取消。草稿保留；请先重新核对原件再编辑。"
            case .rejected(let reason):
                requiresRevalidation = true
                switch reason {
                case .unavailable:
                    message = "原件或出处已不可核对。草稿保留，尚未写入。"
                case .conflict:
                    message = "笔记或书籍已变动。草稿保留，尚未写入。"
                case .persistence:
                    message = "无法保存本机记录。草稿保留，尚未写入。"
                }
            case .reconciliationRequired:
                requiresRevalidation = true
                message = "写入结果待核对。草稿保留，请重新打开后查看实际记录。"
            }
        }
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text("《\(bookTitle)》 · 第 \(paragraph + 1) 段")
                        .font(.subheadline).foregroundStyle(AtlasInk.ice)
                        .accessibilityIdentifier("verified-note-heading")
                    if let subject {
                        Text("主题：\(subject)").font(.caption).foregroundStyle(AtlasInk.ice)
                    }
                    // Display the full immutable row, not a selected topic sentence.
                    Text(fullRow).font(.system(.body, design: .serif))
                        .foregroundStyle(AtlasInk.silver)
                        .fixedSize(horizontal: false, vertical: true)
                        .textSelection(.enabled)
                        .accessibilityIdentifier("verified-note-full-row")
                    Button {
                        important.toggle()
                    } label: {
                        Label(important ? "已标为重点" : "标为重点", systemImage: important ? "star.fill" : "star")
                            .foregroundStyle(AtlasInk.gold)
                            .frame(minHeight: 44)
                    }
                    .disabled(!canWrite)
                    .accessibilityIdentifier("verified-note-priority")
                    TextEditor(text: $text)
                        .scrollContentBackground(.hidden)
                        .foregroundStyle(.white)
                        .frame(minHeight: 155)
                        .padding(10)
                        .background(.white.opacity(0.07), in: RoundedRectangle(cornerRadius: 15))
                        .accessibilityLabel("笔记内容")
                        .accessibilityIdentifier("verified-note-text")
                        .disabled(pending != nil)
                        .onChange(of: text) { if text.count > 800 { text = String(text.prefix(800)) } }
                    HStack {
                        if existing {
                            Button("删除笔记", role: .destructive) { confirmRemoval = true }
                                .disabled(!canWrite)
                                .accessibilityIdentifier("verified-note-delete")
                        }
                        Spacer()
                        Text("\(text.count) / 800").monospacedDigit()
                    }
                    .font(.caption).foregroundStyle(AtlasInk.silver)
                    if pending != nil {
                        ProgressView(cancellationRequested ? "正在核对取消结果" : "正在核对并保存")
                            .accessibilityIdentifier("verified-note-pending")
                    }
                    if let message {
                        Text(message).foregroundStyle(AtlasInk.silver)
                            .accessibilityIdentifier("verified-note-result")
                    }
                }.padding(22)
            }
            .background(AtlasInk.night.ignoresSafeArea())
            .navigationTitle("我的笔记")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(pending == nil ? "取消" : "请求取消", action: cancelOrLeave)
                        .disabled(cancellationRequested)
                        .accessibilityIdentifier("verified-note-cancel")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("保存") { start(.save(text: text, important: important)) }
                        .disabled(!canWrite || !validSave)
                        .accessibilityIdentifier("verified-note-save")
                }
            }
            .confirmationDialog("删除这条笔记？", isPresented: $confirmRemoval, titleVisibility: .visible) {
                Button("删除笔记", role: .destructive) { start(.delete) }
                    .accessibilityIdentifier("verified-note-confirm-delete")
            }
            .alert("放弃当前草稿？", isPresented: $confirmDiscard) {
                Button("保留草稿", role: .cancel) {}
                Button("离开编辑", role: .destructive) { finish() }
            } message: {
                Text("请先复制需要保留的笔记内容。离开不会更改已保存记录。")
            }
        }
        .interactiveDismissDisabled(pending != nil || requiresRevalidation)
        .onAppear { visible = true }
        .onDisappear {
            visible = false
            pending?.cancel()
        }
        .preferredColorScheme(.dark)
    }
}
