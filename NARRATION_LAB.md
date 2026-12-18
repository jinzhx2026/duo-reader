# 多语言听读实验 · 2026-12-18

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
