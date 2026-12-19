import SwiftUI

struct CollectionBack: View {
    let title: String
    var close: (() -> Void)? = nil
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        HStack {
            Button { if let close { close() } else { dismiss() } } label: {
                Label(close == nil ? "馆藏" : "首页", systemImage: "chevron.backward").frame(minHeight: 44)
            }.accessibilityIdentifier("collection-back")
            Spacer()
            Text(title).font(.headline).accessibilityAddTraits(.isHeader)
            Spacer()
            Image(systemName: "books.vertical").foregroundStyle(.cyan).frame(width: 44).accessibilityHidden(true)
        }.padding(.horizontal, 16).background(.ultraThinMaterial)
    }
}

struct GroupEditor: View {
    @EnvironmentObject private var store: CollectionStore
    @State private var draft: StackGroup?
    @State private var erase: StackGroup?
    @State private var sorting = false
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false

    private func shift(_ group: StackGroup, up: Bool) -> some View {
        Button {
            withAnimation(reduced || quiet ? nil : .easeInOut(duration: 0.38)) {
                _ = store.change { $0.shiftGroup(group.id, by: up ? -1 : 1) }
            }
        } label: {
            Image(systemName: up ? "arrow.up.circle" : "arrow.down.circle")
                .font(.title2).frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .buttonStyle(.borderless)
        .disabled(group.id == (up ? store.index.groups.first?.id : store.index.groups.last?.id))
        .accessibilityLabel((up ? "上移" : "下移") + group.name)
        .accessibilityIdentifier((up ? "up-" : "down-") + group.id)
    }
    var body: some View {
        List {
            Section {
                Toggle("新书自动分类", isOn: Binding(get: { store.index.automatic }, set: { value in
                    store.change { $0.automatic = value }
                })).accessibilityIdentifier("auto-sort")
                Button("重新整理未手动指定的书") { store.change { $0.organize() } }
                Button(sorting ? "完成排序" : "调整分类顺序") { sorting.toggle() }
                    .accessibilityIdentifier("category-sort")
            } footer: {
                Text("优先匹配书名和 EPUB 主题，再看正文开头。同分时排在前面的分类优先。无匹配或关闭自动分类时，新书进入待整理区。手动指定的书不会被覆盖。")
            }
            Section("分类与关键词") {
                if sorting {
                    Text("每次移动立即保存。排序影响同分优先级和楼上架位，首层四个方位固定。")
                        .font(.caption).foregroundStyle(.secondary)
                }
                ForEach(store.index.groups) { group in
                    if sorting {
                        HStack {
                            Text(group.name)
                            Spacer()
                            shift(group, up: true)
                            shift(group, up: false)
                        }
                    } else {
                        Button { draft = group } label: {
                            HStack {
                                VStack(alignment: .leading) {
                                    Text(group.name).foregroundStyle(.primary)
                                    Text(group.id == "inbox" ? "未分类书籍的默认位置" : group.words.joined(separator: " · "))
                                        .font(.caption).foregroundStyle(.secondary).lineLimit(2)
                                }
                                Spacer()
                                Text(String(store.index.volumes.filter { $0.group == group.id }.count))
                                Image(systemName: "pencil")
                            }
                        }.accessibilityIdentifier("edit-" + group.id)
                        .swipeActions(allowsFullSwipe: false) {
                            if group.id != "inbox" {
                                Button("删除", role: .destructive) { erase = group }
                            }
                        }
                    }
                }
                Button("新建分类", systemImage: "plus") {
                    draft = StackGroup(id: UUID().uuidString, name: "", words: [])
                }.accessibilityIdentifier("add-category")
            }
        }
        .navigationTitle("整理分馆")
        .navigationBarTitleDisplayMode(.inline)
        .navigationBarBackButtonHidden()
        .toolbar(.hidden, for: .navigationBar)
        .safeAreaInset(edge: .top, spacing: 0) { CollectionBack(title: "整理分馆") }
        .sheet(item: $draft) { group in GroupForm(group: group) }
        .alert("删除分类？书籍将移到待整理区，文件会保留。", isPresented: Binding(
            get: { erase != nil }, set: { if !$0 { erase = nil } }), presenting: erase) { group in
            Button("取消", role: .cancel) {}
            Button("删除分类", role: .destructive) {
                store.change { $0.deleteGroup(group.id) }
            }
        }
    }
}

private struct GroupForm: View {
    let group: StackGroup
    @EnvironmentObject private var store: CollectionStore
    @Environment(\.dismiss) private var dismiss
    @State private var name: String
    @FocusState private var editingName: Bool
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @AppStorage("desk.quiet") private var quiet = false
    @State private var keywords: String
    init(group: StackGroup) {
        self.group = group
        _name = State(initialValue: group.name)
        _keywords = State(initialValue: group.words.joined(separator: "，"))
    }
    private var trimmed: String { name.trimmingCharacters(in: .whitespacesAndNewlines) }
    private var duplicate: Bool {
        store.index.groups.contains { $0.id != group.id && $0.name.localizedCaseInsensitiveCompare(trimmed) == .orderedSame }
    }
    var body: some View {
        NavigationStack {
            Form {
                HStack {
                    TextField("分类名称", text: $name)
                        .focused($editingName)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                        .submitLabel(.done)
                        .onSubmit { editingName = false }
                        .frame(minHeight: 44).contentShape(Rectangle())
                        .onTapGesture { editingName = true }
                        .accessibilityIdentifier("category-name")
                    if !name.isEmpty {
                        Button {
                            name = ""
                            editingName = true
                        } label: {
                            Image(systemName: "xmark.circle.fill")
                                .foregroundStyle(.secondary)
                                .frame(width: 44, height: 44).contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel("清空分类名称")
                        .accessibilityIdentifier("category-clear")
                    }
                }
                Section("馆牌预览 · 轻点下方名称试用") {
                    Text(trimmed.isEmpty ? "未命名" : trimmed)
                        .font(.title3.bold()).foregroundStyle(.cyan)
                        .frame(maxWidth: .infinity, minHeight: 52)
                        .background(.cyan.opacity(0.09), in: RoundedRectangle(cornerRadius: 10))
                        .overlay(RoundedRectangle(cornerRadius: 10).stroke(.cyan.opacity(0.5)))
                        .id(trimmed)
                        .transition((reduceMotion || quiet) ? .identity : .scale(scale: 0.9).combined(with: .opacity))
                    ForEach(["深空观测", "故事长廊", "时间档案"], id: \.self) { preset in
                        Button(preset) {
                            editingName = false
                            withAnimation((reduceMotion || quiet) ? nil : .easeOut(duration: 0.3)) { name = preset }
                        }.accessibilityIdentifier("preset-" + preset)
                    }
                }
                if duplicate { Text("这个名称已被使用").foregroundStyle(.orange) }
                if trimmed.count > 24 { Text("最多 24 个字符").foregroundStyle(.orange) }
                if group.id != "inbox" {
                    Section("自动分类关键词 · 用逗号分隔") {
                        TextField("例如，科幻，太空，行星", text: $keywords, axis: .vertical)
                            .accessibilityIdentifier("category-words")
                    }
                }
            }
            .navigationTitle(group.name.isEmpty ? "新建分类" : "编辑分类")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("取消") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("保存") {
                        var words = [String]()
                        for raw in keywords.components(separatedBy: CharacterSet(charactersIn: "，,、;；\n")) {
                            let value = raw.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
                            if !value.isEmpty && !words.contains(value) { words.append(value) }
                        }
                        let updated = StackGroup(id: group.id, name: trimmed, words: words)
                        if store.change({ data in
                            if let i = data.groups.firstIndex(where: { $0.id == group.id }) { data.groups[i] = updated }
                            else { data.groups.insert(updated, at: 0) }
                        }) { dismiss() }
                    }.disabled(trimmed.isEmpty || trimmed.count > 24 || duplicate)
                    .accessibilityIdentifier("category-save")
                }
            }
        }
        .onAppear { if group.name.isEmpty { editingName = true } }
    }
}
