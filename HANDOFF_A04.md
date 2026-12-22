# 导入书非首段听书 · codex/a04-import-audio
从 1dc9c7c 分出。#330、#332 手机 EPUB 首段已有，不重复。自编 EPUB / TXT 由临时入口传 CollectionStore.receive，注入已存位置 2，正式 VolumeText → 听书 → 暂停 → 下一句跨第 4 段章标题 → 第 5 段再播放 → 暂停 → 返回。独立进程检查段号。实际 speak 只采提交、didStart、range 元数据。另用相同首句、系统音色及速率在独立校验进程测 write 交付，不回灌 UI、不保存音频。模拟器不计实际出声、音质、首声目标、断网或长听。未跑 Files 或 3D。


[f6b15fe · #434](https://github.com/jinzhx2026/duo-reader/actions/runs/50880831287) 两端两格式第 3 段和第一章进入正确，40 秒未跟读，提示音色尚未就绪。首启失败。Duo 原片 17472949653，手机 17473874392，未人工全片复看。下一批记录合成器、查询、枚举、选音、提交的相对时间。只允许在第 3 段显示音色已就绪后明确点一次重试，首次失败单列。跨章与返回独立于跟读，缺少提交、跟读、暂停或独立 PCM 仍判失败。

## [6695a8c · #435 Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50886992041/job/157073102222) 27.3 失败
[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/50886992041/artifacts/17476964680) 668.355 秒，1398×2034，仅核对连续录制日志、时长和上传，未人工全片复看。手机未启动即取消。

- EPUB 第 3 段请求为零点，应用预查 −11.445 秒，听书查找 +0.786 秒，合成器构造随即返回。选音 +1.242 秒开始，超时事件 +43.202 秒，220 秒就绪观察窗内未重试。+275.634 / +282.036 秒手动到第 4 / 5 段。两个 zh-CN 查询均到 +288.014 秒才返回，随后枚举约 188 毫秒。旧请求到提交门前被拦，无第 3 段提交或 PCM。时序支持系统查音色慢，不能确定宿主根因。
- 新点第 5 段的提交 / didStart / range / 暂停相对请求为 185 / 646 / 11479 / 39702 毫秒。后测 TXT 第 3 段 1076 / 1427 / 13873 / 17399，第 5 段 56 / 74 / 251 / 11001 毫秒。实际提交均原句一致，系统 zh-CN Tingting super-compact。TXT 独立 write 首缓冲及首个含信号缓冲 1504 毫秒，22050 Hz。顺序有缓存影响，不比较格式优劣。
- 两格式均跨第二章标题，返回第 5 段可见、工具收起，新进程段锚和阅读记录均为第 5 段。EPUB 第 3 段未验证暂停。手机单独补缺，只将测试就绪观察窗改为 320 秒，保留产品 40 秒及显式重试一次上限。

## [1038a2c · #436 手机](https://github.com/jinzhx2026/duo-reader/actions/runs/50892720756/job/157092820131) 27.3 失败
[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/50892720756/artifacts/17477962849) 326.4 秒 1206×2622，未人工完整复看。TXT 第 3 / 5 段均为原句 Tingting zh-CN，提交、didStart、range、暂停分别 821 / 1333 / 2808 / 8767 和 67 / 96 / 268 / 7365 毫秒。跨章、返回工具收起和独立落盘均通过，独立 write 两项均 1197 毫秒 22050 Hz。
EPUB 第 3 段已有跟读，未重试。84.22 秒发起点击，136.55 秒才合成事件，148.30 秒未等到朗读标签。未到关闭，缺事件文件，不能认定暂停失败原因。只补手机 EPUB，以标识和暂停标签共同定位按钮，记录自然结束及点击后快照，保留暂停和跟读断言。

## [26c5e67 · #437 手机 EPUB](https://github.com/jinzhx2026/duo-reader/actions/runs/50895840566/job/157103490131) 失败
[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/50895840566/artifacts/17480588041) 1304.432 秒 1206×2622，未人工复看。听书合成器 +653 毫秒构造完成，选音 +1096 毫秒，+43066 毫秒超时快照没有音色返回或提交。等待就绪提示时 XCUI 快照查询超时，未到明确重试或暂停，不推断后续音色状态。停止追测。独立手机 EPUB 导航只检查第 3 段停止、跨章和重开位置，不计播放。

## [4c26dce · #438 手机 EPUB 导航](https://github.com/jinzhx2026/duo-reader/actions/runs/50902527639/job/157126380745) 27.3 通过
[连续原片](https://github.com/jinzhx2026/duo-reader/actions/runs/50902527639/artifacts/17483621841) 341.468 秒，1206×2622。第 3 段请求后 4.533 秒点击暂停，尚无提交。11.834 秒进第二章标题，17.848 秒到第 5 段，23.679 秒返回，原段可见、工具收起。独立进程 A04 NAV disk=5，段锚与阅读记录相符。只验证准备中取消和导航，不能证明播放中暂停。
本批仅专项脚本和交接，未接验证分支。无正常播放器可人工连续复看，单显示面，跨屏和真机待验。保留 #434 首次失败、#435 和 #437 音色等待、#436 EPUB 迟点。明确重试未观察到。下次有稳定的系统音色服务及可响应的 UI 查询时，查 EPUB 第 3 段的真实提交、跟读后暂停和同音色独立 PCM，再单列真机首声与听感。无新条件不重跑。

## 可控选音 · 专项 codex/a04-import-audio 自 249f9ad
DuoReaderApp.init 预热，ReadingLamp.onAppear 准备并按 startOnEntry 调用 toggle。LampSpeaker 串行队列选音，目录另查。LampVoice.stop 立即取消 active，清理合成器另排队。LampRequest.willSubmit 加锁检查取消，回调和 40 秒看门狗另核对 active 对象身份。这里测试导入书朗读，不测试辅助功能 VoiceOver。既有 #435/#438 无可控的迟到次序。
[selection-gate] 仅在临时 CI 检出禁用系统目录查询，用信号量控制选音完成，保留正式队列、按钮、超时、请求及提交门，门后只记原句编号，不发声。自编 EPUB 夹具导入，正式阅读工具 → 听书。第 3 段挂起时取消并跨章，至第 5 段释放旧查询。第 5 段新请求等真实超时，明确重试创建时才释放超时查询。再暂停、热启动一次、暂停返回。核对完整事件序列与独立进程锚点。只允许第 3、4 号请求各一次进入输出替身。无自动重试，无真实声学结论。

### [#439](https://github.com/jinzhx2026/duo-reader/actions/runs/50908341479) · 525a145 · 两端 27.3 模拟器通过
下表为同一进程首条事件后的秒数，便于核对动作次序。超时记录在 stop 后，保留产品 40 秒看门狗。时间不代表首声或 UI 帧率。

|作业及原速连续录屏|挂起 1 / 点暂停 / 第 5 段释放 1|挂起 2 / 超时 / 重试释放 2|输出替身收到 3 / 4|
|---|---|---|---|
|[Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50908341479/job/157146271506) [279.817 秒](https://github.com/jinzhx2026/duo-reader/actions/runs/50908341479/artifacts/17483529465)|11.087 / 14.196 / 27.313|33.174 / 75.177 / 78.002|78.002 / 85.515|
|[iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50908341479/job/157146270683) [290.120 秒](https://github.com/jinzhx2026/duo-reader/actions/runs/50908341479/artifacts/17484932050)|13.148 / 16.960 / 50.587|87.500 / 129.495 / 132.445|132.446 / 140.220|

两端均在查询未返回时响应取消和跨章。请求 1、2 均确实晚到，零提交。第 3 号由用户明确重试，第 4 号由暂停后再次点击产生，两者各一次且原句均匹配第 5 段。返回工具收起，独立进程 disk=5。未发现这两个次序下的应用缺陷，无产品修改。
边界：仅测提交门之前的迟到，未覆盖门后竞态、真实 AVSpeech 回调或语音服务永久挂起。串行队列仍须等待旧查询返回才能处理重试。未人工全片复看，单显示面，未验跨屏或真机。#434 首次失败、#435 约 288 秒系统选音及 #436/#437 手机 EPUB 阻塞仍保留。下一步在具备可用本地音色服务的真机上分开测导入 EPUB 冷热选音、实际非静音首声和暂停恢复，按 DEVICE_VOICE_TESTS 单列音质。无此条件不重复旧矩阵。

## 选音并发审计 · codex/a04-voice-lookup 自 e704f1f
- DuoReaderApp.init → warmImport → waiting LampVoice.prepare → speaker A。takeImportVoice 消费者是 LampSettings.fileReader（ImportListening），并非 VolumeText 的听书按钮。LampSettings.sample 还可共享当前 reader 的 speaker。started 只对单个 LampVoice 去重。
- 正式导入阅读工具 listen-now → ReadingLamp(localImport: true) 的独立 StateObject → speaker B。onAppear 非工作室音色会 prepare，若工作室音色不覆盖导入内容，toggle 依既有规则清空该次 profile.identifier 后 prepare。未改变工作室、整页叙述或用户选择。
- 两个 prepare 在独立全局任务里均显式调用 AVSpeechSynthesisVoice(language: "zh-CN")，再各枚举 speechVoices()。合成器构造另排串行队列。choices 和 installed 为每个 speaker 独有，首个目录和完整目录按各自返回更新。#435 Duo 两个对象查询分别在 −11.445 和 +0.786 秒开始，约 +288.014 秒返回，证明应用层两次同参调用，无法推断系统后台请求数或时延因果。
- 真正朗读 read 先解析指定标识，再结合强制语言、短文提示和识别结果。中文且未强制时手选优先，否则 preferredVoice 从本实例目录按地区和质量排序，未命中才调用系统语言查询，最后可回退同语种候选。#435 的 resolve 仅标记进入选择，不能证明当时走了哪个系统调用。不能把它和预热、目录枚举或设备音色标识混成同一请求。
- 暂不改正式路径。将以隔离 Linux Swift 替身验证重复调用、不同请求键、取消和失败边界。共享长期挂起的预热可能连累另一个窗口，系统语言参数也不能描述音色包变化。未取得相同目录世代的可靠依据前不跨场景复用真实音色对象。

## 2b65a43 · Linux 可控对照通过，拒绝共享候选
[最终 #3 运行与逐项日志](https://github.com/jinzhx2026/duo-reader/actions/runs/50930321584/job/157220756407) ，Swift 6.2.3 x86_64 Linux。[#1](https://github.com/jinzhx2026/duo-reader/actions/runs/50928981084) 对照就绪目录，[#2](https://github.com/jinzhx2026/duo-reader/actions/runs/50930129166) 增加预热挂起次序，断言通过但打印有转义错误，#3 改为读取实际调用和输出数组。复现用 `python3 -B ci/a04_lookup.py`，需 Docker。专项分支仅运行 Ubuntu lookup，官方 Swift 镜像按摘要固定，仅读取生成的 Swift 文件，测试容器断网。
- 从正式源码取 LampSpeaker、LampRequest 和 LampChoice，仅给准备阶段固定 zh-CN 调用单独标记。系统声音、识别、合成器和 utterance 是替身，使用虚构 ID。只在测试提供者内试验按引擎、操作、语言、标识和代次共用仍在执行的 discovery。没有持久缓存，手选、实际 read 和枚举不合并。此代次由测试给出，产品没有已证可靠的系统目录世代信号。
- 两份目录都就绪时，底层替身 discovery 从 2 次变为 1 次，仍各自枚举共 2 次。自动均选 best，手选 basic，强制繁体 island。不同键隔离，取消一个订阅者另一位可继续。未命中不缓存，明确重试才重新请求。阻塞中的旧段取消后即使迟到仍未提交，新段按新选 ID 提交。模拟无可用语言返回错误，明确重试后恢复。
- **反例**：保持预热挂起，允许阅读器的独立查询先返回。原路径先完成一次枚举，输出 live/best（优质）。共用挂起查询时枚举为 0，实际读请求走 read/zh-cn，输出 live/basic（标准）。两组此时底层各 2 次调用，晚到后均未额外提交。此反例说明不能保证选音不变，不表示真实系统一定按此顺序执行。没有更改产品、质量或重试策略，没有提速结论。
- 未执行 SwiftUI 入口、真实自动识别、工作室及整页引擎、真实 40 秒计时器或永久挂起恢复。本次用手控完成和显式取消。若底层永久挂起，串行队列仍可能阻塞，不能宣称恢复。#439 的交互证据及 #435 的真实等待边界保留。
- 后续仅在可用 27.3 条件下，通过实际导入阅读工具分别记录 prepare、标识查询、语言回退及目录快照更新的开始结束和最终音质档位，不记录正文。区分默认音色查找和实际 read 的系统调用，先 Duo 后 iPhone 17，保留连续原片。真实首声、停声、听感另需合格真机。

## 单次 EPUB 分段取证 · codex/a04-voice-lookup · 78c5a61
[#1 Linux](https://github.com/jinzhx2026/duo-reader/actions/runs/50932294735/job/157227437721) 84223c0 和 [#2 Linux](https://github.com/jinzhx2026/duo-reader/actions/runs/50932617540/job/157228532483) 78c5a61 均通过。用 `python3 -B ci/test_voice_stages.py` 在有 Docker 的 Linux 上复现。Swift 6.2.3 解析生成的 App 和 XCUI 源码，编译并执行带探针的正式 speaker / 请求和选音替身。合成事件检出两个尚未返回的阶段，拒绝八个非法输入，didStart、PCM 均未给出声学首声。没有 iOS SDK 类型检查、真实 AVSpeech 或模拟器运行结果。未确认 27.3 运行器恢复，本批没有派发 macOS。

#435 的对象地址、音色标识、分离 write 和等待后重试不进入新报告。#439 的选音替身只作历史对照，真实取证禁用 AUDIO_GATE。只在临时检出设置 A04_TRACE=1，正式 App 无改动。复用自编 EPUB → CollectionStore.receive → 预置第 3 段 → VolumeText，点击真实阅读工具、听书一次、检查原句、关闭返回。未测 Files、书架选择、TXT。最多观察 330 秒，跟读或提示已就绪就退出，不代点播放。产品看门狗、语音队列、音色与用户选择不变。探针本身存在开销。

### 以后仅在确认 27.3 且没有同项运行后执行一次
仅使用无用户数据、无其他任务的专用 Mac 临时检出和全新模拟器。先 Duo。不要在工作目录上直接生成，脚本会改动临时副本。在专项提交 78c5a61 的全新临时检出中，已有 Xcode 27.3、27.3 SDK 与对应运行时、Homebrew 时执行：

```bash
set -euo pipefail
export RUNNER_TEMP="$(mktemp -d)"
export GITHUB_ENV="$RUNNER_TEMP/selection"
export SIM_MODEL='iPhone Duo' EXPECTED_MODEL='iPhone19,4'
bash ci/select_xcode.sh >/dev/null 2>&1
while IFS='=' read -r name value; do
  case "$name" in
    DEVELOPER_DIR|DUO_UDID|DUO_RUNTIME|HINGE_TEST_MIN|DUO_HINGE_FLAG) export "$name=$value" ;;
  esac
done < "$GITHUB_ENV"
test "$DUO_RUNTIME" = com.apple.CoreSimulator.SimRuntime.iOS-27-3
A04_TRACE=1 READ_CITATION=true LISTEN_PATH=true AUDIO_GATE=0 STALE_CITATION=false bash ci/store_index.sh >/dev/null 2>&1
cat citation-proof/a04-summary.txt
```

保留退出码。失败也检查现有摘要，缺文件或缺关闭事件不判通过。只留经检查的 a04-summary.txt 和自编夹具 continuous.mp4 原速连续片，不上传环境文件、原始设备清单、构建目录、系统日志或用户资料。录制器仍检查进程、文件、时长。单显示面不计跨屏。不要因未返回重派。未来另行安排的同版本手机对照才改用 iPhone 17 / iPhone18,3。未人工观看。

### 读数和真机对照
- 每行从本进程首次探针开始计单调毫秒，s 为进程内 speaker 序号，g 为请求序号，0 表示尚无关联。warm 与 entry 标明角色。prepare → synth / ready 与 discovery → enumeration → catalog 是并行链路。read 到 work 开始包含串行排队。identifier 是直接查指定标识，saved 是目录命中，manual 是最终手选。自动分支区分 mandarin / otherLanguage、ranked、language、fallback、regional。selected 可能被拒绝，只有 submitted 列的档位代表送入 speak 的选择。timeout、cancel 与 rejected 分列。studio、narrated 为独立路径。没有原文、书名、笔记、对象地址、设备或音色标识字段。
- 每秒异步保存，NOT_RETURNED_AT_CHECKPOINT 仅代表末次快照前未见返回，不能解释为永久挂死。NO_WORK_OBSERVED 包括出队前取消。close 后可能仍有未完成的目录调用。didStart、range、播放器状态和独立 PCM 均不能换算实际首声，报告固定 ACOUSTIC_FIRST_SOUND=UNMEASURED。
- 按 DEVICE_VOICE_TESTS.md，在合格 27.3 真机上用相同自编 EPUB、同档本机音色与媒体音量，正式导入后由书架打开第 3 段，点阅读工具 → 听书。先记资源是否已安装，分别外录进程冷启首次点击、同进程退出再进的热启动，记录点击到扬声器首个实际非静音声的时间，首次下载另列。保留未剪同步画面及有声外录，核对开头原段、返回停声与中断。1 秒目标、30 分钟连续性、盲听及不同语言质量仍独立待验。
