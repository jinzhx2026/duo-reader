# A06 · codex/a06-shared-settings
基线 codex/duoreader-verification 1dc9c7c。#217 的 DeskTests 直达阅读器且三处均期待全部标签，不能证明当前分场景设置。ReaderServiceDesk(initial) 限定抽屉。ReaderScreen 与总设置共用 desk.stock，听书与总设置均由 LampPreferences 绑定 lamp.speed / pitch / pause。
专项 [shared-desk] 只复制 UI 测试，未改 App 或注入偏好。正常入馆 → 读者服务台暖白、舒缓 → 书架《雾港来信》阅读设置薄荷 → 听书设置明快 → 结束听书返回 → 总设置反查 → 从书架正常退出后重启复核。只测单显示面，原速片由现有录制器保存。不测 Metal 异常重启，不推断耳听停声。