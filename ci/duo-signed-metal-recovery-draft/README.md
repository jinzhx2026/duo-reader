# Duo 云端签名：Metal 缺失时同机单次恢复

[真实 27.3 作业](https://github.com/jinzhx2026/duo-reader/actions/runs/52246605312)已通过 SDK 检查并进入 Metal，但还不能判断是缺组件还是别的阻断。此草案只在官方探测进程正常回收、非零返回、标准输出为空且错误与已见过的完整官方「缺 Metal Toolchain」提示一致时补装一次。未知错误、探测超时及格式不符一律停止，不当作缺组件。补装后执行无缓存探测，仅确认可用才继续原合成着色器编译、链接和纸页候选 App 的签名构建。

保留 3600 秒的共同绝对时限、300 秒核验及 480 秒末尾保留时间。只有原探测后仍有足够完整构建预算并能再容纳安装 480+2 秒和复探 35+2 秒才补装。输出只允许预定义阶段和分钟级总耗时，不上传、不运行 Simulator，不声称子进程的后代均已回收。

离线复验：`python3 -B ci/duo-signed-metal-recovery-draft/test_metal_repair.py -v` 和 `python3 -B ci/duo-signed-metal-recovery-draft/test_package.py -v`。真实测试限于本地 Python 子进程，另外使用模拟工具输出和锁定签名构建预算。5 组通过。此提交无工作流，不调用 Apple 工具或安装组件。
