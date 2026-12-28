# 听书终端＋完成页设置 · 精确组合源门槛（休眠）
  
不复制产品补丁、不改变旧单项门槛、不启用流程。冻结正式 stock `015de513341eae3f961145cc8839bcb8fd7eee27`，终端补丁 `c19ad6abe5f4fe5835829da9a5f51abc8bfc4ea1`，完成页补丁 `91cc31ead5c35112ff148bce2fb0d171fc860fe0`；全部来自正式 8140f631da7b5e15e897a3bbfe693b11a98202a8。只读固定完整 Git blob 与 stock/terminal/C-only SHA256、每补丁精确路径/两 hunks/行计数，按唯一完整字节上下文组合，不用模糊位置，不放宽任一旧校验器。term→C 和 C→term 均得到实际候选 blob `b11ba06af2889f77d7fbf615f51b77cbd6731497`（SHA256 cd61cdffcae76065bbfac78d4a3ce2375dfc48fb39ca0b885b8667cd5b751118）；两次反向完全恢复对应中间和正式 stock。C-only SHA256 固定保留。任意假定后像、未知输入或非唯一上下文拒绝。
  
```sh
python3 ci/c-audio-exact-composition-draft/test.py \
  DuoReader/ReadingLamp.swift \
  ci/audio-terminal-exact-inert/ReadingLamp.swift.patch \
  ci/c-completed-settings-draft/completed-settings.patch
```
  
Linux Python 3.12.16 实测正向组合、两个逆序、8项拒绝对照均通过。此仅源一致性；不执行 Swift、写文件或派发云机。
  
独立实验公共记录：[Duo 基线 attempt2](https://github.com/jinzhx2026/duo-reader/actions/runs/52355397955/attempts/2) job161942913951 实际自然完成后打开设置清完成标志、手动误重读末句，整体失败；[Duo 候选](https://github.com/jinzhx2026/duo-reader/actions/runs/52360663553) job161951493041/89940748 14步成功，真实首句、末句自然完成，再重读首句、活动设置停止。公开交接记录取消请求56640.869ms→系统 didCancel 57116.185ms（475.316ms），该观察不等于 checker 强制 didCancel；独立门槛要求首末首三代、前两代 finished、第三代启动/range 与 cancel、无重入/错误，单独终端专项仍需同次正式组合验收。首轮未获机不算产品失败，基线第二次才有真实反例。候选未作全片复阅、无音轨，最大帧间隔46.847s，不能称实际声音或完整光学通过。普通机对照 [52365034944](https://github.com/jinzhx2026/duo-reader/actions/runs/52365034944) 03:30 仍排队。正式保护路径不变，不从此脚本执行任何 App 或实验工作流。
