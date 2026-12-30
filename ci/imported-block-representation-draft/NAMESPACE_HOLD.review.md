# TXT/EPUB 符号行：逻辑位置版本隔离（仅审查）

[实际 Swift 6/6](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52660501149/job/162967385298) 确认旧 ImportedBook.swift `e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d` 的 TXT/EPUB 共用解析循环跳过没有字母数字的块，候选非空检查能保留独立 emoji/纯标点。相同输入中后文从 index1 变 index3；原件字节不变，但逻辑行已变。两种仍裁剪空白、FEFF 和分块；实际 EPUB XML 还有归一化，不推断完整保真；DOCX/PDF 另有入口。

## 不能直接换掉 guard
实际 stock OwnedVolume 使用 raw SHA256 作为 id、owned.<digest> 作为 storageKey；CollectionPassages.Source 的 key 同名，revision import-1:<digest>。同源字节会保持身份、逻辑 key 和 revision 不变；旧缓存可能被认为仍有效。reader VolumeSnapshot 另行原件解析，belongs(to:) 只验 key。阅读进度的原数字、.paragraph、PageAddress、批注与索引可能误指不同段。既有 duplicate digest 路径也不会因新 parser 自动成为新逻辑版本。旧 load clamp 不是迁移；精确 typed primary/sidecar/count 不匹配是拒绝而非转换。缺 count 的历史记录不能推断表示版本，不用 count 猜测。

## 后续契约
- legacy 保持默认原行/原 key/revision，不改共享 guard。新表示必须经明确选取、每版不可变的实际持久 metadata，同步建立逻辑 key、source revision 和 physical digest 三者；没有版本的既有记录保持 legacy，未知版本拒绝，无现存所有者的情况未证明不创建新表示。重复 digest 不自动升级或降级。
- 示例逻辑 key owned.<digest>.repr-nonempty-1 / revision import-nonempty-1:<digest>，仅用于说明不同命名空间，**不是当前可用 ID 格式**。在创建或启用之前，导入、阅读器 snapshot，record/sidecar、note owner、导航、索引/缓存/搜索命中、书籍/最近项目均须一致，不允许独立切换某一个。即使同 digest 同 row count，也不能用错表示 revision。旧记录、书签、笔记与缓存不得自动重用，不做旧数据迁移或双逻辑版假设。
- 可选纯展示符号的方案仍须准确 source→display 位置映射，不应纳入被读、索引或进度，不当同一原文位置验证。
- 前一 [EPUB 非零恢复保护候选](../epub-nonzero-typed-restore-draft/README.md) 仅用于已经严格配对、未变的原逻辑表示，不能修复新旧表示混淆、count 不匹配或同一句跨版问题。实际同源 Files 导入/原件/无补滚原片/新进程仍独立。

基准 `1ddc29ad34ad5997b5a2752a56200ca9c003267b`，主审阅在公开 stock 19 个源码 selector、typed writer recipe after-image 4 个 selector 上精确验证。独立代理 16 抽象命名空间控制通过，非真实导入、索引、UserDefaults 或 App。详见 [source pins](NAMESPACE_HOLD.review.json)。当前 owner/schema 不支持原子版本归属，因此本候选不写正式代码、不激活、不迁移。
