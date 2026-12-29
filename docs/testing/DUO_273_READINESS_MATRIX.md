# DuoReader 当前验收状态与并行收口矩阵

快照：2026-12-29 14:30（UTC+8），开发基线 `58133438c2d03dd2dbd85cd4e7af03692605d2a6`。本页是接续索引，不是产品完成证明。详细证据、历史及精确输入见 [开发交接](../../HANDOFF.md)、[接手检查点](../../HANDOFF_TAKEOVER_273.md)、[原生测试手册](DUO_273_TEST_RUNBOOK.md)。两公开仓库此时无排队或运行中的 Actions。仅使用已授权的免费公有测试容量，正式签名和原始证据接收仍有独立前置门槛；不启动未满足前置条件的执行，不重复盲排。

**15:00 更新（UTC+8）**：独立 C25、F04 真实 Swift 通过，新增于下表。基线 `8a89af93173d3d6faf517511e64e05b051a46424`，前序仅文档变化，包括 EPUB 独立冷启证据说明；两库无在途或排队，Duo 原生仍独立待验。

**15:30 补充（UTC+8）**：当前已通过 C25/F04 及之前实际 Swift 保持；无新增合格 Mac、无正在执行或排队的 Actions。独立排查发现 F05 第二次自动刷新会丢失不可用焦点状态、A06 普通导入阅读的外观源遗漏，源修正与真实验收分开。

**16:00 云机更新（UTC+8）**：标准公有免费 [macOS 26](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52475336330) 和 [xcode-27](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52475415760) 均实际获机，独立第三次 [xcode-27 准入复查](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52475570640) 亦获机。前两次仅 OS/分配元数据，第三次公开手册确认受保护目录检查停在 GROUP_WRITE_HOLD；绿色只表示预检成功完成，不表示准入通过。均未执行 Xcode、App 或模拟器。不改变严格门槛或绕过；不是排队失败，也不证明长期容量。当前两库无执行/排队。固定 ShelfAtlasTests `8d2dc2af` 的独立翻页/展开/折回用例经公开源码复核分别在执行字号20→22的公共尾段之前返回，故不能拼接证明同一次字号与折展通过。原有真实姿态、完整句及连续原片等门槛保持独立。

## 1. 证据分级

- **源准备**：精确当前候选、正反变换、源哈希和合成 Python/JS 守门。候选存放于 `ci/*-draft`，不等于已编进正式 App。
- **真实纯 Swift**：冻结输入在真实 Swift 6.4.3/Linux 编译并执行独立 Foundation 夹具。仅验证明示函数/数据模型，不推出 UIKit/SwiftUI、文件系统权限、PDFKit、SQLite 全路径或设备行为。
- **历史原生**：明确记录设备、运行时、提交和用例；不同 SHA、未执行的选择器、不同手机/屏幕不相互替代。
- **当前原生验收**：当前目标源码组合的真实构建、正确设备上的实际正常入口操作、对应状态/原件/重启等独立证据，以及需要视觉/声音时的同次真实原始证据。不得把几何/AX标记、剪辑、合成时序或成功编译当作目检或物理硬件通过。
- 队列未分配是“未执行”，不是产品失败。只有主动工作才计作进展，不按候选数或测试数换算项目完成比例。

## 2. 已有真实 Swift 执行：不要重复已通过的冻结输入

