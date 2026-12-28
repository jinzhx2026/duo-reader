# Duo 签名构建 SDK 官方路径修正草案

[云 Mac 实测](https://github.com/jinzhx2026/duo-reader/actions/runs/52246113436)最后进入 iPhoneSimulator SDK 路径检查。这里把规范目标绑定到所选 Xcode 内、同一平台目录下真正的官方 `iPhoneSimulator.sdk`，不再假定实际目录一定以版本号结尾。[此前真实通过的 Metal 预检](https://github.com/jinzhx2026/duo-reader/actions/runs/52226806271)采用同平台真实目录、官方 SDK 相等、Xcode 27C47 和 SDK 27.3 的组合证据。这里保留精确 Xcode 与 SDK 版本、Swift 目标的独立检查，拒绝外部目录、无关同级目录、不明叶名和多级别名。E06/E01 的 macOS SDK 与这里的 iPhoneSimulator SDK 分开核验。

复验：`python3 -B ci/duo-signed-sdk-canonical-draft/test_canonical.py -v`。离线测两种真实目录命名的合成对照及路径越界反例；未在 Apple Xcode 执行。此草案不启用工作流，未签名、安装、降版或录屏。
