# Duo 构建后二进制检查细分

[实测](https://github.com/jinzhx2026/duo-reader/actions/runs/52250888321)再次完成了 App 的构建命令，已进入文件及计划核验之后的二进制检查，但未执行签名验收。此草案保留原严格判断和 3600 秒总时限，只在失败时区分 App、分享扩展、测试宿主和测试包的 Info 身份、读取、摘要及 Mach-O 字段。固定类别不表示签名已通过，不输出原二进制、路径、原签名或日志。

复验：`python3 -B ci/duo-signed-thin-stage-draft/test_thin.py -v`。4 组离线测试包含锁定验证器与合成产物的正反例、旧成功状态、隔离子进程及清理。此提交无工作流执行，不在 Apple 设备上测试，未录屏。
