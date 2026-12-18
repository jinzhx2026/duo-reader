# 用户导入新书后，怎样验收首声时间和连续播放

## 验收口径

目前不接受把模拟器成绩按倍率换算成 iPhone 成绩。[Apple 的运行说明](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices)指出，模拟器在 Mac 上运行，无法复现真机性能。宿主机负载、CPU、调度和音频设备可能影响测试。真机存在内存、低电量模式、发热和计算单元差异。没有配对测量，就无法给出影响方向或百分比。

沿用先前的 1 秒首声目标，按从严原则分别测量已安装资源时的冷、热启动。计时从点听书至实际非静音出声。首次安装下载、初次载入和已缓存再读分别记录。连续 30 分钟没有缓冲断音，中文 B 与多语言 F1 同文等响度盲听达标，才考虑替换默认引擎。不同语种单列，不能用均值掩盖失败。仅有模拟器回调、播放器时钟、音频文件或自动转写时，真机整体验收保持未通过。

## 已有证据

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