| 分支任务 | 实际通过范围 | 固定公开执行 | 未覆盖 |
|---|---|---|---|
| 主阅读记录（旧版历史） | 56 JSON + 1 Codable，旧 stock 阅读记录 | [52446178951](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52446178951) | 当前 typed 组合另有下行；非持久化 |
| 当前 typed 阅读记录 | 56 JSON + 1 Codable，`de6001158` / `fd27fa19` | [52450390979](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52450390979) | 真实读写、旧/新 writer、不同 PID、并发和原件 |
| PDF 严格字段解析 | 30 合成字段/数值/编码 | [52444059113](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52444059113) | PDFKit 通知、真实原件、双书状态 |
| Word 同段句锚点 | 14 合成锚点与内存记录 | [52450101357](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52450101357) | 实际布局映射、Files、无补滚归架/冷启 |
| 原文基础匹配 | 9 字节/字符边界独立夹具 | 同上 | 最新 worker 边界另见 F03 |
| E02 样书批注原文 | 实际四份样书与严格原文候选，KnowledgeMap `f469228b` | [52454032990](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52454032990) | 真 Canvas、来源导航、保存和完整可见文字 |
| E07 授权及观测可用性 | 两独立程序，LocalInsightRequest `689f17c7`；撤销、新 UUID、旧票据和观测判断 | 同上 | 真用户选择/系统检查/模型执行；无推定已下载或发送 |
| A08 样书保存准入 | 当前纯 helper `d23e59f9`，旧私人记录和真实原句准入 | [52455223721](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52455223721) | 正常书内编辑、选择、延迟保存、持久化 |
| D03 同前缀分类 | 21 例真实纯 helper `da1d78df` | 同上 | 真分类按钮、方向/动态字号和可辨可点 |
| E05 阅读线索 | 当前 KnowledgeMap `4db49dfd` 严格 rows，真实四样书、阅读线索不假记已读、无效/重复剔除 | [52461684144](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52461684144) | 真实 Files、驻留、星图可点/跳转 |
| F03 原件搜索边界 | 当前两个实际 helper 投影 `2dbc7f29`，16 例完整字素/精确 UTF-8、取消/超时 | 同上 | 全 worker、读取实际文件、SQLite、结果 UI、真实跳原文 |
| C 听书翻页确认 | 当前实际 helper 与 LampText、ListeningIntent 三个冻结源，25 例真实编译执行；目标 UUID、文本、撤销续播与确认元数据 | [52465680799](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52465680799) | 真实父级接收/拒绝、实际写入、回调、声音和首声 |
| F04 成组引文决策 | 两份精确 Pure Foundation 源 `06c4ae4c` / `e5680a6a`；6 种非法持久集合被拒，合法未分组、真实竞争、不同段落及解除后可选语义 | [52468622160](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52468622160) | 真实存储/写入、当前两侧原件、明确释放和 UI |

以上独立执行只以冻结的源和公开执行状态/测试手册范围为准，不宣称当前整包或原生通过。E02、E07 两项、A08、D03、E05、F03、C、F04 九个专项是真实编译运行，并非九个原生模块完成。

## 3. 当前可独立收口（未激活，不重复构造同类候选）

