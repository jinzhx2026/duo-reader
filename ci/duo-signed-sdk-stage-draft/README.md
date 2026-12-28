# Duo 签名构建：Apple SDK 子阶段诊断

真实云主机已把阻断定位到 Apple SDK 检查族，尚不能确认是工具链版本、iPhoneSimulator SDK 路径、SDK 版本或 Swift。此草案只替换这一组阶段标签，各自固定输出 `xcode-version`、`sdk-path`、`sdk-version`、`swift-version`。这些是最后进入的子阶段，不是完整根因；不改命令、路径接纳规则、工具链版本、原有时限和清理约束，不输出路径或原始日志。

复验：`python3 -B ci/duo-signed-sdk-stage-draft/test_split.py -v`。以锁定构建源码核对变换及用真实本地子进程验证四种固定诊断，不执行 Xcode。该提交无工作流执行，不做版本降级、App 测试或录屏。
