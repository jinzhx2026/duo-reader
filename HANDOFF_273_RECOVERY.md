# Duo 27.3 恢复记录

仅 codex/duo-273-recovery。星图候选 28ab428 → 5405df1（复用 e0c313f / 57583b6 的 E06_READER，按需安装官方 runtime）→ e444db49441fd896e1550a6c84362ea409106499（单作业）。未接入验证分支或 main。

[运行 50983904323 / 作业 157398238806 / attempt 1](https://github.com/jinzhx2026/duo-reader/actions/runs/50983904323/job/157398238806) 于 2026-12-22 05:45:53 UTC 创建。05:47 UTC 已获标准 xcode-27、检出成功，正在校验环境。已有执行步骤，不再重试。此前 50964104188 与 50922899990 的 hosted runner 多次未接单，与 [容量问题](https://github.com/actions/runner-images/issues/15291) 一致，不能推断当时 SDK 或应用失败。

只读接续

```sh
gh run view 50983904323 --repo jinzhx2026/duo-reader --attempt 1
gh run view 50983904323 --repo jinzhx2026/duo-reader --job 157398238806 --log
```

仅在 Xcode、SDK、Metal、XCUIHinge 及 Duo 27.3 实际启动通过后编译。自编 EPUB 由夹具经 CollectionStore.receive 导入并挂载 VolumeText，未覆盖 Files 选择器及从书架点书。目标为短划第 2 段、驻留第 3 段、正常重开进星图要点、等长换件拒绝、恢复复核与原段返回。手机、跨屏、真机、真实模型及原速全片人工复看均未验。

05:54 UTC 已确认 Xcode 27.3、iphonesimulator SDK 27.3、Metal 及官方 XCUIHinge 类型检查通过。simctl bootstatus 及启动后读取的系统 27.3、Duo 机型检查均通过。05:59 UTC 正在同机执行编译和 E06，尚不能判产品通过。

备用路线仅作只读审计。[macos-26 arm64 镜像](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) 的 26.7.3 满足 [Apple 所列 26.6+](https://developer.apple.com/xcode/system-requirements/)，未列预装 Xcode 27.3。[标准机标称 14 GB 存储](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) 无法证明解包和运行时空间足够。[Apple 下载入口](https://developer.apple.com/xcode/resources/) 需账户查看其他版本，未证实精确版本的匿名下载路径，未登录或另行安装。

## 2026-12-22 06:30 UTC：首次真实测试结果

- 运行 50983904323 / 作业 157398238806 / attempt 1 已结束（failure），环境和 boot 步骤成功。标准 xcode-27 同机以 Apple 官方机制下载 8.99 GB iOS 27.3 Simulator (24C64)，启动了 iPhone Duo (iPhone19,4, arm64)，应用和 UITest runner 实际编译、签名、启动成功。xcresult 确认系统 27.3（24C64）。这是恢复环境的可复用实证，不保证所有后续 runner 均有容量。
- E06ReaderTests.testDwellRoundTrip 运行 24.843 秒，首个 `owned-ink-0` 静态文本存在但等待 hittable 失败（E06ReaderTests.swift:20）；已采集 accessibility hierarchy，尚未发生短划第2段、驻留第3段或星图回跳。不能推断 E06 内容逻辑错误，也不能声称产品通过。未见本次测试期间 Metal 崩溃证据。
- [原始录像及 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/50983904323/artifacts/17517471313) 已上传：`citation-proof/continuous.mp4`，324.998s，1398×2034（原速、完整性元数据通过）；xcresult 保留失败现场。全片人工复看 0 秒；没有据此判定视觉或跨屏验收。
- 下一步：从同一失败 xcresult 的视图层级、有效点击点与原速录像定位第一段为何存在却不可交互；确认遮挡、实际显示面/读者打开状态、XCUI 标记及布局后，才做窄范围修复或修正夹具并派发新 Duo 27.3 实测。禁止把 `exists` 代替 hittable、坐标强点或盲重跑当前失败；勿修改主分支。恢复成功路线保持同一 runner 安装/启动/编译/实测/留证；iPhone 17 对照另行验证。

## 首段命中单变量诊断

解压附件 17517471313 的 xcresult Zstandard 数据，AX 主窗和 ScrollView 为 466×678，滚动条 0%，前三段各唯一，框分别 (16,16,345,54)、(16,86,345,54)、(16,156,249.3,24)。06:04:50.385 的测试日志返回 activation point (-1,-1)。工具按钮 y=600，另有全窗 Image，不能凭层级断言拦截。连续原片每 10 秒抽查及 244 秒单帧确认外屏上前三段可读，未完整原速观看，未验证内屏。

仅 E06 临时生成的 PersonalShelf 在普通进入时也应用既有出处模式的顶部最小 28pt 保护，检验顶部手势区假设。保留原句、真实滚动、所有 hittable 与驻留断言。增加三个文本的几何与命中诊断。即使成功也仅为受控布局对照，正式普通入口未修。若无效，不继续加边距，查覆盖层和 AX 命中。

[单次对照 51026361067 / 157538898745](https://github.com/jinzhx2026/duo-reader/actions/runs/51026361067/job/157538898745) attempt 1，d69034bfa550a53b9c0e810b3ec25e79df6b69ed，初始 queued。只读接续用 `gh run view 51026361067 -R jinzhx2026/duo-reader --job 157538898745 --log`。不重复派发。

最终状态为 cancelled。2026-12-22 09:48:51 至 10:03:52 UTC，等待 901 秒，runner_id=0，steps=[]，作业页 Annotations 明示 “The job was not acquired by Runner of type hosted even after multiple attempts”。没有执行环境检查、构建、测试或录屏。未追加派发。上一轮真实 27.3 启动证据有效，本轮顶部保护假设未验证。下一步在有新容量及重新执行授权后仅接续此对照，先核实实际命中与驻留，再评估后续星图和手机对照。不得把临时夹具布局视为正式入口已修。

## 同一对照第 2 次分配

[51026361067 / 157549796173](https://github.com/jinzhx2026/duo-reader/actions/runs/51026361067/job/157549796173) attempt 2，仍为 d69034b。2026-12-22 10:05 UTC 已获标准运行器并完成检出，正在核验环境。已执行步骤，停止分配重试。只读查看用 `gh run view 51026361067 -R jinzhx2026/duo-reader --job 157549796173 --log`。