| 优先组 | 已准备的具体候选 | 最短新增验收；不足即留待 |
|---|---|---|
| C 听书 typed ACK | [当前纯源25例](../../ci/c-lamp-turn-ack-pure-draft/README.md)，真实 LampText/ListeningIntent/请求 helper；不是早前 audio14 | exact25 已在实际 Swift 通过，不重跑；下一步真实父级接受/拒绝、一次性写入、暂停/退出、恢复、实际声音分开 |
| F04 成组引文语义 | [组释放](../../ci/f04-group-release-current-rebind-draft/)，[纯源 stage](../../ci/f04-decision-semantic-host-draft/STAGE_INPUTS.md) 实际 Python7 | 现有两个精确输出的实际纯 Swift 已通过，不重跑，不再造 stage；下一步当前双侧真实段落、确认/真实冲突/异常清除与持久记录 |
| EPUB 非零锚点 | [第8段独立冷启](../../ci/epub8-cold-alternate-draft/README.md) V2 | 先核暖归架首完整句和原速片；另证实同一模拟器启动周期内 App 正常退出、以新 PID 启动，核对同一二进制、容器、原件和 index7。核对「最近阅读」标题后，从真实馆藏入口点开，全程无重导入或补滚；恢复标记必须来自新 PID，不得沿用旧标记。暖、冷原片分别核对首个完整可读句；字号另测。既有冷测试仍继承旧 signal 等待 ACK 文件存在，不具备新文档逐请求身份、单调发送或 ACK 内容校验；其标准未实现，不能宣称当前通过 |
| E02/A08/B12 | [实际 Canvas→星图回原文](../../ci/e02-canvas-atlas-return-review-draft/README.md)，[样书保存准入](../../ci/a08-curated-source-current-rebind-draft/) | 保留 1pt 实际双击、同次笔记和字号/冷重开；先移到不同页再星图实际滚动到唯一来源，核完整原文/正确页；真实中文 IME 另验，无坐标替代 |
| F03 全 worker | [原件只读](../../ci/f03-explicit-original-scan-draft/) 和 [原文边界/sticky](../../ci/f03-original-boundary-sticky-draft/) | 真实原件读取、字节合法可跳转、部分匹配/未完成不报零、取消换代、显式退出前不回索引；独立观察 SQLite/持有者/写入事件而非单凭摘要。[同请求一次性原件授权](../../ci/f03-original-once-current-draft/README.md)修正同状态界面重入时不重复扫描，完成保留，未完成提示明确重核，不保留旧完成提示；实际导航生命周期仍待 |
| A06 导入阅读外观 | [当前 typed 设置源重绑 V3](../../ci/a06-typed-appearance-current-draft/README.md)（旧全白/普通设置缺失，13+3精确修改，可逆、复用原 helper；真实 Python） | 正常阅读仅纸色/字号/亮度，真实同页打开与 scoped reset，普通全书布局及听书设置不串；两册不同原件/读取锚点、新 PID、动态字号及实际光学，旧 sheet callback 与新会话身份分开。未启用 |
| E06 章末布局 | [当前 typed 被动观察](../../ci/e06-r1-typed-passive-layout-draft/) | 先真实渲染布局、原文字符范围、前向定位、遮挡与落点关系；诊断不计阅读、自动建议或真正模型输出；A06 V3 同档源码改变真实滚动守门，旧 E06 三锚点原为 1/1/0。[既有三 hook 源重绑](../../ci/e06-a06-hook-rebind-draft/README.md)保留实际 A06 guard，9 pins/42+13+3源正反/16控件数据根 Python 通过；未改或执行 helper/观测/接收。旧字段不支持设置 modal/真实遮挡、实际源范围，不作为新 A06 观测证据 |
| F05 跨书主题 | [受控词表测试](../../ci/f05-controlled-topic-fixture-draft/) 和既有灯塔/河道实际 Files 方案 | 两本不同真实原件、已核整段/独立访问、唯一书身份和返回页/句，旧私人笔记不作引文；新合成源不能替代真实 Files。当前新增[失焦后连续刷新](../../ci/f05-verified-reload-unavailable-draft/README.md)精确单 hunk，失效焦点后保持不可用而非静默选择另一来源；初始与显式选择、有效精确恢复原样。实际 Swift/原件/UI 尚未执行 |
| 文件接入 | [系统真实根](../../ci/share-matrix-root-readiness-draft/) 、[有序 save-root](../../ci/share-matrix-ready-receipt-draft/) 、[恰一 item/附件](../../ci/share-route-item-shape-draft/) | Share 和 OS Open 各自独立路线，真实系统可点根/文件、中途取消、精确 UTI 与原件字节、无重复导入、新进程真正重开。当前三格式为首冷端正例；二次冷保存、重复导入、取消/错型/多项拒绝另验，不能沿用 TXT 已有 persistence/span。旧 matrix runner 的 POST 仍锁原四路径，不能直接用于当前 typed + 单附件组合；须先审查精确当前依赖，保留旧 gate。产品显式已知后缀优先的合同与诊断 strict UTI 拒绝不是同一件事 |
| D01/A05 最近书籍、返回书架 | [现有宽度与叠屏恢复候选](../../ci/d01-a05-library-integration-draft/README.md)可两序精确合并（当前 Library 后像 `cdac9735` → `76398c54`），无新增确定缺陷 | 普通机正常 Files 导入一册但先不打开，首/二层空历史四样书；真实依次开 4 样书+导入书，1–4 不补位、第五挤出、重复置顶、各 44pt 命中与无重叠，实际五键与新 PID 冷启；不调用旧测试的归档/恢复路径。随后 Duo 实际折展/换边/叠屏返回 |
| PDF 正常入口原件 | [首次持久化访问二次校验](../../ci/pdf-initial-source-reverify-draft/README.md) 4输入、2既有+1新实际源正反，复用已有 reverify | 先真实原件/正常开书和初始读页，校验失败无写与可靠退出，A/B 原版/重排/独立字号、归架和新PID；不把二次读当文件锁或已观察竞态 |
| 书架及阅读权威 | [整合冻结](../../ci/e01-final-available-dependency-draft/)，[阅读写入](../../ci/owned-text-writer-wrapper-draft/)，[只读旧记录](../../ci/owned-text-historical-preview-draft/) | 完整组合精确来源/依赖复核，正常健康恢复与合法旧冲突只读分离；读写票据、旧回调不写、真实原件和新 PID、PDF 主/侧车分别测 |
| A07/A09 阅读方向和纸边 | [进度预览](../../ci/a07-progress-preview-draft/README.md)；[已有独立原生测试准备](../../ci/a07-progress-native-v2-depth-rebind-draft/README.md)；[真实尺寸准入](../../ci/a09-fixed-trail-actual-fit-draft/README.md) | 旧 Host/pure/compile 不代替真实普通机横竖屏同单页与 Duo 同双页换轴时取消未确认进度；同一真实页/访问记录、显式确认和真正冷启。当前 typed ReaderScreen `16d44ce2` 只有 spread 观察，A07 helper 未入当前组合；仅移除历史 RTL 上下文后可精确重建 `c201fd8e`，逆向恢复，不等于集成。[A07 当前精确重绑 V2](../../ci/a07-current-preview-rebind-draft/README.md) 与 [A09 当前最小组合](../../ci/a09-composed-current-draft/README.md) 已独立真实 Python 复验。A09 caption→fit→tail 等三种合法次序得到 `1db9bc86`，三个 fit→caption 排列在同一精确锚拒绝；Continuous tail 独立 `fbe6e8b9`、既有 helper `9290302b`，不启用。左页饰带按真实剩余宽高、动态字号、不同纸面纹理/折展测完整可见与隐藏，不从合成模型推断实际显示 |
| 归档第二阶段 | 暂停 | 不随其他独立模块恢复或以相邻任务替代 |

