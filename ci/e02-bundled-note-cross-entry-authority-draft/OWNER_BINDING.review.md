# 共用 typed editor：真实所有者边界（仅审查，禁止直接应用）

当前公开基准 b3c546db，选定 StarAtlas fca0004ea233873e2e68edda3aaa9071c8ae6b0f；ReadingNote 经 owned typed、B12、E02 六处修改，实际计算 `4df055116e1592c2171bb4225815d15dbf79fb03`；LibraryView 经 final-available manifest 32 处，实际计算 `cdac97356477b430d87218e47353ae580a37855a`。两个完整逆向均还原 stock，另有 13 个精确源码 selector 检查通过。ReaderScreen stock `407216f2160bffe7c68f966f095d2d1c977b1992` 另有两处以 live record 直接 annotate 的 StarAtlas caller，尚未证明当前正式组合的所有 owner 接入。

**不是可应用的代码补丁。** LibraryView 的 VerifiedLibraryAtlasOwner 包装与旧 closure 仍为 Void reload/annotate/save。ReaderScreen 出于当前阅读态使用独立内存 record，不应重定向至 UserDefaults 写入器，以免覆盖进度或其他编辑。权威固定页 provider/ticket 尚无可接入实现；两类 owner 必须分别设计和验证，或明确限定 Library owner 验收而不宣称 reader-owned star 通过。无旧写入 fallback，原新笔记和 imported E01 独立路径保留。

现有 Draft.id 是 hit.id 而非 requestID，外层 sheet 依赖实时 source gate；若来源失效，当前内容可能被替换为提示，丢失编辑草稿。候选应在启动编辑前完成来源与 owner ticket 准入，以每次 presentation UUID 和 owner 持有的稳定草稿挂载。提交 intent 只允许文本/星标或明确删除。校验在提交边界，不因 live source 改变而摧毁已打开的编辑器。区分 unchanged（零写）、observedWrite（仅进程内观察）、rejected（确认零写）、reconciliationRequired（已调用写入但回读不明）。旧 presentation 回调不能关闭新 generation，失效不自动重试。拒绝/待核对保留草稿且禁重发，重新验证需明确动作；不得通过 optimistic annotate 假装持久写入。

固定页 Foundation fixture 单独验证 strict lexical 层与目标页范围/既有 note 准入之间的区别，并用实际选定 helper 在纯内存进行 field-only edit/delete 编解码。它尚未实际编译或运行，不证明真实 record、owner 或 SwiftUI。不能用不同的失败域或所有者代替真实入口。

实际源码选择器：
```json
[
  [
    "StarAtlas",
    "draft identity",
    "        let requestID = UUID()\n        var id: String { hit.id }",
    1
  ],
  [
    "StarAtlas",
    "outer guard",
    "if hit.sampleNoteSourceUnavailable || !sampleDraftCurrent(draft) {",
    1
  ],
  [
    "StarAtlas",
    "legacy initial closure",
    "passage: draft.sentence, initial: hit.note, starred: hit.important) { text, star, quote in",
    1
  ],
  [
    "StarAtlas",
    "legacy reconstruct",
    "let annotation = ReadingAnnotation(text: text, important: star, quote: quote, subject: draft.subject)",
    1
  ],
  [
    "StarAtlas",
    "legacy optimistic mutate",
    "sources[i].record.annotate(hit.address.page, annotation)\n                    save(hit.address, annotation)",
    1
  ],
  [
    "StarAtlas",
    "central gate",
    "guard KnowledgeMap.sampleNoteEditAllowed(hit, in: sources) else { return }",
    1
  ],
  [
    "StarAtlas",
    "legacy writer",
    "private let save: (PageAddress, ReadingAnnotation) -> Void",
    1
  ],
  [
    "ReadingNote",
    "legacy callback",
    "let onSave: (String, Bool, String) -> Void",
    1
  ],
  [
    "ReadingNote",
    "legacy save",
    "onSave(text, starred, passage)\n                        finish()",
    1
  ],
  [
    "ReadingNote",
    "legacy delete",
    "onSave(\"\", false, passage)\n                    finish()",
    1
  ],
  [
    "LibraryView",
    "owner wrapper",
    "let save: (PageAddress, ReadingAnnotation) -> Void",
    1
  ],
  [
    "LibraryView",
    "owner closure",
    "record.annotate(id.page, annotation)\n                record.save(key: id.book, store: .standard)",
    1
  ],
  [
    "LibraryView",
    "owner session",
    "session: atlasEditorSession, sources: atlasSources, save: { id, annotation in",
    1
  ]
]
```
生命周期独立抽象检查：unchanged/observedWrite 只关闭准确同代；rejected/reconciliation 保留；提交前失效零调用；旧回调不关闭新代；提交后换代不关闭新代；拒绝/不明不重试；新建与导入不绑定样书 typed。此为 9 个模型期望，非真实保存、Swift UI、持久化或 Duo 通过。
