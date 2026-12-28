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