### 接入候选依赖复查（只读）

旧 `check_route.py` (`110b80ba`) 的 POST 对 Config/Inbox.swift、DuoReader/PersonalShelf.swift、Share/ShareViewController.swift、project.yml 固定的是精确旧四文件 SHA-256。新的 `13049d31` 单附件候选仍保存旧四后像，同时真实 typed picker + Share 后像 `487acf75`，Share extension 后像 `0e343bb8`；它们不是原来两个 POST。矩阵 `64339460` 的准备逻辑仍调用旧 POST 复验；新 `18aba6af` 只改变 rewrite_test、marks、validate，不改变这条依赖。不要以旧 runner 跳过严格 gate，也不要把 rendered matrix 仅存在于隔离源文本当成测试目标已采用。三生成 Swift 固定 EPUB `094d1267` / PDF `0adf1b2e` / DOCX `3a525f81`；先解决当前源码/测试精确关系，再继续独立实际路线。此处只记录已查明的源码不兼容，不提供或启用 runner。

### 15:04 当前旋转与余量布局源收口（未启用）

- A07：13 exact pins，现有前序3阶段、旧五 hunk 正反及完整逆向，旧 helper 保留。V2 原样输出 `c201fd8e`；根独立 Python 找到并修复校验器缺少实际 `@ViewBuilder` 区段锚，并实测五完整区段 byte-equal、拒现有 helper/篡改源。旧实际 pure display 与 compile 不重复，不计当前 UI。
- A09：6 exact pins，现有三个修改的 6 全排列，3 合法完整逆向、3 在同一确切 caption 锚拒收；连续布局两实际 hunk 独立逆向及 donor helper 精确。根实际 Python 两次复验、拒现有 helper/篡改源，未执行原生或布局测量。
- EPUB 文档审计与源码一致：冷后比对不可变暖 app/scroll frame、不会把同一次动态对象查询当旧值，ink frame 跨进程不推定相同。旧 signal 缺逐请求身份与单调发送/ACK 内容守门，新要求未实现，保留待验，不动实际信号或接收。

### 15:30 独立源交叉核验

