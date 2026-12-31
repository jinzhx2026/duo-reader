# 2026-12-31 第22轮｜P0、长DOCX、听读与免费云机

接续 [第21轮](20261231-afternoon-round21.md)。本轮只记录独立候选及真实已获得证据，不激活正式 App，不更改 CI。正式验证基线仍为 `1cede001a6f0767e31b81f4980e47b206ff31c60`，五正式根不变。普通27.2及Duo27.2实验不能替代正式27.3、物理反折/倒扣和完整原速光学验收。

## 1. P0 外屏字号20→22、归架冷重开：精确复现已通过，原生待跑

实际从公开Git取得固定基线，121个正规成员（39,358,216 B）逐项Git blob/字节检验，canonical SHA256 `9ac8ee279db1822b6c801a80cfa770e18ac44ebbbb77963848a8470732d28cd2`；只增加一个 XCTest 测试文件，实际正向应用、逆向移除及重新应用，122文件 canonical SHA256 `ffd2b78d88c74d13c9ad7305330a4887e3d30de5f14eb90d40cb5187cdedec99`。测试源 SHA256 `168f499a69b3f5c750bba57f1966fcedef728bc62c1ebe59fa8949e5579bab8b`。

[候选补丁](round22-review/P0/P0.review.diff)、[121文件钉住](round22-review/P0/stock-manifest.json)、[实际复现逐文件收据](round22-review/P0/local-replay-receipt.json)、[原生验收合同](round22-review/P0/README.md)。Selector `DuoReaderUITests/P0ProviderOuterFontColdTests/testClosedPage2FixedFontColdReopen`。实际触摸外屏翻到第2页、回信地址、完整同句，真实字号控制20→22、归架、真实终止→新PID/同installAt、无补翻页再读同句。五个独立主机ACK事件55秒；原片实际光学与独立设置/读进度回读分开。不能以App自报/同一installAt推断同物理数据根，若主机身份不支持则正式冷根/boot HOLD；无证据不降格。合格Swift编译器在恢复后的工作区不存在，frontend parse/Apple build/native均未执行。

## 2. 长DOCX W1：只改测试层，不是已丢失的bounded eager候选

实际重放已公开的 [warm bundle](https://github.com/jinzhx2026/duo-reader/tree/060987a34fa22a17b734d56ad5004d2b2ad13a69/ci/docx-locator-warm-experiment-draft)：121个stock输入→125输出，逆向精确。原App PersonalShelf SHA256 `40e842439c925d2b69a1b6a3574eb3bf3989591440faa463f85e2780bd1121bb` 不变。合成DOCX 834,603 B，SHA256 `f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898`；ZIP CRC正常，18段实际XML和最后脚注与测试文本精确一致（第11段862 UTF8字节，末段37字节）。

上一轮真实180°内屏已光学见第11段，但旧测试合并guard红，未到重开；0°外屏末段29实际只到约17/18，保留原有读进度0，定位失败尚未修复。W1从已验证warm测试精确独立派生，实际apply/inverse/reapply、125文件钉住仅一个test变化；不声称等同已不可取得的旧eager工作树。测试源 SHA256 `ae4e2cb594b3355c71b504111a4cca0ce7511ebb0971979b93a152e23e2f2693`。[补丁](round22-review/W1/W1.review.diff)、[清单](round22-review/W1/manifest.json)、[验收说明](round22-review/W1/README.md)。

取消两处强制orientation，读实测方向、独立provider真实物理180°、唯一真实开场入口及系统Files必要时唯一Open/打开，固定类别诊断每个视口条件。目标完整AX矩形、先前段落零正面积交叠、精确标签、已验证的窄数值舍入界限、55秒定位/60秒暖恢复及归架前后不补滑均保持。必须另以原片确认完整首行及无前段残字、完整内屏、两进度键与原件字节。W1既不解决末段短脚注自然夹紧，也不是冷恢复/Apple实际通过；eager独立 [Linux admission-only 14项](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52966743144) 不证明实际SwiftUI。末段须真实测量布局/动态页尾，再独立冷验收，禁止放宽现有判据。

## 3. 听读独立原片复核：音轨活动部分通过，语义与设置中断待验

实际重新验证既有 V5 外屏27.2原片26,001,896 B，SHA256 `5e502706d3f0ebd2c6d2fb92b441b21eaa67006a5c4934e1eedc2f15fc2fc2f2`，完整FFmpeg AV decode rc0，H264 1330帧、AAC mono 48k 3760帧，最大视频PTS间隔0.400s。实际诊断器 `PARTIAL_ACTIVITY_ONLY` rc2，基线0%活动、首次播放89.47%（p95 −14.96dBFS）、暂停0%、恢复播放81.13%（p95 −16.36dBFS）、自然结束0%；43–74s实际光学播放/暂停/恢复/自然完成后回到原书第2页回信地址。已完成播放后打开设置不能证明播放中设置空转停止；settings_stop NOT_TESTED，语音内容/语义并未独立验证。自测7个合成对抗用例实际通过，含非语音噪声可满足活动模式但语义仍NOT_VERIFIED。原片和真实收据不公开。

[音频诊断工具及验收](round22-review/audio/README.md)、[检查器](round22-review/audio/check_audio.py)、[合成窗口模板](round22-review/audio/receipt.example.json)、[7项合成自测](round22-review/audio/self_test.py)。原速未剪辑视频、音轨实际活动、可闻且正确的语音、真实动作来源、跨折叠保持均为不同证据门槛。工具不声称模拟器认证或自动识别语义。

## 4. 免费云Mac，独立线路不停止

新标准GitHub Mac预检独立 [run 52976194615](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52976194615)、job164023939070，21:50 QUEUED，21:54:54.810 CST实际分配 `ALLOCATED os_major=27 arch=arm64`（2026-12-31T13:54:54.810220Z），13:54:54.826336Z `ROOT METADATA_OBSERVED`，13:54:54.848851Z `APPLICATIONS GROUP_WRITE_HOLD`，终态success仅表示受控metadata探针完成；CI提交前缀c1f86ca。官方同一runner镜像20261216.0451.1、macOS27.0.1 26A434、westus MacCloud。未执行Xcode、SDK、App或原生测试；同镜像下次不早于23:54:55 CST，无独立新官方证据则23:56续查。CircleCI原27.3镜像仍为已知旧线路，不当作新保护条件；Depot新候选官方Xcode27.3/27.2、7天无卡试用，但须人类注册、同上游镜像保护及实际免费余额待验；VibeView普通27.2/Duo27.1需人类注册、MP4设备流无声、折叠分段，只能辅助不得替代正式原片。Limrun剩23免费额度，停止使用、现金0、overage OFF，不自动续费。不新增账号/云机申请或改变权限。

后续优先：获准真实免费Apple机器后，P0、Clean2 EPUB、W1、既有TXT/短DOCX入口和听书中断独立分批；先确认真实源与原件、目录、读进度和物理姿态，逐项真实原片回看。正式App当前仍只四种导入格式；辅助格式与V5干净候选仍按此前门槛独立验证，不能以源复现或测试脚本代替正式功能。
