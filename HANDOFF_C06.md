# C06/C07 · 保留同一听书实例时的折展交接

codex/c06-session-handoff 从验证分支 8971836（仅补 E07 索引，产品仍为 1dc9c7c）分出。专项仅加回归和 Linux 工作流。没有复现该次序下的产品缺陷，没有修改 App、接入姿态阈值或调整 ROADMAP。

## 入口与现有证据

- BookHingeObserver.onHingeChange 接收系统状态和角度，缺值记 unavailable，未识别记 unknown。HingeBookWindow 从窗口、分隔区和边栏生成 BookViewport。ReadingLamp 以 lampLayout 与 viewport 变化回调选择布局。合上时同尺寸暂留内页，尺寸改变后移除。此缓存只保存 ReaderLayout，不能证明同尺寸仍是原物理屏。
- 导入阅读 VolumeText 传入书名、段号、最近章标题及 startOnEntry=true，固定书 ReaderScreen 使用 quickListen。ReadingLamp 以 StateObject 持有 LampVoice，requestedStart 防止同一实例重复进入时重新切换播放。章节缺失按 LampText.title 或页段号回退。句子来自 text.lines[voice.index]。暂停取消 active 请求，保留 spokenRange 和偏移；明确恢复从上次范围起点提交。设备低动态或安静模式控制部分灯光和动画分支。
- [#348](https://github.com/jinzhx2026/duo-reader/actions/runs/50636490866) Duo 27.3、iPhone 17 同版独立探针通过视图绑定、清除和合成时间戳，两端均无新鲜运动数据。ci/duo_pose.py 是离线参考模型，已有 5 组投影与稳定窗检查。运动探针与模型都没有驱动正式听书入口。未据此认定哪一面朝上。

## [495a27a · Linux #1](https://github.com/jinzhx2026/duo-reader/actions/runs/50976383060/job/157373753467)

运行 python3 -B ci/c06_handoff.py。Ubuntu 24.04、固定摘要 Swift 6.2.3、容器断网。解析 ReadingLamp，编译完整 ReaderLayout、LampText 以及提取的布局和视图变化、出现、标题、LampVoice 系统朗读路径。沿用 C02 的受控媒体会话、时钟、语音提交和回调替身，预热为空操作。使用自编第 3 段三句话，保持同一实例并刻意反复调用出现处理。

1. 播放到第二句，交付有效跟读范围。合成半折、展开、同尺寸合上、变窄次序下保持第二句，无额外提交。
2. 窄布局明确暂停，注入旧句的迟到范围与结束回调。合成 unknown、非有限角度、无铰链值、半折和展开后仍暂停。段号回退、第二句、跟读范围不变，无旧高亮或翻页。
3. 明确点击后仅提交一次第二句剩余文字，从上次跟读范围起点开始。旧结束回调不干扰新请求。

## 未验与下一步

只覆盖同一持有者存活时的逻辑。输入为合成尺寸与状态，不是系统铰链、真实显示切换或传感器故障。页号为夹具固定输入，未证父阅读器位置落盘、销毁重建、新旧会话替换、跨屏文字实际挂载或扬声器不重播。专项未含 C02/C03 候选修复。没有派发 macOS。

待确认 27.3 Duo 真机与工具链后，先校准两种倒扣方向及显示面坐标与时间戳，再验仅既有会话进入朝上屏听书界面、未知或抖动不误接管、暂停与进度可操作、展开回原页句。检查长书名和章名、无目录段号、三维文字与发声联动、暂停静止、低动态和功耗。留双屏未剪原速片、外录和实际复看范围。iPhone 17 同版只对照文字、手动播放暂停和低动态。当前不作视觉、功耗或倒扣通过结论。

## 导入解析期间的试听交接 · f3a8a61 后续

前文“没有修改 App”仅指 #1。本批仍在 codex/c06-session-handoff，仅修复设置页“导入并听书”的交接。未接入验证分支。

**真实入口**　项目关闭多场景。ReadingLamp 自持 LampVoice，打开听书设置前先 stop，ReaderServiceDesk 接收该实例。总设置没有传入 voice 时自建 reader。LampSettings 的 sample 是独立 LampVoice，但和 reader 共享串行 LampSpeaker。fileReader 通过 takeImportVoice 取预热或新建的独立实例，走独立 speaker。各实例的 mediaActive、active 请求与观察者分开，AVAudioSession.sharedInstance() 全局共享。单窗口不排除同一表单内的异步交叠。没有证据表明打开设置本身会造成两个共享 speaker 的活动请求，未改通用 speaker、播放队列或全局路由。

在声音设置点 listen-file，会先 silence()。选文件返回后 load 用 Task.detached 解析，只禁用导入按钮，lamp-preview 仍可点。若此时点“试听这两句”，原先成功加载后弹层可见就用另一实例开始新书，不会再次停止试听。选择保留表单的模态次序，不假设弹层出现会销毁底下的视图。测试在末句试听时交付载入结果，新书明确暂停再点播放，然后送达试听末句正常结束。旧试听仍认为自己持有媒体会话，releaseMedia 请求 setActive(false, options: .notifyOthersOnDeactivation)，新书 playing 仍真。

- [红 #2 · 045f658](https://github.com/jinzhx2026/duo-reader/actions/runs/50976907416/job/157375498117) exclusive=false，旧结束后 active=false，reader still playing=true。明确暂停、正常结束和无重叠零音量对照通过。
- e806df8 只在 ImportListening.startWhenVisible 原启动条件已经满足且 pendingStart 被消费后、toggle 前再调用现有 silence()。先撤销试听请求与媒体占用，再由文件阅读器激活会话，迟到回调由现有请求身份检查拒绝。不新增启动条件，不改音色、音量、通知选项或正常结束。
- [绿 #3 · e806df8](https://github.com/jinzhx2026/duo-reader/actions/runs/50977136540/job/157376198420) 同一用例，交接独占且旧回调后全局仍激活，验证无额外激活变化和句子提交。暂停、明确播放、正常结束、零音量等待后升音量只提交一次、关窗均通过。

复现 python3 -B ci/c06_handoff.py --ownership。#1 保留无参数命令。Linux Swift 6.2.3 使用合成句、实际按钮及成功载入后的代码、启动与关闭方法、LampVoice 请求状态。受控替代文件解析完成、SwiftUI 弹层可见、合成器提交、时钟与媒体会话。替身接受每次停用，断言通知选项。未证明 iOS 实际调度、真实 AVAudioSession 停用成功、耳听断声或物理音源恢复。没有实测共享 speaker 的队列竞争。未派 macOS。待 27.3 Duo 优先、iPhone 17 对照，以自编长书核实解析中的试听可达性、交接后无叠声和旧回调截断，保留原速片及外录。真实折展、倒扣另验。

## A04 · 听书设置明确完成时丢弃未决解析

基于 64e8e18，同分支 codex/c06-session-handoff。只检查 ReadingLamp → lamp-settings → ReaderServiceDesk(.voice) → LampSettings → listen-file → 成功选文件，解析未完时点右上角 lamp-done。该按钮在解析期可以操作，导入按钮自身被禁用。import-done 属于书页，须等 book 非空才能出现，不能用它模拟取消尚未完成的解析。

- [红 #4 · 4c6a017](https://github.com/jinzhx2026/duo-reader/actions/runs/50977643839/job/157377884699) 明确完成后让旧表单状态保留至回调交付。成功仍写 book 和 pendingStart，空书、超限及其他解析失败均写回旧错误。新建设置实例未继承旧状态。没有向已退出的旧页面注入 onAppear，也没有观察到自动开声。
- 2c3a070 在每次 ReaderServiceDesk 展示中持有独立 ImportLifetime。共用的“完成”按钮在 dismiss 前同步标记结束。选文件返回启动解析前、解析结束取结果前均检查这个所属实例，过期成功与失败不再触碰书籍、待播标志、语音和错误。仍执行 loading 清理，未强行终止后台文件解析。没有用 onDisappear 或普通后台切换撤销。没有修改音色、预热、起播条件或 27.3 工作流。
- [绿 #5 · 2c3a070](https://github.com/jinzhx2026/duo-reader/actions/runs/50977865201/job/157378600800) 同一退出用例四种结果均无旧回写。选择器取消不启动任务，保留现有取消提示；正常失败后可重选，后台完成待 active 后首读一次，暂停并主动重播一次，正常关闭。#3 的旧探针提取点随签名变化更新，未重复运行。

命令 python3 -B ci/c06_handoff.py --parse-exit。Linux Swift 6.2.3 编译提取的正式选择结果、完成按钮、解析任务、成功/失败、播放与关闭处理体。受控替代解析器、UI 状态对象、dismiss、phase 和媒体服务。证明旧状态曾获待播授权，不证明 iOS 实际重挂、弹出或出声。没有测交互式下拉关闭、切换抽屉、听书返回阅读按钮及已解析完成但尚未展示的情形。待 27.3 Duo 优先、iPhone 17 对照，真实选择器选自编长书，确认解析期间完成退出、重开、前后台、首读和再次选择，留原速录像与外录。未派 macOS，未接入验证分支。

## A04 · 结束听书，返回阅读 · 722981f 后续

同一专项，沿用 python3 -B ci/c06_handoff.py --parse-exit。以听书设置中存在 returnToBook 的 listen-return 为独立出口，对照 lamp-done。选书后等到解析实际挂起，执行正式按钮处理体，再交付成功或三类解析失败。

- [红 #6 · fa329dc](https://github.com/jinzhx2026/duo-reader/actions/runs/50978265673/job/157379904779) lamp-done 四组均通过。listen-return 成功写回旧书及 pendingStart，空书、超限和其他错误均写回旧提示。
- [绿 #7 · 7fbb2de](https://github.com/jinzhx2026/duo-reader/actions/runs/50978474067/job/157380578027) 仅在 listen-return 的 dismiss() 之前置 importLifetime.ended = true。两出口各四组均通过。旧表单无书籍、待播和错误回写，新表单隔离。取消选择、失败重选、后台完成回前台仅首读一次、再次主动播放和正常关闭也通过。

返回路径先撤销导入，再 dismiss，再调用 returnToBook 一次。此分支父回调为 voice.stop() 后 close()。对读 C03 070d86e 的 ReadingLamp，父回调是 stopForExit() 后 close()，先撤销 transfer.resume 再 voice.stop()。两者分别处理未交付的文件和待续播的换段，顺序兼容。未合并编译。未来组合时，提取父回调的测试也需带上 C03 的 stopForExit 与 transfer，保留顺序和停声断言。

Linux Swift 6.2.3 测试中父声音对象预置索引 2，回调只记录返回，确认该索引未变。未验证正式书页原段、位置落盘、SwiftUI 实际重挂或扬声器。原先独立新表单未发生自动开播，不将旧表单状态写回描述为真机误播。不扩大到抽屉、文件选择器覆盖、普通后台或交互下拉。待 27.3 Duo 优先、iPhone 17 对照，真实导入解析中走两个出口，核对原段、工具收起、无旧弹窗及声音，再次导入主动播放，保留连续原速片和外录。未派 macOS，未接入验证分支。
