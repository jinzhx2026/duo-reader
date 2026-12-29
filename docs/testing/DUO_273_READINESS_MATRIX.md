# DuoReader 当前验收状态与并行收口矩阵

快照：2026-12-29 14:30（UTC+8），开发基线 `58133438c2d03dd2dbd85cd4e7af03692605d2a6`。本页是接续索引，不是产品完成证明。详细证据、历史及精确输入见 [开发交接](../../HANDOFF.md)、[接手检查点](../../HANDOFF_TAKEOVER_273.md)、[原生测试手册](DUO_273_TEST_RUNBOOK.md)。两公开仓库此时无排队或运行中的 Actions。仅使用已授权的免费公有测试容量，正式签名和原始证据接收仍有独立前置门槛；不启动未满足前置条件的执行，不重复盲排。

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

以上独立执行只以冻结的源和公开执行状态/测试手册范围为准，不宣称当前整包或原生通过。E02、E07 两项、A08、D03、E05、F03 七个专项是真实编译运行，并非七个原生模块完成。

## 3. 当前可独立收口（未激活，不重复构造同类候选）

| 优先组 | 已准备的具体候选 | 最短新增验收；不足即留待 |
|---|---|---|
| C 听书 typed ACK | [当前纯源25例](../../ci/c-lamp-turn-ack-pure-draft/README.md)，真实 LampText/ListeningIntent/请求 helper；不是早前 audio14 | 独立纯 Swift 编译运行本次 exact25；然后真实父级接受/拒绝、一次性写入、暂停/退出、恢复、实际声音分开 |
| F04 成组引文语义 | [组释放](../../ci/f04-group-release-current-rebind-draft/)，[纯源 stage](../../ci/f04-decision-semantic-host-draft/STAGE_INPUTS.md) 实际 Python7 | 现有两个精确输出的真实纯 Swift，不再创建第三版 stage；之后当前双侧真实段落、确认/真实冲突/异常清除与持久记录 |
| EPUB 非零锚点 | [第8段独立冷启](../../ci/epub8-cold-alternate-draft/README.md) V2 | 先核暖归架首完整句和原速片；另证实同一模拟器启动周期内 App 正常退出、以新 PID 启动，核对同一二进制、容器、原件和 index7。核对「最近阅读」标题后，从真实馆藏入口点开，全程无重导入或补滚；恢复标记必须来自新 PID，不得沿用旧标记。暖、冷原片分别核对首个完整可读句；字号另测 |
| E02/A08/B12 | [实际 Canvas→星图回原文](../../ci/e02-canvas-atlas-return-review-draft/README.md)，[样书保存准入](../../ci/a08-curated-source-current-rebind-draft/) | 保留 1pt 实际双击、同次笔记和字号/冷重开；先移到不同页再星图实际滚动到唯一来源，核完整原文/正确页；真实中文 IME 另验，无坐标替代 |
| F03 全 worker | [原件只读](../../ci/f03-explicit-original-scan-draft/) 和 [原文边界/sticky](../../ci/f03-original-boundary-sticky-draft/) | 真实原件读取、字节合法可跳转、部分匹配/未完成不报零、取消换代、显式退出前不回索引；独立观察 SQLite/持有者/写入事件而非单凭摘要 |
| E06 章末布局 | [当前 typed 被动观察](../../ci/e06-r1-typed-passive-layout-draft/) | 先真实渲染布局、原文字符范围、前向定位、遮挡与落点关系；诊断不计阅读、自动建议或真正模型输出 |
| F05 跨书主题 | [受控词表测试](../../ci/f05-controlled-topic-fixture-draft/) 和既有灯塔/河道实际 Files 方案 | 两本不同真实原件、已核整段/独立访问、唯一书身份和返回页/句，旧私人笔记不作引文；新合成源不能替代真实 Files |
| 文件接入 | [系统真实根](../../ci/share-matrix-root-readiness-draft/) 、[有序 save-root](../../ci/share-matrix-ready-receipt-draft/) 、[恰一 item/附件](../../ci/share-route-item-shape-draft/) | Share 和 OS Open 各自独立路线，真实系统可点根/文件、中途取消、精确 UTI 与原件字节、无重复导入、新进程真正重开。当前三格式为首冷端正例；二次冷保存、重复导入、取消/错型/多项拒绝另验，不能沿用 TXT 已有 persistence/span。旧 matrix runner 的 POST 仍锁原四路径，不能直接用于当前 typed + 单附件组合；须先审查精确当前依赖，保留旧 gate。产品显式已知后缀优先的合同与诊断 strict UTI 拒绝不是同一件事 |
| D01/A05 最近书籍、返回书架 | [现有宽度与叠屏恢复候选](../../ci/d01-a05-library-integration-draft/README.md)可两序精确合并（当前 Library 后像 `cdac9735` → `76398c54`），无新增确定缺陷 | 普通机正常 Files 导入一册但先不打开，首/二层空历史四样书；真实依次开 4 样书+导入书，1–4 不补位、第五挤出、重复置顶、各 44pt 命中与无重叠，实际五键与新 PID 冷启；不调用旧测试的归档/恢复路径。随后 Duo 实际折展/换边/叠屏返回 |
| 书架及阅读权威 | [整合冻结](../../ci/e01-final-available-dependency-draft/)，[阅读写入](../../ci/owned-text-writer-wrapper-draft/)，[只读旧记录](../../ci/owned-text-historical-preview-draft/) | 完整组合精确来源/依赖复核，正常健康恢复与合法旧冲突只读分离；读写票据、旧回调不写、真实原件和新 PID、PDF 主/侧车分别测 |
| A07/A09 阅读方向和纸边 | [进度预览](../../ci/a07-progress-preview-draft/README.md)；[已有独立原生测试准备](../../ci/a07-progress-native-v2-depth-rebind-draft/README.md)；[真实尺寸准入](../../ci/a09-fixed-trail-actual-fit-draft/README.md) | 旧 Host/pure/compile 不代替真实普通机横竖屏同单页与 Duo 同双页换轴时取消未确认进度；同一真实页/访问记录、显式确认和真正冷启。当前 typed ReaderScreen `16d44ce2` 只有 spread 观察，A07 helper 未入当前组合；仅移除历史 RTL 上下文后可精确重建 `c201fd8e`，逆向恢复，不等于集成。A09 caption→fit→tail 等三种合法次序得到 `1db9bc86`，fit→caption 不兼容，Continuous tail 独立。左页饰带按真实剩余宽高、动态字号、不同纸面纹理/折展测完整可见与隐藏，不从合成模型推断实际显示 |
| 归档第二阶段 | 暂停 | 不随其他独立模块恢复或以相邻任务替代 |

