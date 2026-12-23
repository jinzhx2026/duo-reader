# Duo 27.3 恢复记录

仅 codex/duo-273-recovery。星图候选 28ab428 → 5405df1（复用 e0c313f / 57583b6 的 E06_READER，按需安装官方 runtime）→ e444db49441fd896e1550a6c84362ea409106499（单作业）。未接入验证分支或 main。

[运行 50983904323 / 作业 157398238806 / attempt 1](https://github.com/jinzhx2026/duo-reader/actions/runs/50983904323/job/157398238806) 于 2026-12-22 05:45:53 UTC 创建。05:47 UTC 已获标准 xcode-27、检出成功，正在校验环境。已有执行步骤，不再重试。此前 50964104188 与 50922899990 的 hosted runner 多次未接单，与 [容量问题](https://github.com/actions/runner-images/issues/15291) 一致，不能推断当时 SDK 或应用失败。

只读接续

```sh
gh run view 50983904323 --repo jinzhx2026/duo-reader --attempt 1
gh run view 50983904323 --repo jinzhx2026/duo-reader --job 157398238806 --log
```

仅在 Xcode、SDK、Metal、XCUIHinge 及 Duo 27.3 实际启动通过后编译。自编 EPUB 由夹具经 CollectionStore.receive 导入并挂载 VolumeText，未覆盖 Files 选择器及从书架点书。目标为短划第 2 段、驻留第 3 段、正常重开进星图要点、等长换件拒绝、恢复复核与原段返回。手机、跨屏、真机、真实模型及原速全片人工复看均未验。

05:54 UTC 已确认 Xcode 27.3、iphonesimulator SDK 27.3、Metal 及官方 XCUIHinge 类型检查通过。simctl bootstatus 及启动后读取的系统 27.3、Duo 机型检查均通过。05:59 UTC 正在同机执行编译和 E06，尚不能判产品通过。

备用路线仅作只读审计。[macos-26 arm64 镜像](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) 的 26.7.3 满足 [Apple 所列 26.6+](https://developer.apple.com/xcode/system-requirements/)，未列预装 Xcode 27.3。[标准机标称 14 GB 存储](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) 无法证明解包和运行时空间足够。[Apple 下载入口](https://developer.apple.com/xcode/resources/) 需账户查看其他版本，未证实精确版本的匿名下载路径，未登录或另行安装。

## 2026-12-22 06:30 UTC：首次真实测试结果

- 运行 50983904323 / 作业 157398238806 / attempt 1 已结束（failure），环境和 boot 步骤成功。标准 xcode-27 同机以 Apple 官方机制下载 8.99 GB iOS 27.3 Simulator (24C64)，启动了 iPhone Duo (iPhone19,4, arm64)，应用和 UITest runner 实际编译、签名、启动成功。xcresult 确认系统 27.3（24C64）。这是恢复环境的可复用实证，不保证所有后续 runner 均有容量。
- E06ReaderTests.testDwellRoundTrip 运行 24.843 秒，首个 `owned-ink-0` 静态文本存在但等待 hittable 失败（E06ReaderTests.swift:20）；已采集 accessibility hierarchy，尚未发生短划第2段、驻留第3段或星图回跳。不能推断 E06 内容逻辑错误，也不能声称产品通过。未见本次测试期间 Metal 崩溃证据。
- [原始录像及 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/50983904323/artifacts/17517471313) 已上传：`citation-proof/continuous.mp4`，324.998s，1398×2034（原速、完整性元数据通过）；xcresult 保留失败现场。全片人工复看 0 秒；没有据此判定视觉或跨屏验收。
- 下一步：从同一失败 xcresult 的视图层级、有效点击点与原速录像定位第一段为何存在却不可交互；确认遮挡、实际显示面/读者打开状态、XCUI 标记及布局后，才做窄范围修复或修正夹具并派发新 Duo 27.3 实测。禁止把 `exists` 代替 hittable、坐标强点或盲重跑当前失败；勿修改主分支。恢复成功路线保持同一 runner 安装/启动/编译/实测/留证；iPhone 17 对照另行验证。

## 首段命中单变量诊断

解压附件 17517471313 的 xcresult Zstandard 数据，AX 主窗和 ScrollView 为 466×678，滚动条 0%，前三段各唯一，框分别 (16,16,345,54)、(16,86,345,54)、(16,156,249.3,24)。06:04:50.385 的测试日志返回 activation point (-1,-1)。工具按钮 y=600，另有全窗 Image，不能凭层级断言拦截。连续原片每 10 秒抽查及 244 秒单帧确认外屏上前三段可读，未完整原速观看，未验证内屏。

仅 E06 临时生成的 PersonalShelf 在普通进入时也应用既有出处模式的顶部最小 28pt 保护，检验顶部手势区假设。保留原句、真实滚动、所有 hittable 与驻留断言。增加三个文本的几何与命中诊断。即使成功也仅为受控布局对照，正式普通入口未修。若无效，不继续加边距，查覆盖层和 AX 命中。

[单次对照 51026361067 / 157538898745](https://github.com/jinzhx2026/duo-reader/actions/runs/51026361067/job/157538898745) attempt 1，d69034bfa550a53b9c0e810b3ec25e79df6b69ed，初始 queued。只读接续用 `gh run view 51026361067 -R jinzhx2026/duo-reader --job 157538898745 --log`。不重复派发。

最终状态为 cancelled。2026-12-22 09:48:51 至 10:03:52 UTC，等待 901 秒，runner_id=0，steps=[]，作业页 Annotations 明示 “The job was not acquired by Runner of type hosted even after multiple attempts”。没有执行环境检查、构建、测试或录屏。未追加派发。上一轮真实 27.3 启动证据有效，本轮顶部保护假设未验证。下一步在有新容量及重新执行授权后仅接续此对照，先核实实际命中与驻留，再评估后续星图和手机对照。不得把临时夹具布局视为正式入口已修。

## 同一对照第 2 次分配

[51026361067 / 157549796173](https://github.com/jinzhx2026/duo-reader/actions/runs/51026361067/job/157549796173) attempt 2，仍为 d69034b。2026-12-22 10:05 UTC 已获标准运行器并完成检出，正在核验环境。已执行步骤，停止分配重试。只读查看用 `gh run view 51026361067 -R jinzhx2026/duo-reader --job 157549796173 --log`。

### 第 2 次结果与首个断点

10:23:35 UTC 结束，failure。Xcode/SDK 27.3、Metal、XCUIHinge、Duo 27.3 启动及实际运行成功。临时 28pt 保护下前三段 y=44/114/184，全为 hittable，上一轮普通入口首段 y=16 无命中。支持顶部位置影响命中的假设，不能据此断言系统遮挡机制或正式入口已修。两次宿主不同。

- 10:19:57 UTC 发出 143pt 上划，10:20:05/09 依次点击 owned-tools、owned-close。测试于 124.229s 失败，等待 e06-closed 超时为后果。解压 [原片与 xcresult 17535319892](https://github.com/jinzhx2026/duo-reader/actions/runs/51026361067/artifacts/17535319892) 后确认 10:20:10.586 触发临时夹具断言。崩溃栈为 VolumeText 655 → E06Fixture 111 → E06Audit.finish 60 → record 48。关闭回调已到达。第 48 行合验 page == 2、seen == [0]、paragraphCount == 40，未输出三个单值。
- App 标准输出仅 E06 position 0 939.44502875 → 1 951.3721966666667，无 2。keep 写入当前索引，closeBook 关闭时再次 keep。短划后第二段仍部分留在顶部，第三段可见却未成为滚动锚点。测试输入未满足目标前提，不能归因存储或出处算法。未验证短驻留取消、第三段提交、重开、星图、换件、手机。
- 外屏 LCD display=1，1398×2034，录制退出 0，ffprobe 393.906667s。抽查 214–246s 每 4 秒及 246–258s 每 3 秒，未人工原速完整复看，未验跨屏和真机。
- 下一次独立变更先在正式普通入口验证顶部保护，移除临时同项注入。夹具按第三段相对 ScrollView 顶边的实际距离设计单次短划，落点留在第三段范围，滑后先核实真实锚点为 2 再驻留关闭。输出各位置、时长、提交和落盘字段，保持 [0,1,2]、[0,2] 和 1.4 秒门槛，不用补划或强点掩盖偏差。原作业已执行，不发 attempt 3。

## 正式普通入口专项候选

20fdcf7 在 VolumeText 普通入口复用出处入口的 max(0,28-insets.top)，已移除临时布局注入。仅 codex/duo-273-recovery，未集成。5b32a5f 的 E06 测试通过既有工具按钮 value 只读暴露 position，按第三段中心到 ScrollView 顶部距离单次上划，前后记录边界，两次检查锚点 2，分列驻留、存储和重开字段。保留 hittable、1.4s、原有顺序及文件校验。仍从合成 EPUB 夹具挂载普通阅读器，不覆盖 Files。
[51033928986 / 157564749861](https://github.com/jinzhx2026/duo-reader/actions/runs/51033928986/job/157564749861) attempt 1 初始 queued。只读查看 `gh run view 51033928986 -R jinzhx2026/duo-reader`。

### 51033928986 分配结束，正式入口待验

2026-12-22 UTC，三次均在 902 秒后自动取消。逐次核实 job cancelled、runner_id=0、steps=[]，作业页注释均为 “The job was not acquired by Runner of type hosted even after multiple attempts”。汇总 failure 不代表产品失败。

- [attempt 1](https://github.com/jinzhx2026/duo-reader/actions/runs/51033928986/job/157564749861) 10:27:06–10:42:08
- [attempt 2](https://github.com/jinzhx2026/duo-reader/actions/runs/51033928986/job/157575507879) 10:43:04–10:58:06
- [attempt 3](https://github.com/jinzhx2026/duo-reader/actions/runs/51033928986/job/157585620692) 10:58:27–11:13:29

同一运行分配上限已到，不再重派。没有执行任何环境、编译、测试或录像步骤。上一批 51026361067 attempt 2 的 28pt 临时对照不能替代正式入口验收。等待独立容量恢复证据及后续安排，从 5b32a5f 验证普通入口命中、ScrollView 相对距离、单划锚点和驻留，再核重开、星图、换件与复原。Duo 27.3 通过后才排 iPhone 17 同版对照。

## 12 月 22 日容量对照与恢复

#433–440 的 13 个 xcode-27 作业中 12 个执行过步骤。#442、预检 50964104188 和前三个恢复 run 合计 8 次分配中 6 次零步骤，另两次实际启动并录制。抽查 #433、#439 及 50983904323、51026361067 的执行日志均为 xcode-27-arm64/20261216.0451，均下载 27.3 (24C64)。后两次外屏录制 exit 0，分别失败于首段命中及短划未到目标。参考 [GitHub 维护者说明](https://github.com/actions/runner-images/issues/15291#issuecomment-7035028373)，未接单取消发生在测试前。样本仅代表本库，不推断平台总体成功率。

新推进指令及[同标签公开作业成功](https://github.com/kychiou/PlugMirror/actions/runs/51062224554/job/157661199059)后，27378e5 仅改善作业摘要，保留 20fdcf7 / 5b32a5f 的产品和测试。51063778680 首次 157666548945 等待 902 秒 runner_id=0、零步骤、注释未接单。[第二次 157677525294](https://github.com/jinzhx2026/duo-reader/actions/runs/51063778680/job/157677525294) 已分配，Xcode/SDK、Metal、XCUIHinge 与 Duo 27.3 boot 通过，已进入编译实测，不再申请分配。

### 51063778680 attempt 2 实测

157677525294 于 13:32:22 UTC 实际启动 Duo 27.3，镜像 20261216.0451，官方 24C64。正式普通 VolumeText（合成书挂载，未走系统选书）首三段 y=44/114/184，均 hittable，布局注入已移除。ScrollView (0,28,466,650)，第三段距顶 156pt。单划 168pt 实移 158pt，第三段 y=26，越过上边界 2pt，position 从初始 0 到采样时 3。第 72 行正确拒绝，未到关闭、持久化或星图，不能判驻留算法失败。未重跑。下一次应把顶部落在第二、三段间隙，按实际行框及本次观察的 10pt 手势差校准，保留锚点 2 和全程顺序断言。

[原片与 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/51063778680/artifacts/17553595679) 已上传。LCD 1398×2034，录制 exit 0，预期 400.250 秒，实测 400.492 秒。仅确认录制完整性元数据，未人工完整复看，非跨屏、手机或真机证据。

## 单次手势落在段间空白

a4ca959 仅调整测试输入、增加落点检查并更新作业步骤名称。[51073716088 / 157700612495](https://github.com/jinzhx2026/duo-reader/actions/runs/51073716088/job/157700612495) attempt 1 初始 queued。用实际第二段下沿、第三段上沿的中点减滚动区上沿，加上同速实测手势差 10pt。上一轮几何下为 (168+184)/2−28+10=158pt，预期位移 148pt，向两侧各余 8pt。短划后与关闭前都要求锚点 2 且第三段距顶严格介于零和段间距，保留其余断言。只读接续 `gh run view 51073716088 -R jinzhx2026/duo-reader`。

首次 157700612495 于 13:48:22–14:03:24 UTC 等待 902 秒后取消，runner_id=0、steps=[]，注释 hosted runner 未接单。[同一 run 第 2 次 157712110595](https://github.com/jinzhx2026/duo-reader/actions/runs/51073716088/job/157712110595) 已获机器，校验环境并启动 Duo 27.3 成功，进入编译测试，禁止重复分配。

### 51073716088 attempt 2 / 157712110595 结果

Duo 27.3 (24C64) 外屏实测。正式 VolumeText，合成 EPUB 经夹具导入。前三段均可命中，ScrollView y=28，第二/三段间隙 168–184pt。只上划一次 158pt，第三段 y=39.667，相对顶 11.667pt，滑后及关闭前均为 anchor-2。未改产品布局。解压 xcresult 核对 app 标准输出，位置依次为 0、1、2，单调时间 1103.272176、1116.760645、1117.088356。第 2 段经过 0.327711 秒，只有 0 和 2 提交，分别驻留 1.725873 与 1.514922 秒。E06 stored 2 [0] Optional(40) 2 [0, 2]，通过同进程读回、版本、原句与顺序断言，e06-closed 可命中。

首次失败在 E06ReaderTests.swift:93。14:26:45.914 UTC Pressing Home button 后 5 秒后台和 8 秒挂起等待均失败。xcresult 内 Xcode 日志仅 14:26:10.720 进入 Running Foreground，14:27:05.587 测试清理时从前台直接转 Not Running，无后台事件。附件中 SimLaunchHost 报告日期为 12/16，与本次不同。未执行主动 terminate 和第二次 launch。不能据此判定跨进程持久化失败或通过，不能确认 Home 未生效的系统原因。下一独立诊断保持手势和断言不变，记录 Home 前后 App / SpringBoard 状态及 scenePhase，核实 Duo 外屏支持的系统切换入口，要求后台确证后才正常终止、不同 PID 验磁盘。禁止以前台强杀或延长等待冒充后台。Duo 通过后再接手机。

[附件 17556817348](https://github.com/jinzhx2026/duo-reader/actions/runs/51073716088/artifacts/17556817348) 原速连续外屏 LCD 1398×2034，录制 exit=0，预期 356.64 秒，实测 356.808 秒。仅抽查 268–304 秒每 4 秒，关闭后仍见“已核对”，未人工完整原速复看。未验证星图、换件、复原、跨屏和真机。已执行失败不重派。

## 后台与重开分开验收

#430 Duo 同样未观察到 Home 转后台。#431 作业 157016129717 以前台书架终止后从 PID 13619 到 17632，只能证明跨进程。Apple [XCUIDevice](https://developer.apple.com/documentation/xcuiautomation/xcuidevice) 支持模拟 Home，未承诺 Duo 外屏一定改变前台。[activate()](https://developer.apple.com/documentation/xcuiautomation/xcuiapplication/activate%28%29) 用于激活已有应用或启动目标应用。

73979f7 仅改夹具与工作流步骤名，保留布局、手势和门槛。[51083513384 / 157734559292](https://github.com/jinzhx2026/duo-reader/actions/runs/51083513384/job/157734559292) 首次 queued。关闭后记录 scenePhase、PID 和 uptime，Home 前后记录 app、SpringBoard 和设置状态。Home 未确认且仍在前台才激活系统设置，不操作设置项。仅在应用后台或挂起时允许 terminate，重启须核验原 PID 真实 background 事件、新 PID 及偏好文件。两条系统入口分别记账。

### Duo 通过并接手机对照

[51083513384 / 157734559292](https://github.com/jinzhx2026/duo-reader/actions/runs/51083513384/job/157734559292) attempt 1 全步骤成功，73979f7，XCTest 204.602s。Duo 27.3 (24C64) LCD。158pt 一划两次 anchor-2，距顶 8pt。按 Home 前、后及等待后 app/board/settings 均为 4/4/1，Home 未证实进后台。激活系统设置后从 4/4/4 转为 3/4/4，再终止 PID 23098。独立进程核实 seed 的 background 事件、PID 不同、磁盘原始字节和锚点。书架→星图→要点只出 1、3，夹具等长替换后拒绝，恢复复核后 source-3 回到原句且工具收起。E06 PASS。未走 Files，未证明 Home 自身有效。[连续原片与 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/51083513384/artifacts/17560506538) 482.027s 1398×2034，退出 0，未人工全片复看，不含跨屏和真机。接续仅切换运行器上的模拟器目标和证据名称，iPhone 17 同版同用例。

Duo 附件 e06-timing 复核，PID 23098 依次 active、inactive、background，单调时钟 1191.672 / 1204.349 / 1213.079，随后新 PID 24851。第 2 段经过 0.328662 秒，提交 [0,2]。[iPhone 17 51089984280 / 157757158586](https://github.com/jinzhx2026/duo-reader/actions/runs/51089984280/job/157757158586) attempt 1 已获运行器，24bc756，校验环境中。

### 手机首个断点

51089984280 / 157757158586 attempt 1 实际执行失败，未重跑。iPhone 17 27.3 (24C64) 三段 hittable。AX ScrollView y=0，首段 y=78，与 Duo 的 28/44 相比，首段相对滚动框多 62pt。第二段末 y=202、第三段首 y=218，按 AX 上沿算出 220pt，上划实移 207pt，第三段 y=11，落在状态栏区域。第 80 行 anchor-3 被拒绝。解压 xcresult 得到 0→1→3，提交 0 和 3，第 4 段驻留 1.503721s，未到 Home 或重开。此为合成样书，不能判断手机后台行为或持久化。未改变已验证的 Duo 流程。

[手机原片与 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/51089984280/artifacts/17561409681) 1206×2622，189.02s，退出 0。仅抽查 102–120 秒每两秒顶部区域，能看到滑后状态栏与第 4 段。未复看全片。下一条独立诊断应从 ScrollView 内真实可视区域测量 adjustedContentInset 或 SwiftUI ScrollGeometry.contentInsets，核实首段起始位置与列表内边距，不能用 AX 外框代替内容上沿或硬编码手机 62pt。保持单次手势、真实锚点、驻留和双进程要求。

## 实测有效上沿

0040f42 只改 E06 临时生成工具、UITest 和步骤名，首段屏幕 y 减 SwiftUI 内容栈内外框之差，交叉核对 AX 滚动框上沿加 ScrollGeometry.contentInsets.top，误差超过 1pt 即失败。以有效上沿计算段间中点，短划后及关闭前再次校验边距与锚点。未写 position 或改产品布局、时长和层级。手机 [51095199556 / 157775401348](https://github.com/jinzhx2026/duo-reader/actions/runs/51095199556/job/157775401348) attempt 1 初始 queued。

51095199556 首两次 157775401348 / 157788170495 均等待 902 秒，runner_id 0、零步骤、注释未接单。[attempt 3 / 157800649749](https://github.com/jinzhx2026/duo-reader/actions/runs/51095199556/job/157800649749) iPhone 17 27.3 真实执行失败，不重跑。AX y=0，SwiftUI inset=62、栈 y=62、首段 y=78，两种上沿测量一致。单划 158pt 实移 140.333pt，第三段距顶 15.667pt，第二段下沿推算仅越界 0.333pt。第 99 行 anchor-1。xcresult app 日志仅 0→1，分别驻留提交 1.668 / 1.533s，目标 2 未到达。不能把几何命中段间空隙当作阅读锚点切换。未验重开和星图。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51095199556/artifacts/17565889635) 122.463s，1206×2622，exit 0，抽查 74–79 秒顶部区域，未完整复看。仅切设备做同算法 Duo 回归，不调像素、不改产品。

### 共用测量 Duo 回归未获运行器

a803194，[51107596545](https://github.com/jinzhx2026/duo-reader/actions/runs/51107596545)，157819051698、157831477714、157843752688 各等待 902 秒。三个 job 均 cancelled、runner_id 0、steps=[]，注释 hosted runner 多次未接单。无新编译、实测或原片，禁止继续分配。73979f7 的 Duo 通过仅限旧夹具。两端未同版通过，不接入产品。下一步先离线核对 SwiftUI 滚动目标切换与布局测量，诊断中按单调时钟记录每次锚点变化与停止滚动的实际时刻，分开看手指位移和正文位移。保持单次真实操作和 1.4 秒驻留约束，不能因边缘偏差直接加像素或放宽断言。

## 17:09 UTC 离线诊断 · 4650d18（未编译、未运行）

正式 VolumeText 的 LazyVStack 使用段索引 id，scrollTargetLayout 在外层 padding 之前，scrollPosition(id:anchor: .top) 绑定 position。位置变化时 keep 保存该索引，独立 task(id: position) 从位置任务启动起等待 1400ms，解析前后均检查取消、closing 与 position，再捕获并保存。它没有等待滚动停止。不能由提交时间倒推出手指抬起时刻。Apple [位置绑定](https://developer.apple.com/documentation/SwiftUI/View/scrollPosition%28id%3Aanchor%3A%29) 说明返回最靠上的滚动目标，未规定 AX 文本框越界多少或在何帧切换。[几何](https://developer.apple.com/documentation/swiftui/scrollgeometry)、[相位](https://developer.apple.com/documentation/swiftui/scrollphase)和[相位变化当时的几何](https://developer.apple.com/documentation/swiftui/scrollphasechangecontext/geometry)可用来区分触摸、减速与 idle。AX 行框、SwiftUI 目标和已提交索引须分开判读。

|运行|实际输入 / 正文位移 pt|第 3 段 y 前→后 / 有效上沿|合成事件→XCTest 开始等待空闲→首次读框（UTC）|应用证据（索引从 0 起）|
|---|---|---|---|---|
|51083513384 Duo|158 / 148|184→36 / 28|14:56:48.978→50.722→50.926|0→1→2，1 经过 0.328662s，提交 0、2|
|51089984280 手机|220 / 207|218→11 / 62（由后次同布局复核）|15:19:24.958→26.825→27.061|0→1→3，1 经过 0.336547s，3 在 1.503721s 提交|
|51095199556 手机|158 / 140.333|218→77.667 / 62|16:15:36.722→38.338→38.501|0→1，无 2，1 在 1.533437s 提交|

三个样本均未直接记录 SwiftUI 停止时刻。两次 158pt 实移差 7.667pt，已接近间隙半宽 8pt。第二段下沿推算仅越过 0.333pt 时仍是 1，不能证明是舍入、目标边界还是绑定延迟。旧夹具和新几何观察开销也有差异，不据此归因产品。

仅在临时生成的阅读器记录 interacting→idle（允许经过减速）、事件时刻的 contentOffset、contentInsets、visibleRect、布局栈与 position；独立记录绑定 old/new、keep、commit 的 systemUptime。保留原单次 0.05s 按压、slow 250pt/s、末端 0.25s 持有，不调整手势差。158pt 名义动作约 0.932s，实际动作按日志核实。手势返回即记录原值，最多按 1.4s 观察窗口等真实相位结束，绝不等待指定目标出现。首次 idle 检查和 3 秒后都须为 2，保留间隙、0→1→2、1 经过小于 1.4s、只提交 0 和 2、真实后台、不同 PID、磁盘与换件复核。若 idle 时仍为 1 且提交 1，停止像素调参；若 idle 后才切换，用绑定和提交时序核对。未改正式产品。仅静态核对注入锚点唯一、五字段接口和一次 press，不能当 Swift 编译或新验收。

51107596545 已封存。17:05:02 UTC 之后至本次检查，仓库无新运行，抽查公开提交关联作业未找到此后新启动并成功的标准 xcode-27 作业，不能断言全平台无容量。未派发。待新容量信号后只切专项工作流至 iPhone 17 / iPhone18,3，保持同机 27.3 启动与原片；禁止重派原 run。未双端验证，不集成。读断点用 `gh run view 51095199556 -R jinzhx2026/duo-reader --job 157800649749 --log`。

## 手机相位诊断

[标准 xcode-27 独立成功](https://github.com/Shahzaib322002/yorin/actions/runs/51172045642/job/158044177725) 2026-12-22 21:21:45 UTC 开始。确认无并行后，以 8965097 启用 4650d18 的 iPhone 17 27.3 相位诊断。[51180318389 / 158072840456](https://github.com/jinzhx2026/duo-reader/actions/runs/51180318389/job/158072840456) attempt 1 初始 queued。只读接续 `gh run view 51180318389 -R jinzhx2026/duo-reader`。

### 51180318389 手机结果 · 8965097

首次 158072840456 等待 901 秒未接单，runner_id=0、steps=[]、注释确认。[第 2 次 158084017952](https://github.com/jinzhx2026/duo-reader/actions/runs/51180318389/job/158084017952) 于 iPhone 17 27.3 实际执行 22.306s，失败在 E06ReaderTests.swift:111。保留一次手势、原阈值和原产品代码。不重跑。

解压 [17602640298 原始录屏和 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/51180318389/artifacts/17602640298)，应用日志按 systemUptime 记录。642.689488 位置 0，644.378820 提交 0。655.722934 idle→interacting，offset −62，inset 62。655.927472 绑定 0→1，656.279195 绑定 1→3，keep 同样只记录 0→1→3。656.554815 interacting→idle，锚点 3，offset 82.333，实际移 144.333pt，无减速相位。656.753383 手势调用返回时已 settled，656.789602 首次断言采样仍为 3。没有 2 的回调。3 在停止前约 276ms 已出现，排除本次仅因 XCTest 在停止前采样失败。仅见 0 提交，失败终止早，不能推断 3 完整驻留。未到后台重开和来源环节。

实测有效上沿 62pt，第三段 y=73.667，相差 11.667pt。抽查约 29–32s 和 48–51s 顶部画面，后者可见第三段为第一条完整原句。单次手势底层绑定与文本位置不一致，不能仅用再等或改像素解决。下一独立诊断可记录各段真实 SwiftUI 目标框及可见比例，与绑定和 idle 同步对照，先区分布局目标和可访问性文本框，不能据本次直接改进度。没有新 Duo 或双端集成。

录像进程 exit 0，墙钟 90.69s，AVFoundation 和 MP4 mvhd/tkhd/elst 54459/600=90.765s，但 mdhd 30819/600=51.365s，ffprobe 297 帧末样本时间 51.360s，1206×2622。保留未剪原片，不把容器时长当作有效样本覆盖。末尾是否静态保持未证实，未全片人工观看。后续录屏检查需分列最后样本、测试最后动作和容器时长。

## 逐段可见性和原始媒体核验 · e358c9e

旧片 17602640298 的 ffprobe 时间基 1/600，297 包，首末 PTS 0 / 51.360，首末 DTS −15.620 / 35.740，296 包 PTS 与 DTS 不同。cslg shift 9372 ticks，不能用最后 DTS 当画面结束。忽略 edit list 后末 PTS 仍 51.360。按 PTS 排序最大间隔 13.393s（始于 5.248s），另有 8.622、6.188、3.058s。单段 elst 起点 0、速率 1，未见独立静帧编辑。录制 ready 22:32:14.269 UTC，最后滑动调用约 +48.15 至 +49.85s，观察约 +49.89s，样本覆盖该时间范围，抽查可见实际滑动和回桌面。容器比 mdhd 多 39.400s，无证据证明末段保持或漏录。原件不修改。新增 Python 样本表解析对该片复现时长与间隔，CI 分列容器、样本、时钟近似对应的动作和可视未验项。仅支持此类单视频轨、简单编辑，解析不支持时明示未验。

仅夹具测量每行 id 所在布局框（非 SwiftUI 私有内部矩形），打印采样时间、裁剪区域、面积占比、50% 目标可见回调、AX 和相位/绑定/提交。保留真实动作与断言。[51188803669 / 158102229736](https://github.com/jinzhx2026/duo-reader/actions/runs/51188803669/job/158102229736) 手机首次 queued。后续负例待主流程稳定后单独测：阅读页未关闭，在 1.4s 前真实切后台并跨过阈值，检查不能新增证据，回前台重新驻留为正对照。现有 task 未显式检查 scenePhase，关页后后台不能覆盖，不预先修改产品。

## 手机行框实测

51188803669 首次无人接单、零步骤，第二次 [158112494529](https://github.com/jinzhx2026/duo-reader/actions/runs/51188803669/job/158112494529) e358c9e 实测失败，未重跑。1148.809907 位置 1，1149.024812 起 50% 可见目标列表从 2 开始；1149.443058 停止，绑定仍为 1，1150.349548 提交 1。几何与 AX 一致。原诊断误将 SwiftUI 全局 viewport (0,62,402,778) 再扣安全区，原 fraction 作废。按实际 viewport 复算，第 2 段 y=7.667 高54，可见0%；第 3 段 y=77.667 高24，全可见；第 4 段 y=117.667 高24，全可见。提交距 idle 仅约 0.906s，任务按位置变化计时。此为同一次观察，不证明内部门槛。仅修正诊断计算，保留独立可见目标回调，未改产品。
[手机原片及 xcresult](https://github.com/jinzhx2026/duo-reader/actions/runs/51188803669/artifacts/17605282669) 328 样本，1/600，最后动作检查约 137.997s，最近 PTS 差 0.430s，末 PTS 194.985s，ffprobe 流与容器 206.077s。底层解码表总时长 250.065s 大于 edit 时长，并非负尾帧。末段 PTS 139.905→194.985 间隔 55.08s，不能证明连续可视。未完整观看。接续仅 Duo 对照。

### 2026-12-22 Duo 回归通过，手机仍失败

e15637d，[51197908379 / 158133296367](https://github.com/jinzhx2026/duo-reader/actions/runs/51197908379/job/158133296367) attempt 1，Duo 27.3 XCTest 185.962 秒。viewport (0,28,382,616)，实际位移 148pt。第 2–4 段 y 为 −34、36、76，裁剪可见比例 0、1、1。1095.470507 可见列表首项 2，1095.593645 位置切到 2，1095.923145 idle 时仍为 2。位置 0→1→2，经过 1 仅 0.290201s，提交 [0,2]。第 3 段在位置变化后 1.489676s 提交。Home 未证实，切设置后 PID 20953 进入 background，23483 重开，读盘、出处、等长替换拒绝、复原和原句返回通过。自编 EPUB 夹具挂载，非 Files 选书。

[原片与 xcresult 17607997518](https://github.com/jinzhx2026/duo-reader/actions/runs/51197908379/artifacts/17607997518) 1398×2034，时间基 1/600，1909 样本，容器 436.653s，ffprobe 流 433.510s，末 PTS/DTS 433.508/313.508，最后 source-verified 约 411.499s，最近样本差 1.177s。抽查 411s 后首个真实样本可见合成原句和书页，不能单凭此证明最后阅读位置。手机抽查 138s 后首个样本，第 3 段完整可见；第 2 段末行在安全区内仍有字形，0% 仅指有效内容裁剪框，并非所有物理像素都不可见。两片未剪、未全片人工复看，长帧间隔是否静止未证实，不能当跨屏或真机验收。

结论限于本次配对。两端有效区域均以第 3 段为首个完整段落，手机正式 position 仍可能保留 1，进而提交已离开有效区域的段落。不能将 scrollPosition 单独视为驻留可见凭据。下一步用捕获时可见目标集合与位置一致性做可控反例，保留部分可见长段、快速取消和真实后台边界，先复现再评估最小保护。不得把 50% 诊断阈值直接定为产品阅读规则。手机未过，不集成，未重派实际执行失败。

## 可见驻留候选

[a8c5971 红](https://github.com/jinzhx2026/duo-reader/actions/runs/51202511000) 基线模型按现有 position 和 closing 守卫回放，idle-1 / idle-3 分别错选 1 / 3。[a3cefcc 绿](https://github.com/jinzhx2026/duo-reader/actions/runs/51202706936) 提取正式 VisibleReading，均选 2，回滚、部分/长段、跳转、离馆、后台、边界与受控计时通过。Linux 时间为替身，非真实后台。产品候选只在专项：单列取与有效区域正面积相交的首段，明确跳转在用户下一次交互前保留请求且仅当该段可见才允许驻留。raw position 仍接收滚动/跳转，不按几何回写。关闭、非活跃、滚动、不可见和版本变化取消驻留，静止活跃 1400ms 后对馆内源分块重新 SHA256 复核，写前再查候选和段落。测试按语义锚点核对真实顺序，原始 binding 另记。未双端通过不集成。

手机 81194f9 [51202881952 / 158150081583](https://github.com/jinzhx2026/duo-reader/actions/runs/51202881952/job/158150081583) attempt 1 已分配。后续早后台必须单独实测，不能用关页后重启路径代替。

## 手机残边与独立后台用例
81194f9 / [51202881952](https://github.com/jinzhx2026/duo-reader/actions/runs/51202881952/job/158150081583) attempt 1 已执行，L122 失败，不重跑。158pt 实移136.333，第二段 11.667+54−62=3.667pt（6.79%），第三段 y81.667，第四段 y121.667。AX 与布局一致。a3cefcc 任意正交集策略与 raw 均选1，idle 865.931804 至提交1 867.396191。保留严格几何断言，未到后台或出处。
[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51202881952/artifacts/17610130656) 容器139.048333s，324样本，1/600，最大PTS 128.230对应DTS 57.77，解码末包PTS/DTS 93.811667/92.188333。末锚点检查约+92.001，最近样本差0.443s。最大间隔36.01、34.418s，未全片人工核验。
dce01ea / 51205879699 仅 clipped-tail 红，662b24c / 51206153398 job 158161002013 Swift 全绿。候选以动态 title3 一个字高（上限为段高）近似可阅读部分，保留长段与部分可见。这是产品假设，受控时间和提取逻辑不能替代 UI。独立 E06_EARLY 通过系统设置切走，不更改设置，要求后台在截止前、同进程前台重新驻留。后续 Duo 主流程对照，手机主流程仍待验。

af998a1 / [51206611750](https://github.com/jinzhx2026/duo-reader/actions/runs/51206611750) 首次158162566468零步骤未分配自动取消，第二次158171645367手机27.3实际执行。PID23551 首计时1059.811315，inactive 1060.195265，设置前台。xcresult 崩溃栈 E06ReaderFixture.swift:37 earlyPhase 在 background 的时间与空提交联合断言触发，XCTest L17失败。未记录准确后台时刻和提交数，不能判定取消效果。后续需分别持久记录这两值与前台重计时，不能用 inactive 代替后台。原片17612850809 容器235.902s，304样本1/600，最大PTS206.685/DTS149.75，末包206.667/149.768，间隔58.728、56.913秒，无成功后台动作标记，未全片复看。未重跑。下一项独立Duo主流程。

## E06 / F05 · 27.3 专项未集成

[Duo d92853b](https://github.com/jinzhx2026/duo-reader/actions/runs/51213062167/job/158184266411) 首次分配，testDwellRoundTrip 174.550s 通过。第三段距顶11.667pt，两次 anchor-2。跳过第二段，第三段驻留，Home 未证实，经设置后台后独立进程重开、换件拒绝、恢复出处回跳通过。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51213062167/artifacts/17613212382) display=1，382.56s，1959样本，末PTS380.975，末解码刻度228585/600，出处标记358.724s 最近样本差0.287s，最大间隔59.978s。未全片复看，连续性、跨屏及真机待验。

手机 51202881952 第二段残边误选，662b24c 动态字高候选仅受控回归和上述 Duo 通过。51206611750 早后台夹具联合断言失败。下一步分别记录后台时刻、提交数并验证前台重新计时，手机主流程需独立验证新候选。保留1.4秒及严格来源、可见性断言，双端通过前不接入。


13af395 / 51216704347 job 158196359973 首次分配，iPhone17 27.3 主流程 L146 失败。实移118.667pt，第二段剩21.333pt，超过默认20pt，第三段距有效顶37.333pt，未落入16pt间隙，anchor-1。保留原断言，不调整像素或缩小可读范围。未验证落盘或后续流程。原片17616161163 容器166.802s，356样本，末PTS162.417，末解码97450/600，最大60.025秒间隔始于102.392，已晚于末检查97.94（最近样本0.50s）。Duo 51213062167 三处约60秒间隔均在首次拖动228.51s前，换件/恢复/点击出处附近偏差≤0.03秒，Home差5.50秒。无全片人工结论。另行独立测早后台。

[早后台 d6737be](https://github.com/jinzhx2026/duo-reader/actions/runs/51221647293/job/158212896379) 首次分配，PID24595。起点1007.312668，inactive +0.369s，background +1.643s，返回计时1011.983651、active 1011.985909，均零提交零摘录。1013.587923 首次提交一条，距 active 1.602s。XCTest 通过，证据检查 INVALID-late-background，作业失败。证明 inactive 后未误提交及前台重计时，未覆盖截止前 background。原片17617616650 容器94.747s，442样本，末PTS93.285，末解码55971/600，最长41.283s自3.352s起，后台与前台提交标记距样本0.01/0.06s。未全片复看。
下一步先评估系统切换耗时和真实手势变异，需新的独立输入控制依据，不能调像素、缩短阈值或放宽断言。保留 Files、跨屏、真机、全片复看待验。

## 宽段独立书 01f87bb
[51225656359](https://github.com/jinzhx2026/duo-reader/actions/runs/51225656359/job/158243033914) 前两次158226249834、158234751748 runner 0、零步骤、hosted 未接单，第三次手机17 27.3 实测。有效区间110–191.667pt 覆盖历史118.667–148，单划158实移144.333，第三段可见95.333，两次anchor-2。关页及重开夹具断言通过（0→1→2、经过<1.4、提交仅0/2、版本原段、后台、不同PID读盘），Home后app=3。未从附件另取具体PID与驻留毫秒数。
要点 source-1/3 均存在，L62整段静态文本断言失败。KnowledgeMap.sentences 按句划分，每来源选一句，StarAtlas 显示 item.quote。新第三段含两个句号，整段预期错误。下一次需单句长段独立书或单独精确句级预期，保留读盘与回跳全文断言。换件、恢复未到，勿重跑原作业，暂不派Duo或接入。
原片17621931112 容器244.378s，1028样本，末PTS236.9，末解码142140/600。最大59.987秒间隔自176.913起，晚于末标记要点165.66（差0.01s），拖动起止差0.91/0.37、两次锚点差0.52/2.84、重开差0.63秒。未全片人工复看。手机Home已实际送后台但本次在关页后，不能证明1.4秒前可达。

## E06 / F05 · 27.3 宽段双端通过，已选择性接入

[验证分支 fda217d](https://github.com/jinzhx2026/duo-reader/commit/fda217dadbcfa86042e6aead2c86b618d829bb15) 从98b9503接入 PersonalShelf、ReadingRecord、AtlasBookDirectory、AtlasTopicCheck 与 StarAtlas 的逐句出处部分，未接入 E07 卡片、夹具或工作流。逐文件回读一致。以下构建来自专项，裁剪后的验证分支尚未单独编译。保持旧记录不倒填、动态字高可见性和1.4秒。宽段样书字节不变，按主题权重允许两条预列完整句中恰好一条，双端换件前和复原后均命中首句。跳过第二段，第三段提交，关页后台、不同PID读盘、等长换件拒绝、恢复回跳全文和记录复核通过。

- [Duo b115dcf](https://github.com/jinzhx2026/duo-reader/actions/runs/51237921710/job/158275086580) 首次158267037592未分配零步骤，第二次186.953s通过。实移148pt，经设置后台。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51237921710/artifacts/17626145307) 429.573s，2010样本，末PTS426.257、解码255754/600，最大间隔60.147s在拖动前，Home差5.65s，末次出处差0.74s。
- [手机61d0b75](https://github.com/jinzhx2026/duo-reader/actions/runs/51234298430/job/158254971610) 首次143.602s通过。实移144.333pt，Home后台。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/51234298430/artifacts/17623440439) 279.133s，1439样本，末PTS276.513、解码165908/600，最大间隔59.998s在拖动前，末次出处差1.15s。
- 51221647293 仅证实 inactive 取消与恢复。后续独立手机 Home 需实测后台早于1.4秒。保留窄间隙边界，Files、跨屏、真机及原速全片人工复看未验。
