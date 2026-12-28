# A06/A05 · 新样书默认连续排版字号一致性（休眠候选）
  
冻结正式 7ec3e8beebfb253daa0ec92ef38f55b0d847a026；ReaderScreen stock 407216f2160bffe7c68f966f095d2d1c977b1992 → 2bc947098cb9ec6db7115110d6d47bbe32a3055f，ShelfView stock e6eb00a5ad3e8abbb90fa9c5a191d0fcf3ec5284 → b3b3d4c2f7093f442a3f5627b38f556ebf6df4d3。这是两份临时重建的产品候选，未接入正式 App 或任何工作流。
  
正常新书路径：在服务台阅读设置将普通字号 20 提到24，保持独立连续字号未设（默认0），启用「新书默认连续排版」，打开未读固定样书。设置 Stepper 通过 `existingPoints ?? points` 显示24；ReaderScreen L98–107 和 ShelfView L227–238 各自动设置 mode，却未初始化 nil flowPoints，ContinuousReader.metrics L126 回退20。手动进入连续排版会以当前字号初始化，故自动路径与其不同。预览 flowCache 和正式 reader 共享实际排版 metrics。此为确定源状态与模型，不是已观察到的真实 UI。
  
候选只在现有 automatic-new 且未被有效引用目标强制固定、无已存字号且无正全局连续字号覆盖时，取 ordinary `desk.points`（无值20）；预览/正式 reader 同步。保留已有 per-book 字号、全局正值原有优先级、手动开启、已打开、显式关/开、拥有书预览排除、有效目的地和无效/外书目标分别处理。preview 若 -reader 则不新写入；保留 -flowTest suite 和 -openingLab 既有全量重置、以及 snapshot 正配置旧行为。未扩展既有 legacy 连续记录 nil 的迁移，避免改变旧读书位置/偏好。
  
`python3 ci/a06-auto-flow-points-draft/verify.py .` 在 Linux/Python 3.12.16 实测 34 项双路径状态场景（17×2）及19项准确源/旧新对照，总53项通过；固定两产品输入+post、逆向、实际手动/自动源、设置与诊断路径、正值覆盖、空/零、20默认、24新值、22存量、26覆盖、已经阅读/禁用/显式模式、有效/无效目的地、snapshot 与拥有书预览、openingLab。实际 Swift 编译、真实字号渲染及持久化未运行。
  
合格 Duo/普通机分别以干净普通偏好和真实服务台字号控制 20→24、默认连续开启且不触碰连续字号，正常书架打开新样书（不手动点连续排版）。核预览→正式画面字形实际24，现有 flow-settings 实际版 metrics 值与 flow-position 放回证据，独立原句/视口且连续原片；归架冷启动同书验证实际字形与存储。另验证全局26覆盖、已有22、有效引用固定、手动启用、禁用默认和普通固定页防回归。独立于 A06 导入阅读与 A07 折展；不从字号标签推断实际视觉。
