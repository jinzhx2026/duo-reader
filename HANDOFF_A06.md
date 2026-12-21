# A06 · codex/a06-shared-settings
基线 codex/duoreader-verification 1dc9c7c。#217 的 DeskTests 直达阅读器且三处均期待全部标签，不能证明当前分场景设置。ReaderServiceDesk(initial) 限定抽屉。ReaderScreen 与总设置共用 desk.stock，听书与总设置均由 LampPreferences 绑定 lamp.speed / pitch / pause。
专项 [shared-desk] 只复制 UI 测试，未改 App 或注入偏好。正常入馆 → 读者服务台暖白、舒缓 → 书架《雾港来信》阅读设置薄荷 → 听书设置明快 → 结束听书返回 → 总设置反查 → 从书架正常退出后重启复核。只测单显示面，原速片由现有录制器保存。不测 Metal 异常重启，不推断耳听停声。

## [#440](https://github.com/jinzhx2026/duo-reader/actions/runs/50912422560) · 3cb931c
Duo 27.3 作业 157160217066 通过，单 LCD 原片 17487830610，409.343 秒。三处抽屉范围、双向选中、听书第 1 页返回及收起、重启保留。手机 27.3 作业 157160216717 原片附件 17487388897，失败未核完整时长。到听书返回第 1 页及工具收起均通过，143.42 秒发送还书点击，145.43 秒起读取 library-settings 的即时 isHittable 时激活点无效，未点击。未证明产品分叉。下一步核对 personal-shelf 恢复、真实按钮稳定可点，补读前与返回后 ink-0-0 原段及 lamp-line 属于该段的断言。无坐标或产品修改。

## [#441](https://github.com/jinzhx2026/duo-reader/actions/runs/50916515396) · 52f6541
初次双端未分配运行器即取消。Duo 环境下载 27.3 后 CoreSimulator 状态 Code 32，单补环境。手机作业 157183850175，附件 17489458155。原段可见且逐字相同，听书句子属于原段，工具收起。还书后 personal-shelf 已启用，library-settings 与首次进馆几何一致 (274,76,44,44)，连续稳定且 enabled，仍 45 秒不可点击。保留同进程反查失败。历史 #332 还书后其他入口也出现过激活点问题，不能由此推断产品设置分叉或物理触控失败。不重开 D09 或 3D 诊断。另测仅重启后从入馆按钮进入总设置反查，不改 testRoundTrip 门槛。

## 截止 2026-12-21 23:33 UTC · 8b59f67 · 暂停补测
- **Duo 27.3** [#440 作业](https://github.com/jinzhx2026/duo-reader/actions/runs/50912422560/job/157160217066)与[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/50912422560/artifacts/17487830610)确认同进程反查、正常重启保留及原页返回。该版未逐字核对原段。[#441 单补](https://github.com/jinzhx2026/duo-reader/actions/runs/50916515396/job/157195222195)已启动 27.3，找到 enter-library 后计算点击位置失败，XCTest 报 app 不在运行，未入馆。无证据归因为 Metal。[附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50916515396/artifacts/17489973993)未核完整时长。
- **iPhone 17 27.3** [#440](https://github.com/jinzhx2026/duo-reader/actions/runs/50912422560/job/157160216717)与[#441](https://github.com/jinzhx2026/duo-reader/actions/runs/50916515396/job/157183850175)均在还书后总设置入口受阻。[#441 附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50916515396/artifacts/17489458155)未核完整时长。总设置到快捷页正向、快捷页改值、原句属于原段、返回段落文字和工具收起通过。未验同进程反查或重启保留。
- [#442 手机独立持久化](https://github.com/jinzhx2026/duo-reader/actions/runs/50922899990/job/157195785899) 只有一个作业。整体 failure，作业 cancelled，无 started_at、runner_name、步骤，日志 404 BlobNotFound。无产品结果。没有重复运行，GitHub 接口未提供取消原因和实时运行器池状态。不能确认 xcode-27 恢复，未重派。
- 只涉及测试及交接，尚未证实选项存储分叉。A06 保持待验。录屏未人工完整复看，单显示面，未测跨屏、真机、真实音频停声。下一步仅在确认 27.3 运行器恢复且无重复运行后补一次 8b59f67 的 #442 手机 testPersistenceOnly。即使通过也保留同进程点击故障。后续需在可用设备核对还书后触控与辅助功能命中差异，勿用坐标绕过。
