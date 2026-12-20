import SwiftUI

struct ReadingNote: View {
    let title: String
    let number: Int
    let unit: String
    @State private var passage: String
    let lines: [String]
    let onSave: (String, Bool, String) -> Void
    @State private var text: String
    @State private var starred: Bool
    @State private var confirmRemoval = false
    @Environment(\.dismiss) private var dismiss
    @Environment(\.accessibilityReduceMotion) private var reduced
    private let existing: Bool
    private let onClose: (() -> Void)?

    private func finish() {
        if let onClose { onClose() } else { dismiss() }
    }

    init(title: String, page: Int, unit: String = "页", passage: String, lines: [String] = [], initial: String, starred: Bool,
         onClose: (() -> Void)? = nil, onSave: @escaping (String, Bool, String) -> Void) {
        self.title = title
        self.unit = unit
        number = page + 1
        _passage = State(initialValue: passage)
        self.lines = lines
        self.onSave = onSave
        self.onClose = onClose
        existing = !initial.isEmpty || starred
        _text = State(initialValue: initial)
        _starred = State(initialValue: starred)
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text("《\(title)》  ·  第 \(number) \(unit)").font(.subheadline).foregroundStyle(AtlasInk.ice)
                    if lines.count > 1 {
                        Menu {
                            ForEach(lines.indices, id: \.self) { index in
                                Button(lines[index]) { passage = lines[index] }
                            }
                        } label: {
                            Label("选择本页原句", systemImage: "text.quote").font(.subheadline)
                        }.foregroundStyle(AtlasInk.ice)
                    }
                    Text(passage).font(.system(.body, design: .serif))
                        .foregroundStyle(AtlasInk.silver).lineLimit(4)
                        .padding(.leading, 14).overlay(alignment: .leading) {
                            Capsule().fill(starred ? AtlasInk.gold : AtlasInk.ice).frame(width: starred ? 4 : 2)
                        }
                        .background(alignment: .leading) {
                            RoundedRectangle(cornerRadius: 6).fill(AtlasInk.gold.opacity(0.14))
                                .scaleEffect(x: starred ? 1 : 0, anchor: .leading)
                        }
                        .overlay(alignment: .topTrailing) {
                            if starred {
                                Image(systemName: "sparkles").foregroundStyle(AtlasInk.gold)
                                    .offset(x: 6, y: -12)
                                    .transition(.scale.combined(with: .opacity))
                            }
                        }
                    Button {
                        withAnimation(reduced ? nil : .spring(duration: 0.46)) { starred.toggle() }
                    } label: {
                        Label(starred ? "已标为重点" : "标为重点", systemImage: starred ? "star.fill" : "star")
                            .foregroundStyle(AtlasInk.gold)
                            .padding(.horizontal, 14).frame(height: 44)
                            .background(AtlasInk.gold.opacity(starred ? 0.2 : 0.06), in: Capsule())
                    }
                    .accessibilityIdentifier("note-priority")
                    TextEditor(text: $text)
                        .scrollContentBackground(.hidden)
                        .foregroundStyle(.white)
                        .frame(minHeight: 155)
                        .padding(10)
                        .background(.white.opacity(0.07), in: RoundedRectangle(cornerRadius: 15))
                        .overlay(RoundedRectangle(cornerRadius: 15).stroke(AtlasInk.gold.opacity(0.38)))
                        .accessibilityLabel("笔记内容")
                        .accessibilityIdentifier("note-text")
                        .onChange(of: text) { if text.count > 800 { text = String(text.prefix(800)) } }
                    HStack {
                        if existing {
                            Button("删除笔记", role: .destructive) { confirmRemoval = true }
                        }
                        Spacer()
                        Text("\(text.count) / 800").monospacedDigit()
                    }.font(.caption).foregroundStyle(AtlasInk.silver)
                }.padding(22)
            }
            .background(AtlasInk.night.ignoresSafeArea())
            .navigationTitle("我的笔记")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { finish() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("保存") {
                        onSave(text, starred, passage)
                        finish()
                    }
                    .disabled(!starred && text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    .accessibilityIdentifier("note-save")
                    #if targetEnvironment(simulator)
                    .modifier(DraftEvidence(page: number))
                    #endif
                }
            }
            .confirmationDialog("删除这条笔记？", isPresented: $confirmRemoval, titleVisibility: .visible) {
                Button("删除笔记", role: .destructive) {
                    onSave("", false, passage)
                    finish()
                }
            }
        }
        .preferredColorScheme(.dark)
    }
}

#if targetEnvironment(simulator)
// Read the existing UIKit selection without establishing a new focus binding.
private struct DraftEvidence: ViewModifier {
    let page: Int
    @Environment(\.bookHinge) private var hinge
    @State private var reading = "pending"

    @ViewBuilder func body(content: Content) -> some View {
        if ProcessInfo.processInfo.arguments.contains("-draftEvidence") {
            content.accessibilityValue("page=\(page) status=\(hinge.status.rawValue) \(reading)")
                .task { @MainActor in
                    while !Task.isCancelled {
                        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
                            .flatMap { $0.windows }.filter { $0.isKeyWindow }
                        let views = windows.flatMap { editors($0) }
                        let editor = views.first(where: { $0.isFirstResponder }) ?? views.first
                        var next = "focus=unknown"
                        if let editor {
                            let r = editor.selectedRange
                            next = "focus=\(editor.isFirstResponder) cursor=\(r.location):\(r.length)"
                            next += " marked=\(editor.markedTextRange != nil) lang=\(editor.textInputMode?.primaryLanguage ?? "unknown")"
                            // Locate the word for a real XCTest double tap. Never set selectedRange.
                            if editor.text == "31 pencil 42",
                               let start = editor.position(from: editor.beginningOfDocument, offset: 3),
                               let end = editor.position(from: start, offset: 6),
                               let range = editor.textRange(from: start, to: end) {
                                let rect = editor.convert(editor.firstRect(for: range), to: editor.window)
                                if !rect.isEmpty && !rect.isInfinite {
                                    next += " word=\(rect.midX):\(rect.midY)"
                                }
                            }
                        }
                        if next != reading { reading = next }
                        try? await Task.sleep(for: .milliseconds(200))
                    }
                }
        } else {
            content
        }
    }

    @MainActor private func editors(_ view: UIView) -> [UITextView] {
        guard !view.isHidden, view.alpha > 0 else { return [] }
        if let editor = view as? UITextView, editor.isEditable { return [editor] }
        return view.subviews.flatMap { editors($0) }
    }
}
#endif
