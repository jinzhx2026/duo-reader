# E02 · 星图固定页既有笔记：四入口共用权威写入（休眠验收草案）

基于公开开发分支 `eb870345cc074c02c5c3305be98887577b780cc1`。本目录不属于 App target，不改变工作流，不运行模拟器、不接入原片或回执。**不是已实现的保存功能。**

## 当前准确缺口
- 当前选定 E01/E07/E02/E05/F05 StarAtlas 组合（`fca0004ea233873e2e68edda3aaa9071c8ae6b0f`）并非三项旧 stock BUNDLED_NOTE 草案。主题卡、双来源比较、我的笔记、要点四入口已经共用 `actions`，且既有笔记的引文/主题取自 note，导航仍使用独立卡片引文。样书来源不可用时统一阻止编辑；笔记视图禁用伪原文导航。现有 literal verifier 可以返回第一个精确字素匹配，不保证相同句出现位置唯一。
- **四入口仍共用旧 void 编辑保存回调**，会从 UI 引文/主题重建 ReadingAnnotation。Stock ReadingRecord `fd912b6e91bb853492c786a1d42407eb2593cd69` 在 annotate 内才 trim/cap；对固定页不重建 evidenceTerms。合成旧 note “甲”加已有 terms、提交“ 甲 ”，可以在原始字符串不等与写入后相等之间丢失 terms。此为源推导反例，非生产数据实际损失。Stock LibraryView `73ee907b5a7f391022f3b0da3a3c312057e6f882` 重新 load 后 void 写入，却未比对打开时权威快照。
- 已选导入 TXT/EPUB typed E01 路径独立，不替换或重复实现。选定 ReadingRecord `de6001158fc53a3df21c48c02a679da86b7518d9` 已有 `editReaderNotePersonalFields` 和 `deleteReaderNoteOnly`（配方 `ec698d56f6ab064eff8a4d0a4081955183247297`），候选固定页应复用。导入的现有协调器 `78b345d7e025bdb0010907d0427edf6016e392ad` 有独立来源验证；不得直接假定固定页等同。

## 下一补丁必须满足的独立边界
1. 四入口仍以一份权威记录、精确 key/page、唯一所属样书和已核引文进入同一 typed editor；个人编辑与导航引文隔离。来源不明不允许 fallback 写入。导入/新建入口不改。
2. 打开时读取准确 key 的实际 Data，严格 schema、字段/字节、页范围核验；缺失、损坏、重复、未知或有损字段拒绝，不 fallback 到 lenient load。现有 StrictReadingRecordJSON `823f079f91d48458a276ccab197221f6b0c016b8` 尚需实际固定页 nil paragraphCount 及异常样本验证，不仅凭源假定可用。冻结 owner/代次/实际 Data 和完整 note；关闭、重绑、换 owner 作废。
3. 保存/明确删除前重新读取并精确对照 opening Data、note 全字段及有效所属来源。仅提交文本/星标或确认删除，不接受导航 quote/subject 作为写 payload。陈旧拒绝零写、保留草稿。无 await 穿过最终检查和本地写；若无法证明共同写入 fence，暂不激活。原始 Data 相同并非跨进程 ABA/CAS 证明。
4. 使用 Swift 提交归一化（trim、Character 数量超过 800 拒绝；空且不星标不当隐式删除）。与旧文本 UTF-8、星标比较；规范化后未变零写，不重编码。改变仅调用现有 personal-fields 方法；删除仅调用 note-only 方法。保留旧 quote/subject/ordered terms/revision、无关页/书/阅读进度。
5. 编码及严格自读先验；已调用写入但读回不能确认时区分 reconciliationRequired 与 rejected/no-write，保留草稿并要求权威重载。进程内读回不是持久保证。独立真机/模拟器验收包括每个可达入口、另一句同页导航、取消、陈旧保存/删拒绝、同源冷启动复读、其他书页隔离。不得把合成样本的可达性当真实 UI 或构造假自然竞争。

