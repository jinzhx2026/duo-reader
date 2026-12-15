# 知树阅读 DuoReader · 开发交接

更新于 2026-12-15，覆盖第 134 轮。后续开发请继续维护本文件，先读本页，再看对应任务日志和源代码。**历史验收 4/10，当前禁止打包、提交或分发 IPA。**

[从哪里接手](#从哪里接手) · [操作命令](#接手操作) · [源码导航](#源码导航) · [后续计划](#下一轮从哪里开始) · [十项验收](#十项逐项复核) · [进度台账](#以后怎样续写本页)

## 从哪里接手

- 工作分支为 [codex/duoreader-verification](https://github.com/jinzhx2026/duo-reader/tree/codex/duoreader-verification)。主分支 main 仍在 c2138c0（第 38 轮）。新工作区只拉取 main 会看不到后续实现。保留用户改动，不强推、不擅自合并。
- 最新应用为 [5819add](https://github.com/jinzhx2026/duo-reader/commit/5819addce5d361eded3a2d13ede3e8ee39a58443)。[取书后全屏复测 #116](https://github.com/jinzhx2026/duo-reader/actions/runs/49569222378) 已发起，核对首次阅读截图和系统铰链回调。
- 检查 #113 选书时的 SimMetalHost 中断。[基线 #114 · 410cc10](https://github.com/jinzhx2026/duo-reader/actions/runs/49565087892) 转动书库，[候选版 #115 · ad81fc5](https://github.com/jinzhx2026/duo-reader/actions/runs/49565704997) 转动相机与灯光。每版各用两台独立 Duo 模拟器跑直接取书、手势旋转后取书。#114 直接选书完成，正文未铺满，见第 134 轮。其余路径在核对中。
- 最近的完整工作流 [#113](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836) 为 [9eea042](https://github.com/jinzhx2026/duo-reader/commit/9eea042d5a0f0cd273fff39da254543dee180f56)。独立阅读补跑与控件通过，手势和书库取帧失败。活动内屏展开、半折、触摸手感仍欠证据。后续仅改文档或离线校验的推送跳过云端构建。

## 产品与限制

做一款免费、中文、原生的 iPhone Duo 阅读器。追求照片质感的书和可旋转、可进入的立体图书馆。参考电影五维空间的纵深、交错书墙、体积与光线，保留原创场景。开屏用旋转科幻装置、书龙和开门仪式，取书、开书、送还、翻页沿用同一套空间和光影。不要图库背景代替 3D 馆，不要动漫感、手或桌面。

- 桌面图标必须保持用户提供的知树原图，见 ci/test_icon.py。应用内开屏可独立设计。
- 按内容分馆，再提供手动查找、检索和自动取书。四册样本为《雾港来信》《长河落日》《夜行手记》《纸上山河》。星图关联读过的内容、原文和笔记，区分已翻阅、笔记和重点。导入先 EPUB/TXT，视觉和体验优先。
- 最新决定为打开内屏默认整屏读书。左右页贴合两半屏幕，书脊随物理折线，横轴时上下排页。外屏为无书沟的单页。工具栏默认隐藏，只留页脚小圆点。笔记或星图由用户主动开启，关闭恢复双页，合上再展开不自动占用半屏。
- 每轮只推进一个目标，改归属模块。先查参考站和对应开源实现，核对许可后原生实现。仓库暂时公开，禁止公开受限移植代码。定稿后转回私有。无 Mac、无付费开发者账号，不要求用户反复装包找问题。
- 项目用 XcodeGen 的 project.yml，应用最低 iOS 18，Duo 能力与 UI 测试使用 Xcode 27.1 / iOS 27.1 SDK。原定真机为 iOS 27.2.1。保留 SwiftUI、RealityKit 与 Metal 路线，已放弃 Web 原型、切片翻页、整页硬翻和不可控的布料方案。

## 第 122 至 125 轮与证据边界

| 提交 | 做了什么 | 主要文件 |
| --- | --- | --- |
| d8dfa10 | 共用物理折线和阅读位置，兼容非居中的书脊 | ReaderLayout.swift、ReadingWindow.swift、CurlMesh.swift |
| 3263e79 | 接入系统铰链角度和姿态，书沟随开合明暗变化，增加纸纹、纸层与页码 | HingeBookWindow.swift、BookPaper.swift、SpreadReader.swift |
| 59664a9 | 默认整屏，按需对照笔记或星图，可跳回原文并恢复双页 | ReaderScreen.swift、StarAtlas.swift |
| 01fb316 | 单独启动阅读测试，截图与状态成对记录，区分系统回调和指定布局 | DuoReaderUITests/FolioTests.swift、DuoPoseTests.swift、ci/hinge_feedback.py |

[阅读测试](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/job/152400440267) 3 项通过，1 项自动开合跳过。hinge-feedback 内有 12 组记录。唯一来自系统的读数为模拟器外屏闭合 0°、466 × 678 pt、单页第 1 页。11 组 fixture 验证布局和点击，不能作为内屏开合实测。模拟从第 2 页合上仍停在第 2 页，重开显示第 1、2 页。笔记测试使用预置引文。当前云端 SDK 的 XCUIDevice 缺少 hinge 成员，自动开合能力与应用接收系统回调是两件事。

[手势测试](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/job/152400440700) 外屏上下角往返翻页、选书归架通过。搜索无结果测试在等搜索框出现时断开，控件测试在点书签后等第 3 页时断开，尚未执行返回书架。入场和独立星图测试超时。[分段帧](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/job/152400440859) 入场获得 10 个不同样本，取还书光照对比失败，后续开书、翻页、书馆运动取帧缺失。静态图、脚本页面布局或单个成功任务均不能判定 10/10。

## 验收与后续顺序

历史 4 项为 3 找书、5 内屏双页、6 外屏单页、8 控件在位。它们是早期证据，仍须复核完整流程。待过的 6 项为 1 入场写实、2 真实立体馆、4 开书光影、7 软纸跟手、9 三态全屏和 10 完整验证。

1. 先查失败日志和崩溃记录，再做最小复现。保留首个故障和失败帧，禁止放宽断言换取绿灯。
2. 在支持自动开合的 Duo 模拟器上关联目标角度、实测角度、系统回调、活动屏幕、页码和边缘。缺少接口就标记跳过。真机验证连续开合和触摸后再验收。
3. 用同一书、同一机位逐段检验写实材质与取还书光影。再查翻页背面文字、扭转、阴影、取消与落页。第 2、3、4、7 项必须有脚本演示或 UI 手势分段帧。最后复核十项并记录 SHA。未通过禁止触发 build.yml。
4. 每次代码改动和取证结束都在这里写下提交、运行链接、通过及失败、证据来源、下一步。不要依赖前一位智能体的私有目录或聊天记忆。

## 取书路径实测 · #114 至 #116

| 运行与原图 | 动作 | 结论及原始记录 |
| --- | --- | --- |
| [#114 直接](https://github.com/jinzhx2026/duo-reader/actions/runs/49565087892/artifacts/16894146036) | 从书卡取《夜行手记》 | UI 用例通过。[事件和像素](docs/evidence/114/direct.json) 核实[首次正文露底](docs/evidence/114/reading-after-flight.png)，不可据此认可全屏 |
| [#115 旋转](https://github.com/jinzhx2026/duo-reader/actions/runs/49565704997/artifacts/16895142286) | 同进程手势拖动后取同一本书 | UI 用例通过。转动前后中部灰度平均绝对差 30.81。正文满屏。按第 133 轮复核[归架截图](docs/evidence/115/rotated.json) 比归架完成记录早 27 毫秒，无控件，不计作已恢复 |

两次均运行于独立 Duo 模拟器，使用 1024 × 512 的实拍光源、32 位通道、布面、法线、粗糙度、纸边、封面与 16 张接触贴图。#115 的 1936 组变换检查在 Apple simd 下通过。没有复现 #113 的 SimMetalHost 中断，不能据此认定已根治。第 131 轮的 UI 测试首图只在控件可以访问后采样，无法证明启动时完全没有空馆。#114 直接路径的 controls-ready 比首次场景更新早了 4.066 秒。需复查门开启前第一帧真实画面。

原图保留在 Actions 附件，关键取证索引持久保存在 docs/evidence 内。eventsSeconds 使用应用单调时间，capturedSeconds 用附件时间减应用开始装配时的 Unix 时间。edgesLRTB 为最外单像素左、右、上、下灰度均值，corners 为四角约 3% 采样。majorityBrightX 和 Y 取一行或一列中至少半数像素灰度达到 170 的起止范围，右界不计入。该范围只帮助定位浅色纸面，不替代系统窗口和边缘检查。

## 第 134 轮 · 从书架进入正文就应铺满

[#114 直接取书](https://github.com/jinzhx2026/duo-reader/actions/runs/49565087892/job/152614987572) 在新模拟器完成取书、开书、返回与空查询，未重现 #113 的崩溃。[原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/49565087892/artifacts/16894146036) 的 reading-after-flight 是一个真实反例。收到 reading 后约 1.03 秒截到的正文仅约 1088 × 1836 像素，屏幕为 1398 × 2034，右侧仍显示书库。原来的页面均亮度检查能通过。单张图不能确定露底持续了多久。归架后首图有书架，控件当时尚未可见，紧随其后的空查询点击通过。

ShelfView 保留原有取送书轨迹和开书仪式。移除 ReaderScreen 的二次缩放，使用无动画的交接事务一次切换到阅读布局。参考 [SwiftUI identity](https://developer.apple.com/documentation/swiftui/anytransition/identity)、[事务控制](https://developer.apple.com/documentation/swiftui/transaction/disablesanimations) 和 [Pow Iris](https://github.com/EmergeTools/Pow/blob/main/Sources/Pow/Transitions/Iris.swift)（MIT）中将效果限定在过场层的做法。五站既有调研见下方。未移植第三方代码。

取书路径新增 -hingeFeedback，保留最早的正文截图，在读取系统回调之后再采一张。两张都必须通过 ci/hinge_feedback.py 的 active_paper，核对角度、模式、页码、窗口与截屏尺寸、四角、最外一行和一列、外屏无书沟。禁止用后图覆盖失败的前图。模拟器正常默认闭合。未上报 API、仅有模拟姿态、空白纸面、缩小或露底均失败。31 项离线测试通过，包含模拟同类露底的反例。原始 UI 结果待核对。

## 第 133 轮 · 核对截图和应用实际所处阶段

在第 131 轮基础上，ci/verify_shelf.py 用 XCTest 附件时间与应用 Unix 时钟校对每张图，耗时仍使用单调时钟。要求同一台 Duo、同一用例、同一进程、尺寸一致。选书前先见到书库，正文截图必须在开始阅读和点击返回之间，归架画面必须晚于归架完成。限制只应用于这两条外屏诊断路径。检查中部书架和纸面，拦截空场景、空白正文或拖动前后无像素变化。30 项本地 Python 测试通过，合成样张只用于检查脚本。

解压每条路径到**单独的副本目录**后运行下列命令。云端 #114、#115 使用第 131 轮校验器，复查这两次的旧附件时使用 f93f469。第 134 轮起要求新附件和系统读数。重算结果和原始结果分开保留。失败时保留所有原图与事件，重算目录会先移除旧 result.json 以避免误读。

```bash
python ci/verify_shelf.py /tmp/shelf-direct direct
python ci/verify_shelf.py /tmp/shelf-rotated rotated
```

## 第 132 轮 · 保持书库静止，转动观察者

[第 131 轮基线 #114](https://github.com/jinzhx2026/duo-reader/actions/runs/49565087892) 使用 410cc10。第 132 轮保留相同的两条独立诊断路径，候选版改变 RealityKit 的层级。原来整个 archive 节点随每帧角度变化，它带着全馆模型和环境光接收组件一起转。现在书库固定，观察者使用原旋转的逆变换，带动镜头、主光、补光和实拍环境光。镜头推进、取书弧线和封面朝向均在同一个观察者坐标系里定义。架位灯留在书架上。没有降低光照、文字或阴影品质，也不把这项优化直接等同于修复 SimMetalHost。

资料包括 [RealityKit 性能测量](https://developer.apple.com/documentation/realitykit/improving-the-performance-of-a-realitykit-app)、[环境光跟随角度](https://developer.apple.com/documentation/realitykit/imagebasedlightcomponent/inheritsrotation)、[相对空间换算](https://developer.apple.com/documentation/realitykit/hastransform/convert%28position%3Ato%3A%29) 与 [RealityUI](https://github.com/maxxfrazer/RealityUI) 的父坐标系动画（MIT）。未拷贝项目源码。本轮只在支持 Apple simd 的环境中执行新增 1936 个姿态的相机、光源、观测方向和取书终点检查。Linux 只覆盖现有纯 Swift 核心检查。现场渲染与测试结果仍须另核。

## 第 131 轮 · 单独复测两条选书路径

[Snapshot 工作流](.github/workflows/snapshot.yml) 在手动选择 shelf_pair 或提交信息指定 `[shelf-pair]` 时，只运行两台独立 Duo 诊断机器。常规推送仍走四项完整任务。诊断运行不作整版验收。direct 直接选《夜行手记》，rotated 在同一进程中先拖动旋转，再选同一本书。两者均保留实拍环境光。#113 的旋转和选书在两个进程，不能视作同一会话。

下载 shelf-direct 和 shelf-rotated，先读 shelf-events.tsv（进程、单调时间、Unix 时间、阶段），再对照 attachments、archive-light 和 result.json。首次场景更新只表明 CPU 逻辑在推进，实际可见内容单独查截图。若选择中断，看 picked 有无写入，区分测试点击尝试与应用已开始取书。诊断埋点只在模拟器带 -shelfAudit 时写文件。

## #113 阅读补跑通过

[阅读测试第 2 次尝试](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/job/152595418432) 在 9eea042 上重跑成功。3 项 UI 测试通过，自动开合 1 项跳过。控件与阅读任务通过，整个 Snapshot 仍然失败。不要把日志中 Python 单元测试的模拟数值当成后续实测。

- [翻页原图包](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16892876480) 共 11 帧，全部匹配同一 SHA 与前台回复。[逐帧时刻和 PNG 校验值](docs/evidence/113/flip-frames.json) 对应 [分步回放](docs/evidence/113/flip-samples.mp4)。视频按每秒 2 张等时展示，未插入中间动作。真实采样时刻不等间隔，不能用该回放判断帧率、连续拖动或触感。
- 模拟器外屏 466 × 678 pt，脚本准备两张正文纹理。0 秒为第 3 页《水线》，1.70 秒为第 4 页《缺口》，3.70 秒回到第 3 页。前翻 6 个不同画面，回翻 4 个，合计去重 8 个。正文区域换文灰度差 12.15，回到原页残差 0，首尾整屏 RGB 逐像素相同。纸面中段仍需真机慢拖和对照 FarView 复核。
- [铰链与布局原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16891761543) 及[重算结果](docs/evidence/113/hinge-feedback.json) 均已核对。唯一系统样本仍是闭合外屏 0°。11 组模拟布局与点击检查通过。#111、#113 的默认双页、横竖半折、合盖与重开原图一致。星图相较 #111 有局部动态差异。云端仍缺 XCUIDevice.shared.hinge。
- 下载的 turn-frames 压缩包 SHA-256 为 `908b2e8f901c3b1d34c3a76f47f4e9654dd150ac6408a6ea112e7befd444388d`，hinge-feedback 为 `5f77951ec35a6ad41e771050b579c45e15a9185d7a43f2691a5f46bb49b9794b`。如 GitHub 重新打包，单张图以清单中的校验值为准。

## #113 手势测试与故障边界

[第 1 次尝试的手势日志](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/job/152559379408) 中，独立冷启动搜索、手动旋转、点开标题后首次查询、卷末标注与跨书星图通过。整项任务仍失败。

- [星图实测原图](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16888865425) 含四馆定位和星图共 12 张截图。测试实点 A 文学、B 地理、D 地图、C 天文，逐一核对馆藏。跨书测试没有预置阅读记录，打开两册书、键入重点笔记后，通过“灯塔”切换出处并跳到《夜行手记》原句。卷末测试预置已翻阅前 11 页，最后一翻、输入笔记、标重点和回查均由 UI 测试驱动。
- [入场首次交互](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16887817031) 可见书库和首次点击反馈。[连续手势附件](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16887328370) 含旋转及俯仰两帧、上下角翻页落页两帧与两份崩溃报告。点击选书时 App 终止，METAL 102，主线程为 RealityKit 的 ImageBasedLightReceiverManager.updateIBLData → MTLSimDevice.newBuffer。该栈仅指示发现服务中断时的位置，不能判定环境光是根因。
- 翻页用例有两张落页图，但 UI 测试运行器在 XCTCrashLogTracker.waitForPendingCrashlogs 处 SIGNAL 5，未得到完整成功结果。不能将两帧当作跟手与往返通过。应使用干净会话复测选书和手势，配合 reading 的独立脚本。
- 下轮优先在同一构建用可重复路径记录首次真实出图和服务中断的时刻。分清书馆装配完成、帧已呈现和 App 仍在前台。拍到空帧时保留失败，不默认删掉实拍光照或降低书名清晰度。

## 第 130 轮 · 拦截空书库误判

人工复核 [#113 snapshots](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/artifacts/16884369451) 发现，shelf-outer 确实可见三维书库，但 innerprobe-shelf、innerprobeflat-shelf 和 wideprobe-shelf 都只显示控件。旧 baselines 步骤只检查这三张图片整体有内容，结果误判。旋转和压缩的外屏探针不等于实际内屏，无法由这些图断言真机空馆。

本轮只改 ci/snapshot.py 与离线测试。对旋转视口和两种横向视口分别采样避开控件的馆内区域，复用已有的亮度与标准差判据。保留首个失败 PNG，检查通过才写入该帧清单。回放 6 组共 24 张历史图片，拦截 #113 三张空馆和早期第 98 组的一张空馆，另 20 张正常通过。26 项 Python 检查通过。此改动修正验图，不改变 RealityKit 的渲染，空馆故障仍待定位。

#112 的其余三项和 #113 的 reading 初次运行均因没有领到 GitHub 托管机器而取消。#113 的帧任务完成了编译和入场 10 帧，但取还对照、仪表、开书及环游未完成。不要把排队取消记成应用失败。已在同轮其余任务结束后单独重试并通过 [reading 第 2 次尝试](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/job/152595418432)。

## #112 与 #113 书签复测结果

[基线控件任务](https://github.com/jinzhx2026/duo-reader/actions/runs/49548769777/job/152557015590) 与 [优化版控件任务](https://github.com/jinzhx2026/duo-reader/actions/runs/49549438836/job/152559379297) 在各自全新的 Duo 模拟器上都通过。实测目录、字号、纸色、亮度、进度、书签跳转和返回书架。两次都收到系统闭合 0°、466 × 678 pt。点击前为[第 1 页](docs/evidence/113/bookmark-before.png)，点击后为[第 3 页](docs/evidence/113/bookmark-after.png)，黄色书签仍在。基线与优化版两个对应时刻 1398 × 2034 的 RGB 像素分别完全相同。

| 同一操作 | [#112 纹理记录](docs/evidence/113/s112-paper-audit.jsonl) | [#113 纹理记录](docs/evidence/113/s113-paper-audit.jsonl) |
| --- | --- | --- |
| 进度回到第 1 页 | 上传 1、2 页 | 仅上传第 1 页 |
| 书签跳回第 3 页 | 上传 2、3、4 页 | 仅上传第 3 页 |
| 该次跳转的正文基础层提交数据量 | 32.54 MiB | 10.85 MiB |
| 完整用例的正文上传次数 | 8 次排版，共 21 张 | 9 次排版，共 9 张 |

关键对照取进度调回第 1 页之后的第一次第 3 页完整排版，字号 22、暖白、工具栏展开。基础层按 BGRA8 每像素 4 字节 × 1398 × 2034 × 张数计算，不含纸背、mipmap 和内存对齐。模拟器的 allocatedSize 与 currentAllocatedSize 全部返回 0，不能将此数当作显存节省或进程峰值。两个运行中滑块途经页数不同，#113 还多排了一次第 2 页。返回书库过渡时两版都另有一次 1146 × 1932 排版。不要将整场总数折算成帧率提升。

独立用例两版都没有重现 #111 的中断，因果尚未证实。#113 取书光照对照仍失败，装帧与环境光文件已加载，retrieve 首帧只有控件，control 首帧为模拟器桌面。不可以此判定书架或取书已通过。

## 第 129 轮 · 为外屏前翻与回翻独立取证

第 128 轮应用提交 bd69e8c，与第 129 轮检查代码一起推送。将 flip 的 11 个时刻移入 reading 任务的 turns 阶段，紧随铰链附件上传，独立保留 turn-frames。无需加载 RealityKit 书库。脚本检查 Metal 就绪且脚本所需两张正文纹理均已上传，两段各至少三个不同样本。另比较第 3 页、第 4 页、回到第 3 页时的正文区域，剔除页脚和圆点变化。旧 #110 回放两段有 5、4 个不同样本，正文平均灰度差 9.42，返回残差 0。旧 #99 仅 0.02，无法证明换文。此检查是对固定样书的回归筛查，仍需人工看字形、弧度和重影。

## 第 128 轮 · 减少外屏翻页纹理

第 127 轮基线为 [9ea2659 / Snapshot #112](https://github.com/jinzhx2026/duo-reader/actions/runs/49548769777)。此轮从代码确认单页向前、向后都只卷起当前页，目标页由 SwiftUI 绘制，纸背使用独立纸色纹理。原计划在中间页还生成前、后两张整页纹理。现按 TurningLeaf 的正反面生成上传清单，手动单页中间页由 3 张改成 1 张。双页保留所有可翻的正反面，-flip 脚本另保留返程所需页。未降低分辨率或关闭 mipmap。

已读 [Apple Metal 内存建议](https://developer.apple.com/documentation/metal/reducing-the-memory-footprint-of-metal-apps)、[设备内存指标](https://developer.apple.com/documentation/metal/mtldevice/currentallocatedsize) 和 harism/android-pagecurl 中 CurlPage 的正反纹理生命周期（Apache-2.0）。未移植第三方代码。本地 Swift 测试枚举 0 到 100 页、各锚点、单双页及往返脚本，验证无缺面和多余面。需对照两版的 paper-audit.jsonl、书签跳转前后和翻页中段。分配减少不能证明 SimMetalHost 终止原因。

## 第 127 轮 · 分开复现模拟器中断

controls 任务首先单独执行书签跳转，gestures 任务在另一台模拟器首先启动搜索无结果用例。先看 cold-controls 和 cold-gestures 附件。前者的 paper-audit.jsonl 在每次排版开始、逐页上传前和替换纹理前记录页码、页纹理字节数、Metal 设备分配量与单调时间。previousBytes 与 uploadedBytes 只统计正文纹理，deviceBytes 是采样瞬间设备资源量，不代表进程内存或最高值。仅模拟器测试参数 -paperAudit 启用。书签前后截图附有锚点与系统回调。未改变生产渲染策略。

## 第 126 轮 · 复核铰链反馈

[50826c0](https://github.com/jinzhx2026/duo-reader/commit/50826c044592810983de61a6fb1e2578e6012e40) 加强了离线检查。此提交未重跑 Xcode。用 #111 原附件复核，12 组数据均可对应原图，22 项 Python 测试和 Swift 核心测试通过，包括 180 个阅读状态与 51 个偏轴翻页姿态。以下数值来自同一份历史附件，不重复计分。

| 来源与样本 | 窗口和状态 | 核对结果 |
| --- | --- | --- |
| [native 原图](docs/evidence/111/native.png) | 466 × 678 pt，1398 × 2034 px，系统回调 closed，0° | 第 1 页。最外圈左、右、上、下平均灰度分别为 246.12、246.04、246.43、246.26，中央灰度差 0.02 |
| [01-open 原图](docs/evidence/111/01-open.png)、02-half、03-flat | 指定 951 × 669 pt，竖轴 x = 475.5，180° → 90° → 180° | 第 1、2 页。书沟与纸面灰度差 68.88 → 95.39 → 68.88。模拟半折两侧各预留 25.5 pt |
| 04-table、05-cover、06-reopen | 指定横轴半折、闭合、重开 | 上下排页，合上停在第 2 页，展开后重新显示第 1、2 页 |
| [notes 原图](docs/evidence/111/notes.png)、citation、resume | 指定内屏，UI 测试依次点击 | 第 2 页打开笔记，点击引文转到第 1 页，关闭后回到双页 |
| [atlas 原图](docs/evidence/111/atlas.png)、restored | 指定内屏，UI 测试依次点击 | 星图保留当前页与重点引文，关闭后恢复第 1、2 页 |

仓库中的四张 PNG 均为原始模拟器截图，保留测试框。带“模拟布局”按钮的灰色区域属于外屏测试容器。未裁切的 native 才用于检测实际屏幕边缘。灰度按 0 至 255 计，边缘平均值用于筛查整条黑边，仍需人工看四角与局部缺口。脚本不判断动画连续性。

- SwiftUI 的 [onHingeChange](https://developer.apple.com/documentation/swiftui/view/onhingechange%28isenabled%3A_%3A%29) 提供状态与角度。[reservedRegions](https://developer.apple.com/documentation/swiftui/geometryproxy/reservedregions%28kind%3Aoptions%3Alayoutdirectionbehavior%3A%29) 提供物理分界，摊平也保留轴位，激活时为正文避让。角度驱动书沟阴影，布局依据系统姿态和可用区域。不要让角度抖动触发反复分页。
- ci/select_xcode.sh 编译探测 [XCUIHinge.angle](https://developer.apple.com/documentation/xcuiautomation/xcuihinge/angle)，不要强开编译标志。接口可用时 DuoPoseTests 依次驱动 0°、90°、180°、90°、0°，保存 pose 图片和 sensor 文本。XCTest 记录弧度，应用回报度数。ci/verify_poses.py 逐帧核对请求角、实际角、回调、当前页、窗口比例、折线、四边和内外屏切换，输出 poses.json。当前只有合成测试覆盖这条自动化路径，尚无这五帧真实活动屏证据。
- ci/hinge_feedback.py 生成独立的 feedback.json。系统样本缺回调、标记为 fixture、丢页或残留书沟都会失败。应用在旧系统仍可按窗口几何降级。不要把退化布局计作 API 实测。折叠态 display 3 的黑屏不能计作展开证据，也不能凭其判定应用崩溃。

## #111 故障定位与证据索引

- 两份 Apple 崩溃报告均来自 [active-displays](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/artifacts/16861524341)。均以 METAL 102 / SIGABRT 终止，原因是与 SimMetalHost 的 XPC 连接中断。尚不清楚是渲染负载还是宿主服务不稳定，不能推断真机也会崩溃。
- 搜索用例在 [LookupTests.swift 第 70 行](https://github.com/jinzhx2026/duo-reader/blob/01fb3166230761bca8714db02b4188e178816622/DuoReaderUITests/LookupTests.swift#L70) 等待 book-query，尚未输入搜索词。进程 8227 的故障线程位于 Metal 渲染管线编译。另一次手动旋转和选书归还通过。
- 控件用例在 [ReaderControlsTests.swift 第 41 行](https://github.com/jinzhx2026/duo-reader/blob/01fb3166230761bca8714db02b4188e178816622/DuoReaderUITests/ReaderControlsTests.swift#L41) 点击 saved-3 后等待 page-3。进程 13589 的调用链为 SpreadReader.renderLeaf → PaperRenderer.texture → newTextureWithDescriptor。前面目录、字号、纸色、亮度、书签与进度操作已执行。优先单独复现这条路径，比较每次排版变化的纹理数量、尺寸和峰值。不能据此认定书签逻辑错误。
- [snapshots](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/artifacts/16863631450) 中 retrieve 第一帧馆内空白，control 首帧无前台回复，innerprobeflat-shelf 未装配，orbit、flip、open、shelfdemo 未完成。手势外屏翻页测试通过只证明落页和往返，不能替代翻页过程取帧。
- [hinge-feedback](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/artifacts/16862837396) 与代码 01fb316 对应。归档 SHA-256 为 03d02899e50ec93245fab05c4e544c38c10e03ac6085889e882b5d0714a44a13。解压后先看 feedback.json，再按 file 查找原始 PNG，manifest.json 对应 XCResult 附件。仅 fixture 可按 viewport 裁去测试框，原生屏幕必须保留全图。Actions 附件有保留期，过期可按相同提交、同一启动参数重跑并单独标记。

## 接手操作

干净目录可以直接克隆工作分支。有未提交工作的目录先看 git status 和分支，不要覆盖、重置或强制切换。

```bash
git clone --branch codex/duoreader-verification https://github.com/jinzhx2026/duo-reader.git
cd duo-reader
git status --short --branch
git log -8 --oneline
git diff --stat 01fb316..HEAD
```

装有 Swift 编译器和 Python 3 的环境可跑以下检查。Swift 核心测试覆盖布局、卷曲数学、阅读记录、分类、星图和馆内几何。Linux 无法替代 Xcode 编译 SwiftUI、RealityKit、Metal 或执行 Duo UI 测试。

```bash
python3 -m venv /tmp/duoreader-checks
source /tmp/duoreader-checks/bin/activate
python -m pip install 'Pillow>=11,<13'
python -m unittest discover -s ci
bash ci/test_reader.sh
git diff --check
```

如有 GitHub CLI 且当前账号可读 Actions，以下命令下载历史附件到新目录复核。否则在上方 Actions 链接下载。脚本会写入新的 feedback.json，保留原始压缩包与导出的原始报告。

```bash
evidence=$(mktemp -d)
gh run download 49503735057 --repo jinzhx2026/duo-reader --name hinge-feedback --dir "$evidence"
cp "$evidence/feedback.json" "$evidence/feedback-original.json"
python ci/hinge_feedback.py "$evidence" "$evidence/report.md"
cat "$evidence/report.md"
```

### iOS 实测

- 看 [.github/workflows/snapshot.yml](.github/workflows/snapshot.yml)。正常推送会启动 Snapshot test，也可以在 Actions 选择工作分支手动启动。四项任务独立运行，最长各 40 分钟。新环境不能假设有写权限，按需验证当前 GitHub 连接，不在文档、仓库或日志里保存访问凭据。
- Mac 使用 XcodeGen 运行 `xcodegen generate`，选择 DuoReader scheme 和 iPhone Duo 模拟器。已有构建可用下列命令单独复现失败，先后在独立的模拟器会话执行，分别保留 xcresult。若仅用命令行，示例先构建再运行一个测试。将测试名换成下表中的目标即可。自动开合需按工作流探测并传入 DUO_HINGE_FLAG，下面普通手势示例无需该标志。

```bash
xcodegen generate
destination='platform=iOS Simulator,name=iPhone Duo'
xcodebuild build-for-testing -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "$destination" -configuration Debug -derivedDataPath build \
  CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-
result=$(mktemp -d)
xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "$destination" -derivedDataPath build -parallel-testing-enabled NO \
  -only-testing:DuoReaderUITests/ReaderControlsTests/testControlsChangeReadingState \
  -resultBundlePath "$result/Reader.xcresult" CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=-
xcrun xcresulttool export attachments --path "$result/Reader.xcresult" --output-path "$result/attachments"
```

| 入口 | 用途 |
| --- | --- |
| LookupTests/testSearchMissStaysOnShelf | 独立冷启动书库，再查找不存在的书。先确认文本框出现 |
| ReaderControlsTests/testControlsChangeReadingState | 直进阅读器，测试目录、书签、排版、进度、从收藏恢复和返回 |
| FolioTests、DuoPoseTests | 直进阅读器，用 -hingeFeedback 记录系统或模拟来源。-folioLab 与 -studySample 仅供模拟器布局和笔记用例 |
| PageTurnTests、AtlasTests、EntranceTests | 上下角往返、跨书回查、冷启动首次交互。分开运行以定位故障 |
| ci/snapshot.py | 阶段 entrance、lighting、baselines、turns、motion。由工作流设置 DUO_UDID，安装 App 并创建 shots 后运行。检查画面、前台回复、时刻记录与图书馆装配状态 |

### 源码导航

所有应用源文件在 [DuoReader/](DuoReader/)。先从实际调用链读起，仓库仍有旧视图。

| 问题 | 归属模块和注意事项 |
| --- | --- |
| 入口与仪式 | DuoReaderApp.swift 定义书目。ShelfView.swift 中的 ContentView 管理 LibraryThreshold、EntranceView、LibraryView、OpenBookView、ReaderScreen。冷启动先显示独立标题画面，点击才挂载书馆 |
| 场馆与取书 | LibraryView 处理检索、分馆和手势。Shelf3DView 组装 RealityKit 场景。ArchiveCourse、ArchiveLattice、GalleryPacking、GalleryLandmark 管镜位、纵深、排架和地标。BookTransit 定义取还轨迹 |
| 书的质感 | ArchiveBinding、BoundEdition、SpineProfile、ShelfVolume 管实物布纹、弧背、书名纹理与装帧。Studio.exr 光照只做环境反射。project.yml 排除了 library.jpg。iOS 书脊字走纹理，避免依赖 MeshResource.generateText |
| 阅读与翻页 | ReaderScreen → HingeBookWindow → SpreadReader。ReaderLayout 定义双页和分界，ReadingWindow 区分读者所在页 anchor 与跨页起点 base。CurlMesh、PaperSurface 负责卷曲曲面、正反面纹理与遮挡。别把修订写到旧 ReaderView 或 PageCurlView |
| 分馆、批注与星图 | LibraryTexts 每册 12 个固定样本页。LibraryCatalog 依据正文词汇预分文学、自然地理、天文、地图四馆。ReadingRecord 存进度、书签、浏览和个人笔记。KnowledgeMap、StarAtlas、ReadingNote 负责主题、出处和返回原文。当前为本地词表和同页关联，未实现任意导入书籍的通用摘要或分页 |

### 下一轮从哪里开始

1. **先核对 #116 两张阅读截图和铰链读数，再对照 #114 与 #115。** 对照首次可见书库、点击前后、归架、首个未到达阶段和崩溃栈。先记录真实失败，避免误判 Simulator 的首帧启动或 GPU 服务故障。保留环境光和书墙细节。两条独立用例都通过也不能证明长会话稳定性。
2. **分段验图。** 外屏翻页 11 帧已独立通过。将 PageTurnTests 和馆内操作分开，补齐上下角实际拖动、取消、反向过程。再恢复同一 C01 架位 retrieve 20 帧与 control 5 帧的对比，复查首帧空馆、邻书受光和归架残光。避免长录屏。若另录视频，先启动录制再启动应用，保存录制进程 PID，以 SIGINT 正常收尾并 wait，小于 20 KB 判失败，同时检查解码，不能仅凭文件存在宣称成功。
3. **阅读体验。** 先实测开合过程与半折轴，手动对照与恢复后复核页码，加入对照打开时合盖重开的 UI 回归。用长段正文检查字号、断行、底部溢出与中缝留白。现有短样本不能证明长文排版。之后做可重排分页，给笔记和书签增加稳定文本位置，再接 EPUB/TXT。
4. **写实度。** 单独比较书沟形态、纸纹与翻页高光连续性，再推进书库近景、镜位和取送光照。未来可让星图按时间回放阅读路径，允许笔记导出并复习重点。均为候选方案，未实现。

## 十项逐项复核

| # | 验收项 | 已知状态与复核方法 |
| --- | --- | --- |
| 1 | 入场 | 待验。无参数冷启动，点标题，按段看装置旋转、书龙横飞、门开、进入馆内并首次响应。#111 有 10 个不同样本，不能证明整条链 |
| 2 | 真实 3D 馆 | 待验。手动旋转、俯仰、缩放、按馆定位，检查多轴透视、遮挡、实体厚度、书名清晰度与真实光照。#111 手动旋转成功，仍有空馆故障 |
| 3 | 找书 | 历史已证。#113 独立空查询和无结果通过，跨书跳转通过，连续选书用例中断，仍需复测飞出与归位 |
| 4 | 开书 | 待验。核对抽离、封面转动、书口、投影、接入阅读页全过程，避免画面跳变或正文叠印。open 序列需重取 |
| 5 | 内屏双页 | 历史布局已证。活动内屏必须同时显示相邻的两个正文和各自页码，装订线贴合系统分界，工具栏默认收起 |
| 6 | 外屏单页 | 历史已证，#111 收到真实模拟器闭合回调。再查折回时保留右页、无压痕和两种方向 |
| 7 | 软纸翻页 | 待验。#113 外屏 11 帧已证换文和复原。上下角、前后翻、拖停、回抓、取消、落地逐段看弧起、对角扭转、文字贴纸，无灰带、重影、撕裂、空白。真机记录跟手延迟、帧时间，目标 120 Hz，同条件与 FarView 对照 |
| 8 | 控件 | 历史在位。逐个点击回退、目录、字号、纸色、亮度、书签、进度，复查小圆点与笔记、星图对照。#111 失败，#112、#113 独立控件流程通过 |
| 9 | 三态全屏 | 待验。活动外屏、半折、展开、回折同时核对系统读数、画面四边、四角、书脊、横竖轴和阅读位置。模拟布局不得计作实际开合 |
| 10 | 验证闭环 | 待验。同一个待发布提交保留内外屏截图、分段动态帧、UI 测试和真机记录，逐条复核。硬件缺失就标记待验，绝不以 IPA 代替验证 |

## 研究与发布纪律

- 每轮选定一个效果，先查 [MotionSites](https://motionsites.ai/)、[React Bits](https://reactbits.dev/)、[Uiverse](https://uiverse.io/)、[Anime.js](https://animejs.com/)、[Aceternity UI](https://ui.aceternity.com/) 与对应 GitHub 实现。记录来源、许可证和借鉴原理。MotionSites 只取灵感，React Bits、Aceternity 的受限移植源码不得公开再分发。用户给的电影画面仅供研究空间感，不入库。
- 粒子和开书时序可参考 [Vortex](https://github.com/twostraws/Vortex)、[Pow](https://github.com/EmergeTools/Pow) 的原理。卷曲可参考 [android-pagecurl](https://github.com/harism/android-pagecurl) 的圆柱模型，落地用原生 Metal。实物织纹、书口和环境光的来源、许可和摘要见 [MATERIALS.md](MATERIALS.md)。引入任何新资源前重新核对具体版本许可。
- 十项未全过，只运行 Snapshot test。build.yml 是手动工作流，要求完整 accepted_sha 与当次 github.sha 一致，且明确批准。不要绕过检查、自动签名、提交 App Store、擅自修改仓库可见性或重开旧循环。仅在定稿后按要求转回私有。免费侧载是后续交付选项，切勿在仓库保存 Apple ID、签名信息、访问密钥或读者真实笔记。

## 以后怎样续写本页

每次先更新顶部日期、最近实际执行的应用 SHA 和下一步。每轮在下表追加一行，标记是代码、模拟布局、系统回调还是真机证据。同步后复查远端 SHA 和文档入口。只改文档可用 [skip ci] 避免重复构建，应用改动正常推送并跟踪 Snapshot。

| 日期 | 轮次与提交 | 变更与结果 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-15 | 122–125 · 01fb316 | 铰链联动、沉浸双页与可选对照。#111 阅读 3 过 1 跳过，其他两组失败 | 复核失败附件与全屏检测 |
| 2026-12-15 | 126 · 50826c0 | 离线复查 #111 的 12 组原始记录。22 项 Python 测试和 Swift 核心检查通过。未新增真机证据 | 独立复现书签跳转和模拟器 GPU 终止 |
| 2026-12-15 | 127 · 9ea2659 | 独立复现书签跳转和书库启动故障，采集纹理更替记录 | 两版控件通过，保留 #111 故障记录 |
| 2026-12-15 | 128 · bd69e8c | 按实际卷起的纸面决定纹理，保留脚本回翻，Swift 核心检查通过 | 已对比单次正文上传 3 张降至 1 张，保留双页正反面 |
| 2026-12-15 | 129 · 9eea042 | 独立取外屏翻页 11 帧，检查两段动作及换文、复原 | 补跑通过，11 帧首尾 RGB 相同，真机手感待测 |
| 2026-12-15 | 130 · 0eb8474 | 空馆探针按各自视口检查，24 张历史图片回放、26 项离线测试通过 | 下一轮隔离选书时的 GPU 中断，空馆渲染原因未明 |
| 2026-12-15 | 131 · 410cc10 | 直接取书与同一会话旋转后取书分别留图、记录阶段 | 核对两种路径首次显示和回到原位 |
| 2026-12-15 | 132 · ad81fc5 | 固定书库与环境光接收节点，改为反向转动观察者 | 与 410cc10 同一取书测试对照，检查运行日志及画面 |
| 2026-12-15 | 133 · f93f469 | 用 XCTest 附件时刻复核场景与选书阶段，增加空馆、空纸、静态与错序反例 | 复查发现 #115 旋转路径的归架截图提前 |
| 2026-12-15 | 134 · 5819add | 修正真实取书后正文露底，将开书后的连续两张图与铰链读数关联 | 同步复核直接和旋转后取书 |
