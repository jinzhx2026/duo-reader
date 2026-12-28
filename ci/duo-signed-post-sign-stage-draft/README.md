# Duo 签名构建后的核验诊断（未启用）

[实际云 Mac](https://github.com/jinzhx2026/duo-reader/actions/runs/52249719907)已完成 Xcode 27.3 的 `build-for-testing`，随后在产物或签名核验中阻断，不能宣布签名通过。本草案把原有核验分开：生成工程、编译清单、产物清点、四包、测试计划、架构、各包 codesign 命令与身份/权限、最终复核。仅用固定代码说明最后阶段或命令失败类别，不输出包内容、权限细节、路径或原始日志。不改变任何原命令、判断、清理或时限。

复验：`python3 -B ci/duo-signed-post-sign-stage-draft/test_post.py -v` 4 组实际本地测试包括锁定计划和产物校验在合成样本上的正反例、固定输出和隔离清理。没有执行 Apple 签名，不安装或启动模拟器，不上传。
