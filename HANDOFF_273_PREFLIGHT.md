# 27.3 一次性环境预检

2026-12-22 03:35:28 UTC，codex/preflight-273-once。验证基线 1dc9c7c，cc29fa3 仅在此分支禁用 snapshot 和打包，ab0f9a5e469703706dc9d54dbca8274d56d1e6e0 增加一次性单作业探针。[run 50964104188 / job 157333414902](https://github.com/jinzhx2026/duo-reader/actions/runs/50964104188/job/157333414902)。

GitHub 接口没有 runner 池状态。检查预检前 16 个分支当前 HEAD 的 push 和 workflow_dispatch，未见同项作业或近期 27.3 成功证据。该检查不覆盖历史提交的所有运行。唯一一次派发后观察约 2 分钟，作业持续 queued，未见开始时间、已分配运行器或步骤。无法据此判定运行器离线、SDK 缺失或产品失败。5 分钟执行上限不限制排队，原作业仍可能稍后执行。只读跟踪上述 ID，不重派。

作业不 checkout，不构建应用，不下载组件，不读用户内容，不列已有设备。仅检查已安装 Xcode 与模拟器 SDK 均为 27.3、iOS 27.3 runtime 可用、独立临时 Duo 启动并核对实际版本及机型。仅关闭删除本次创建的实例，命令输出不打印设备标识。只有作业 success 且日志含上述三个版本可用、Duo iOS 27.3 boot verified 和 Temporary Duo removed 才报告就绪。若失败，按首个不可用阶段记录，清理未确认另列。

尚无恢复信号，E06/F05 继续停在 e0c313f。未派 UI、未合并、未发布。此分支工作流改动不接入任何产品分支。
