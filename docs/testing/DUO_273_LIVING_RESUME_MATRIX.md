# 知树阅读 27.3 · 持续接续与最小验收矩阵
2026-12-26 22:31（UTC+8）快照；基线 `8f75df7147c8ec7e56fbadef172ecd4bc11dda9b`。正式产品 `1cede001a6f0767e31b81f4980e47b206ff31c60` 的五产品路径未改。本矩阵补充 [最新交接](../../HANDOFF_TAKEOVER_273.md)、[原接续方案](DUO_273_RESUME_PLAN.md)，不更改 ROADMAP 50 项历史统计。历史记录、当前功能实测、原始取证验收、真机是不同层级。

## 当前原生收口与优先队列

| 范围 | 实际已取得的证据 | 仍需验证 |
| --- | --- | --- |
| TXT、DOCX、单册 PDF | [TXT 51900017492](https://github.com/jinzhx2026/duo-reader/actions/runs/51900017492) 80 B 两段、原始账本复核；[DOCX 51902245237](https://github.com/jinzhx2026/duo-reader/actions/runs/51902245237) 34090 B、11 段、表/脚注、原件保留与重开；[PDF 51877895414](https://github.com/jinzhx2026/duo-reader/actions/runs/51877895414) 单书原版/22 磅重排、扫描页、非零页级重开，精确组合已接入正式产品 | 不重复已通过的单件导入；DOCX 短件不等于非零锚，PDF 不等于 OCR/原段/双册隔离；朗读入口不是实际声音 |
| EPUB | [51884295570](https://github.com/jinzhx2026/duo-reader/actions/runs/51884295570) 原基线真实导入但重开第一段；[51932303080](https://github.com/jinzhx2026/duo-reader/actions/runs/51932303080) 被动观察及 [51937457741](https://github.com/jinzhx2026/duo-reader/actions/runs/51937457741) 无重型观察的独立候选实际 XCUITest 1/1、spine 0/7/8/15、归架正常点击、不滚动恢复第16段（索引15）；后者精确解码器预编译并执行，原始 PTS 重复，整体 FAIL | 仅功能通过，原始严格取证未过，正式产品仍为 1cede001。候选 `ci/epub-resume/position.patch`，阶段 readiness 只属测试同步；不把 shared-return 产品假设当作修复。待严格原片及 TXT/DOCX 共享阅读回归后再考虑单差异集成，不重写历史组合 gate |
| 双 PDF | [51909669528](https://github.com/jinzhx2026/duo-reader/actions/runs/51909669528) 两件导入，A p3/22磅、B独立 p1/20→p2/26，第二次归架 AX 命中无效；[51935266535](https://github.com/jinzhx2026/duo-reader/actions/runs/51935266535) 首件真导入，第二件旧测试误从实际本机目录退回 Browse Locations，未选第二份；原片重复 PTS，整体 FAIL | [51940123229](https://github.com/jinzhx2026/duo-reader/actions/runs/51940123229) 已分配后终止取消，无日志/密文且实际UI未知。180m协作预算、源准入、独立UUID、外层加密上传及二审反例修复完成离线；未来新精确父提交入口、实际Mac仍待，不重跑旧任务，不承诺硬截止。 |
| Duo 封闭及展开 | [51913475462](https://github.com/jinzhx2026/duo-reader/actions/runs/51913475462)、[51923635364](https://github.com/jinzhx2026/duo-reader/actions/runs/51923635364) HEVC 及 [51928614769](https://github.com/jinzhx2026/duo-reader/actions/runs/51928614769) H264 三次真实闭合功能成功，实际466×678pt、1398×2034、真实文件/80 B/原文，三次独立原样均重复原始 PTS、整体 FAIL | 停止盲换 codec；[51948205430](https://github.com/jinzhx2026/duo-reader/actions/runs/51948205430) 未分配取消无接口结论。`ci/duo-host-help-draft` 五条50秒私有宿主帮助探测、`ci/share-persistence-host-help-workflow-draft` [51960754649](https://github.com/jinzhx2026/duo-reader/actions/runs/51960754649) 独立Share+宿主帮助已排队，steps=null，暂无底层接口或真实Share结果；真实设备映射仍须实际证据，再进行独立 `ci/duo-transition-workflow-draft` 外→内→外。 |
| 双取消 | [51921129014](https://github.com/jinzhx2026/duo-reader/actions/runs/51921129014) 旧UI/独立原片通过而云端编译超时；[51954966760](https://github.com/jinzhx2026/duo-reader/actions/runs/51954966760) 新预编译原生1/1、准确两次取消、无导入/书籍/pending、空馆藏、清理和原始 sample gate、私下独立重放均通过 | 不重复已通过双取消，不扩大至其他设备/流畅度 |
| 系统 Share/Open 与冷重启 | 既有真实本机 TXT/DOCX/PDF 没有覆盖独立 OS association、extension 或进程重启；原 Share 测试在 Browse location row 可能误认真实根 | `ci/share-persistence-workflow-draft` 已有分离 Share/Open 的独立休眠生成器；[51960754649](https://github.com/jinzhx2026/duo-reader/actions/runs/51960754649) 为 Share+宿主短帮助独立入口，已排队尚无真实结果。真实 TXT 入口先完成；真实选件/UTI、归档且无待处理、明确 terminate→notRunning→正常重新 launch、再读原文、原件与唯一条目不重复。其后只扩充尚未经验证的格式，避免 smoke 和 matrix 重复跑同一路径；真实 provider basename/UTI 不合时收集失败诊断，不降条件 |

## 历史范围只保留原证据，不扩大

- B04–B10：[内屏首次开书 51712820735](https://github.com/jinzhx2026/duo-reader/actions/runs/51712820735) 后背景渐退、真实 180° LCD-1 与双页原文；[51709939422](https://github.com/jinzhx2026/duo-reader/actions/runs/51709939422) 中间角度可见但背景跳黑。参见 [内屏测试](DUO_273_INNER_FIRST_OPEN.md) 及最新交接。12-25 已有外屏正反翻、短拖、固定样书的 1/3/7/6 双侧叠页和红丝带归架/退签证据；B05/B06 只几何/自动化，B09 固定样书；不同书位、纸色连续、减弱动态、硬件触感另验。不重复完整旧轨迹。
- B11/A08：历史 [内屏稳定左卡右句及关闭恢复双页](https://codemagic.io/app/6b2cd8db02fc83e8b9f15151/build/6b2d05f62ec2fb6a1d443f63) 已有分项；普通书本实际展开、折回和约90°半折保句与 **Atlas 打开时** 实际切屏不同。ReadingModeVideoTests/FolioTests 的 fixture 对照只能算模拟布局。
- E06/F05：[Duo 51237921710](https://github.com/jinzhx2026/duo-reader/actions/runs/51237921710)、[iPhone 17 51234298430](https://github.com/jinzhx2026/duo-reader/actions/runs/51234298430)、[集成 Duo 51245819993](https://github.com/jinzhx2026/duo-reader/actions/runs/51245819993) 有隔离宽段驻留、重启、等长换件拒绝/还原和记录不改证据。未完整重看原片，存在约60秒 VFR 间隔；[51250580101](https://github.com/jinzhx2026/duo-reader/actions/runs/51250580101) 早 background 缺口。不把 seeded 路径当两册真正 Files 现场采集。
- F02/F05：[50864493022](https://github.com/jinzhx2026/duo-reader/actions/runs/50864493022)、[50870601277](https://github.com/jinzhx2026/duo-reader/actions/runs/50870601277)、[50876178625](https://github.com/jinzhx2026/duo-reader/actions/runs/50876178625) 历史按书第20段、错版本/未访/等长变更/退馆拒绝恢复、同名主题切书/邻点返回、记录不改；隔离自编 EPUB、预置记录和故障控件，不是两册实际 Files。现有 AtlasSourceCheck/VolumeSnapshot 核原件摘要、访问、版本与原段。恢复 fileExists 缺口是独立 `ci/archive-transaction-draft`；不宣称已产生假引文。
- F03 历史169册21632段及取消/失效探针不支持全局改造；F04固定词义旧专项、旧中断和 Metal 未过，不为绕过而停3D；E07端侧模型与撤回未集成。共现不等于语义推理、自动合并。PDF仅页级，DOCX原段候选独立验。

## 当前依赖门槛后的三个最小、不同的原生用例

1. **真实同句与批注 / DOCX 原段出处分别验收。** `ci/txt-passage-d09/FilesPassageTests.swift`（FilesRootTests/testExportPickSearchAndRead）、最新 `ci/txt-passage-root-draft` 真语义 Files readiness 和 `ci/txt-passage-root-workflow-draft` 独立生成器（原生未跑）。[51950954564](https://github.com/jinzhx2026/duo-reader/actions/runs/51950954564) 已实际通过真实搜索、第二段、上下文、原文返回，笔记面板正确显示真实引文但旧 AX firstMatch 错选背后正文，未保存。[51958185688](https://github.com/jinzhx2026/duo-reader/actions/runs/51958185688) 新独立 modal selector 实测1/1、实际批注保存/重开/来源位置及存储全部通过，原始PTS独立严格、云端解码有账本；仅shutdown超时清理未确认、整 CI FAIL，最终原始gate/binder未执行，不重改已过功能。精确UUID独立清理候选另行审查。实际80 B Files→不存在的查询→唯一第二段“木船绕过浅滩，驶向灯塔。”及邻段→真实 passage-read→双击该源、保存/重开批注；独立 host 核真实 reading record/paragraph/quote/revision。不是再跑单纯导入。另用 `ci/docx-provenance-native`（DOCXProvenanceTests/testRealFilesSearchTamperRestore）及 `ci/docx-provenance-workflow-draft`：实际34090 B→D09原段→同长度合法 ZIP 元数据修改拒绝→恢复且进度不改；单连续严格原始账本。通过后才评估 DOCX 知识树。
2. **纸页 + 原生 Duo 星图打开时折展仍保同一句。** 固定《雾港来信》外屏实际第2页完整句→真实180°内屏稳定1/2→打开独立左卡右句→星图仍开启时真正折回→外屏单第2页、面板收起→再展开默认1/2与原句→重开/关闭星图锚不变。复用 `DuoReaderUITests/ShelfAtlasTests.swift` testShelfInnerAtlasPage2（anchor=2、951×669、左卡右句、无重复 ink）与 testShelfFoldPage2 原生 hinge/settled；`ci/record_shelf76.py` 12-atlas-inner、`ci/record_duo.py`、`ci/duo-transition-d09/{transition_host.py,decode.swift}` 双LCD映射/配对门槛作代码参考，不复用不同用例回执。新 `ci/atlas-fold-native-draft` 已有最小真实测试候选及18项离线检查，仍需真实映射后的独立 paired host；不能套用旧验收。ReaderScreen.onChange(layout.spread) 重置 mode/panel/showAtlas 保留 record.page 是待验合同。只证明实测稳定状态；动画期间切屏另需真实共同时间锚证明尚未结束，禁止 -foldDuringExit、-switchLab 或固定等待冒充。真正两原片、逐样本时间/尺寸及动作原速复核；关键中间帧缺失则标未证实。不重复已证稳定开合、普通 fold、inner-first。
3. **两册实际 Files 导入后的知识树出处。** 依赖 EPUB 真归架/非零的完整严格验收及 TXT 真同句；EPUB 候选已有实际功能但录屏 PTS 红。复用 `ci/d09/FilesRootTests.swift` 与 donor；`ci/epub-d09/EPUBRootTests.swift` 与 build_fixture.py，真实导入 OrbitHarbor.txt(80 B) 和 PocketOrbit.epub(5481 B、16段)，实际可见段驻留并由 host 实读 capturedRevision/dwellRevision、完整段、段号，1.4s 仅门槛不能独立证明。共同主题“灯塔”，明确排除样书来源；真实 library-atlas/topic-index/tree-entry-灯塔，切换两册出处，按书目录 atlas-book-<digest>、atlas-passage-<observed index> 与真实 citation-original/citation-book/段号/实际 import-1 ID，保持层级、焦点、位置，前后真实 record/paragraph 不改。主题引用按 KnowledgeMap.quote(for:) 验，按书原段才要求完整段。复用 `ci/BookSourceTests.swift/testRoundTrip`、`ci/TopicReturnTests.swift/testReturn` 真 selector/拒绝/返回断言；不运行 `ci/book_sources.py`/ `ci/topic_return.py` 预置记录或 fixture-archive/recover。新 `ci/knowledge-two-files-{draft,ui-draft,host-draft,lifecycle-draft}` 已有真实双donor编成、13阶段read-only ACK、专用生命周期候选，各自11/8/16/13项离线通过；真实Mac/严格原片及实际全套receipt门槛未验。先验两册现场采集、切出处、按书返回，实际归档恢复与等长变更拒绝另批（先独立 archive transaction）。不额外扩大视觉/聚类/大库故障。

## 原生激活和停止规则

- 真正 27.3 Xcode 27C47 / iOS 24C64；Duo iPhone19,4 实际 hinge/LCD，普通机独立对照。一次只激活一个免费共享 Mac 任务，不降级、不买额度、不碰 main、不发布 IPA；其余可并行做不同离线候选和审查。
- 每次以实际最新父提交锁定正式产品、支持文件、用例、真实工具链和有限历史深度；独立新工作流/专用证据白名单；旧 `.github/workflows/shelf-atlas-273.yml` / `codemagic.yaml` 仅作历史参考（曾传明文 evidence），不直接激活。
- 新工作流唯一公共 artifact 为当前 v3 接收方密文 object.age；不公开原始录像、诊断明文或密钥。原生录制完整实际 encoded sample-table、逐帧 PTS、独立解码、尺寸/SHA、原速实际动作；双屏时窗不等于光学同步。只有真实成功及严格原片证据才能验收；失败区分 UI/设备/原始重复/解码器/分配，不反复提交同一未分配例、不拼不同运行的录像。
- 本快照提供当前分层结果与独立候选，实际运行及认证回执以最新交接和证据为准。

## 23:02 增量状态（2026-12-26）

- [Share + 宿主帮助 51960754649](https://github.com/jinzhx2026/duo-reader/actions/runs/51960754649) 及 [双 PDF 180m 51962903535](https://github.com/jinzhx2026/duo-reader/actions/runs/51962903535) 均未分配即取消，无原生步骤、日志或密文，不视为产品失败或通过。不连续重投同一入口。
- 六模块精确冻结源（E06本地章末要点核心、D05分类稿冲突、D06旧定位请求、B08实际落页力度、C听书意图、D10归档恢复事务）16 个产品路径联合隔离应用和 3 项防重叠/前后像检查通过。唯一新的 [51965052189](https://github.com/jinzhx2026/duo-reader/actions/runs/51965052189) 为精确 27.3 单次六模块 Swift fixture 和编译，尚未分配；不含 UI、安装、录屏或正式原生验收。失败亦保留加密诊断。
- 正式产品仍是 1cede001；OS Open、EPUB、DOCX 非零锚、Duo 实际切屏与双册知识树各自门槛不变。新开发候选与此原生入口及前六冻结模块分别版本锁定，后续按实际依赖再核验。
- 23:09 实际运行更新：[51965052189](https://github.com/jinzhx2026/duo-reader/actions/runs/51965052189) 已完成分配；全部六模块（归档两组）实际Swift编译/fixture及共享reader测试通过。旧共享馆藏测试提取Book.swift未包含VolumeSnapshot，先于完整App编译中断，整体FAIL。加密诊断已认证。下一独立入口修复确切测试依赖，保留源与历史结果，不把独立fixture通过当应用或UI验收。
- 2026-12-27 00:00 实际首批完整编译验收：[51969990602](https://github.com/jinzhx2026/duo-reader/actions/runs/51969990602) terminal SUCCESS，真实Xcode27.3/27C47 arm64，App/BookShare/XCTest编译及真实二进制/候选编译输入验证、16源码路径与2精确生成plist最终范围均通过。此前真实7组fixture/共享reader、共享馆藏证据独立保存。此非真实UI或设备验收；候选未正式合入。第二批独立编译与D10/A03真实功能门槛分别推进。

## 01:00 增量状态（2026-12-27）

- [第二批 51975693900](https://github.com/jinzhx2026/duo-reader/actions/runs/51975693900) 实际7/9主机Swift fixture通过、30路径严格App/BookShare/XCTest编译及生成物范围通过；D07真实目录Unicode别名合并和E06完整字符边界fixture各失败，整体FAIL。独立修订及新增回归见 [最新交接](../../HANDOFF_TAKEOVER_273.md)，最终 [51977744622](https://github.com/jinzhx2026/duo-reader/actions/runs/51977744622) 已锁新候选10组及完整严格编译，01:00仍未分配；没有本次新Swift或UI结论。
- 正式产品仍为1cede001。D10接续采用新 ci/archive-live-workflow-v3-draft 独立结构化原生回执，A03采用新 ci/a03-decoder-preflight-workflow-draft phone-only独立严格原始门槛；按最新Runbook逐项执行并私下确认录屏，不把编译或合成结构检查等同于产品验收。

## 01:10 增量状态（2026-12-27）

- 第二批最终51977744622未分配取消，无新Swift结果；修订待全量真实门槛。D10独立真实51979727661已分配，停于REGRESSIONS，未到Toolchain/UI，无artifact。实际浅256离线完整85项在规范路径通过；符号链接TMPDIR模拟Darwin真实路径别名独立复现旧test_lifecycle误报。新 ci/archive-live-workflow-v3-tmpdir-draft 仅用于后续不同精确入口，改用规范私有临时根、完整八组原断言和固定公开组状态；真实Mac确切异常仍未取得。原生、加密和原片门槛不变。
- F04分组确认故障、E01/E02连续版批注事务、A06导入书阅读设置三个独立产品候选已完成离线源码回归。E02与A06各自精确有序重基第二批30源码路径，单独各31路径；A06 ordered PersonalShelf post 6fd3aa06e6bb3034ab912571a79e82b068610d75b6c5af87cc2a4ad36147c926、LampSettings post 5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce、OwnedReadingAppearance 9e207478a21b06cda3102fe110722a10eb70083b22cbf7028d729268c3f6f57a，其余28路径精确不变，A03/D10安全区域与E07显式授权/回收逻辑保留。两种候选均未真正Swift编译/UI，不改原30路径门槛；实际组合32路径及F04另设显式验收。正式产品仍1cede001。
- 根随后对精确第二批30路径在隔离副本实际依次应用E02 ordered、A06 ordered、F04三独立补丁，全部 git apply --check/实际应用/diff --check 成功，7个预期改动后像完全匹配，总共34产品路径。此仅源码组合可行性，不是Swift编译或产品验收，不改旧30路径gate或正式产品。
- 按01:07最新测试手册增加规范临时根后每脚本固定名、UTC BEGIN/END、真实exit状态，以及校验后Python数字版本/平台/架构。全八组85项及git clean原断言不变；raw日志仍不公开，失败不进入原生。独立V2离线生成/别名回归及退出状态测试通过。

## 01:30 增量状态（2026-12-27）

- D10 [51981046004](https://github.com/jinzhx2026/duo-reader/actions/runs/51981046004) 实际85项Mac前置回归全部通过、工作区干净；真实失败回执认证、127文件准备后像与根独立重建完全匹配、专用设备UUID清理确认。失败位于create确认之后至created记账前，未编译/boot/真实UI/原片。仅对无匹配追加有界确认和真实私有失败取证候选，错误身份不放宽。旧Mac异常仍未取得；不改历史红灯。第二批最终候选先转新的单次准确重绑定；三独立新产品候选仍待Swift/UI。

## 01:35 当前唯一真实作业（2026-12-27）

- [51983551374](https://github.com/jinzhx2026/duo-reader/actions/runs/51983551374) job160725327245 已进入新的分配窗口，01:35仍queued/steps=null。准确激活 f3452710e0748055f2738935a79a9ad3752800af，单一新workflow .github/workflows/duo-second-batch-final-d07-e06-rebind.yml SHA256 0ae675c10b90ad1242666ecc7055005759371a049a9ee62d3a006aed15bcb2e9；原84输入、10组独立Swift fixture、30路径strict App及加密诊断原样，根真实新父浅256准备通过、浅128拒绝。当前不再派其他Mac、不修改正式产品、不把等待当作测试通过。
- D10独立确切 created 事件重名修订和回归源码已在 0a21652dddb8946a859c07ae56058e17a595e86d 休眠，旧代码实际TypeError重现，新代码mock首次build调用和清理证明，根2+7项离线通过，未真实编译/UI。V4私密失败取证、cipher SHA与独立workflow正在并行审查；不绕过当前唯一任务。

## 01:46 重大实际编译/主机回归结果（2026-12-27）

- [51983551374](https://github.com/jinzhx2026/duo-reader/actions/runs/51983551374) terminal SUCCESS：实际十组独立Swift fixture全过（含修复D07真实Unicode别名与E06完整Character边界），STRICT_APP PASS、App/BookShare/XCTest编译产物、实际30路径编译输入/范围、生成/编译后两条plist精确稳定及最终marker均过。加密诊断官方ZIP/发送密文双摘要和私密实际解密独立重核通过。首批和第二批严格编译层完成，正式产品未合入；UI、录像、物理设备、第三批34源码范围另验。
- D10 V4 11文件 exact 97e3940c4e06c5510e71b928607437072374eaef 事件单参数修订、失败真实诊断/phase/摘要绑定、独立正向不变，经121项旧+新离线验证；新V4工作流独立生成器待唯一原生接续。下一仍是D10真实创建、编译、iOS27.3界面、实际归档/恢复及独立原片门槛，不能只凭回归通过。

## 01:49 当前唯一真实原生作业（2026-12-27）

- [51985163391](https://github.com/jinzhx2026/duo-reader/actions/runs/51985163391) job160730441246 queued/steps=null；精确激活8a10d83ba17c743df801d50c269ecde4689b5c1e/treeae090e667723f2158c23df5274514ae8097490b6，唯一 .github/workflows/duo-d10-archive-live-structural-v4.yml SHA256 4c5420ea2b05de9f4061e6eaeb44422b477469f4057aa62459cff83cbf11b8fc。根对实际最新父完成深256完整121项离线预检及错误scope/深64反例，V4确切事件修订+独立加密失败诊断；没有本批真实Mac或UI结论。只派这一个免费Mac，成功后仍要同次原片/结构和私下光学验收。A03独立模拟过程调用审计无确定性缺陷，未实际native。第三批A06/E02/F04 34路径源码编译入口在其他代理独立准备，不纳入当前D10。
- 第三批独立 ci/third-batch-compile-draft 精确复用已通过的f345271 84输入与30路径准备，E02→A06→F04有序到34路径，仅三处既有后像依赖。根3项实际浅256 source及独立执行控制离线检查通过，含F04原4项源码投影实际运行。未来仅E02及A06新实际Swift主机fixture和整App/扩展/XCTest及两plist严格审计；已通过前10组只引用历史，不再跑。F04真实CollectionStore依赖iOS原件验证，无可靠独立Mac fixture，不造fake store，保留UI独立真实验收。此仅休眠runner，不是第三批已编译、已激活或真实UI；D10/A03优先。

## 02:05 增量状态（2026-12-27）

- D10 [51985163391](https://github.com/jinzhx2026/duo-reader/actions/runs/51985163391) 真实121回归全部过、真实created事件和四检查构建命令返回，确切失败post-build check_manifest unexpected formal input，尚未binary检查、boot、UI或原片。双摘要和V4诊断认证+实际UUID清理确认，原件准备127路径复核。已并行修订生成物严格两plist审计，不放宽整体范围；A03独立native准备接续。
- A07横竖屏/双页轴向未取消旧目录预览、D04移除末册旧架focus引向不存在/替换书架，两具体源码候选组合后精确35路径通过离线prepare和apply，32其余路径字节不变，新Swift及UI未跑。原第三批34入口不改，正式产品不合入。

## 02:10 当前唯一真实原生作业（2026-12-27）

- [51987691904](https://github.com/jinzhx2026/duo-reader/actions/runs/51987691904) job160738466768 实际Mac Setup成功、Verify and encrypt执行中。精确激活3d093c8e209da4e3058379ac5f5c7ed16027f483/tree4e11bdb64820af0f1f7658fb20864fb2f3c6f614，唯一 .github/workflows/duo-a03-geometry-phone-decoder-preflight.yml SHA256 fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95。实际phone-only LTR/RTL、AX真实命中和页锚/未缩放几何、同次两原片严格采样与私下核验，未有本次结论，不证明真实Duo铰链。禁止同时领另一云Mac。
- D10 V5 ci/archive-live-generated-v5-draft 独立源候选：生成前严格旧scope，实际两个XcodeGen后至两个build前只允许准确两份已知生成plist，原字节大小、语义、重复键、实际PBX lexical references（不冒充完整PBX设置解析）、原源码摘要和文件目录严格集；实际两个build后重复核验。D10实际V4差异路径未知，不宣称历史已证明。独立V5成功回执要求两份实际生成阶段记录、source-manifest与实际created UUID/时间及原片阶段顺序交叉绑定；失败仅可选有效prefix，旧V4真实异常绑定、精确cleanup和正向原片门槛不改。根25项新离线通过，代理实际浅256旧121+新25合计146通过，无本轮实际Mac或UI。后续新独立V5工作流受唯一native lease控制。
- V5 独立新入口 ci/archive-live-workflow-v5-draft：根/代理实际浅256本地完整146项、三次CLEAN和规范临时根预检，旧V4 121项及阶段标记和原生工具链/原片/清理门槛字节保持；追加新25、精确9文件与既有audit/gate依赖pin、唯一V5 sender/receipt和cipher SHA，深64和额外范围/错误父拒绝。休眠未激活，当前A03实际Mac执行中，下一native lease内才按实际终态重绑。

## 02:30 增量（2026-12-27）

- A03 [51987691904](https://github.com/jinzhx2026/duo-reader/actions/runs/51987691904) 实际普通iPhone17 27.3真实AX、LTR操作/设置往返/页锚1通过；RTL首次controls x328<实际要求366，XCTest1失败，无完整第二臂、严格原始PTS或checks。私密A03-GEO-1双摘要/原片独立解码通过，47/28帧，最大PTS间隔20.857/60.678秒，抽帧仅支持LTR稳定动作/RTL页右对齐并退到主页，不称原速连续或UI整体通过。专用设备严格清理已确认。明确候选为物理偏移→RTL逻辑转换，另验实际环境和原断言，先接独立D10 V5。

## 02:35 当前唯一真实原生作业（2026-12-27）

- D10 V5 [51990787645](https://github.com/jinzhx2026/duo-reader/actions/runs/51990787645) job160748283091 已实际分配，Setup成功、Exact D10 structural diagnostic and ciphertext执行中，尚无真实V5 UI或生成物审计结论。精确激活f3203e5861106c1a91ec063e1dbfe47be0bc0e5a/tree0fe9760af79865f7880db7d92f933a1dede108b1；唯一 .github/workflows/duo-d10-archive-live-generated-v5.yml SHA256 5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07。根对最新父完整浅256前置146项、深64/错scope/pin验证通过，唯一免费Mac不并发。
- A03实际RTL按钮左移候选 ci/a03-rtl-logical-offset-draft：原A03物理范围RTL [130,400]、center265、offset+65，但逻辑RTL位移可能再镜像到center135，正好实际x328；转换为逻辑-65才预期物理x458。实际RTL书页右对齐图像支持方向确已变化，不能由离线公式代替真实命中。最小3路径ReaderLayout/ReaderScreen/ContinuousReader改物理到逻辑边界，原测试、宽度/范围/录屏门槛不改。根准确重建实际失败activation prepared源码及反例检查通过；Swift fixture未当地执行，真实独立工作流需确认。本次未触及另外有同类偏移的导入版路径，后续精确30/34/35有序兼容另核。
- A03 ci/a03-rtl-ordered-draft 精确三个既有源码路径的physical→logical修订分别有实际final30、final34、future35独立有序后像，所有旧其他品路径字节及逆向恢复保持（保留E02回调、A07预览保护、D04焦点等）。另单独两处owned导入VolumeText工具栏相同物理偏移→逻辑候选，分别final30与final34/future35，一条PersonalShelf路径，仅两调用，未真实导入RTL验收。根实际三上下文prepare/overlay及反向检查通过，未新增Swift/native通过。真正失败phone fixture续跑只用裸3路径最小修订，不混入其他功能或旧gate。
- 02:47 已冻结下一独立 ci/combined35-compile-draft：原actual30+第三34，再A07/D04到35及两种最小A03 RTL有序偏移。根3项实际浅256源码/执行控制通过，F04真实4源码checks与D04实际纯模型提取（非CollectionStore实例/UI）及全35源码后像精确。计划新E02/A06/A07/D04/A03 RTL五实际Swift host组与严格整App/扩展/XCTest/两生成物审计；已实际过第二批10组保留历史不重复。原第三34/原门槛历史不变，不能激活已知旧RTL偏移的旧third入口当最终；当前仅休眠runner，未Swift/Native，无实际进口RTL或楼层/旋转UI结论，D10与修订A03原生优先。

## 03:03 增量及唯一原生作业（2026-12-27）

- [D10 V5 51990787645](https://github.com/jinzhx2026/duo-reader/actions/runs/51990787645) terminal FAILURE，实际生成前后两份准确 plist、严格构建、真实三二进制 pin、iPhone17/iOS27.3、正式 Files 实点 TXT 选件/确认、馆藏显示该合成书；认证 fail receipt、实际 127 项 prepared 源清单独立重建、专用设备清理均通过。真实 host 第一次状态采集时系统 callback 日志查询 20 秒超时，XCTest 中断，无完整 checkpoint/ACK 或归档恢复结果。原样 2647 HEVC 帧独立解码过，但显示 PTS 非严格递增，无法称完整视觉/时序通过。专门代理定点优化回调采集，保留真实来源、ACK、原片及全部产品断言。只有加密回执，不放宽旧 gate。
- [A03 51993909465](https://github.com/jinzhx2026/duo-reader/actions/runs/51993909465) job160758240026 新唯一共享免费真实作业。激活 5aabccb712540de1d46fc791460358efaa5fd25e，三路径最小 RTL 修订，单一新 workflow SHA256 f3041a35c5c2c86fd6415a54178449a731a7e9bf9a75d3c13bf1e39f8a71c6be；实际最新父三项离线预检及 direct head scope 已过，真实新 UI 尚无结果。严格原回执及新增 authenticated source binder 均须通过，仍需私下原片。
- 35 路径外层休眠编译入口由另一代理独立开发，当前仍仅源码候选；旧十组已实际通过不重复，无正式产品集成或第二原生作业。
- 后续 combined35 独立休眠入口 ci/combined35-workflow-draft 已完成：冻结真实第二批模板84历史输入加后续114固定pin；根实际深256前置、真实 F04 四源码测试及 D04 精确抽取、35路径prepare与错误深128/scope/输出路径拒绝均过。仅准备五个新真实Swift组+整App/扩展/XCTest严格编译，不重跑旧十组；当前无真实新Swift或UI。只在修订A03实际结果确认后按新父重新绑定，不同时领免费Mac。
- D10 V5 精确原片只读诊断补充：实际 2647 个原编码样本/decoded count，600 ticks/s，两个原编码 composition PTS 重复各1次（43852、43864），原始 frame PTS 无负跳变但不严格递增；单次负跳变为 FFmpeg best-effort 推断，不能冒充原始 PTS。DTS严格、独立完整解码仍不能替代原时间证据；不修复或重编码原片、不放宽门槛。另独立 D10 V6 ci/archive-live-callback-v6-draft 真正单一 bounded log stream、实际启动就绪、实际设备与安装二进制路径身份、保留原始流、拒绝遗漏/重复/错路径和未完成输出，原五阶段 ACK/旧生成物及原片 gate 不变。失败保留 raw bounded 流加密独立诊断，正向必须真实原流与所有 checkpoint/state 互相重放验证。根9/9新合成测试通过、独立代理再审通过；实际 macOS 27.3 NDJSON header/flush/退出行为尚未执行，未宣称已修复原生，无新激活。实际 A03 继续唯一共享Mac作业。
- 独立 ci/d10-original-timestamp-draft 仅只读诊断工具：根实际5项合成测试及本次授权原片整数 ledger 对比执行，原编码与 raw decoded PTS 多重集完全一致、2647/2647、缺失或额外0、两个重复 raw/encoded ticks 一致，FFmpeg inferred 2228 与原值不同；诊断按预期退出1。正向原 AVFoundation 与 encoded gate 均不可替代；未改原片/产品/录制器或实际 native。本工具可用于下一次失败证据的准确分类，不重复跑旧成功用例。
- D10 V6 独立休眠入口 ci/archive-live-workflow-v6-draft 使用实际 V5 workflow 模板、精确五文件 V6 source freeze 与旧146项前置及三次 CLEAN 原样，追加9项新合成专项和第四次 CLEAN；代理真实最新父浅256三项生成器测试全过，深64/额外路径/错误trigger/pin均拒绝。新唯一触发路径 .github/workflows/duo-d10-archive-live-callback-v6.yml；正式发车前必须重绑实际最新父且仅单一文件scope，真实新 V6 Mac/原片未验，A03仍为唯一共享免费作业。V6 新版本密文回执只保留 raw stream 私下加密，有效正向必须原结构和原片门槛及真实 stream/state 互相绑定，不能由旧 V5 回执或本地测试替代。

## 03:12 后独立功能推进（2026-12-27）

- F04 ci/f04-native-35-draft 已精确绑定 final35 product postimages、实际 134 prepared source rows，6 个仅模拟器诊断 delta；复用历史真实 CollectionStore/VolumeSnapshot seed 与确定性自制 EPUB，并非 Files 真实导入证据。分别准备真实损坏/重复决定无法撤销时隐藏旧分组、恢复后实际撤销，以及 #410 建议列表开着直接中断重开（无正常关闭代替）。每例独立新设备；重启核实际原件、目录、原阅读记录及非零段落、确认状态。根独立6项实际源码检查通过；无新 Swift 编译/UI/真实回执，须独立 runner/严格录屏和清理，不重标 #410。
- 双册PDF独立 ci/pdf-deadline-fresh-workflow-draft：旧180m工作流 [51962903535](https://github.com/jinzhx2026/duo-reader/actions/runs/51962903535) 未分配即取消，无功能结果，不重跑旧一次性路径。新入口精确保留旧98 source pins/双正式 Files、语义 picker、四被动 AX、跨书字号/模式/页位置/关重开、原样 HEVC、严格清理和加密回执，native tail 仅 artifact 名变化；前置补 canonical TMPDIR 和公开固定UTC/退出状态。代理实测深256 116前置、候选检查/clean、两合成 age 命令及3 wiring检查全过；仍无修订 picker 实际UI或旧B-close问题新结论。独立休眠待单一免费Mac，先接现有A03，绝不重跑已成功单书PDF。
- D04 ci/d04-native-ui-draft 各独立真实UI准备：既有 combined35 producer 修订真实最后B移除且保留A用例（35产品+测试路径）；另真实源码发现当前已选B移除时旧 LibraryView.section 未清除、楼层夹紧后误用同方向A，单独窄修订以管理前楼层/方向/分组身份与revision及有效新focus判旧筛选是否失效，保留其他行为。LibraryView 34660558…→1e1bf8f9…，单新增产品路径（36后续产品范围），测试路径成37，旧35/正式产品不改。真实已建立两份合成TXT及馆藏 fixture，不证明Files真实导入或物理铰链。根5项真实 prepared 源检查通过（36/37精确范围和错误拒绝）；普通phone/Duo闭合用例与实际native/原片另验，不合并既有35；先准备独立phone producer runner。
- A07 ci/a07-progress-native-draft 真实 normal-phone 进度预览候选，准确 combined35 source map、原 XCTest 操作原样 + 被动9阶段和两原 HEVC；真实手取消、横竖屏同spread预览取消、history1、确认页12/history2、真终止重开。编译源清单+实际二进制/两生成 plist、预编译 decoder、专用UUID严格 cleanup、原始采样严格门槛； distinct A07-PROGRESS-1 私密加密回执，失败无 positive binding。代理/根3项实际源码/合成外部过程/回执检查，尚无新 Swift、真实UI或原片，不改正式产品。
- E02 ci/e02-continuous-native-draft：实际源码为同步 Canvas CoreText 命中、原句/记录提交路径，无假定的延迟回调API。单独诊断 passive painted geometry（不改callback/gesture/record，原字节可逆），真实 XCUI 唯一Canvas双击UTF16 offset12、实际原文/笔记保存、字体20→22、真实冷重开同原点和笔记；独立真实suite记录必须恰一原句/上下文/字号/anchor。根实际4项源码/合成反例通过，未知Canvas/Stepper属性或suite path 均fail closed；尚需真实native runner/原片/严格加密回执，不称Unicode部分命中、进口或物理设备。
- 长 DOCX ci/docx-anchor-picker-draft：既有29段非零恢复 runner 已独立准备，旧短书不证明非零。实际源码含与已实测失败的双PDF第二picker同类宽松root/Browse逻辑（非已实测DOCX失败）；现仅逐字复用已审查PDF语义root helper适配精确 HarborAnchor 文件，实际唯一可操作本地选择前再核，原donor Save及完整29段真实操作/恢复、回执和原片门槛原样。根3项实际源码/离线prepare通过，仅修改诊断UI，未实际Swift/native。另代理独立新休眠wrapper及一次性入口，不重跑旧短DOCX或已证实的EPUB非零功能。EPUB早前真实非零恢复通过但旧原片严格时间戳失败，不能称最终视觉通过。
- A03 [51993909465](https://github.com/jinzhx2026/duo-reader/actions/runs/51993909465) terminal workflow failure/job cancelled，未获分配，steps=null、无artifact、job日志404；不得算修订实际UI失败或通过，不立即重投同一无分配作业。待下一不同免费窗口接已审D10 V6，A03修订源保持休眠候选。
- F04 ci/f04-native-host-draft 独立真实 unreadable/duplicate 负例 host/lifecycle：准确 fixture source freeze，134 source rows，唯一测试诊断 postimage 及7个真实nonce阶段。独立只读实际app容器原件/目录/ReadingRecord/nonzero/decision，双读稳定+严格ACK，畸形和重复字节在真实失败撤销前后不变，最终确认别名且无分组，实际新进程重启。专用UUID、严格生成/真实二进制与XCTest、原样1206×2622 HEVC及旧严格样本、实际清理门槛；根4项真实源码及合成state反例通过。独立加密回执/outer仍由代理准备, 无实际native或视觉结果。
- A06 ci/a06-owned-cold-native-draft 独立真实 imported owned appearance cold recovery: 精确第二批30 + A06 31 product paths、2仅诊断 observer/test，共33；实际 Files/同一合成 TXT 唯一入馆、字号/纸色/亮度24/warm/100→22/mint/82（精确实际 slider 断言）、反向本馆显示、真终止/重启同一书、原段落和持久化desk值；真实只读原件/目录、D09 callback/lifecycle、PID边界、无重导入。预编译旧decoder、严格原两plist/原片ledger/V2清理门槛及认证回执独立manifest重放，源测试与实际Mac/UI严格区分。无非零/RTL/PDF或物理结论；新外层入口待准备。独立原生负例不替换既有35联合编译。
- A07 ci/a07-progress-native-workflow-draft 实际独立休眠一次性入口：确切 combined35 transitive 114 pins + A07/已审 native 134 pins，根/代理真实深256 pretoolchain、源准备和独立3测试通过，深64/scope/pin drift 拒绝。只运行真实A07一个case，不重跑旧Swift组；独立原片/加密回执/清理，全新native未执行。
- 长DOCX ci/docx-anchor-semantic-workflow-draft 精确旧runner仅在原prepare后插入一次已审HarborAnchor语义picker准备，旧82 pins +11，实际原host/collector/decoder/一次原严格gate/seal不变；canonical TMPDIR/公开固定分阶段退出码、180m免费标准上限、实际加密上传id/digest/terminal+cancellation guard，不声称PDF专用硬截止。根/代理真实浅256 14有序前置套件/候选/clean及3 wiring/wrapper测试通过，深64/mixed pin拒绝，无实际新Swift/UI或复测旧短DOCX。
- F04 ci/f04-native-receipt-draft 单负例真实结构回执准备：F04-NEGATIVE-1 独立版本，只读真实7 ACK与原件/目录/记录/真实XCTest/原片严格样本及实际UUID清理；正向 replay 实际源清单、两生成 plist/PBX raw（不声称独立 stage timestamp）、raw actual state/lifecycle/device/binary，实际失败 bounded 类型并不携带 positive。只 age 密文发送，独立光学另验。根6项离线 exact/合成反例通过，实际Mac/加密运行未验。
- combined36 ci/combined36-d04-consumer-draft 是单独后续 source-only 范围：精确冻结 old35 + 已审 LibraryView consumer 单路径窄修订，所有35原有后像逐字不变，新完整 canonical map SHA72cabae89b953a923a65e2849b21592571e7a33000ea5901a139a84560092c54，不含新诊断XCTest。根3项真实 reconstructed prep/verify/反向恢复至35和错误范围拒绝通过；未执行Swift/native，不替换旧35，正式产品未改。后续整编需精确绑定此新增路径，旧已验十组保持历史。

## 03:30 新免费原生窗口及独立功能接续（2026-12-27）

- D10 V6 [51997361541](https://github.com/jinzhx2026/duo-reader/actions/runs/51997361541) job160769251318 唯一新共享免费原生作业已排队，精确激活 e2be4d64de7d4eff213ed6a2c18efb1f1f6e5f2f/tree a5514adbd22a842e77d1150a563517110a9bf7a2，单一 .github/workflows/duo-d10-archive-live-callback-v6.yml SHA256 002aa7a4b327c371d6658381cf2dcc96a032ecf34948f6321230616b5dba762c；根对最新父完整155项源回归与scope/pin/深64反例通过、实际direct child核验；无新真实Mac/UI/录像结论。A03 前次未分配已终态、不立即重投同一作业。保持 D10 V6 distinct callback/raw/state replay、严格原片/清理与私密加密回执。
- D04 ci/d04-native-runner-draft 仅现有 producer 普通手机真实 UI，精确combined35+测试36、不应用新 consumer。两段原HEVC实际B移除/目录与A收缩、预编译decoder、准确二plist/PBX、真实二进制/SwiftFileList、iPhone17/27.3、唯一实际 XCTest树和专用UUID清理，原样严格编码/解码时序+独立 D04-UI-1 加密凭证。根6项实际源码/合成绑定及旧9严格采样通过；无原生执行，不证明实际Files/恢复/物理或折展。独立外层待准备。
- F04 ci/f04-native-workflow-draft 独立负例外层，实际深256 canonical TMPDIR、F04四套20源前置及3个 wiring/scope/pin反例通过；精确新唯一 .github/workflows/duo-f04-negative-structural-v1.yml，F04-NEGATIVE-1 私密密文，实际原片严格 + optical 独立，仍休眠、无真实Mac结果。
- K2 知识树双真实导入独立 ci/knowledge-two-files-build-revision-draft：源码确实存在旧 event(out,name,**kw) 与 name= 实际创建事件重名的确定性 TypeError，未曾跑原生；新版本仅修事件并在真实三个 XcodeGen 后/三个 build 前及后分别精确检查以前同spec实际证实的两生成plist raw/semantic/PBX，K2独立 created/source/phase bind，不把以前其他case记录冒充K2。K2-STATE-2 保留原13 checkpoint及实际两个文件来源、原始采样/原状态 replay。代理旧89和新增4通过，根4个源测试重复通过；未实际Mac。
- K2 ci/knowledge-two-files-structural-receipt-draft 独立 K2-STRUCTURAL-1：仅结构回执、原始严格门槛、实际源生成审计/state及13 ACK/UUID/确切manifest，私下重放，视觉未验；拒绝任何缺产物、错结果、失败、篡改和越界tar。根4实际源码和合成运输反例通过，独立age pipe/上传和视觉校准仍由代理准备；不伪造native-pass/no public raw。
- A06 ci/a06-owned-cold-workflow-draft 独立一次性休眠入口，确切108 input pins 和31产品+2诊断源，根/代理真实深256原前置、独立真实source prepare33、3 wiring测试通过，深64/漂移拒绝。跨进程实际阅读外观/真实原件/存储/PID、原片严格+加密D09隔离回执，不称实际新 UI。保留唯一共享Mac。
- E02 ci/e02-continuous-host-draft 实际单case host/record/独立 E02-CANVAS-1 私密回执准备，原测试只有两实际 recorder ACK arms 01-note/02-reopen；真实Canvas点按/保存/调字号/冷重开原句、独立真实选中一条record JSON、准确modern XCTest原case/UUID、原始采样和严格清理。根修正仅离线 test harness 条件提交（已提交ref无diff时跳过），实际根3项复验通过、旧源/native不变；原片/Swift/实际Mac尚无，外层待绑定。
- A03 ci/a03-rtl-rebind-workflow-draft 新独立休眠入口准确绑定旧未分配取消51993909465及原最小 RTL修订、原源绑定/断言/原片/清理与回执，新唯一 .github/workflows/duo-a03-geometry-phone-rtl-logical-offset-rebind.yml。根/代理3项真实浅256、预检、wrong scope/depth/pin/trigger反例通过；旧未分配不是功能失败、不立即重投。同一修订仍未实际UI，当前D10 V6唯一活动job，后续不同窗口才可绑定此入口。
- D04 ci/d04-native-workflow-draft 单普通phone producer原生一次性入口，实际 D04 host freeze 加141固定inputs、精确实际深256 pretoolchain、源scope/独立3 tests（根实际最新3/3及错误深64、mode/path/trigger/consumer漂移拒绝）。精确新 .github/workflows/duo-d04-removal-focus-phone-native.yml，仅现有producer36含测试，不同时纳入36产品新consumer或Duo/物理/折展。真实录屏/严格采样/加密回执不变，未执行native。D10 V6 已实际分配执行中，不能同时开Mac。
- E02 ci/e02-continuous-workflow-draft 单真实 curated Canvas 批注一次性休眠入口，精确150文件pins、20实际祖先，完整深256前置（combined35 source checks、33相关测试、CLEAN）及独立3范围测试通过，拒绝深64/错误parent/trigger/mode/scope/pin。真实双击保存重排冷重开单case、独立E02-CANVAS-1、只密文和实际原片/精确清理门槛。唯一新路径 .github/workflows/duo-e02-continuous-canvas-native.yml，尚无本case真实Mac/UI。不重复历史owned TXT批注功能或冒充延迟回调。
- K2 ci/knowledge-two-files-callback-prefix-v2-draft 独立结构取证缺陷修订：实际旧State及完整13检查点重放均接受先前callback时间戳10→11的重算hash变更，现要求之前ACK完整归一callback行（含时间）严格前缀不可变，实际live错前缀无ACK、独立replay同恶意变化拒绝；新 K2-STATE-3 / K2-STRUCTURAL-2 与历史旧身份隔离。既有原13阶段、source、生成、原始录屏/采样、清理与视觉门槛不变。根6项实际源+合成反例（含13 ACK真实本地协议/合成状态）通过；无真实Mac、age或视觉结果，不借D10新log stream（K2未实测超时）。后续wrapper须严格新版，不激活旧回执。
- combined36 ci/combined36-compile-draft 新独立后续严格编译入口：只加入已审D04 LibraryView consumer 新路径，完整36 source-map；旧35 runner及既有各独立native测试不变。根实际 36 source prepare、严格 compiler proxy（模拟OS编译边界非Swift）、五新 fixture loop与失败继续整App检查2项通过，根/代理真实浅256 source preflight、错误深64/pin/scope和新旧入口独立3项通过；仍需实际新5组 Swift/E02/A06/A07/D04/A03与App/Share/XCTest/两实际generated plist audit，旧已实证10组不重复。新唯一 .github/workflows/duo-combined36-d04-consumer-strict-compile.yml，120 pins，私下加密诊断，真实新编译/UI/物理未验。待纠正A03实际结果及唯一Mac空闲再验，原35旧source-only入口不冒充最终产品。
