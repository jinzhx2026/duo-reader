# 音频集成候选 · codex/audio-candidate

从验证分支 [cb717d2](https://github.com/jinzhx2026/duo-reader/commit/cb717d261ddfb2c3b6206cab81a942252e629387) 隔离，产品基线为 1dc9c7c。候选产品提交 [f322750](https://github.com/jinzhx2026/duo-reader/commit/f3227501eb6007cf7bc05529335796dcf8ac2694) 仅含下列三个 Swift 文件。未合入验证分支或 main。后续只评估产品提交，勿将候选专用工作流、分支过滤和诊断带入产品。

## 组合依据

逐一读取原提交及其父提交。每个文件的父版与基线或前一个已选改动的结果逐字相同，才采用该文件的提交后内容。无产品冲突。2c3a070 中的测试提取器改动不属于产品提交。

|来源|原父提交|产品文件|意图|
|---|---|---|---|
|5f3f424|901b5b8|ReadingLamp.swift|点击关闭立即停止，阻止待升音量请求|
|856311e|f7a7818|ReadingLamp.swift|中断开始和原设备不可用时撤销跨段续播|
|7fdc209|0ef8216|ReadingLamp.swift|退出、设置返回、后台和消失统一先撤销续播再停声，覆盖首行的直接停止|
|e806df8|045f658|ImportListening.swift|文件接管前停止解析期间新启动的试听|
|2c3a070|4c6a017|ImportListening.swift、LampSettings.swift|完成设置时撤销未决解析，阻止过期成功和失败回写|
|7fbb2de|fa329dc|LampSettings.swift|结束听书返回时同样先撤销未决解析|

与 cb717d2 比对，LampSpeaker、LampVoice、音色选项和导入 toggle 原样保留，不改媒体音量、激活策略、音色等级或选音回退。源码一致只能说明未改这些路径，不能证明听感相同。

## 联合验证

测试来自 C03 070d86e 和 C06 7a2bef6。五份 Swift 夹具和 ci/c02_volume.py 原样保留。ci/c06_handoff.py 适配 onDisappear 的父停止方法，抽出真实 stopForExit，在 parse-exit 的父回调提供有待续播的 transfer。保留原断言，另查 listen-return 先撤销 importLifetime → dismiss → returnToBook，父回调清除 transfer.resume → voice.stop → close，保留换段方向。独立观测页面锚点与请求，不把内存状态当实际阅读位置落盘。

[首轮 #1 · c5dfc20](https://github.com/jinzhx2026/duo-reader/actions/runs/50979061801/job/157382481783) 五组通过。ownership 在 Python 第 58 行仍查找 try await Task.detached，未编译该组。2c3a070 已改为先取 .result，核对 lifetime，再 parsed.get()。7d0da01 只更新该处提取条件，要求新顺序和原 onAppear 同时存在。未改产品和 Swift 行为断言。

[联合 #2 · 7d0da01](https://github.com/jinzhx2026/duo-reader/actions/runs/50979366000/job/157383466267) 同一次 checkout，一个 Ubuntu 24.04 作业。以下命令加前缀 `python3 -B ci/`，使用固定摘要 Swift 6.2.3 容器，测试容器禁网。

|命令后缀|结果与范围|
|---|---|
|c02_volume.py|通过。零音量等待、首次提交一次、暂停/换句/过期、退出后视图消失前零提交|
|c02_volume.py --interruption|通过。无中断续播一次，暂停、中断结束无授权、已返回、旧设备断开均不续播，明确重播有效|
|c02_volume.py --lifecycle|通过。关闭、设置返回、后台恢复、消失均无迟到续播，正常换段和主动播放保留|
|c06_handoff.py|通过。同一实例合成折展无重复提交，暂停后旧范围及结束回调无效，原句位置明确恢复|
|c06_handoff.py --ownership|通过。试听交接独占，旧结束后新会话仍激活，停用携带通知其他音源选项，正常结束、零音量恢复保留|
|c06_handoff.py --parse-exit|通过。完成、返回各四组迟到结果不写回。新设置独立，取消选择、失败重选、回前台首读及主动重播保留|

仅做整文件语法解析和提取路径编译，各组独立进程运行。使用合成内容、控制回调与计时、替身音频会话和提交器，未真实渲染、发声、选音或触发文件选择器。夹具编译存在未使用局部量及固定 received=true 导致 geometry 分支不可达的警告。未做整 App 类型检查，不能证明 iOS 生命周期、无缝换屏、音质或物理设备表现。

## 恢复后最小顺序

1. 先取得新的 27.3 Xcode、模拟器 SDK、实际运行时和 Duo 启动证据，排除重复作业。用产品提交做全 App 和 UI 测试目标编译，先 Duo 再 iPhone 17 同版。勿重派已取消的环境预检。
2. 从正式导入阅读非首段进入听书。实际文件选择、解析中试听、两个退出动作、重选首读、暂停重播、跨段返回原段和工具收起。核对正常续播和后台/退出后无迟到续播。
3. 27.3 真机验证零音量升高、首字、拨键、原音色和音质、耳机断开、系统中断与其他音源恢复。Duo 实际折展、倒扣、原页句与跨屏另验。保留未剪原速片、双显示证据和外录，记录人工复看范围。完成后才评估正式接入。
