# A06 · codex/a06-shared-settings
基线 codex/duoreader-verification 1dc9c7c。#217 的 DeskTests 直达阅读器且三处均期待全部标签，不能证明当前分场景设置。ReaderServiceDesk(initial) 限定抽屉。ReaderScreen 与总设置共用 desk.stock，听书与总设置均由 LampPreferences 绑定 lamp.speed / pitch / pause。
专项 [shared-desk] 只复制 UI 测试，未改 App 或注入偏好。正常入馆 → 读者服务台暖白、舒缓 → 书架《雾港来信》阅读设置薄荷 → 听书设置明快 → 结束听书返回 → 总设置反查 → 从书架正常退出后重启复核。只测单显示面，原速片由现有录制器保存。不测 Metal 异常重启，不推断耳听停声。
 
## [#440](https://github.com/jinzhx2026/duo-reader/actions/runs/50912422560) · 3cb931c
Duo 27.3 作业 157160217066 通过，单 LCD 原片 17487830610，409.343 秒。三处抽屉范围、双向选中、听书第 1 页返回及收起、重启保留。手机 27.3 作业 157160216717 原片附件 17487388897，失败未核完整时长。到听书返回第 1 页及工具收起均通过，143.42 秒发送还书点击，145.43 秒起读取 library-settings 的即时 isHittable 时激活点无效，未点击。未证明产品分叉。下一步核对 personal-shelf 恢复、真实按钮稳定可点，补读前与返回后 ink-0-0 原段及 lamp-line 属于该段的断言。无坐标或产品修改。
