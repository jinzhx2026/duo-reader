# C02 · 零媒体音量与明确退出

专项 codex/c02-volume-intent，从 codex/duoreader-verification 的 1dc9c7c 分出。仅专项。ROADMAP C02 仍待真机验收。

## 入口及问题

导入书 VolumeText 以 startOnEntry 与 localImport 打开 ReadingLamp，首播与 lamp-play 都走 LampVoice.toggle → speak → readyForMedia。固定书 ReaderScreen 也使用同一返回按钮。媒体为零时先激活播放会话、保留播放意图，观察 outputVolume，回调在主线程复核正在播放、观察仍在、当前音量大于零，再移除观察并重新进入 speak。此时才创建语音请求。暂停走 stop，换句先 stop 再按此前播放意图启动当前句。请求超时走 stop 并取消 LampRequest。#439 验选音等待及重试，没有覆盖这里的零音量和返回动作次序。DEVICE_VOICE_TESTS 的实际首声口径仍保留。

旧 lamp-close 只调用 close，导入书和固定书均仅移除听书层状态。若已点击退出且 onDisappear 尚未送达，播放意图仍在。以此顺序送达音量事件，正式判断允许提交。5f3f424 仅将 lamp-close 改为同步先 voice.stop() 再 close()，与设置页返回一致。保留视图消失、后台和中断原有兜底。未改变系统音量、音质、语音队列、重试或进度逻辑。

## 同一 Swift 用例

- [#1 · 901b5b8 · 红](https://github.com/jinzhx2026/duo-reader/actions/runs/50938959177/job/157249944187) 编译通过。其余四组通过，返回后消失前 reads=1 submissions=1 playing=true，退出码 1。
- [#2 · 5f3f424 · 绿](https://github.com/jinzhx2026/duo-reader/actions/runs/50939180594/job/157250690833) 测试未改，五组均通过。相同时间窗 reads=0 submissions=0 playing=false，随后消失再调高仍无请求。

覆盖零音量无读取、重复升音量仅提交完整第一句一次、回调排队后明确暂停、消失后再升音量、换句时旧回调在队列中只提交新句、触发 40 秒看门狗后迟到提交被拒、点击退出与消失之间升音量及二次停止。旧回调可能参与唤醒已重新授权的当前句，断言约束提交的内容和次数。不会断言系统观察回调的代次。

复现用 python3 -B ci/c02_volume.py，需 Docker 和仓库既用的固定摘要 Swift 6.2.3 镜像。Ubuntu 24.04 专项 push 只跑 C02 相关路径，snapshot 在本分支排除。勿把分支专用工作流过滤器带入验证分支。若后续接入，产品差异仅 5f3f424 一行。

## 证据边界与下一步

Linux 解析整份 ReadingLamp.swift，抽出系统朗读路径的 LampVoice、LampRequest、实际按钮动作和提交门编译执行。用可控会话、观察事件、主线程任务、计时器和提交接收器替代框架及声学输出。关闭回调只记关闭，显式分开动作和消失事件。证明给定顺序下的应用逻辑，不证明 SwiftUI 在设备上实际出现此时间窗或扬声器曾出声。未测提交门之后的声音、录音版、语音引擎、真实 KVO、UI、原速录像或 iOS 构建。未派发 macOS。

待有可核实的 27.3 设备，Duo 优先、iPhone 17 对照。用自编 EPUB 从阅读工具进听书，分别在媒体零时直接调高、先暂停、换句、点击返回同时调高、离开后再调高。拨键开关与媒体零或非零分别记，保留连续原片和外录。核对首句首字、无重播、明确停止后无声、媒体音量只随用户操作、原段位置与工具收起。首声、音质、耳机与扬声器分开记录。
