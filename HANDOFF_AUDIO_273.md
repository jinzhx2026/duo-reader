## A04 / C02 C03 C06 · 独立音频候选
从514d0d3隔离，三文件与旧基线逐一一致后引入6862a35候选，a1311ab 暂存，806dbd0 [Duo 27.3 51281150776](https://github.com/jinzhx2026/duo-reader/actions/runs/51281150776/job/158408881564) 首次分配。无注入候选编译、同机临时副本 A04_TRACE 自编 EPUB 第三段正式听书和关闭返回原段通过。未使用 Files。未接入验证分支。
单调毫秒。s1预热 discovery 278.436、枚举45.772，catalog 454.914。点击9697.700，s5 discovery 3.121、枚举45.019，catalog 10419.049。g9 request 10827.261，自动普通话 ranked，standard 提交10875.653（点击后1177.953），didStart 12979.719（3282.019），首range 14778.232（5080.532），cancel 24916.290，close 24984.568。此次未见288秒阻塞。synth 是对象初始化，未测 PCM、播放器时钟、外录首声或质量。[原片与摘要](https://github.com/jinzhx2026/duo-reader/actions/runs/51281150776/artifacts/17642419538) 录制门槛通过，未复核样本及人工全片。下一项同进程关闭再进热启动对照，独立请求代次，实际听感、物理音量、耳机及中断留真机。

## C 系统取消 · codex/audio-cancel-273
903b22f 首入/热重入已验 51288751640 与 51293748416，不重跑。ce0d36ac 两块 patch 各唯一匹配，52221511212 纯 Swift。ce7db1a 夹具在真实首个 range 后调用同一系统合成器 stopSpeaking(.immediate)，保留有效应用请求，不伪造 delegate。不是自然来电。
1f77ec0 [52257950005](https://github.com/jinzhx2026/duo-reader/actions/runs/52257950005/job/161604515658) 同机Duo Xcode/SDK/boot 27.3 24C64，无注入编译成功。s5 g9 standard 15925.621ms range，15925.683 stopAccepted，16167.367 didCancel，16167.594 finished 正常完成分支仍消费。reset=false stuck=false，未复现播放按钮卡死，复现取消被当完成。关闭返回原段，L57红。[原片](https://github.com/jinzhx2026/duo-reader/actions/runs/52257950005/artifacts/18036047070) 未全片人工复看。候选只消费当前身份一次，验证须真实 didCancel 后恢复提示、明确点播放、新代提交与范围、无旧代完成。未测声学首声、PCM、系统来电、真机。

## 恢复检查点 · codex/audio-cancel-273
父音频分支 903b22fd21a9b933799d5f2bd14d383020824c52 未改。363e80dce4820013c62df0cd2862a12f8fae3455 的 ReadingLamp.swift 与将 ce0d36ac7a5403e665611863639d7caf92d18bfb 两个唯一上下文补丁应用到该父版本后的内容逐字一致。只有当前 utterance 可在串行队列取走一次 reply。显式停止仍先清身份。正常结束逻辑不改。
272e4401153f97da3473d39dc523faac1070f85e · [Linux 52284607566](https://github.com/jinzhx2026/duo-reader/actions/runs/52284607566/job/161692895191) 已通过。python3 -B ci/check_cancel_trace.py 对真实首轮失败标记和9个合成反例拒绝，合成手动恢复通过，检查注入点唯一。仅元数据和源码，不是 SwiftUI/系统声学验证。
11:23 UTC 52282907017 与52284391568 占用两条 Mac 路线，不堆投。恢复时仅在有空位时更新本支 .github/workflows/audio-integrated-273.yml 的基线名称及产物名，先 Duo 27.3 24C64，保留真实第三段、首 range 后 stopSpeaking、didCancel、显式 retryTap、新代提交和关闭原段。通过后手机对照。仍为固定中文合成 EPUB，未测多语言；质量字段只表明系统提交档位。未经实测不接入。不要将旧 51288751640/51293748416 配对或 52221511212 纯 Swift 当作修复后通过。

## 修复后 Duo · 严格作业仍红
d9e0620ce3c49530fe31277cc203f951fdd46176 只改工作流名称和产物，产品仍363e80d。[52285836507 attempt 1 job 161697000586](https://github.com/jinzhx2026/duo-reader/actions/runs/52285836507/job/161697000586) 首次获机，同机Xcode/SDK/runtime 27.3 24C64，未注入编译通过。第三段 g9 18454.617ms range，18455.078 stopAccepted，19207.696 didCancel，19209.993 reset，19212.823 cancel。UI reset=true stuck=false。31602.293 retryTap，g11 31925.785 request，31947.622 submitted，32438.200 didStart，32550.501 range。两次均standard，未见旧代finished。
g11 44844.870 cancel、44846.934 close、44906.916 didCancel。末次是关闭后59.982ms真实系统回调，未再产生reset或完成。原日志标记回放：全局 ids("didCancel")==[first] 与全程顺序两项不符；截至close的前缀满足，两代及质量相同、手动重试、无超时检查符合。原始记录未修改。日志不足以排除其他独立失败，不能判作业通过。[原片与摘要18046697746](https://github.com/jinzhx2026/duo-reader/actions/runs/52285836507/artifacts/18046697746) 未人工完整复看。未测声学首声、自然来电、PCM或真机音质。
下一步另批按请求与关闭边界验证原始记录，显式保留并限制取消后第二代系统回调，拒绝旧代迟到消费、重复、自动重播。保留红对照。此轮限改工作流标识，未改检查器、未重跑、未派手机，未集成。

## 关闭后回调检查
7cce3291269486614a8e2ecc476add03fa2fef17 [Linux 52290166673](https://github.com/jinzhx2026/duo-reader/actions/runs/52290166673/job/161711519814) 通过。stopForExit 撤销 transfer.resume，voice.stop 先取消当前请求，speaker.stop 串行清 current/reply 再 stopSpeaking。delegate 原始通知与 LampSpeechTerminal.take 通过身份检查后的消费不同。仅允许第二代已明确 cancel、close 后同 speaker/generation 单个 didCancel，测试上限1秒，不准其他尾事件。52257950005 红对照、合成正例与错代、重复、无关闭、过早/超时、迟到完成等反例已跑。原始 18046697746 下载直读，39 个 mark 通过新规则，原作业不改判。未剪原片42847617字节、177.158s、1023样本，录制176.90s、停止时存活退出0。旧日志没有独立 XCTest 退出码，不据此推断完整通过；未人工全片复看。实际修复产品未改。

## Duo 27.3 取消恢复绿色
13cb15656d142db4ea17489c8bc79e1e226bb157 [52291341672 / attempt 2 / 161723876345](https://github.com/jinzhx2026/duo-reader/actions/runs/52291341672/job/161723876345) 全部通过。首次161715390896零步骤未分配取消。保留52257950005取消误完成与52285836507全局唯一回调误判两次红。Xcode/SDK/Duo boot 27.3 24C64，未注入编译通过。正式自编EPUB第三段系统合成，s5 g9 standard 首range 13936.606ms，stopAccepted 13936.730，didCancel 14117.048，reset 14118.338，cancel 14119.638。UI reset=true stuck=false。retryTap 21795.772 后 g11 request 21814.333，standard submit 21883.484，didStart 22094.595，range 22446.806，cancel 32638.751，close 32641.618，didCancel 32676.807，仅关闭后35.189ms的系统通知。无旧代完成或自动重播，返回原段，XCTest exit 0，检查器和录制通过。
[原片18052115647](https://github.com/jinzhx2026/duo-reader/actions/runs/52291341672/artifacts/18052115647) 独立复核986帧解码，PTS无倒序，关键画面有证据，无音轨。非全片人工验收，非扬声器首声或真实来电。下一步iPhone17同版对照，不整支合并。

## iPhone 17 27.3 同版绿色及独立声学边界
0a5981b6c92435c82b3a9b9c23109b16ddfe37df [52333330849 attempt 1 job 161857718717](https://github.com/jinzhx2026/duo-reader/actions/runs/52333330849/job/161857718717) 11步全绿。相对35d0ac9仅工作流切手机与只读解码，产品仍363e80d。同机 Xcode/SDK/boot 27.3 24C64，未注入产品编译成功。与Duo同自编中文 EPUB 第三段，同系统参数，自动选择实际提交 standard。g9 首range 14912.934ms、stopAccepted 14913.023、didCancel 15123.827、reset 15124.150、主动失效 15124.674；retryTap 22814.455 后 g11 request 22837.019、submit 22852.999、didStart 23201.669、range 23509.285。g11 cancel 33925.986、close 33931.152、didCancel 33962.256，关闭后31.104ms通知，无额外消费。XCTest exit 0，reset=true stuck=false，手动恢复和返回原段、录制及独立解码均通过。原受控取消是系统合成器 stopSpeaking，不是自然来电。
[手机未剪原片18067079522](https://github.com/jinzhx2026/duo-reader/actions/runs/52333330849/artifacts/18067079522) AVAssetReader解码984帧，PTS非递减，最后226.875s，时长227.477s，最大间隔60.07s，音轨0。未全片人工复看，不能保证每段活动连续。Duo与手机两片均无音轨，现有环境无已连接27.3物理设备及同步外录，ACOUSTIC_FIRST_SOUND=UNMEASURED。回调只反映系统事件，不能当作PCM、扬声器或音质。
下一步按 DEVICE_VOICE_TESTS.md 执行独立验收。Duo优先，手机对照，固定导入文本、语言、音色、语速、系统媒体音量与输出路径，记录资源是否下载。已装资源后分别外录冷启动首次点击与同进程重入，保留触控和扬声器同一时基的原片，实测首个非静音语音，逐次对照1秒目标。中文B、多语言F1逐语种同文等响盲听，连续30分钟另验。缺真机、外录或听评时保持未验。未修改正式验证分支，不能整支合并；独立正式基线上的两块最小变更仍需完整集成验证。
