# 外屏唯一测试：首次执行证据（尚未启用）

[Apple Xcode 13 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-13-release-notes)及 [WWDC21 Diagnose unreliable code](https://developer.apple.com/videos/play/wwdc2021/10296/)说明可配置重复执行/失败重试；测试结果聚合为一个用例不能证明首次即通过。不要猜测 Xcode 27.3 JSON 中未见的 retry 字段。

- 在同一独立合格主机的实际 `xcodebuild -help` 确认 `-test-iterations`，只允许一次精确命令含 `-test-iterations 1` 和 `-parallel-testing-enabled NO`，不带失败重试、直到失败或重启重试参数。独立查实际生成的 xctestrun/测试计划重复策略；未知则暂停。只有一个独占 job/attempt、一条调用、全新结果目录。
- 单独在实际 27.3 的 `xcresulttool help get test-results test-details` 确认合适接口及标识，取本次唯一测试的实际迭代记录；不将合成 20/20 或 summary 当作无重试实证。若无法证实，记录该次 UI 结果但“是否首次通过未确认”。
- 真实闭合设备、唯一拥有权、外屏映射、原片以及实际字形/原句核验仍各自必需。

这是验收命令/来源约束，不是新增真实执行证据、App 或生产配置变更。
