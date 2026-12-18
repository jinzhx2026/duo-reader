# 用户导入新书后，怎样验收首声时间和连续播放

## 验收口径

目前不接受把模拟器成绩按倍率换算成 iPhone 成绩。[Apple 的运行说明](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices)指出，模拟器在 Mac 上运行，无法复现真机性能。宿主机负载、CPU、调度和音频设备可能影响测试。真机存在内存、低电量模式、发热和计算单元差异。没有配对测量，就无法给出影响方向或百分比。

沿用先前的 1 秒首声目标，按从严原则分别测量已安装资源时的冷、热启动。计时从点听书至实际非静音出声。首次安装下载、初次载入和已缓存再读分别记录。连续 30 分钟没有缓冲断音，中文 B 与多语言 F1 同文等响度盲听达标，才考虑替换默认引擎。不同语种单列，不能用均值掩盖失败。仅有模拟器回调、播放器时钟、音频文件或自动转写时，真机整体验收保持未通过。

## 已有证据

### 第 260 轮 · 同文复测首句合成和音频启动

[代码](https://github.com/jinzhx2026/duo-reader/commit/96adf2ee45ace81553b88ba6e1b2ae7182fda6c4) · [运行](https://github.com/jinzhx2026/duo-reader/actions/runs/50329190153/job/155252040064) · [核查工具](https://github.com/jinzhx2026/duo-reader/commit/e164093a5b0d02d807d851a78a401d6e13235660)

本轮有意重建 #259 的 2908 号测试书。新建文本文件，未使用预录音频。测试的是独立 iOS 模拟器工程，模型已安装，F1、10 步、原速、种子 42。打开即听和跳段时先提交当前首句，按用户发起任务的优先级执行，让合成与音频启动有机会重叠。同一任务交给朗读队列，不重复请求。停留后听仍用后台优先级，单独计入停留时间。未改主 App 的系统朗读和界面，未上传用户正文。

[原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50329190153/artifacts/17242451128)已核验 SHA-256。自动测试通过，即时听书未通过。模拟器模型加载另计 5.083 秒。下表为单次测量，单位为秒，计时终点是播放器时钟越过首句前导静音。

| 场景 | #259 点击后 | #260 点击后 | #260 从打开或跳转算起 | #260 首句合成调用 |
| --- | ---: | ---: | ---: | ---: |
| 打开即听 | 25.939 | 33.748 | 33.748 | 33.580 |
| 准备后听 | 0.141 | 0.139 | 3.223 | 3.080，点击前完成 |
| 未准备的跳段 | 28.324 | 15.407 | 15.407 | 15.234 |

- 打开 TXT 约 0.003 秒。音频启动 3.308 秒，其中 3.307 秒与合成重叠。两者就绪后约 1.5 毫秒交付音频，再过 0.145 秒媒体时钟越过前导。同文两轮结果波动大，不能声称新调度稳定提速。准备后听的点击前等待为 3.084 秒。
- 立即播放组七句共 20.680 秒，播放实际耗时 47.154 秒，估计排队迟到累计 26.464 秒。准备后听的六句仍有约 2.058 秒累计迟到。未达连续播放要求。日语和西语另测整句合成 26.027、11.774 秒，未测中文合成。十个模拟器 WAV 与 #259 逐字节相同，包括跳段、日语、西语。只说明固定输入和种子下的音频一致。
- 同机随后运行 Mac CPU Core ML，下载与初始化合计 14.416 秒。原生首句三次计算为 0.443、0.368、0.296 秒，跳段句为 0.389、0.424、0.286 秒。原始首句仍有约 0.48–0.53 秒前导。Mac 未走 iOS 播放器，与模拟器使用不同运行库，不能折算成真机首声或视为音质验收。
- **可复现的慢句**为 “The boat was almost home.”。native-6、11、14 三段各约 2.074 秒，计算分别为 8.337、8.453、7.808 秒，#255 同句曾用 10.582 秒。首轮七句合成共 10.916 秒，其中该句约占 76%。原生日志没有给出具体耗时算子。不能断言所有短句都慢。
- 下一步优先在固定模型版本下分测文本处理、时长预测、向量估计、声码器。用相近长度的不同句子和原句增减少量文字做交叉复测，记录各阶段输入长度与耗时。保留原速、10 步和音色，不能依靠识别特定句子或预录绕过。仍需实机有声外录、30 分钟长听和中文 B 流式首包。

#### 怎样核查

```sh
python3 ci/voice_audit.py /path/to/r260 --mode stages
python3 ci/voice_pair.py /path/to/r260 /path/to/r259 --native
python3 ci/prepare_device_voice.py ~/VoiceStages --memory-playback --replay-number 2908
```

解压附件后执行。配对脚本的第二个目录用 [#259 附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50326279727/artifacts/17240996305)。原生 WAV 检查需要 ffmpeg 和 ffprobe。VOICE_STAGE 记录打开、文本就绪、开始启动播放器、播放器初始化完成的单调时钟。VOICE_INFERENCE 记录进入、退出引擎合成调用的时刻与样本数，包含引擎内部排队和调度，不能解释成纯计算时间。与播放器重叠部分只计一次。PCM_READY 至 MEMORY_CLOCK 包含调度及前导静音。没有实际扬声器录音时不计作出声验收。37 项本地自动测试通过，真机工程三种配置经过替代下载与构建步骤的布局检查。

### 第 257 至 259 轮 · iOS 内存播放和未预取跳段

[测试代码](https://github.com/jinzhx2026/duo-reader/commit/c453a3cfa85d95d7553e027a24a4e8cc2a66f8d8) · [模拟器作业](https://github.com/jinzhx2026/duo-reader/actions/runs/50320871855/job/155223095356) · [真机准备和审计代码](https://github.com/jinzhx2026/duo-reader/commit/8e5d4520bad47fd81f997b0a49ab7da68b0f5fce)

独立测试保留 F1 音色、10 步、原速和固定种子。第一组从打开随机 TXT 开始，包含创建音频引擎的时间，模型已经载入。第二组重新打开同一本书，提前合成首句后模拟点击，播放首段并检查首句 PCM 一致。第三组跳到由同一房号新构造的陌生第二段，检查输出位置与内容。后两组复用已启动的 AVAudioEngine。每组最多同时调度两个缓冲，全部播放后才写测试文件。测试为便于复核保留了短书样本，不适合直接用于整本书。未改主 App 或界面。

第 257 轮排队后取消。[第 258 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50323772488)换用 macOS 26，旧对照程序的元组循环编译失败。改为[显式索引](https://github.com/jinzhx2026/duo-reader/commit/e7d12771bffb627f993a0bb040081e227b1e4e58)后，[第 259 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50326279727/job/155241898412)自动测试通过。[原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50326279727/artifacts/17240996305)已校验 SHA-256、十个 WAV 和 14 个播放完成回调。2908 号合成新书，模型加载另计 4.202 秒。下表均为单次模拟器测量。

| 场景 | 点击至拿到音频 | 点击至媒体时钟越过前导 | 从打开或跳转算起至越过前导 |
| --- | ---: | ---: | ---: |
| 新 TXT 立即播放 | 25.698 秒 | 25.939 秒 | 25.939 秒 |
| 提前准备 4.600 秒后点击 | 0.0011 秒 | 0.141 秒 | 4.741 秒 |
| 跳到全新第二段 | 28.147 秒 | 28.324 秒 | 28.324 秒 |

第一组七句 20.680 秒音频耗时 26.999 秒播放，估计累计迟到 6.317 秒。第二组六句 18.887 秒音频耗时 18.945 秒，未检出排队迟到。两组长度、引擎状态和运行时负载不同，不能据此计算性能提升倍数。第 254 轮同文的六段英语及日、西语共八个 WAV 与本轮逐字节相同，房号句不同。日、西语本轮只测合成，分别耗时 13.37、11.02 秒。未测中文生成或真实扬声器，未达 1 秒首声与 30 分钟长听要求。

两次长等待都发生在首个 PCM 回调前。下一步分开记录开书、引擎启动、模型推理、调度与音频交付。优先同文对照原生 Core ML 与现有 F1 并复测未准备的跳段，中文 B 另测授权的 GPU 流式首包。不要靠延迟显示播放按钮改善数字。

复测命令如下。安装资源和生成测试工程需要 Mac。用真实作业的房号替换 2908 才能同文对照，去掉整个 `--replay-number 2908` 参数可重新随机生成。

```sh
python3 ci/prepare_device_voice.py ~/VoiceMemory --memory-playback --replay-number 2908
python3 ci/prepare_device_voice.py ~/VoiceFile --replay-number 2908
python3 ci/voice_audit.py /path/to/r259 --mode memory
python3 ci/voice_onset.py /path/to/r255/native-*.wav
```

在两个工程分别运行 OfflineVoiceTests。真机须保留原速有声外录、测试输出 timing.txt 和附件 WAV。记录 VOICE_ENV、LOAD、PCM_READY、PRIME_SECONDS、MEMORY_CLOCK、BUFFER_QUEUE、BUFFER_DONE 和 MEMORY_END。估算排队迟到按相邻缓冲的预计结束时间计算，不能代替录音断档分析。首句媒体时钟只说明播放器进度，不能代表扬声器出声。三种工程配置在本地完成布局检查，下载与 Xcode 构建使用替代步骤。33 项本地 Python 测试通过。

另用 #255 九个原始文件评估仅在起播时跳过前导静音。每 220 个采样点检查均方能量，在 −75 dBFS 前另留 100 毫秒，最多跳过 500 毫秒，检测到较强瞬态则放弃。首段预计可跳过 409 毫秒，至 −45 dBFS 仍有约 175 毫秒。#254 已处理的首句建议保持原样。仅离线估算，未改动原文件或播放逻辑，需回听轻声与辅音。

[第 250 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50271773684/job/155055680509)使用同一台托管 Mac 的模拟器和 3375 号正文，按 2、1、1、2 个线程重建独立会话。固定 F1、10 步、速度 1、种子 42。每轮 7 句英文共 20.87 秒，另有日语、西语各一句。后面三轮和首轮逐句比对，27 对 16 位 PCM 全部相同。更换线程数在本次输入下没改变声音字节。样本量不足以估计稳定的 P95。

| 轮次 | 线程 | 模型载入 | 首句生成 | 英文七句生成 | 生成耗时 ÷ 音长 | 预计额外空档 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 | 2.27 秒 | 12.31 秒 | 38.07 秒 | 1.82 | 8.85 秒 |
| 2 | 1 | 2.02 秒 | 5.18 秒 | 48.28 秒 | 2.31 | 23.82 秒 |
| 3 | 1 | 2.56 秒 | 6.65 秒 | 42.05 秒 | 2.01 | 16.53 秒 |
| 4 | 2 | 3.08 秒 | 9.25 秒 | 45.13 秒 | 2.16 | 17.51 秒 |

推理计时包含校验和边缘处理，生成后再写文件。首句开头另有约 0.10 秒静音，以 10 毫秒窗、−45 dBFS 量测。表内额外空档由测得的逐句时间推算，单工作线程即使不限预取也无法实时供音。日语两次单线程耗时 47.83 和 5.31 秒，波动大，不能只保留最快一次。

[第 251 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50271972093/job/155056356140)在 Linux 验证 2271 号 TXT。排队后文达到 6 秒或 3 句即暂停补充，最后一整句可越过时间阈值。只有一个合成任务，在途任务计入数量。七句英文独立转写、顺序、取消和播放失败检查均通过。载入约 0.44 秒，载入后约 0.56 秒送入按音长等待的测试回调。与第 250 轮六个相同英文句子对照，共同长度内最大差 1 个 16 位量化单位。编号不同的第三句不比较，段尾留白长度也有不同。不能将这两台不同机器的时延直接相减归因为优化收益。

[第 252 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50272117874/artifacts/17216049662)显式注册 [Core ML 执行提供程序](https://onnxruntime.ai/docs/execution-providers/CoreML-ExecutionProvider.html)。在 vector_estimator 创建执行计划时出现卷积输出尺寸过小及张量无法广播，未生成音频。注册成功并不代表使用了 Neural Engine。真机应按 [Apple 性能报告](https://developer.apple.com/documentation/coreml/analyzing-a-core-ml-model-s-performance-in-xcode)检查各阶段实际使用的计算单元。

[第 254 轮](https://github.com/jinzhx2026/duo-reader/actions/runs/50272820539/job/155059213569)在独立 XCTest 中用 AVAudioPlayer 播放 2008 号 TXT。3.22 秒模型预热另计。打开文件后 4.79 秒交付首句，5.98 秒媒体时钟越过开头静音。以各句首次媒体时钟采样时间减去当时播放偏移量估算开始时间，相邻开始时间相减再扣前句音长。七句音长 20.64 秒，六次额外空档合计约 7.46 秒，最长约 4.09 秒。含测试写盘和播放器调度开销，未直接测量扬声器。

## 如何复核

在仓库根目录执行本地测试和对照分析。分别解压第 250 轮 CPU 产物和第 254 轮播放器产物。播放器检查需要 timing.txt 和 en-0.wav 至 en-6.wav，真机使用时需保存测试控制台对应的完整计时行。分析程序会校验文件、样本数、顺序、静音和重复结果。报告固定标明单靠这项测试不能发布。

```sh
(cd ci && python -m unittest test_voice_audit test_mandarin_stream test_stream_probe test_narrate lookahead)
python ci/voice_audit.py /path/to/unpacked-cpu-trial
python ci/voice_audit.py /path/to/unpacked-player-trial --mode player
```

在开发 Mac 的仓库根目录准备真机工程。需要 Python 3、Xcode、XcodeGen、Git 和 curl。目标路径须为仓库之外尚不存在的目录。第一条命令用于与第 250 轮对照，第二条用于随机新书和播放器。可用 `--replay-number 2008` 重建第 254 轮文本，明确标为复测。

```sh
python3 ci/prepare_device_voice.py ~/VoiceTrial3375 --cpu-trial --replay-number 3375
python3 ci/prepare_device_voice.py ~/VoiceTrialFresh
```

脚本下载并校验运行库及约 401 MB 的模型、音色和许可资源。在隔离测试工程添加资源，保留主 App 原设置，不安装、不生成 IPA。真机须通过 Xcode 配置有效开发签名。选择 OfflineVoiceTests 方案，分别运行模拟器和物理设备。检查 VOICE_ENV、LOAD、PLAY、MEDIA_CLOCK、PLAYER_END，保存测试附件与原速外录。记录机型、系统版本、内存峰值、电量、热状态、输出路线、冷启动、预热与跳段。现有准备脚本只在本地用替代下载和构建步骤验证过资源布局，尚无物理设备签名、运行、外录或长听验证。

## 为什么有的听书 App 点下去就能听

一个可操作的近似是，用户等待时间等于准备首个可播放片段还剩的时间，加播放器和输出设备启动时间。若准备已经完成，前一项可以接近零。若从未见过的正文刚刚选定，能否立刻听到取决于首段生成和传输，不能用缓存命中成绩替代。

- [微信读书团队公开的早期方案](https://developer.cloud.tencent.com/article/1866891)对热门书做预合成缓存，在线朗读时同步准备下一句。前一种服务已有内容，后一种更适合未知新书。未公开的 App 内部实现不能从听感反推。
- [微软语音服务的连接复用建议](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-lower-speech-synthesis-latency)将建连放到用户可能发起请求之前。[ElevenLabs 的时延说明](https://elevenlabs.io/docs/eleven-api/concepts/latency-methodology)区分服务端时间和实际用户等待。预连接不需要发送书籍内容。只有用户明确启用在线朗读后才考虑发送必要片段。
- 已有完整文字也可以边合成边播放。对中文 B，优先测 [原版 Qwen 的流式部署](https://docs.vllm.ai/projects/vllm-omni/en/latest/user_guide/examples/online_serving/text_to_speech/)。先交付足以开始播放的短音频，保留上下文，持续补充。仍需核实 GPU、网络、首声、截断、长听和盲听。没有抓到实际服务首包前不作性能承诺。
- [AVAudioPlayerNode](https://developer.apple.com/documentation/avfaudio/avaudioplayernode)支持直接调度内存音频。下一步应测稳定音频会话和复用播放节点，避免逐句写 WAV 和启动播放器。不要让预热抢走其他 App 的音频。点击到首个媒体时钟的差值不能全部归因于写盘。
- 只对已经安装的本地引擎试验短时保存当前位置首句。打开书、恢复阅读或翻页停稳时准备。若点击过早，复用同一个任务，不等预热再发起第二次请求。变更正文、位置、语言、引擎或关闭书时应失效，不在磁盘保存整本书。该策略仅解决首句等待，不保证持续速度。当前主 App 的“导入并听书”会自动启动，若导入后即听，不能假定用户会先停留几秒。

必须分别报告三种场景。首次导入立刻听，打开书停留后听，跳到未预取位置立刻听。前两种须同时报告从打开书算起的总等待和从点击播放算起的等待，避免把等待隐藏在导入过程。

### 第 256 轮 · 新文本首句提前准备

[代码](https://github.com/jinzhx2026/duo-reader/commit/023e80080e6998999c21607a43d5df62ff5c81d1) · [测试](https://github.com/jinzhx2026/duo-reader/actions/runs/50318731680/job/155215606138) · [原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50318731680/artifacts/17237226424) · [计时和数字检查](https://github.com/jinzhx2026/duo-reader/commit/0d98389c20b129b58c64f095215778cc9049bacc)

独立 Linux Swift 测试，F1 原音色，10 步，固定种子 42。先跑完七句，再用本次随机房号拼出新首句 “Room number 1301 was upstairs.”。仅将当前首句留在本地内存，点击时复用已完成或正在进行的任务。两次生成的音频样本逐点相同，长 2.685 秒。同名改文跳到第二段未误播，中文未交给 F1。未改变主 App 界面或播放路径，未上传用户正文。

| 单次测量 | 秒 | 计时终点 |
| --- | ---: | --- |
| 独立模型加载 | 0.4591 | 引擎准备完成 |
| 热模型提前准备新首句 | 0.4474 | 整句音频已在内存 |
| 准备完再点 | 0.000557 | 首次回调交付音频 |
| 新首句刚开始准备就点 | 0.4407 | 首次回调交付音频 |

最后两行是不同试次。没有计入系统播放、输出设备和真实导入界面，更不能用来推断中文、其他语言或 iPhone 的首声。第 254 轮媒体时钟与这次回调不可直接比较。测试包保留的是七句及日、西语音频，额外的首句仅做内存比较。

已校验附件 SHA-256。解压后运行 `python3 ci/voice_audit.py /path/to/r256 --mode opening`。13 项审计测试通过。七句中的 en-2.wav 原文为 “Our room number was 1301.”，自动转写为 “Our room number was 13-1.”，须回听定位。数字比对只提示风险，英文房号、年份、序数和各语言的读法仍需分开验收。保留 `release_eligible=false`。

### 第 255 轮 · 独立 Mac CPU Core ML 试验

[作业成功](https://github.com/jinzhx2026/duo-reader/actions/runs/50316765532/job/155208770376) · [原始附件](https://github.com/jinzhx2026/duo-reader/actions/runs/50316765532/artifacts/17236033906)。随机房号 2650。下载加初始化 25.68 秒，不能当成每次启动耗时。引擎就绪后，从打开 TXT 到首句生成完成约 0.477 秒，其中计算 0.450 秒。第七句仅 2.07 秒音频却计算了 10.58 秒，原因待查。日、西语各生成一句，未验收听感。

附件 SHA-256 已核对，九个 WAV 均可解码。以 10 毫秒窗口 RMS 超过 −45 dBFS 测得第一句前导约 0.58 秒，七句英文前导 0.38–0.58 秒，尾部 0.55–0.71 秒。若整句生成后直接播放，首句估计需 0.477 + 0.58 ≈ 1.06 秒，尚未计入播放设备。后续单独测首段静音处理，保留轻声、呼吸和自然句间停顿，严禁逐句硬切。复跑异常短句并记录热状态和编译开销，不推断 iPhone 表现。
