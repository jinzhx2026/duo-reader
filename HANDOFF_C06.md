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
