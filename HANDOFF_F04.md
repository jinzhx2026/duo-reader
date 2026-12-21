# F04 摘录版本接续 · 2026-12-21

历史基线：验证分支 `1dfef5b`，#395 已在 Duo 与 iPhone 17 的 27.3 模拟器通过临时应用探针。没有产品接线、真实文件摘要或真机验收。

专项改动暂放 `codex/f04-capture-revision`，避免覆盖其他工作。代码 `78bf9c5`；[CI](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480) 的 [Duo 27.3 iPhone19,4](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480/job/156633209973) 已通过，日志 F04 READ CITATION PASS。[iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480/job/156633209498)  同样通过，日志确认 27.3 iPhone18,3 与 F04 READ CITATION PASS。摘录和批注分别保存可选采集版本，旧 JSON 不迁移、不倒填；无版本的条目不参加 F04 建议。仅编辑笔记且引文逐字节未变则保留原出处；未核验的新引文不继承版本。探针覆盖旧 JSON、混合版本、编码重载、引文编辑与回改。未改界面，无录像；当时正式阅读入口尚未写入新版本，正式知识树与进度路径不变。

## 本地原件核验

175520c 为 ImportedBook 增加内存解析入口。e9b44cb 在临时应用中写入两份自编 TXT，读取 Data 核验 SHA-256 后用同一份数据解析，读取后替换路径，复查等长篡改、换版同句、还原、旧解析版本和错段。[#397](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771) 的 [Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771/job/156639506214) 与 [iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771/job/156639506774) 均确认 27.3 F04 READ CITATION PASS。

旧记录不倒填，无版本不建议，保留两侧出处，不自动合并。

## 阅读接线恢复点 · f3e9373 阅读采集接线

LibraryView 预载与 VolumeText 直接打开共享 VolumeSnapshot.open。段落与来源一起传递，摘要不符拒绝打开。停留与批注共用 capture，仅完整引文可获版本，旧摘录重读和旧批注编辑不补记。专项探针直接调用上述方法，核对错书拒绝、摘录编码重载、批注版本与旧记录不补记。未改界面，无手势录像。尚未验收真实界面操作、真机、EPUB 和建议展示。

[#398](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398) 成功。[Duo iPhone19,4](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398/job/156645090771) 和 [iPhone 17 iPhone18,3](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398/job/156645091132) 均在 iOS 27.3 模拟器启动并输出 F04 READ CITATION PASS。验证分支仍为 1dfef5b。


## EPUB 进程重开 · 805fa89

[#399](https://github.com/jinzhx2026/duo-reader/actions/runs/50765016523) 两端编译后因脚本引号错误失败，已由 e6b2ab1 修复。临时 CI 应用在隔离目录准备自编 EPUB，直接进入正式 VolumeText，XCUI 停留、双击、输入、保存，终止后重新启动。新进程进入阅读页之前检查磁盘 plist、版本与出处，等长替换后核对旧键与新键均无建议，还原后再打开笔记。通过标准为两端 F04 EPUB REOPEN UI PASS 与不同 PID。既有 F04 READ CITATION PASS 不能替代本批证据。没有更改产品界面，未覆盖书架选书或真机。

## 2026-12-21 · F04 本地 EPUB 跨进程核验

[e6b2ab1 · #400](https://github.com/jinzhx2026/duo-reader/actions/runs/50766714432) 在 iOS 27.3 模拟器完成。两端均输出 F04 READ CITATION PASS、F04 EPUB PASS 和 F04 EPUB REOPEN UI PASS。

- [Duo iPhone19,4](https://github.com/jinzhx2026/duo-reader/actions/runs/50766714432/job/156659136381) 首进程 16196，重开 17307，disk=1，建议数 1/0/0/1。
- [iPhone 17 iPhone18,3](https://github.com/jinzhx2026/duo-reader/actions/runs/50766714432/job/156659135932) 首进程 16799，重开 17651，disk=1，建议数 1/0/0/1。

自编 EPUB 由临时 CI 入口装入隔离目录，进入正式 VolumeText 直接打开路径。XCUI 在首段停留，双击第 2 段输入并保存批注，退到后台并终止。新进程在阅读页出现前检查磁盘 plist 和 ReadingRecord，核对摘录、批注原句、段号与采集版本，再由 XCUI 重开批注核对笔记。另一册由采集方法生成对照证据。原件可建议，等长替换后旧摘要不符、新键不能沿用旧记录，均无建议，恢复原件后再次可建议。无版本不建议，旧记录不补记，不自动合并。

上文 涵盖 #396–398。#399 脚本引号错误已修复，#400 加入 bash 语法预检。未改产品界面，无本批录像。未覆盖书架选书与预载转场、真机折展、倒扣、出声。建议目前只在 CI 核验。下一步走书架预载与重开路径，接建议前复核双侧原件、版本与明确确认及撤销，界面改动保留原速连续录像。

## 星图只读适配器 · c97e02d

[#401](https://github.com/jinzhx2026/duo-reader/actions/runs/50769777178) [Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50769777178/job/156669319047) 与 [iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50769777178/job/156669318500) 均已在 27.3 模拟器通过 F04 ATLAS READONLY PASS。CitationReview.review 针对当前在馆册与持久记录重读原件，仅按原三组完整语句返回建议，指定建议重开时复核两端；不调用阅读进度写入或合并。临时应用用两本自编 EPUB 核对等长替换、退馆、过期采集版本和恢复，要求 F04 ATLAS READONLY PASS。此提交仅适配器，无产品界面验收。下一步接馆藏星图只读列表、依据、左右出处，保留原速连续录像。

## 馆藏星图只读界面 · 首轮验证记录

馆藏星图右上引号按钮打开词义建议，点建议核对两侧原句，点各自出处看书名、原段号和采集版本。列表、建议和任一侧打开时重新核对，退馆或失效时拒绝。界面不提供合并和确认。临时应用通过正式 LibraryView、StarAtlas 进入，进程重启比对两册记录。要求 F04 ATLAS UI PASS 与两端各自原速连续录像。本轮不切屏，不验收真机。

[#402](https://github.com/jinzhx2026/duo-reader/actions/runs/50773682012) 6bda9da：[Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50773682012/job/156682336537) 默认录制进程提前退出，未执行星图 UI 验证，仅两个诊断文件。[iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50773682012/job/156682336954) 27.3 星图双侧出处与重启进度检查通过，[原速录像包](https://github.com/jinzhx2026/duo-reader/actions/runs/50773682012/artifacts/17427670083) 未人工复看。后续提交改为 Duo 先复现默认录制，再按实际 LCD 映射录制。记录退出码与 stderr，校验存活、大小和时长。

## 2026-12-21 · F04 馆藏星图只读建议

[8d29135 · #403](https://github.com/jinzhx2026/duo-reader/actions/runs/50776538255) 通过。正式入口为馆藏 → 知识星图 → 右上引号按钮「词义建议」→ 建议依据 → 各侧「查看出处」。显示两册原句、书名、原段号和采集版本。沿用三组完整句规则，缺版本不建议，不倒填，不合并，未接确认或撤销。打开列表、建议、任一侧或切回前台均重查两册当前证据。仅在馆原件可用，不调用阅读跳转。

- [Duo iPhone19,4 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50776538255/job/156691970217) · iOS 27.3 模拟器，[连续原速录像和诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50776538255/artifacts/17428990645) 204.875 秒，1398×2034。#402 早退在 #403 操作前复现，默认录制无法选择两个显示器，退出码 22。映射 LCD 1、LCD-1 3，指定 LCD 1 后录制退出码 0。
- [iPhone 17 iPhone18,3 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50776538255/job/156691969625) · iOS 27.3 模拟器，[连续原速录像和诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50776538255/artifacts/17429250739) 247.942 秒，1206×2622。单屏 LCD 1，退出码 0。

两端 XCUI 通过 LibraryView 进入 StarAtlas，打开建议并逐侧比对书名、原句，新进程核对两册记录及位置未改。自编两册 EPUB，首册正式阅读采集、另一册调用采集方法。#401、#403 只读适配器测试验证原件等长替换、退馆、过期版本均拒绝，恢复后通过。异常状态未逐一手动在界面复现。录屏门槛检查进程存活、退出码、文件和时长，未人工完整复看。未跨屏，内屏及双屏切换、折展、倒扣、真机均待验。下一步优先补建议页停留期间替换或退馆后的界面拒绝测试，跨屏时保留两路连续原速证据。

## F04 失效专项 · 首轮记录

#403 原速人工复看范围：Duo 0 / 204.875 秒，iPhone 17 0 / 247.942 秒。录像包存在，本次没有可供连续播放的通道，未以抽帧替代，不能判定视觉异常有无。

[store-index] [read-citation] [citation-stale] 仅运行 CitationInvalidationTests/testVisibleSuggestion，不跑 #403 主路径。临时 CI 工程向星图建议页附加隔离夹具操作栏。两册各有非零进度，建议展开后等长替换对侧原件，分别点左、右出处，核验拒绝、返回后仍拒绝、还原后经重新打开核验才恢复；另验退馆与恢复、进程重启后两册记录不变。无正式产品代码变化，不验收跨屏与真机。

[#404](https://github.com/jinzhx2026/duo-reader/actions/runs/50781295961) 7e81222：Duo 的测试进程与录制进程均正常退出，AVFoundation 时长门槛失败，未计通过。原脚本把编码器启动等待计入视频预期时长，未打印失败视频时长，无法确定差值。[iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50781295961/job/156708075703) 27.3 通过，[原速录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50781295961/artifacts/17429568477) 249.533 秒。下一批仅补 Duo，等录制开始信号后再启动测试并单列启动时间，结束时回到进度检查页，保留全过程及原时长门槛。

## 2026-12-21 · F04 展开建议后的失效专项

本批仅 CI 夹具、测试、录制与文档。两台 iOS 27.3 模拟器均输出 F04 STALE UI PASS。测试未重跑 #403 阅读主路径。临时工程在隔离目录中生成两册 EPUB，向已打开的正式建议页附加夹具操作栏。左、右出处各测试一次，改动对侧原件第 2 段，字节长度和首段引文不变。点出处后拒绝，返回依据页也拒绝。原件还原后错误页未自行展示旧内容，重新进入才显示。退馆后两侧原句与出处按钮消失，恢复后再核对显示。新进程比对两册持久记录、书签和非零段落位置未变。

- [Duo 27.3 · #405](https://github.com/jinzhx2026/duo-reader/actions/runs/50784149350/job/156717822628) 7d363bf，[原速录像和诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50784149350/artifacts/17431441248) 243.310 秒，1398×2034。#404 Duo 时长校验失败，未计通过。#405 只补 Duo，编码器就绪后启动 XCTest，启动耗时 2.687 秒，计时区间 243.128 秒，保留原时长门槛。
- [iPhone 17 27.3 · #404](https://github.com/jinzhx2026/duo-reader/actions/runs/50781295961/job/156708075703) 7e81222，[原速录像和诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50781295961/artifacts/17429568477) 249.533 秒，1206×2622。

人工复看缺口：本次无连续播放通道。#403 原速录像 Duo 0 / 204.875 秒、iPhone 17 0 / 247.942 秒；本批 Duo 0 / 243.310 秒、iPhone 17 0 / 249.533 秒。未用抽帧代替，视觉异常有无尚无法判断。下一步在可播放环境逐条原速复看，记录异常时间点。Duo 只录 LCD 1，不验收跨屏、真机或折展。

## 本地确认与撤销 · 落盘专项通过

ROADMAP F04 区分读者确认、撤销与手动合并、拆分。本批只处理一对版本化证据的明确决定，不改知识树。CollectionStore 独立文件 citation-decisions-v1.json 只保存关系及双侧书键、采集版本、段号。打开和写入前复核两侧，原件被替换、退馆或记录不符时不可用。同一有效证据恢复只读回原决定，不触发写入；撤销后再恢复保持未确认。损坏文件不得覆盖。三个临时应用进程分别确认、重启撤销和重启复核，未接 UI。此前录像仍无连续播放条件。

[#406](https://github.com/jinzhx2026/duo-reader/actions/runs/50787274680) a885478：[Duo 27.3](https://github.com/jinzhx2026/duo-reader/actions/runs/50787274680/job/156728407651) PID 11514、11953、12289；[iPhone 17 27.3](https://github.com/jinzhx2026/duo-reader/actions/runs/50787274680/job/156728407111) PID 12479、12869、12902。两端 F04 DECISION DISK PASS。重复确认不写，等长替换、退馆拒绝写入，还原不重写，撤销后重新打开为空，损坏文件保留。

## 明确确认与撤销界面 · 用例

建议依据页显示未确认或已确认，确认与撤销均须弹窗明确选择。写入前再次复核两侧，不能核对则隐藏原句。仅 CI 添加隔离夹具按钮。UI 专项标签 [store-index] [read-citation] [citation-stale] [decision-ui]，两端须核验 F04 DECISION UI PASS 和原速录像。

## 2026-12-21 · F04 明确确认与撤销

馆藏 → 知识星图 → 词义建议 → 建议依据。默认未确认。选择确认建议或撤销确认后还须在弹窗明确操作。取消不写。仅在两侧仍有效时更新本机独立记录，关系、书键、采集版本和段号决定身份。原件替换、记录不符或退馆时隐藏；同一证据恢复后读取原决定，不新建确认。撤销后恢复仍未确认。未改知识树，未扩大三组原句规则。

- [Duo 27.3 落盘](https://github.com/jinzhx2026/duo-reader/actions/runs/50787274680/job/156728407651) 和 [界面](https://github.com/jinzhx2026/duo-reader/actions/runs/50789419000/job/156735598589) 通过，[原速连续录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50789419000/artifacts/17434217912) 244.570 秒，1398×2034，仅 LCD 1。
- [iPhone 17 27.3 落盘](https://github.com/jinzhx2026/duo-reader/actions/runs/50787274680/job/156728407111) 和 [界面](https://github.com/jinzhx2026/duo-reader/actions/runs/50789419000/job/156735599128) 通过，[原速连续录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50789419000/artifacts/17434691062) 233.578 秒，1206×2622。

a885478 的 #406 每端三个独立进程，验证重复确认、来源失效、退馆恢复、撤销重开和损坏文件不覆写。2c4e272 的 #407 从自编双册夹具通过正式星图操作，核对取消、失效拒绝、确认和撤销重启、退馆恢复及进度不变。两端均为模拟器。#403、#404、#405、#407 无可用连续播放通道，人工复看均为 0 秒。下一步明确手动合并、拆分与单条确认各自的范围及回退行为。通用聚类、跨屏和真机未验收。

## 手动展示分组 · 模型通过

AtlasPresentation 从原 KnowledgeMap.index 生成临时展示组。仅已确认、两侧可验证且原图确有对应原词条和段号的建议可另行操作。别名、互译仅允许合为展示组，同名异义仅允许分开显示。其他同名出处继续保留。每个版本化出处只参加一个覆盖，拒绝重叠与环路，不做传递归并。撤销分组保留确认，撤销确认同时清除该组，重新确认不复建。旧 JSON 缺可选 display 时保持原组。自编四册，三个独立进程。尚未接界面，不声称星图已展示。

[#408](https://github.com/jinzhx2026/duo-reader/actions/runs/50793934068) 8036b84 [Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50793934068/job/156750867150) 与 [iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50793934068/job/156750867558) 27.3 模拟器各三个进程通过，含不确认不分组、冲突拒绝、损坏数据保留、退馆与还原、撤销后重启。环路通过拒绝共用端点预防，不构建传递闭包。

## 星图建议依据页 · 局部分组用例

仅在星图的建议依据页使用原主题索引生成展示分组。两侧词条都存在且建议已确认，才提供另一步归并显示或分开显示。变更和撤销均弹窗，原星图节点、连线和全馆索引保持不变。两册自编 EPUB，三组固定原句。须验证双端操作、重启和原速录屏。

#409 7cfc101 [Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50796083227/job/156758184574) F04 DISPLAY UI PASS，[原速录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50796083227/artifacts/17435894968) 430.103 秒。iPhone 17 测试方法失败，静默日志未显示具体断言。下一批仅手机补测，等待转场后按钮可点击和旧标题消失，输出 XCTest 步骤与结果摘要，不改产品逻辑。

[#410 手机](https://github.com/jinzhx2026/duo-reader/actions/runs/50800719102/job/156773861917) 首进程三组操作完成，直接终止时仍在建议列表。第二进程 library-atlas 存在但 activation point invalid，未进入第二轮星图。后续仅手机验证显式关闭建议、关闭星图、回到书架、退后台终止、重启的路径，保留可点击断言与几何日志，不改产品，不将该路径算作弹层中断恢复通过。

## 2026-12-21 · F04 星图建议依据页局部分组

两侧原词条均在主题索引且原件与采集证据有效，确认建议后才可另行选择归并显示或分开显示。操作与撤销均需明确选择。仅影响该建议页的两处展示。撤销分组保留确认，撤销确认清除对应分组，重新确认不复建。原有无分组字段的决定继续按未分组处理。未改星图原节点、连线、词条、全馆索引或阅读记录。未扩大三组固定例句。

[模型 #408](https://github.com/jinzhx2026/duo-reader/actions/runs/50793934068) 两端各三个独立进程，自编四册。核对别名、跨语言、同名异义、其他同名出处、冲突与错误原件、退馆恢复、重启和撤销。每个版本化出处最多参与一对，不允许链式或闭环连接。拒绝时核对原文件未改。下列两端使用同一产品代码 7cfc101，自编双册 EPUB，操作三组关系、取消、重新打开、撤销、再重启并核对进度。

- [Duo 27.3 · #409](https://github.com/jinzhx2026/duo-reader/actions/runs/50796083227/job/156758184574) 通过，[连续原速录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50796083227/artifacts/17435894968) 430.103 秒，1398×2034，LCD 1。
- [iPhone 17 27.3 · #411](https://github.com/jinzhx2026/duo-reader/actions/runs/50804583613/job/156786993272) 3570cc0 正常关闭建议与星图、返回书架、退后台终止后重开通过，[连续原速录像](https://github.com/jinzhx2026/duo-reader/actions/runs/50804583613/artifacts/17440914184) 438.428 秒，1206×2622。三次均实际点击星图入口。

手机 #409 失败。[#410](https://github.com/jinzhx2026/duo-reader/actions/runs/50800719102/job/156773861917) 在建议列表直接终止后，第二进程 library-atlas 存在但无法获取有效点击位置。#411 未修改产品或绕过点击，验证了另一条退出路径。中断路径仍待定位，下一步保留弹层终止现场，核对重启窗口、工具栏几何和崩溃日志。两端均为模拟器，无跨屏与真机验收。无连续播放通道，两份录像人工复看均为 0 秒。

## iPhone 17 星图重启诊断 · 同机两种退出

#409 手机静默日志仅知测试方法失败。#410 第二次启动时 library-atlas 存在，判定可点击报激活点无效；当时无失败 frame 和前台状态。#411 三次均前台，窗口 402×874，按钮约 (267,709.67,100.33,44)，从书架正常退出后重开可点击。三份手机录像无连续播放通道，人工复看 0 秒，未据此判断故障。

本批仅临时 CI 工程。自编双册同一模拟器同一安装，首次打开建议并关闭、回书架退后台终止；冷启进入建议，在前台保留建议列表直接终止；再冷启进入建议。三进程分别记录 app 状态、窗口、书架启用、按钮 frame、hittable、访问函数和实际页面。没有坐标点击。最小用例不重复之前的三组编辑，不能代替同样编辑状态下的弹层终止。标签 [store-index] [read-citation] [citation-stale] [group-ui] [atlas-relaunch] [citation-phone-only]。

[#412](https://github.com/jinzhx2026/duo-reader/actions/runs/50810260874/job/156806280452) a4f3fd8，[原片与事件](https://github.com/jinzhx2026/duo-reader/actions/runs/50810260874/artifacts/17442527429)。iPhone 17 27.3 同一安装。首进程 13066；正常退出后 PID 14484，前台，按钮 (267,709.67,100.33,44)，窗口 402×874，enabled 和 hittable 均真，实点进入星图与建议。保持建议列表在前台直接终止后 PID 16405，scene active、窗口 key、书架启用，应用侧按钮 (266.83,709.67,100.33,44)，native=false。XCTest 在获取按钮快照时失联，未点击。匹配 UDID 与进程号的 .ips 为 SIGABRT / METAL。未证明 #410 也是此根因，不能推断真机表现。#412 录制进程存活至结束退出码 0，因测试失败未校验资产时长。后续仅诊断第三进程用静态背景替代 3D，保留原入口和点击，不作为产品通过。

## 2026-12-21 · F04 手机重启诊断，未作产品修复

Duo 本批不适用，未改共享产品，仍沿用 #409 局部分组单屏范围。以下为 iPhone 17 iPhone18,3、iOS 27.3 模拟器、自编双册。临时工程从 LibraryView 使用真实星图按钮；未走坐标点击。两条路径共用同一安装与同一馆藏，未重复三组编辑操作。直接终止由 XCTest 在前台建议列表可见时执行，新进程的异常退出为另一事件。

- [#409 手机录像包](https://github.com/jinzhx2026/duo-reader/actions/runs/50796083227/artifacts/17436423123) 仅有方法级失败。[#410](https://github.com/jinzhx2026/duo-reader/actions/runs/50800719102/artifacts/17438288831) 第二进程能找到入口但无法确定激活点，缺当时几何、前台状态与对应 .ips。[#411](https://github.com/jinzhx2026/duo-reader/actions/runs/50804583613/artifacts/17440914184) 正常关弹层、回书架、退后台终止，3 次均前台且 frame 一致，可实际进入。
- [#412 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50810260874/job/156806280452) a4f3fd8，[未剪原片、启动事件与诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50810260874/artifacts/17442527429)。PID 13066 首启、14484 正常退出后均 active，书架已启用，窗口 402×874，按钮 (267,709.67,100.33,44)，enabled 与 hittable 为真，实点到达建议。前台直接终止后新 PID 16405，应用侧 active、可见主窗口、书架已启用，按钮 (266.83,709.67,100.33,44)，native=false。XCTest 在读 frame 时失联，未获得可点击性亦未点击。匹配模拟器 UDID 与 PID 的报告为 SIGABRT、METAL。录制进程退出 0，因测试失败没有校验资产时长。
- [#413 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50813870611/job/156818687602) 85861d1，[未剪原速录像与启动事件](https://github.com/jinzhx2026/duo-reader/actions/runs/50813870611/artifacts/17443568130) 194.415 秒。PID 13360、15116 使用 3D；仅直接终止后第三进程 16196 改为静态背景并由 onAppear 调用 revealHall。三次真实按钮均在相同位置，前台、启用、可点击并到达建议，没有匹配的终止报告。第三次书架启用早于 active，时序也发生改变，仅供定位，不能判为产品通过。

录像仅核验文件与可得日志，无连续播放通道，五份人工复看均为 0 秒。结果将排查重点缩至模拟器图形进程和 RealityKit 书架启动时序，不能把 #410 归为同一根因。未更改按钮热区、生产渲染或合并验证分支。下一步应按进程号关联 SimMetalHost 终止码、GPU 错误与应用线程，并保持 3D、仅改变首次挂载时机做对照。共享产品改动后须补 Duo。无真机或跨屏结论。

## RealityKit 初次挂载时机 · 仅手机临时工程

#412 只保存应用 PID 16405 的 SIGABRT / METAL 摘要，缺终止码与宿主 PID，不能从历史其他作业推断。原时序为冷启后 4.16 秒转 active，约再过 1.12 秒书架启用，随后快照失联。#413 第三进程去掉 3D，仅用于定位。

本批前三次启动均走 liveScene 和 Shelf3DView。首启、正常退出后不延迟；仅建议弹层前台直接终止后第三次冷启，等待实际前台主窗口和非空布局，连续两次屏幕刷新观察到同一视窗和安全区域才挂载一次。未使用固定睡眠。记录 RealityView 开始、组装、首个就绪事件、启用和实点。采集匹配模拟器进程的应用报告，以及终止信息包含本批应用 PID 的 SimMetalHost 摘要。单次通过也不能证明根治或真机表现。

## #414 结果与下一步
61480e0，iPhone 17 27.3 [日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50817516452/job/156831255883) [原片与诊断](https://github.com/jinzhx2026/duo-reader/actions/runs/50817516452/artifacts/17446696959) 374.86s，未人工复看。正常退出后 PID 16867 比 active 早 2.684s 开始装配；SimMetalHost 9672 METAL 101 GPU error 4 指向 16867，约 1.1s 后应用在 IBL 更新时 METAL 102 XPC 中断。第三进程未执行，不能评价仅第三次延后挂载。下一批把同一条件和断言用于全部三次冷启，仍只改 CI 临时目标，保留真实 3D。

## 2026-12-21 · F04 正式 3D 挂载时序诊断，产品仍未修

- Duo 27.3 本批未跑。只改手机诊断临时目标，验证分支保留 3129b2e。若移入共享代码须补 Duo 对照。
- iPhone 17 27.3 模拟器 [#414 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50817516452/job/156831255883) [原片 374.86s](https://github.com/jinzhx2026/duo-reader/actions/runs/50817516452/artifacts/17446696959)。61480e0 原计划仅第三次延后，前两次装配分别早于 active 9.556s、2.684s。正常退出后第二进程书架已启用，未完成点击。14:16:20.162 UTC SimMetalHost 9672 报 METAL 101，GPU error 4 提及此前或过多 GPU 错误，指向 PID 16867。14:16:21.266 应用 16867 报 METAL 102，XPC 中断时正在更新 IBL 缓冲。栈只能定位断连现场，首个 GPU 错误原因未知。第三次未执行。
- [#415 日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50821904251/job/156846335602) [原片 122.45s](https://github.com/jinzhx2026/duo-reader/actions/runs/50821904251/artifacts/17447931333)。2da1a04 三次均在 active、前台可见 key 窗口、连续两次刷新几何稳定后挂载，无固定延时。初启 7568、关闭弹层和星图退后台再终止后 8405、建议弹层前台直接终止后 9063 分别在 active 后 2.693、1.053、1.005s 开始正式 RealityKit 装配，各一次。三次均场景就绪、书架启用，前台窗口 402×874，library-atlas frame (267,709.67,100.33,44)，实际点击 library-atlas 和 atlas-citations 到达建议页，无匹配崩溃报告。
- 两段原速连续录像均为 1206×2622，仅核对自动时长、尺寸与归档，当前无可用连续播放器，人工完整复看、跨屏及真机均待验。#413 静态对照不计修复。
- 一次通过仍可能是模拟器宿主差异。下一步在同一 27.3 配置、各自全新宿主做配对对照，仅切换首次挂载条件，从首个进程之前捕获按 PID 关联的 SimMetalHost 统一日志，检查首次 GPU 错误是否在 active 前提交时出现、是否早于 error 4。若两组均发生则挂载条件不足。未取得因果证据前不改共享产品，不盲重跑。


## 有界配对预设
独立作业 original1 / stable1 / stable2 / original2，各两组，同提交同机型同三次重启，矩阵提交顺序不保证调度顺序。只切换首次挂载条件。SimMetalHost 统一日志从录像前启动，仅存 GPU 错误候选，按 PID 与 .ips 复核，空列表不证明无错。不追加重跑。

## 2026-12-21 · F04 #416 有界配对结束，延后挂载仍会崩溃

Duo 27.3 未跑，未改产品。验证分支保持 3129b2e。iPhone 17 iPhone18,3 模拟器 27.3，专项 19e58cf，四个独立作业并行，宿主负载未控制。相同正式 3D、同一条件分支，仅初始放行状态不同。原始 0/2，稳定后 1/2。无追加重跑，不据此估计改善幅度。

每次成功到达均实际点击 library-atlas 和 atlas-citations。PID 依次为初启、正常退出重启、建议弹层前台直接终止重启。UTC 为宿主首条 IOGPUMetalError（内容 private），随后毫秒内可见 GPU Timeout 2。

| 作业 | 应用 PID / 到达建议页次数 | 宿主与应用证据 | 原速归档 |
|---|---|---|---|
| [original1](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/job/156858140088) | 14655→16580→17423，2 次 | 15:06:26.191 PID 10122，15:06:32.362 METAL 101 error 4 关联 17423，15:06:34.700 应用 METAL 102 | [492.09s](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/artifacts/17450777183) |
| [original2](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/job/156858139668) | 14193→15759，1 次 | 15:05:22.525 PID 8343，未取得关联宿主报告，15:05:29.860 应用 METAL 102，仅时间相邻 | [归档](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/artifacts/17449912775) 录制 PID 10495 停止时仍存活，退出 -9，完整性失败 |
| [stable1](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/job/156858140053) | 14733→16782，1 次 | 15:05:51.187 PID 10063，15:05:57.158 METAL 101 error 4 关联 16782，15:05:58.313 应用 METAL 102 | [498.13s](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/artifacts/17451046732) |
| [stable2](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/job/156858140507) | 15886→16481→17352，3 次 | 宿主流正常退出，未匹配 GPU 错误或崩溃报告 | [195.94s](https://github.com/jinzhx2026/duo-reader/actions/runs/50825286239/artifacts/17450700645) |

stable1 第二进程 15:05:40.042 active，40.151 key 且连续两次刷新布局稳定，41.972 开始装配，44.539 启用书架，随后超时。说明条件不足。两份关联报告中的 error 4 之前已有超时，具体命令缓冲和根因仍未知。后续若有 GPU 追踪环境，优先关联首个超时的客户端 PID、命令缓冲及宿主调度，区分共享负载与场景提交。三份通过自动时长和尺寸检查的录像均为 1206×2622，未人工完整复看，跨屏及真机待验。

