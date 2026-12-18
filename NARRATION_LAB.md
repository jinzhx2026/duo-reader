# 多语言听读实验 · 2026-12-18

[新书朗读调研与性能复核](READER_TTS_RESEARCH.md) · 包含微信读书的预取策略、Readium 和 Readest 等阅读器源码、当前 Swift 原型的实测与限制。

[设备差异与真机复测](DEVICE_VOICE_TESTS.md) · 固定输入对照、播放器时钟和单独的真机工程。

## 导入即听的音质目标与实测方法

用户已认可《迟到的信》中文 B 整本录音和多语种试听。新书无需手工生成录音包。把点听书到实际出声的时间、长听不断流、听感相当分开验收。单有系统朗读回调不能算音质通过。

### iPhone 系统朗读

导入页直接按正文合成，不上传书籍，不匹配预录片段。启动即预热系统合成器，提前查询普通话并缓存 [可用音色](https://developer.apple.com/documentation/avfaudio/avspeechsynthesisvoice/speechvoices%28%29)。按地区和语言匹配，在匹配范围内优先选 [较高质量](https://developer.apple.com/documentation/avfaudio/avspeechsynthesisvoicequality)。用户已选的中文音色优先。能选择的声音取决于设备，不能保证已安装优质版。[WWDC20](https://developer.apple.com/videos/play/wwdc2020/10022/) 说明系统朗读接口不直接提供 Siri 声音。

第 238 轮模拟器重试后选中标准 Tingting，详见 [交接](HANDOFF.md)。预热不保证系统已载入实际推理所需资源。尚未将下列两种模型接到 App 的导入入口。优先在真机用同一段新正文测冷启动和预热效果，保留真实出声录音并进行听感对照。

### 技术选择

1. 中文优先复现 [Qwen3-TTS 1.7B CustomVoice](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice) 的 Serena 与 ci/narrate.py 中的 B 版语气指令。模型和指令相同仍会受流式分块、量化、随机性影响，应与保留的整页录音做等响度盲听。不要用 0.6B 的数字推算 1.7B 的实机表现。[论文](https://arxiv.org/html/2601.15621v1) 的 101 毫秒是 1.7B 最低首包时间。第三方 [iPhone 16 Pro Max 量化测试](https://huggingface.co/RumiLabs/Qwen3-TTS-12Hz-1.7B-CustomVoice-MLX-4bit/blob/main/README.md) 使用模型交换和预缓冲，约 8 秒语音起声约需 4.1–4.4 秒，每秒计算仅得到约 0.73–0.87 秒音频。运行环境不同，不外推至本机。
2. 需要稳定低延迟时优先试验 [vLLM-Omni 的同款流式模型](https://github.com/vllm-project/vllm-omni/blob/main/recipes/Qwen/Qwen3-TTS.md)。让模型常驻，首个完整意群立即进入合成，同音色边播边准备后文。只在用户明确启用在线朗读后才可发送所需片段。当前 App 不连接服务器。离线模式须明确显示所用引擎，播放中不擅自换声线。
3. 外语优先试验 [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) 的 F1 和 10 步，已有 [Swift iOS 实现](https://github.com/onethreeeseven/supertonic.swift) 可对照。31 个标注语言中没有普通话。先测已有十种样音，其他语种逐一测。分发前核查 [OpenRAIL-M 第 4、5 条](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE) 的告知、协议和使用限制。本轮未分发模型权重。
4. 参考 [Readium TTSEngine](https://readium.org/swift-toolkit/latest/documentation/readiumnavigator/ttsengine/) 的分层，把书籍位置、语言、读法和播放进度与具体发声引擎分离。按书籍版本、位置、实际读法、引擎版本、声音、提示和采样配置缓存。跳段后废弃旧请求，暂停时保持书中位置。

### 可复现实验

- 同机运行 1.7B CustomVoice 服务时使用 `python ci/stream_probe.py trial01 --port 8091`。仅请求回环地址上预先启动的服务，仅发送内置示例第一页。需验证服务输出是 24 kHz、单声道、有符号 16 位小端 PCM。保存 WAV 和到达记录。以 120、250、500、1000、2000 毫秒缓存估算欠载次数和总时长，估算没有包括手机解码、扬声器或网络开销。先用原录音回放检查过接收和分析程序，尚无 GPU 实测。
- 每台真机分别测冷启动、热启动、已缓存、离线、弱网、耳机切换与连续 30 分钟，记录首个非静音样本、真实外录起声、卡顿、内存和温升。建议起始目标为热启动点按后 1 秒内可听、正常条件下连续半小时无断音，需实测再定。首次下载模型计入首次体验，不能藏在热启动数据里。
- 用同一段原文随机排序对听，检查中文人名、多音字、句中重音和段尾收束，日语日期、英文缩写、混排切换，以及 10 分钟后的节奏。先与固定参照对比，再由母语者验听新段落。拒绝遗漏、重复、吞首字和突兀换声。

## 第 232 轮 · 新书音频生成

[工作流](https://github.com/jinzhx2026/duo-reader/actions/runs/50234168769) 用原创新文 ci/mixed.json 实际合成中文、英文、日文、中文四段。下载 [原始 M4A 和定位清单](https://github.com/jinzhx2026/duo-reader/actions/runs/50234168769/artifacts/17199770343)。章节起点为 0、19.17、26.10、31.63 秒，约 43.48 秒，全段解码都有信号。声音来自电脑端，不能据此确认手机端起声或日语日期正确。复现标记 `[narrator-lab] [mixed-book]`。

### 本地多语种有声书工具

电脑端 Python 工具。将 UTF-8 文本或逐段标注的 JSON 制作为可按段跳转的 M4A。生成的 M4A 和定位清单可独立使用。当前 iOS 应用还不能导入这套通用清单。

### 运行

在包含 narrate.py 的目录执行，仓库中是 ci 目录。需要 Python 3.11、FFmpeg 和 ffprobe。建议新建虚拟环境，在外部工作目录存放书稿、输出和缓存。以下示例适用于 Linux CPU 环境。

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install numpy
python test_narrate.py
python narrate.py mixed.json train.m4a --plan
python -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install qwen-tts==0.1.1 supertonic==1.3.1
python narrate.py mixed.json train.m4a
python narrate.py book.txt book.m4a --lang zh-Hans
```

纯外语可只安装 numpy 和 supertonic，纯中文可省略 supertonic。首次使用会联网下载模型，中文模型较大。脚本只在本机推理，无书稿上传步骤。不要把个人书稿、缓存或产物放入公开仓库或提交到 CI。使用前请核对模型及内容的许可范围。

### 如何控制读法

- TXT 每个非空行作为一段，必须指定默认语言。JSON 是数组，参见 mixed.json。每段的 lang 优先于默认语言。zh 使用普通话 Serena，en、ja、es、ar、fr、ko、hi、de、pt、ru 使用 Supertonic F1。地区标签会保留，选声只按主语言，无法保证特定地区口音。粤语不在此清单中。
- text 是原文。可选的 spoken 是这一段实际送入模型的完整读法，可局部处理日期、缩写、人名和多音字。留空会报错。不同语言请分段标注，脚本不翻译，也不从文字猜语言。
- 超长段先寻找句末，再找逗号等停顿或空白。中文和日文每次最多 100 个代码点，其他语言 220。无法安全切开的长串和过长的自定义读法需自行分段。缩写、引号和诗歌等特殊排版需核对。段间加 450 毫秒，同段拆分处加 120 毫秒，原录音自身的静音也会保留。
- 默认缓存位于输出目录的 .narration-cache，使用 --cache 指定其他位置。语种、朗读文本、声音设置相同会复用录音。换模型版本、重新试读或缓存损坏时请指定新缓存。缓存含可听原文，定位清单含明文，注意保管。
- 同名输出会被替换。*.cues.json 的 paragraph 从 1 开始，offset 是相对于原段开头的 UTF-16 偏移量。start 和 end 是 24000 Hz 采样点，除以 rate 得到秒。时间点来自真实音频长度，仅定位到合成段。拼接前每段使用固定增益，未做句内压缩。导出后完整解码并复核章节数量、起点和总时长。技术检查无法判定发音和语义是否正确。

## 第 229 轮接入范围

- `ParallelReadings.plist` 包含开篇的 13 段 AAC 录音、显示文本及第二句的时间点。外语版按同一情境改写，不作逐字译文。未打包模型权重，也没有把其他章节自动改成新声线。
- 解压 #226、#227 原始录音到 takes 和 world 后执行 `python3 ci/pack_parallel.py takes world DuoReader/ParallelReadings.plist`，需要 FFmpeg。相同运行环境中复建结果与已提交资源逐字节一致。时间点由原录音的停顿确定，更换录音时须重新核对，不能只按文本长度推算。
- 播放按整段进行，切换声线或语言从新录音开头待播。初始共读选择为 A，主阅读器设置独立。系统朗读在后台按页推断语言；置信度低于 0.55 或无法识别时仍沿用中文路径。非中文匹配不到声音会提示。未实现书内混排逐段识别、任意文本实时神经合成或跨次打开共读页保存位置。

## 第 226–228 轮实验

以下实验仅用固定样文与预设音色，未将模型放入 iOS 包，未改变阅读器或默认语音。无界面改动。不能用此结果替代连续录屏与真机听验。

## 可复现的实验

- [#226](https://github.com/jinzhx2026/duo-reader/actions/runs/50201525671) 用 `[narrator-lab] [expressive]` 运行 ci/expressive_lab.py。Qwen3-TTS-12Hz-1.7B-CustomVoice 版本 0c0e3051f131929182e2c023b9537f8b1c68adfe。三段同时在 CPU 合成用时约 230 秒，只代表本次 CI 主机。Serena 默认 10.08 秒、Serena 提示 11.68 秒、Uncle_Fu 提示 13.76 秒。前两段比较同一声音的两次生成，随机采样也会影响结果。重点听「一圈一圈」「林晚舟」「栈桥尽头」「迟到了三年的信」。第二段约 8.16 秒起有约 0.95 秒低电平，需听辨是否过度停顿。
- [#227](https://github.com/jinzhx2026/duo-reader/actions/runs/50202279736) 用 `[narrator-lab] [polyglot]` 运行 ci/multilingual_lab.py。Supertonic 3 的 F1 以同一情景试读英、日、西、阿、法、韩、印地、德、葡、俄语。附英文缩写、日文日期及量词的原文与口语化对照。英文改写包含语措变化，不能据此单独归因。未评估未抽测的语种。
- [#228](https://github.com/jinzhx2026/duo-reader/actions/runs/50202596595) 用 `[audition-check] 50201525671 50202279736`，参数是上面两轮 Actions 运行 ID，依赖尚未过期的录音产物。ci/audition_transcript.py 给 Whisper small 指定语言，识别时不提供原文。共 17 段。标点、大小写和空格归一后，英、西、法、葡、俄五段正文与识别一致。中文有同音字和繁简差异。日文原文「4月1日」被识别为「4月4日」，指定「しがつついたち」后识别为「4月1日」。另查韩语 항구、德语 Stegs、阿语 الميناء、印地语整段。识别差异只用于定位疑点，需母语者听辨，不计为合成错误率或自然度评分。

## 应用接入建议

1. 原文和朗读文本分离。保留原书 UTF-16 范围，日期展开、缩写、同形异音词均映射回原范围。优先本书指定读法，随后用出版物标注、按语言的词典与上下文规则，歧义时保留原文。例句和词典不可跨语言全局替换。
2. 采用 BCP 47，按手动选择、局部语言标签、书籍语言、段落识别的顺序。标签冲突或低置信度时允许更正。短人名沿用段落语音。中英混排先试同一多语音色，必要时在自然边界切换。不要仅凭汉字推断为中文。
3. LampSettings 的候选仅含 zh/yue，ReadingLamp 已增加按页识别，手动选声仍需扩展。接入时按语言保存声音，候选不足时优先同语种的系统声音，再提示下载或选择。保留原有语言偏好。禁止默默用中文读外文。未获同意不发送用户书稿。
4. 合成以完整意群为单位，保留段内轻重，不固定逐句增益。对齐置信度不足时只高亮段落，不根据字数伪造时间。测试原文跳句、改读法、跨屏暂停、变速和恢复点。真机测首音延迟、内存、发热与离线能力。应用接入前对许可和分发条件单独复核。

## 对照项目

- [Readium](https://readium.org/swift-toolkit/latest/documentation/readiumnavigator/ttsutterance/voiceorlanguage/) 按朗读单元指定声音或语言。
- [calibre](https://manual.calibre-ebook.com/viewer.html) 提供 Piper 与系统引擎选择，区分词或句高亮。
- [NaturalReader](https://help.naturalreaders.com/en/articles/11511510-voice-and-playback-settings-personal-version) 允许用户修正专名与缩写。
- [Apple IPA](https://developer.apple.com/documentation/avfaudio/avspeechsynthesisipanotationattribute) 可为专名标注发音，逐音色验证。
- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) 与 [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) 语种不同，后者公开列表无中文。
