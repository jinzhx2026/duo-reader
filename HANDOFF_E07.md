# E07 · 关闭设备端归纳后的迟到结果

codex/e07-local-consent 从验证分支 ad87635（产品 1dc9c7c）分出。仅专项，未接入验证分支。ROADMAP E07 仍为部分。

## 入口和问题

读者服务台 → 书馆 → 允许设备端归纳（LampSettings.swift / desk-insights）与 AtlasCard 共用 AppStorage desk.localInsights，默认 true，未改默认值。星图 → 主题 → 对照 → 对照摘记（StarAtlas.pairedSources / atlas-card）→ 用 Apple 智能归纳（atlas-summarize）。入口以主题和左右来源 ID 设置卡片身份。E06 要点原句与本卡的双段生成不同。此前核对的 AtlasTests、DrawerTests、KnowledgeTests 和 AtlasDisplayTests 未发现关闭再恢复期间的迟到结果断言。

AtlasCard 先显示甲乙原文，再按开关、FoundationModels 系统可用性和 zh-Hans 支持状态提供按钮。只有主动点击才产生 UUID，取消按钮清除 UUID。请求只拼接两侧各前 420 个字符。回写前核对任务取消、请求编号、两侧引文及归纳长度。原先设置关闭只隐藏区域，旧 UUID 未撤销，关停期间或重新开启后交付的答案可在重新开启时出现。未发现卡片内网络或云回退路径。

4d87ecd 只改 AtlasCard。观察到关闭时清除请求、忙碌状态与结果，依靠现有 task(id:) 撤销任务，成功和失败回写另查 enabled。重新开启不会创建请求。未改变引文检查或加入其他模型。

## 同一用例

- [#1 · 78ee5c4 · 红](https://github.com/jinzhx2026/duo-reader/actions/runs/50974871149/job/157368832015) Swift 6.2.3 编译通过。先关闭，分别在旧答案返回前、返回后重新开启，两组 stale visible true，退出码 1。
- [#2 · 4d87ecd · 绿](https://github.com/jinzhx2026/duo-reader/actions/runs/50975067870/job/157369480011) 同两组 stale visible false。重新开启后再主动点一次，旧回调未清掉新请求的忙碌状态，只有新结果显示。该重叠请求断言在修前因前两组失败未运行。
- 正常启用且主动点击调用一次，有效引文下归纳可见。空闲与关闭时无调用，替身模拟设备不支持、系统未启用、未就绪、中文不支持时检查阻止状态。取消、抛错和引文不符均有对照。两侧合成原文始终存在，UI 原文位置仅源码核对。

运行 python3 -B ci/e07_consent.py。Ubuntu 24.04，固定摘要 Swift 容器，执行测试时禁网。完整 AtlasCard 只做语法解析，提取状态、按钮、开关回调、可用性及任务体编译，替代 SwiftUI、FoundationModels 和系统可用性。合成两段，不上传用户内容。替身直接交付开关变化并故意不取消旧任务，仅观察请求次数、提交内容和可见状态。专项工作流过滤不应移植到验证分支。

## 下一步

无新 27.3 运行器证据，未派 macOS。未验证 iOS 类型检查、SwiftUI 多窗口偏好通知和快速切换是否合并、真实换来源或离开时的任务生命周期、同一来源 ID 下文件变化。待条件满足后 Duo 27.3 优先、iPhone 17 同版对照，使用自编双册和正式入口，记录关闭、重开、主动请求与两侧原文，保留连续原速片。需支持 Apple Intelligence 的真机单列系统未开启、模型未就绪、中文支持与不支持、真实归纳质量及断网行为，不能从替身推断。