## 已复核及复现
从准确基准的 checkout 只读运行：
```sh
node ci/e02-bundled-note-cross-entry-authority-draft/verify_cross_entry.cjs /path/to/checkout
node ci/e02-bundled-note-cross-entry-authority-draft/AUTHORITY_MODEL.cjs
```
主审阅在隔离 V8 中实际运行等同 verifyReview 核心：11 公共输入 Git blob SHA、77 个独一修改及每段/全量 inverse 成功、准确最终 blob、14 源码 selector、9 抽象路由期望；篡改源、错误 selector、错误末端 SHA 三个反例均拒。另在 V8 运行 11 个独立固定数据 authority model 控制。Node CLI 包装尚未实际运行；JS model 使用 trim 和 scalar 数仅限简单固定夹具，不等价于 Swift Character/Foundation normalization，不运行真实 store/SwiftUI。保留既有实际 Swift 10 注释快照比较的范围，未复跑。没有新 Swift 编译、真实保存、冷启动、App/Duo 原生或验收通过。

## 后续固定页源码与所有者复核（09:05 UTC+8）

新增 [纯 Foundation 源夹具](BundledFixedPageStrictAdmissionFixtures.swift) 和 [精确依赖](FIXED_PAGE_SOURCE_PINS.review.json)：选定 ReadingRecord 一个修改与 strict JSON 三个修改逐段正反检查，最终实际 SHA 匹配。覆盖 nil/empty、Unicode、重复/未知/非法字段、合法底层 JSON 中非法目标页、实际现有 field-only helper 内存编解码。夹具尚未编译/运行，不改任何 App 或 workflow。

[共用编辑器接口阻塞审查](OWNER_BINDING.review.md) 独立复核 ReadingNote 6 与 LibraryView 32 修改、全量 inverse、13 精确选择器和 9 个抽象生命周期控制。Library 和 ReaderScreen 是不同的记录所有者，未建立 typed authority 前不接入旧写入器。现有 draft identity 与 sheet realtime guard 需保持活草稿，不因失效误关闭。未启用或编译原生。

## 2026-12-30 10:00 数据层实测与纯权威转换候选

[固定页严格记录实际 Swift 作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52656064184) 与 [既有摘录实际 Swift 作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52656886640) 均通过 Linux Swift 6.4.3，验证真实选定 helper 的内存编解码，非 store 或 App。新增 [纯转换 API](BundledFixedPageNoteTransition.swift)、[独立 fixture](BundledFixedPageNoteTransitionFixtures.swift) 和 [精确 source pins](TRANSITION_SOURCE_PINS.review.json)：打开记录与当前记录 Data 精确比较，严格解码和实际目标范围、旧快照、Swift Character/trim、精确 UTF-8 无变化，明确删除，字段级 helper 生成 proposedReplacement 并严格回读和独立元数据不变量。无变化/拒绝没有 replacement；不执行实际写入或持久化，不实现 owner ticket、来源核验、写栅栏、跨进程 CAS/ABA；已提出 bytes 不等于进行了写入。owner 仍有两个不同域。两个新 Swift 文件尚未编译或运行，保留上面真实已通过的范围。主审阅核对 12 个关键源码选择器和 40 个 fixture precondition 调用位置，非执行结果。

## 10:30 真实转换测试与 Library 专用预留候选

[纯转换两项并行 Swift 作业中的笔记 job](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52660501149/job/162967384883) 已实际通过 exact ab4ca9b 中的 pure transition/fixture；仍不等同所有者、写入、持久化。新的 [Library 预留 V2](BundledLibraryNoteReservationV2.swift)、[源夹具](BundledLibraryNoteReservationV2Fixtures.swift) 和 [依赖](LIBRARY_RESERVATION_SOURCE_PINS.review.json) 在内存 MainActor 引用实例中由同步真实 owner 决策发放单一当前 presentation。只允许准确 instance/ordinal/代次，过时首次 begin（未曾 admission）、外部实例/错 generation 或 stale revoke 不影响更新代；当前代尝试一次后即消费，提交票据先消费再查 exact key/edition UTF-8、source Data、count/target 与 opening/current Data，拒绝时无替换。序号单调、常量空间、耗尽永久退休，不保留无界历史 UUID 或循环复用。调用者必须独立承担真实所有者、当前展示选择、原件/来源校验、最终写 fence；不声称 UUID 或相同 raw bytes 本身证明真实身份、CAS、ABA、跨所有者竞争或持久化。Library 和 ReaderScreen 两个域不混用，旧 writer 无 fallback。仅得到 pure transition proposed bytes。V2 源/夹具未实际编译；静态检查与反例结构不是 SwiftUI 运行结果。

## 11:00 真实预留测试与样书来源准入候选

