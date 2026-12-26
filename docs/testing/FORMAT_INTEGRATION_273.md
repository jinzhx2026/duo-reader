# 27.3 格式能力边界与最终合并门槛（2026-12-26）

基准：复制模式已通过实际 TXT 选件的 `de2f9c57f752ec1bc0b961b2becc6a8107b866e5`。PDF 与 DOCX 保持独立候选。以下是源代码核对，不是新的产品验收；在各自原生通过前不叠加、不修改 main。

## 不要把「能从本地选入」误称为全链路支持

| 能力 | 基线 TXT/EPUB | PDF 独立候选 | DOCX 独立候选 |
|---|---|---|---|
| 应用内 Files | TXT 已实际通过；EPUB 实际回归已准备 | 类型列表加入 PDF；实际选入仍待通过 | 类型列表加入 DOCX；实际选入仍待通过 |
| 文件大小、暂存、馆藏 | TXT ≤8 MiB、EPUB ≤128 MiB | PDF ≤128 MiB，原件哈希与 PDFKit 校验 | DOCX ≤8 MiB，暂存原件比对、归档哈希 |
| 阅读 | 原段与现有 EPUB spine | 原页、文字页重排、页级位置；不做 OCR | 标题、段落、表格、脚注的自适应阅读；不提供原版 |
| 系统打开／分享 | 配置声明两种类型；新增格式尚未增加 | 未声明 PDF | 未声明 DOCX |
| 同句与出处 | 既有原段索引／证据门槛 | 明确不参与原段索引，不能把 PDF 页当原段 | 候选仍未加入原段索引、AtlasSourceCheck 白名单 |
| 回收站及永久删除 | 既有路径 | 候选扩展 PDF 删除、重导时校验归档 | 候选扩展 DOCX 删除；重导和恢复仍要检查原件 |
| 设备形态 | 27.3 iPhone 17 属普通机 | 不等于 Duo 原生折叠 | 不等于 Duo 原生折叠 |

## 合并次序与源代码风险

1. 独立完成实际入库、原件、阅读、重开和拒收验证；PDF 与 DOCX 仍有共同后像冲突（`Config/Inbox.swift`、`DuoReader/CollectionStore.swift`、`DuoReader/PersonalShelf.swift`），不可直接叠加。保留 `asCopy: true`，类型合并必须明确选择 TXT/EPUB/PDF/DOCX，同时保持各自大小上限、错误提示、原件逐字节保真及取消无写入。
2. 将支持格式、UTI 与默认扩展名集中为显式映射，但区分应用内支持、系统接收和原段索引能力。现有 `BookInbox.types` 仅 EPUB/TXT；`ShareViewController` 使用数组首项与二选一 fallback，不能在追加格式后沿用。同步 `project.yml` 的 `LSItemContentTypes`、单附件分享 activation rule，以及 `DuoReaderApp.onOpenURL` 的真实系统打开路径。各格式分别测试带扩展名、无扩展名但准确 UTI、错误/多附件/取消；正确声明不等于实测分享通过。
3. DOCX 已有同一入口的确定性原段提取，可在独立原生通过后单独扩展 `CollectionStore.syncPassages` 与 `AtlasSourceCheck.load` 的 DOCX 白名单；用全文索引、阅读采集、精确句子、标题与脚注、原件变动及过期版本的正反例保证 `CollectionPassages.Source.revision` 和 `CitationReview` 的一致性。当前这两处只准 TXT/EPUB，而 `AtlasBookDirectory` 会列出全部藏书，因此需给不支持原段映射的格式明确提示，不把受限能力显示成文件损坏。
4. PDF 暂时严格保持独立页级阅读。不可让 `ImportedBook` 的 TXT fallback 解析 PDF 二进制、不可把 PDF 页号伪装成原段句号、不可为扫描页生成虚假 OCR 原文。PDF 可信出处后续需显式 page ID + 文字层版本 + 可回到同一原页的引用模型，混合页和复制许可分开验证。
5. 归档与恢复：现有 `recover` 仅检查文件存在；新格式最低验收应包括同摘要重复导入、回收站恢复、坏本机副本拒绝/明确提示、永久删除及阅读状态清除（PDF `.pdf-v1`、DOCX 原段）。不因为索引恢复成功就宣称原件有效。原件改动的复测要使用合成文件、可逆临时目录，禁止覆盖用户资料。
6. 所有候选合并后重新编译 App、Share 与 XCTest；至少实际回归 TXT、EPUB、PDF、DOCX、系统取消、原件 SHA、原版/重排/段落位置，以及知识星图/同句/批注各自严格门槛。先普通 27.3 iPhone 验收，再 Duo 模拟器内屏原生形态。只有确认最终产品路径和原片才宣称通过，仍不提前打 IPA 或改 main。

