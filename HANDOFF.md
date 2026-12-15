# 知树阅读 DuoReader · 开发交接

更新于 2026-12-15，覆盖第 126 轮。后续开发请继续维护本文件，先读本页，再看对应任务日志和源代码。**历史验收 4/10，当前禁止打包、提交或分发 IPA。**

## 从哪里接手

- 工作分支为 [codex/duoreader-verification](https://github.com/jinzhx2026/duo-reader/tree/codex/duoreader-verification)。主分支 main 仍在 c2138c0（第 38 轮）。新工作区只拉取 main 会看不到后续实现。保留用户改动，不强推、不擅自合并。
- 最近已在云端编译的应用提交为 [01fb316](https://github.com/jinzhx2026/duo-reader/commit/01fb3166230761bca8714db02b4188e178816622)。[Snapshot #111](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057) 已结束，阅读成功，手势和分段取帧失败。第 126 轮只改离线检查程序，应用代码仍与该版本一致。
- 已核对 #111 两份崩溃报告。下一步将书库启动与书签跳转放在干净的独立模拟器中分别复现，检查资源峰值和 GPU 服务状态。同时保留独立阅读测试，不让书库问题阻塞铰链验收。真实展开、半折及手感仍欠证据。

## 产品与限制

做一款免费、中文、原生的 iPhone Duo 阅读器。追求照片质感的书和可旋转、可进入的立体图书馆。参考电影五维空间的纵深、交错书墙、体积与光线，保留原创场景。开屏用旋转科幻装置、书龙和开门仪式，取书、开书、送还、翻页沿用同一套空间和光影。不要图库背景代替 3D 馆，不要动漫感、手或桌面。

- 桌面图标必须保持用户提供的知树原图，见 ci/test_icon.py。应用内开屏可独立设计。
- 按内容分馆，再提供手动查找、检索和自动取书。四册样本为《雾港来信》《长河落日》《夜行手记》《纸上山河》。星图关联读过的内容、原文和笔记，区分已翻阅、笔记和重点。导入先 EPUB/TXT，视觉和体验优先。
- 最新决定为打开内屏默认整屏读书。左右页贴合两半屏幕，书脊随物理折线，横轴时上下排页。外屏为无书沟的单页。工具栏默认隐藏，只留页脚小圆点。笔记或星图由用户主动开启，关闭恢复双页，合上再展开不自动占用半屏。
- 每轮只推进一个目标，改归属模块。先查参考站和对应开源实现，核对许可后原生实现。仓库暂时公开，禁止公开受限移植代码。定稿后转回私有。无 Mac、无付费开发者账号，不要求用户反复装包找问题。
- 项目用 XcodeGen 的 project.yml，应用最低 iOS 18，Duo 能力与 UI 测试使用 Xcode 27.1 / iOS 27.1 SDK。原定真机为 iOS 27.2.1。保留 SwiftUI、RealityKit 与 Metal 路线，已放弃 Web 原型、切片翻页、整页硬翻和不可控的布料方案。

## 最新一轮与证据边界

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

## 第 126 轮 · 复核铰链反馈

[50826c0](https://github.com/jinzhx2026/duo-reader/commit/50826c0) 加强了离线检查。此提交未重跑 Xcode。用 #111 原附件复核，12 组数据均可对应原图，22 项 Python 测试和 Swift 核心测试通过，包括 180 个阅读状态与 51 个偏轴翻页姿态。以下数值来自同一份历史附件，不重复计分。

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
- 搜索用例在 [LookupTests.swift 第 70 行](https://github.com/jinzhx2026/duo-reader/blob/01fb316/DuoReaderUITests/LookupTests.swift#L70) 等待 book-query，尚未输入搜索词。进程 8227 的故障线程位于 Metal 渲染管线编译。另一次手动旋转和选书归还通过。
- 控件用例在 [ReaderControlsTests.swift 第 41 行](https://github.com/jinzhx2026/duo-reader/blob/01fb316/DuoReaderUITests/ReaderControlsTests.swift#L41) 点击 saved-3 后等待 page-3。进程 13589 的调用链为 SpreadReader.renderLeaf → PaperRenderer.texture → newTextureWithDescriptor。前面目录、字号、纸色、亮度、书签与进度操作已执行。优先单独复现这条路径，比较每次排版变化的纹理数量、尺寸和峰值。不能据此认定书签逻辑错误。
- [snapshots](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/artifacts/16863631450) 中 retrieve 第一帧馆内空白，control 首帧无前台回复，innerprobeflat-shelf 未装配，orbit、flip、open、shelfdemo 未完成。手势外屏翻页测试通过只证明落页和往返，不能替代翻页过程取帧。
- [hinge-feedback](https://github.com/jinzhx2026/duo-reader/actions/runs/49503735057/artifacts/16862837396) 与代码 01fb316 对应。归档 SHA-256 为 03d02899e50ec93245fab05c4e544c38c10e03ac6085889e882b5d0714a44a13。解压后先看 feedback.json，再按 file 查找原始 PNG，manifest.json 对应 XCResult 附件。仅 fixture 可按 viewport 裁去测试框，原生屏幕必须保留全图。Actions 附件有保留期，过期可按相同提交、同一启动参数重跑并单独标记。