- A07/A09 当前组合与旧 E02 测试的 ReaderScreen、SpreadReader、ContinuousReader 三影响源中 14 个实际入口/页码/原版 source selector 出现数完全一致（19 个冻结公开源，真实 Python）。旧整包哈希仍需将新组合另行明确绑定；不推断真实几何或录屏，不重复旧测试。
- A06 当前 typed 导入阅读器缺原有 appearance 入场（全白、只有系统动态字号）。V3 13+3 精确源码修改、14 pins、旧 helper 与四完整权威/笔记/听书区段原字节保持。源只新增 scoped 道具、当前 lease/progress/page UI 会话和 UUID 挂载回调身份，不加入新的持久化写入。根 Python 实际通过且拒旧 helper/篡改；E06旧诊断第三锚点冲突，不直接叠。实际 UI、冷启同页、设置持久化、光学独立。
- F05 当前一次新的精确源修改只保留 verified reload 的既有 -1 不可用状态。11 pins、77 次原有/新增编辑正反与完整逆向、8抽象条件，根实际 Python；篡改源拒绝，另14个 E02 Atlas selector 出现数前后相同。实际正常进入、显式选择另一有效来源、真实原件失效与再次刷新仍待。
- 当前独立笔记组实际精确复重建（CollectionStore4694569c、ReadingRecordde6001158、PersonalShelf65e168f5、ReadingNote9cb9e416、ReaderScreen16d44ce2、VerifiedAtlasNoteEditorfcc7cebb），现有 42/31 抽象控制保持，未发现新确定缺陷，不重复造候选。真实两句两主题旧私人笔记编辑不改变原有出处字节/元数据，显式删除只删该笔记、不同 PID、取消前后提交以及旧回调不关闭新编辑器另测。

### 16:04 三个独立休眠源码收口（未启用）

- E06：旧三 hook 第三与 A06 交互守门冲突。原样保留前两，第三 pre/post 只换 A06 actual guard。实际根 Python 9 pins、42+13+3 编辑正反、16 token 精确数量，篡改源拒绝。旧 helper 不覆盖设置/遮挡且可能在 modal 下触发，明确不支持这些证据；无新 helper/观测/接收/运行。
- PDF：正常首次实际 PDFKit 页面/文字块检查后，原先缺少再次读取已核原件再提交阅读访问。复用旧 reverify、原始数据/摘要/current/取消及原 typed lease/ticket，失败释放 writer 保持真实错误页正常退出，并保留后续 mode/font/line 路径。4 pins、2 既有阶段+1 新 hunk 全逆向以及 5 抽象分支，根 Python 实际通过；不是原件互换竞态实测或锁。
- F03：现有只读授权在同一 SwiftUI request 重挂时存在重复原件扫描、旧完成提示与等待并存。新同 request 一次性消耗；完成结果保留，已经消费未完成则显示中断并需新明确请求，晚旧结果拒绝，普通索引及原件/来源层不变。6 pins、5 原阶段+7 新编辑正反、6 抽象生命周期分支，根 Python通过，真实界面重入/取消未实跑。

## 4. 合格原生环境出现后的优先链（不是执行授权或派发）

1. **Duo 27.3** 优先：历史已确证独立同机补装、准确 Duo 启动与清理（[52229584043](https://github.com/jinzhx2026/duo-reader/actions/runs/52229584043)），不可跨机推定环境。历史纸面实验实际启动/构建后在用例枚举停下；校正枚举后自然开书尚未执行。只有真实当前目标、实际指定用例、正常点书/稳定首原文及合法独立原片才接受闭合外屏自然开书；再分开真实前翻/回弹/纸叠、90°/180°/0°、内外屏映射、同书同句、视觉连续性。两个LCD或普通机不等于折展、实际硬件不等于模拟。
2. **普通 iPhone 17 27.3** 独立对照：真实普通入口（冷启动后进入按钮可点/实际操作）、TXT Files、原始文本/归架保持；然后 EPUB#8、DOCX 长文同段不同句、PDF 双书与各独立布局。旧 DOCX 14 只锚点；PDF 实际通知归因、A/B 原版重排往返与不同字号需另验。各真实结果仅适用于其提交、原件、设备和过程。
3. **交互/辅助功能**：D02 大厅独立稳定实际角度与书籍结果真实点按，D03 动态字体/方向码真实可辨可点，E02/A08/B12 实际原句/编辑/中文输入，B10 实际系统减动效切换顺序，C 听书真实取消/声音，E07 明确授权实际流程。之前纯程序或旧原生有限场景不重复算通过。
4. **受物理条件影响的独立验收**：实机折叠、半折、倒扣、双屏呈现、人眼原速纸面、真实声音与触感。历史 Duo 原始视频有重复 PTS/解码数量差异；不删帧、重排、重编码或降格把原片拒收变成通过。未取得可信视觉证据，不承诺发布。

继续并行独立源工作，但先收口已有明确候选和不重复测试；既有真实通过范围按 SHA 复用，当前整包与实际正式操作仍独立验收。