### 后续独立窄任务：原段索引采集的一致性

`CollectionPassages.reconcile` 和 `original` 当前先读字节计算哈希，再从 URL 独立调用 `ImportedBook.open`，并用文件 stamp 保护。最终格式合并后建议评估将解析限定在已验证的同一份字节快照（`openSnapshot(bytes,named:)` 已存在）；配合源版本、取消竞态、修改中原件、非经验证的缓存命中与大文件内存上限，做独立测试。现在不修改公共产品源以免污染尚待验的独立候选。

## 09:01 本地 Files 合并草案（不接入产品，2026-12-26）

DOCX 在 [51870358595](https://github.com/jinzhx2026/duo-reader/actions/runs/51870358595) 已通过独立宿主矩阵、iOS XCTest 及私下原片复核（云端 AVFoundation 单独失败）；PDF 已在 [51867659659](https://github.com/jinzhx2026/duo-reader/actions/runs/51867659659) 自动全绿，而原片补验 [51874260171](https://github.com/jinzhx2026/duo-reader/actions/runs/51874260171) 正进行。当前不合并正式产品，先保留一个可重复核对的 **仅应用内 Files** 合并草案 `ci/format-candidates/combined-local.patch`，SHA-256 `ba31fafb2d21cdb2a364df4e014e583549072060c9e9ae90ba2d394ba037cc0b`。以上述 copy 基线为唯一输入，五个既有文件与一个新增 PDFVolume 的精确合并结果锁定，原始独立补丁及测试历史不变。

三方合并实际出现 7 处冲突（Inbox 1、CollectionStore 5、PersonalShelf 1）；另外自动合并**会静默留下 DOCX 的 EPUB-only 128 MB 条件，把 PDF 错限制为 8 MB**，故显式调整为 TXT/DOCX 各 8 MB，EPUB/PDF 各 128 MB。四种扩展名的 Files 类型、入库收集、永久删除保留，复制选择器一直 asCopy:true；PDF 和 DOCX 各自原件验证及错误提示均保留，PDF 页级位置清理不丢失，两种阅读器的独立后像锁定，新 PDFVolume 包含已实际通过自动测试的 44 点字号 +/- 控件修订（后像 SHA-256 `8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3`）。现有系统分享仍只声明 EPUB/TXT，禁止将此草案解释为 Share、系统打开、原段索引或归档完整支持。

在明确的开发 commit 运行：

```sh
python3 -B ci/format-candidates/check_combined.py --repo . --ref HEAD
python3 -I -B -m unittest discover -s ci/format-candidates -v
```

精确基线、六路径补丁、后像摘要、无额外/链接文件及静态检查均通过（13 项离线回归），没有新 Swift 编译或合并后的 native UI 结果。必须在独立 PDF 原片门槛确认后才决定接入，接入后重新验证四种实际导入、格式大小边界、重复/取消及恢复。Share、出处索引、归档校验及 Duo 仍分阶段。开发分支正式产品此时保持原样。

### 合并后专用回归模式（离线准备）

每种实际回归使用独立、可丢弃、精确 commit 的 checkout，禁止在已被观察器插入的 checkout 连续跑多个 prepare。新增显式入口：`ci/d09/run.sh --combined`（TXT）、`ci/d09/run.sh --combined-cancel`（取消两次）、`ci/pdf-d09/run.sh --combined`、`ci/docx-d09/run.sh --combined`（包含其宿主矩阵）、`ci/epub-d09/run.sh --combined`。它们首先检查六路径精确后像和原 LibraryView；PDF 合并后已经是新 +/- 控件，不再重写该文件。独立候选的默认模式仍保持原摘要检查。取消检查扩展至四种格式且拒绝链接、挂起文件、非空馆藏。合并草案实际应用后五条 prepare 均通过，离线 46 项测试通过；尚无合并后的 Swift 或原生结果。正式 dispatch 仍须利用新 commit 绑定、全产品路径差异检查、CI 输入 SHA、精确 27.3 工具链及既有加密回执，一次只运行一个免费 Mac。


已合并的准确提交另用 `python3 -B ci/format-candidates/check_combined.py --ref "$GITHUB_SHA" --integrated` 校验（只读 Git 对象，六路径且无其他产品变化）；原不带参数的模式用于未合并基线临时应用草案。两者不能混用。合并后须有 [双书 PDF 隔离回归](PDF_MIXED_273_CASE.md#合并回归两本书的重排字号和页码互不串用)，不把历史单书证据拓宽。

## 09:35 Share/系统打开的下一阶段静态草案

在本地 Files 合并候选原生测试排队期间，单独准备 [Share 与系统打开草案](../../ci/share-route-draft/README.md)。准确四路径补丁 SHA-256 `e1b8a8468ff22b9c3410a2358a1df9c9c322a959c98c9b97490d88c5f7dd1a5d`，只有合并后确切源才能应用。统一四种类型映射和大小上限，真实 provider 只能选择一种明确支持类型，不再用数组第一项推断格式；扩展名与声明冲突、缺失且无可靠类型、泛型或歧义拒收。单附件 Share activation 与系统文件类型声明对齐，保留现有 onOpenURL 和 copy 入口。静态补丁、前后像、配置与额外差异拒绝通过；Swift 宿主测试代码已准备但未执行，实际 Share / Open In 仍待分阶段 native 门槛，无正式产品修改。

## 回收站原件一致性后续草案

当前 `recover` 只有存在检查；活动重复入库分支直接返回，已归档重复导入仅 PDF 显式核验副本。已准备独立只读 [原件完整性草案及宿主矩阵](../../ci/archive-integrity-draft/README.md)：严格 SHA 命名、普通非链接文件、各格式大小限制、流式 SHA 与前后描述符/路径一致性检查，不改原件。实际接入需先解决主线程阻塞、批量原子性、并发归档/删除/重导、既有模拟合成 ID 及缓存键，绝不为早期测试添加生产绕过。宿主矩阵只用合成临时文件，Shell 语法通过，但 Swift 尚未编译或执行，功能不算通过。不是当前合并产品改动。

## 09:56 合并候选 PDF 原生与完整原片通过（2026-12-26）

[51877895414](https://github.com/jinzhx2026/duo-reader/actions/runs/51877895414) 完整 CI SUCCESS，精确组合补丁与后像在 27.3 iPhone 17 实测通过：实际系统选件/字节/馆藏、原页与重排 20→22、扫描页不做 OCR、重开页 2、页 3 保持重排字号及明确原版保持，双段云端解码和私下认证原片独立全解码均通过。原始加密 ZIP 按摘要核对并私下保存，详见交接。无需重复独立 PDF 同一旧候选。接入六路径合并产品后，`--integrated` 精确 Git 门槛保留，后续原生回归尚须逐项完成；PDF 双书不是本次单书证据。
