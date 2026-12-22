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
