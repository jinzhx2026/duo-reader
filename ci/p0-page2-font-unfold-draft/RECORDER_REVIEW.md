# P0 字号／展开：同一会话顺序录制草案

仅拟接入 `DuoReaderUITests/ShelfAtlasTests/testShelfPage2FontNativeUnfold()`。两个原片顺序录制，不假定 simctl 可并行录双屏。正式设备、独立显示映射和确切 selector 仍是前置条件，不变更现有录制器或允许运行候选。

1. `p0-font-cover`：在真实外屏完成同机 LCD 映射后，等宿主实际观测到 recorder started 并发回 ACK，再操作 20→22pt。保留调前和关闭面板稳定后的原句及字形。收到 end 请求后，让宿主停止、回收录制进程、确认有效原片，再发 end ACK。
2. `p0-font-unfold-inner`：同一设备及 App/XCTest 会话保持折叠，已独立核实内屏映射且录制实际就绪后，才发 ACK 放行真实铰链展开；核对同一句和唯一活动页 `anchor=2`。如果折叠状态下无法独立验证内屏映射或启动，停止，不推进铰链。
3. 记录 `coverStop < innerReady < hingeAction`，两段分别保留真实单调时间、完整解码和独立原片核验。允许停机换段的空档；不得据此宣称同步双屏过渡。现有 07-inner 是调字号之后，通用外屏附件不足以证实调字号前后。

当前源审查指出须有一个显式混合录制流程，分别接入现有单屏 `clip()` 与配对握手，不是只加录制允许名单。历史闭合映射不是这次实际映射证据。测试、App 和工作流均未启用。
