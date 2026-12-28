# Duo XcodeGen 隔离环境的最小修复

[云 Mac 实际失败](https://github.com/jinzhx2026/duo-reader/actions/runs/52248325560)定位到 XcodeGen 生成命令，先前归档、解包、版本和 Metal 检查已通过。[正式 2.46.0 源码](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Sources/XcodeGenCLI/Commands/GenerateCommand.swift#L103-L107)明确读取 `USER`，缺失则退出。原有隔离构建环境未设置它。仅在锁定的项目生成命令加入固定的合成 `USER=duo_build`，用于项目用户数据路径；不继承真实账户、不扩大其它环境、不改 App、时限、资源下载或清理。

`python3 -B ci/duo-signed-generator-user-draft/test_user.py -v`：本地实际隔离子进程、受控生成/审核路径和固定输出 3 组通过。尚未在 Apple 工具链执行此修复，不声明 App 可编译、签名、安装或录屏。这个提交不启用工作流。