### 接入候选依赖复查（只读）

旧 `check_route.py` (`110b80ba`) 的 POST 对 Config/Inbox.swift、DuoReader/PersonalShelf.swift、Share/ShareViewController.swift、project.yml 固定的是精确旧四文件 SHA-256。新的 `13049d31` 单附件候选仍保存旧四后像，同时真实 typed picker + Share 后像 `487acf75`，Share extension 后像 `0e343bb8`；它们不是原来两个 POST。矩阵 `64339460` 的准备逻辑仍调用旧 POST 复验；新 `18aba6af` 只改变 rewrite_test、marks、validate，不改变这条依赖。不要以旧 runner 跳过严格 gate，也不要把 rendered matrix 仅存在于隔离源文本当成测试目标已采用。三生成 Swift 固定 EPUB `094d1267` / PDF `0adf1b2e` / DOCX `3a525f81`；先解决当前源码/测试精确关系，再继续独立实际路线。此处只记录已查明的源码不兼容，不提供或启用 runner。

## 4. 合格原生环境出现后的优先链（不是执行授权或派发）

1. **Duo 27.3** 优先：历史已确证独立同机补装、准确 Duo 启动与清理（[52229584043](https://github.com/jinzhx2026/duo-reader/actions/runs/52229584043)），不可跨机推定环境。历史纸面实验实际启动/构建后在用例枚举停下；校正枚举后自然开书尚未执行。只有真实当前目标、实际指定用例、正常点书/稳定首原文及合法独立原片才接受闭合外屏自然开书；再分开真实前翻/回弹/纸叠、90°/180°/0°、内外屏映射、同书同句、视觉连续性。两个LCD或普通机不等于折展、实际硬件不等于模拟。
2. **普通 iPhone 17 27.3** 独立对照：真实普通入口（冷启动后进入按钮可点/实际操作）、TXT Files、原始文本/归架保持；然后 EPUB#8、DOCX 长文同段不同句、PDF 双书与各独立布局。旧 DOCX 14 只锚点；PDF 实际通知归因、A/B 原版重排往返与不同字号需另验。各真实结果仅适用于其提交、原件、设备和过程。
3. **交互/辅助功能**：D02 大厅独立稳定实际角度与书籍结果真实点按，D03 动态字体/方向码真实可辨可点，E02/A08/B12 实际原句/编辑/中文输入，B10 实际系统减动效切换顺序，C 听书真实取消/声音，E07 明确授权实际流程。之前纯程序或旧原生有限场景不重复算通过。
4. **受物理条件影响的独立验收**：实机折叠、半折、倒扣、双屏呈现、人眼原速纸面、真实声音与触感。历史 Duo 原始视频有重复 PTS/解码数量差异；不删帧、重排、重编码或降格把原片拒收变成通过。未取得可信视觉证据，不承诺发布。

继续并行独立源工作，但先收口已有明确候选和不重复测试；既有真实通过范围按 SHA 复用，当前整包与实际正式操作仍独立验收。
