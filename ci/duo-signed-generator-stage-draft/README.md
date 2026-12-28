# Duo 签名的工程生成阶段拆分

[实际云 Mac](https://github.com/jinzhx2026/duo-reader/actions/runs/52247474528)越过 SDK 和 Metal，最后进入工程生成阶段；未开始 App 编译。官方 XcodeGen 2.46.0 归档已独立核对摘要、CRC、可执行成员、iOS 预设和 arm64 架构。归档正确不意味着云机上的解包、命令或工程核对通过。

这个离线草案将原命令和原核对分别标记为解包、归档校验、布局、二进制、版本、运行生成器、防二进制变化和工程校验，不输出原始日志或路径；时间、清理、SDK、Metal、实际命令和证据门槛不变。只有失败时额外提供一个固定阶段，成功输出保持一行。

`python3 -B ci/duo-signed-generator-stage-draft/test_generator.py -v` 复验。3 组检查包含 8 个模拟失败点、实际本地隔离子进程及输出负例；未执行 Xcode 或 App，也未启用工作流。
