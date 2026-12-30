# 知树阅读 · 多格式支持边界与原生回归矩阵

状态：2026-12-31 01:06（UTC+8）HTML 独立实际结果后；公开证据以正式源码及已记录的真实运行区分。开发/验证分支 `codex/shelf-atlas-273`，独立测试仓库 `jinzhx2026/duo-cloud-ci` 只是 CI，不是第二套产品。源码/独立测试通过不等于已接入正式 App。

## 1. 正式入口和当前结论

正式产品五根保持 [1cede001a6f0767e31b81f4980e47b206ff31c60](https://github.com/jinzhx2026/duo-reader/tree/1cede001a6f0767e31b81f4980e47b206ff31c60)。当前实际 Files 入口仍只支持 TXT、EPUB、PDF、DOCX；其余均尚未启用正式导入。关键源码：

- [PersonalShelf.swift](https://github.com/jinzhx2026/duo-reader/blob/1cede001a6f0767e31b81f4980e47b206ff31c60/DuoReader/PersonalShelf.swift#L45-L55)：`ad378abbd5e015fba5a144a9e52a29a7a9bcb516`，现有系统 picker。
- [LibraryView.swift](https://github.com/jinzhx2026/duo-reader/blob/1cede001a6f0767e31b81f4980e47b206ff31c60/DuoReader/LibraryView.swift#L495-L511)：`73ee907b5a7f391022f3b0da3a3c312057e6f882`，正常 Files 回调进入旧 receive。
- [CollectionStore.swift](https://github.com/jinzhx2026/duo-reader/blob/1cede001a6f0767e31b81f4980e47b206ff31c60/DuoReader/CollectionStore.swift#L651-L827)：`523db497f38d35e92b6376ee8553f51204928efb`，旧接收、扫描、归档及原件身份；L724 明确四种扩展。
- [ImportedBook.swift](https://github.com/jinzhx2026/duo-reader/blob/1cede001a6f0767e31b81f4980e47b206ff31c60/DuoReader/ImportedBook.swift#L71-L150)：`e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d`，旧 `.doc` 明确拒绝，DOCX 8MiB、EPUB 128MiB/受限解包 32MiB、TXT 8MiB 严格 UTF8 或带 BOM 的 UTF16，拒绝 NUL。泛型正文分支绝不是其他格式已支持。
- [PDFVolume.swift](https://github.com/jinzhx2026/duo-reader/blob/1cede001a6f0767e31b81f4980e47b206ff31c60/DuoReader/PDFVolume.swift)：`a9cd5506afd1a33c977e4ba1b5cf22297ccbe2d1`，实际 PDFKit 原版页和独立可靠文字层重排；非 OCR。

## 2. 用户能看到的三个不同概念（另有 HOLD）

1. **原版视图**：实际按原件版式显示，PDF 的 PDFKit 原页属于此类。没有经过真实原版 renderer 验证的 Word、EPUB、RTF、HTML/ODT/FB2 不得把正文或源码标为原版。
2. **源文（非原版排版）**：精确解码的文本/Markup/RTF 语法/CSV/JSON 等字面内容，不代表网页、表格、PDF 或 Word 原始视觉；HTML、Markdown 链接/图片/脚本及表格公式等必须惰性显示，不执行、不外读。现有 TXT/EPUB/DOCX 正文展示有既有段落处理，也不是逐字节源码查看器。
3. **自适应阅读**：由用户显式选择、按每个已验证原件独立记录偏好，只有可靠整件解析成功才显示有限重排；与源文、原版模式分别保存位置。若无真实可靠映射，不承诺跨表示同一句。
4. **HOLD / 原件已保存，暂无法显示原版**：内容不可靠、格式不支持或不能安全解码，原件保留，明确告知原因；有效源文可回退，不能安全显示的不得造文字、伪造版式或自动转换。原件始终与派生表示分离，不改写、不自动重命名或合并。

## 3. 已有正式格式：普通 iPhone 原生历史与仍欠验证

| 格式 | 现版能力与真实历史证据 | 仍未闭环 / 下次验收 |
|---|---|---|
| TXT | 普通 iPhone 17 / iOS 27.3 / Xcode 27.3 正式源码 [51900017492](https://github.com/jinzhx2026/duo-reader/actions/runs/51900017492)：真实系统 Files 保存、选件、80B 原件逐字节、唯一馆藏、两段正文、听书入口及关键原片。独立真实 Linux FD/stock decoder/同一 bytes SHA/私有发布 [52784877183](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52784877183)。 | 听书入口不等于音频首声。真实冷重开、取消/重选/重复/异常原件无损、不同编码和长文本还须复验。旧正文提取过滤仅无字母/数字的独立标点/emoji 是问题，不应直接改历史段落索引；新增展示须保留其 namespace。 |
| EPUB | 普通 iPhone 17 的 [51884295570](https://github.com/jinzhx2026/duo-reader/actions/runs/51884295570) 实际导入、5481B 原件、唯一馆藏、题名作者、16 段线性 spine、听书入口可用；但原生重开回到首段，整体红。临时候选 [51932303080](https://github.com/jinzhx2026/duo-reader/actions/runs/51932303080) / [52057796294](https://github.com/jinzhx2026/duo-reader/actions/runs/52057796294) 第16段恢复功能通过，原片严格时间轴未闭环，不是正式修复。独立 Linux 完整 parser/FD [52786436726](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52786436726) 与真实源 locator 独立进程 [52730604664](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52730604664) 通过。 | 正式 stock Linux cold UserDefaults 缺失 [52729529941](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52729529941) 保留红，不能推断 iOS 失败。实际第8段完整原句、无滚动 warm 与真实 cold 重开、同运行原片/PTS/独立视觉验收。EPUB 现为正文布局，非出版原件 CSS 视觉保真。 |
| PDF | 单书精确合并候选 [51877895414](https://github.com/jinzhx2026/duo-reader/actions/runs/51877895414) 普通 iPhone 17 27.3：真实 Files、151383B 原件、唯一馆藏、实际原版文字图表、20→22 磅、扫描页明确未做 OCR 且仅原版、归架页/模式/字号和原片过。双书 [51909669528](https://github.com/jinzhx2026/duo-reader/actions/runs/51909669528) 两本真实导入正确、A22/B26 操作到 B 关书，但书架命中异常未完成交叉重开。独立 Linux 双书私有原件/进程 [52729252161](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52729252161)；身份预检 [52790514869](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52790514869) 明确 PDFKIT=NOT_RUN。 | 一书通过不能代替双书；B 第2页 26pt 重排→原版→归架/重开原版→重排26，A 第3页22 保持、A 扫描页真实非空原版地标；实际冷重开、逐书原件/位置、独立 PTS/原片。文字层不可靠、扫描和图表保留原版，不引入 OCR。 |
| DOCX | 正式 [51902245237](https://github.com/jinzhx2026/duo-reader/actions/runs/51902245237) 普通 iPhone 17 27.3 完整成功；[51870358595](https://github.com/jinzhx2026/duo-reader/actions/runs/51870358595) 候选实际 Files、11段、标题、表格、脚注、原件逐字节、短样本重开及听书入口有原生证明。现为正文重排，保留图形在原件中，不显示 Word 原版布局。独立 Linux 全 parser/FD [52788419461](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52788419461)、同段 source span [52732312640](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52732312640)、独立冷伴随记录25 [52766110293](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52766110293) 通过。 | 长文 [52120284895](https://github.com/jinzhx2026/duo-reader/actions/runs/52120284895) 真失败：首段和目标段同时可见。A/B 同段不同句的首次完整可读原句、真实无滚动归架重开，统一60s门槛及原片。QuickLook 私有预览 lease 本地旧/新8+8 [52764052040](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52764052040) 仅 Linux，不证明实际 Apple canPreview、Word 原版视觉或安全性。 |

**证据等级：**上表普通 iPhone 的历史原生不能替代实际 Duo 27.3 原生。Duo H0/目前隔离实验、编译、元数据和 P0 正式阅读专项各自有严格限制，不应当作这些格式的实际 Files、双书、冷重开或原版视频已经通过。本矩阵不把实验或源-only结果计入正式产品。2026-12-31 01:06 的 [当前验收队列](DUO_273_CURRENT_ACCEPTANCE_QUEUE.md) 记载标准 GitHub 与 Bitrise 已实际获得宿主但均 GROUP_WRITE_HOLD，未取得新的合格正式原生宿主；不等于 27.3 或产品失败，也不能降低保护门槛。

## 4. 已实际测试的未接入类型

以下均是独立 Swift/Linux 合成输入，实际编译执行，与正式 Files、馆藏、冷重开、原版渲染、听书均分开。编号与控制数各自独立，不相加为产品验收。新增格式当前默认只允许保留/安全展示候选，不启用生产。

| 格式 | 已实际验证的限制能力 | 真实证据 / 未支持 |
|---|---|---|
| Markdown .md | 1MiB，严格 UTF8/BOM/CRLF 原始源文；显式基本标题重排，fence、链接、图片、HTML/JS 仅字面；坏编码/NUL/FEFF-only HOLD。独立 source byte/Character 和 adaptive row/Character 分开。 | [52732082429 14](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52732082429)；[52796908977 40](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52796908977)。实际 parser `848467a5`+mode `09842569`。真实 `.md` Files 尚未启用。 |
| HTML / HTM | 1MiB，严格 UTF8 literal 源码（非网页原版）；显式闭合无属性有限纯文本标签和固定实体一次解码，复杂/未知语法返回安全源文，坏编码/无源文 HOLD；JS、DOM、网络、文件外读禁止。 | [52733691308 32](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52733691308)、[52738967795 24](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738967795)、[52798464149 41](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52798464149)，parser `0978d109`。同 digest 的 html/htm 不能自动重命名或新增馆藏。 |
| CSV / TSV | 1MiB，严格UTF8源文，显式有限分隔文本单元格（引号、CRLF、嵌入换行/分隔符），公式样式只作惰性文字，坏结构回源文。不宣称 Excel 编辑/公式计算/原版表格。 | [52735193873 35](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52735193873) parser `96f9aca9`；与其他明确扩展阶段 [52738967795 24](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738967795)。 |
| JSON | 1MiB，严格UTF8原文，显式有限词法阅读，数字原始 lexeme 保留、不擅转换巨数或执行；重复 decoded key/坏语法回源文。 | [52737197246 69](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52737197246) parser `7086e312`；阶段 [52738967795 24](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738967795)。 |
| RTF | 1MiB，有效严格 ASCII 源码语法（非格式化原版）；显式有限控制/签名 BMP Unicode 转纯文，复杂字段/字体表/嵌入对象等返安全原文或 HOLD，不执行。 | [52767450645 50](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52767450645) + [52788967161 29](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52788967161)，parser `2012745e`。不支持任意 RTF 或 RTFD，未实际验证 Apple/QuickLook。 |
| ODT | 8MiB ZIP，1MiB aggregate XML，strict mimetype/manifest/namespace/CRC/三成员约束，默认 ORIGINAL_HELD（无原版或可安全 literal），仅明确选择有限纯文字重排，复杂/未知全包 HOLD。 | [52770772628 38](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52770772628) + [52791660682 34](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791660682)，parser `b7cdab53`，精确官方 ZIPFoundation 0.9.19。 |
| FB2 | 4MiB严格UTF8/XML固定namespace/元数据/正文/section，默认 ORIGINAL_HELD；明确选择有限纯文字，实体/图片/binary/链接/复杂拒绝，无外读。 | [52774670390 42](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52774670390) + [52794013581 41](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52794013581)，parser `6f054f1b`。并非完整 FB2/XSD 或 FB3。 |
| 旧 DOC | **未支持**。必要 CFB/FIB shape 检查的 positive 仍 HELD，甚至非元数据改变仍可能 shape 通过。不能据此鉴别合法 Word、原版渲染或安全性。 | [52768884844 43](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52768884844) 仅结构诊断，不导入、不开 QL、不在线转换。 |
| 其他纯文本/未知格式 | 暂不启用更多扩展名。普通 `.txt` 之外不是泛型数据支持；后续按实际用户样本、明确格式、安全解码/原件/原版能力单独评估。 | 不自动扩张 `.data`、Share、Inbox 或 OS Open。不同格式同 raw digest 不自动 relabel、合并或新建重复馆藏。 |

## 5. 实际最小 Apple 回归矩阵与收敛顺序

每组用真实正常入口、独立新 lease/实际 device ID、准确 source/build selector、原件 SHA/唯一 catalog、独立持久位置、原始速率未剪录屏及同次独立解码/PTS/目视验收；真实冷必须原进程结束、同一 boot 新进程再进正常书架，不能临时 seed/flags/旧恢复 overlay。普通 iPhone17 比较不替代 Duo19,4 的正式27.3/真实内外屏及 hinge。H0/隔离实验可以作其明示范围内功能观察，但不继承正式保护或原片合格结论。

| 优先级 | 独立回归 | 最小真实验收 |
|---|---|---|
| P0-A | 现有 TXT + D04/D10 实际库安全 | 先一次正常 Files 80B、唯一馆藏、两段正文；再取消/重选/同格式 duplicate/异常实际无丢失，正常冷重开与实际音频首声。源 FD、SHA、真实当前 catalog generation/owner、无覆盖 publish/re-read、stage 释放必须先成为真实 App 同一存储主体。 |
| P0-B | 用户优先 Word/PDF | 短 DOCX 11段/标题/表及脚注/源字节/短重开；PDF 单书原版图表/混合文字、20→22 及无OCR扫描页。Word 原版能力单独实际受控私有 copy + Apple per-item canPreview/离线安全/真实画面；若未证明，显示未支持原版。 |
| P0-C | 长 DOCX / 双 PDF / EPUB 三份独立 native | DOCX A/B 同段不同句各一 fresh lease、60s绝对无滚动且原片首句；PDF A22/B26 原版→归架重开原版→重排26 不串书，A2真实扫描地标；EPUB 第8段完整首句，无滚动 warm/cold、真实同原件及严格原片。不能仅 AX/行号/页号。 |
| P1 | 第一新 Files 类型 .md | 实际新 build 先复验现有四格式不退化，再独立新类型严格 type + suffix、实际 asCopy callback、原件 SHA/no-clobber、两书默认源/显式自适应、重开偏好和位置互不影响；坏UTF8/取消/重选/同字节TXT冲突不覆盖；若 mixed TXT+MD，旧 dormant carrier 是 legacy receive 先于 MD guard，**不能宣称整批原子**。 |
| P2 | HTML/CSV/TSV/JSON | 按明确扩展分别验证真 Files 与独立书 mode/位置、安全 literal/有限 adaptive、复杂/未知/同digest不同后缀不覆盖、不执行 HTML/资源或公式。 |
| P3 | RTF、ODT、FB2 / 旧 DOC | 只启用已验证安全子集并明确无原版可预览时 HOLD；真正原版 renderer 与选件/保真/安全单独过关。旧 DOC 在有用户实际需求和真实合法样本/原件校验及受控原版可用性之前继续拒绝。 |

D04/D10 当前已有实际 Linux 私有协作目录 [52747856705](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52747856705)、阶段释放 [52754592267](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52754592267)、断点 [52756315734](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52756315734)，持久收据 [52797430094](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52797430094) 尾部仍 `HOLD_TAIL_UNANCHORED`；均非正式 catalog owner/Apple 跨进程 CAS/断电证明。真实 Apple 收敛优先于不断扩展合成格式数值。无付费第三方库、在线转换、OCR 或脚本运行；听书仅可靠文字层，原生入口与真实首声、音轨、同句恢复分别验收。

详细历史及严格原片范围见 [接管文档](../../HANDOFF_TAKEOVER_273.md)、[原生测试 Runbook](DUO_273_TEST_RUNBOOK.md) 和 [当前验收队列](DUO_273_CURRENT_ACCEPTANCE_QUEUE.md)。本文件仅公开安全的格式支持矩阵，不含任何原始文件/媒体/用户信息或私密接收材料，也不激活工作流或产品路径。
