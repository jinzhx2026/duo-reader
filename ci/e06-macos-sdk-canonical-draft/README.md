# E06/E01 的 macOS SDK 目录修复草案

[云 Mac 的一轮只读观测](https://github.com/jinzhx2026/duo-reader/actions/runs/52246984911)确认 Xcode、SDK 版本、Swift、选定 Developer、路径字面值及目录均通过，旧规则仅因版本化路径解析为同平台目录的官方 `MacOSX.sdk` 而拒绝。此变更只允许两个官方名直接解析到同一选定物理 SDK，继续拒绝路径跨平台、不相关同级 SDK、父目录逃逸或多级别名；未改变原 SDK/Xcode 版本和测试源。

`python3 -B ci/e06-macos-sdk-canonical-draft/test_derive.py -v`。以锁定的真实代码做精确生成及合成文件系统正反例。实际独立 E06/E01 夹具需在云 Mac 单独运行，不是 Duo iPhoneSimulator、App 或录像验收。未启用工作流。
