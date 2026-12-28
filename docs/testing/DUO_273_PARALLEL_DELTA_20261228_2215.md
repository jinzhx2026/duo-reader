# 2026-12-28 22:15 并行接续差量（UTC+8）

本页补充 `HANDOFF_TAKEOVER_273.md` 22:07 段，不替代正式验收队列。公开开发分支 `codex/shelf-atlas-273`，未修改 main、正式产品源或已激活工作流。全部以下候选仅独立休眠草案，未组合或接入正式 App。

| 模块 | 确切候选 | 已复核 | 不代表 |
| --- | --- | --- | --- |
| D09 TXT 失败保留 | `ci/d09-txt-rejection-draft` | 22 项 Python 检查，精确非法 UTF-8/有效空白两种合成供件及旧原件、目录、阅读状态保留 | 实际选择器回调、Swift 解析失败类型、真实 Files |
| D07 下载临时所有权 | `ci/d07-fetch-exclusive-inner-temp-draft` | 九层精确源再构建、逆转、两层交换次序及 13 项 JS 对照。独占创建，已知同 inode 普通叶才尝试 unlink，仍有路径竞争窗口 | Darwin 编译、真实文件系统、敌对父路径、崩溃一致性 |
| A06 双书排版及进度 | `ci/a06-shared-appearance-isolation-draft` | 14 项合成合同，区分共享外观、独立非零阅读锚点和未改的 full-layout defaults | 真实长文滚动、两书 Files、系统偏好、冷启及原片 |
| F03 原文导航 | `ci/f03-original-utf8-identity-draft` | 11 项 NFC/UTF-16 模型、实际合成 SQLite 索引对照、两条互斥的精确可逆补丁 | Swift String/NSRange 实测、真实缓存迁移、Files、实际原文跳转 |
| A02 纸面提示 | `ci/a02-paper-hint-quiet-draft` | 源策略四组合旧 3/4→候选 4/4，十项源不变量保持 | 动画即时停止、实时设置变化或实际光学、Duo |

前三种和 F03 的精确提交 [3125998ec92efc66bfe9c5c90a3857ec31830623](https://github.com/jinzhx2026/duo-reader/commit/3125998ec92efc66bfe9c5c90a3857ec31830623)，A02 [71971d3f92283839fe7909befc890613f6bb99c4](https://github.com/jinzhx2026/duo-reader/commit/71971d3f92283839fe7909befc890613f6bb99c4)。在同一确切 tracked tree 重跑，共 64 项模型/合同验证，另有源码锚点和合成 SQLite 检查。

**D10 实际环境新证据。** [52311483633](https://github.com/jinzhx2026/duo-reader/actions/runs/52311483633) job 161782928738，触发 `33d5dad78e63cf631620a976495996e7e5d690a7`。实际分配标准 Mac 后 22:12:20 报固定 `D10 LEGACY SOURCE VERIFIED`、`D10 APPLE PROVIDER UNSET`、`D10 APPLE OBSERVATION BLOCKED BUILD_VERSION`。说明已通过前置 source、selector 命令和 bundle 形状；后续严格 `xcodebuild -version` stdout/时间/退出/无 stderr/精确版本组合阻塞，不可由此推断具体版本或失败子原因。未到 SDK 查验、Swift 编译或 D10 夹具。此前目录诊断补排和 D10 分段首轮皆零步骤取消，不计实际失败。保留精确门槛；不要重跑同一诊断后宣称 App、签名、安装或 Duo 通过。

后续：按独立用途避免抢占公共免费容量，新工具链诊断须与原始固定阶段区分；正式签名、原始录屏和真实 Duo 仍需独立满足验收条件。并行候选的前像必须重新核对，切勿将同一产品文件的候选直接叠加。