[Library V2 实际独立 Swift](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52664287300) 已通过。新增 [纯来源准入](BundledLibrarySourceAdmission.swift)、[源夹具](BundledLibrarySourceAdmissionFixtures.swift)、[准确 pins](LIBRARY_SOURCE_ADMISSION_PINS.review.json)。选定既有 sample gate 找第一处 literal，单凭 key prefix 或 cached Swift String equality 不足以证明唯一实际固定原文。新 helper 要求真实 owner 直接传 sampleBooks 与当前 atlasSources 的准确 projection，唯一 key（含规范等价 alias 拒绝）、非导入样书、整本 ordered pages/subjects/标题 UTF-8、严格当前 raw record 与 mounted/displayed note 所有精确字段相同、目标固定页存在唯一完整 Character 边界 quote。用实际 edition UUID/key/title/author/subjects/pages 长度 framing 得到精确 source Data 而非 caller digest，导航引文不参与。示例 actual LibraryText.harbor 中第一句和另一导航句分开，合成 owner/list 不等于实际 ownership。源核对 9 selector 和 10 fixture precondition 调用位置，未编译或运行。真实 Book UUID 是当前 owner 身份部分，并非跨进程不可变认证；caller 仍须在真实提交边界重查，失败时退休 ticket，V2 不自动写。ReaderScreen 和 imported 路径不混用。无实际 owner binding、store/持久化或 App 启用。

## 11:30 旧整份记录覆写风险：固定页 visit-only 转换

[样书来源准入真实 Foundation 作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52668601431/job/162994092408) 已实际通过。选定 ReaderScreen（stock 407216f2 经 A06/Lamp/A08 8 edits 全 inverse，根实际 output 16d44ce2）仍在 record.visit(window) 后通过 .onChange(of: record, initial:true) 和归架把旧全量缓存保存；LibraryView stock callback 重新加载 annotate+save。旧记录可覆盖新笔记，即使之前 pure V2 正确；ContinuousReader 另有 flowPosition 和 page 耦合。

新 [固定页 visit-only](BundledFixedPageVisitTransition.swift)、[源夹具](BundledFixedPageVisitTransitionFixtures.swift) 和 [pins](FIXED_PAGE_VISIT_SOURCE_PINS.review.json) 不接收任何旧整份缓存，只有 caller 当前严格 raw record 与捕获/现有 exact owner/source/edition/key/layout/window generation。先核验合法已经提交的 authoritative page==anchor 与非 continuous sample，再复用 ReadingRecord.visit(window) 合并可见叶子（含奇数末页和 overflow 拒绝）。无变化不产生替换；提议 bytes 重新严格解码并逐字段核对最新 note text/quote/subject/terms/revision/星标、其他摘录、progress、flow/书签原封不动。拒绝过期身份/页面/布局、错格式、越界、损坏记录。根9源码 selector 和23 fixture precondition 调用位置，不是 Swift 执行。候选只记录访问，不设置 page、bookmark、font、flow/continuous 或 note，不构建实际 owner 或持久写栅栏，不替换正式全部 writer。**未消除覆写风险**，仍须实际统一操作所有者、移除所有 generic record.save 回调、独立处理页位置/continuous 耦合并验收；不声称 CAS/跨实例互斥、未编译新源或启用 App。

## 12:00 真实访问与固定页 token 测试及 visited 原字节候选

[实际 visit-only Swift](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52672631927/job/163007323446) 和 [独立 lexical page token](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52675468308/job/163016604524) 均通过。前者只证明字段与文本字节保留（JSONEncoder 非目标键序/空白可能变化），后者严格 token 替换且前后原始字节保持。新 [visited lexical recipe](FIXED_VISITED_LEXICAL.review.json) 对实际 selected strict + owner page-token c32b246f 仅加一个独立 Parser 根 decoded visited 成员的 closing bracket 定点追加，输出 dab407b8；visit wrapper 另两个唯一 edits 输出0ef73b4a，保留前置 exact owner/page/window 与 metadata guard。严格先验/后验、最新实际记录 proposed bytes，旧整数顺序、键转义、空格、其他所有原字节原样，只追加真正新增叶子，no-op 无 bytes。已有空数组 [] 支持；缺失 visited 明确 unsupportedMissingVisited，不创建成员；当前 strict Parser 不接收 [ ]，本次不放宽；null、重复键/整数、分数或越界保持源并拒绝。固定检查 [源夹具](BundledFixedPageLexicalVisitedFixtures.swift) 未编译，根实际逐段 SHA/正反验证；不重复现有 page-token 验收，不做任意字段迁移。不接入正式 writer，实际 owner、全部 generic save 去除、持久读回仍未验证。
