# 知树阅读 · 2026-12-25 接续方案

## 2026-12-31 16:56（UTC+8）· 起止微动与原片核对

产品五根仍为 1cede001，验证分支 `codex/shelf-atlas-273`。[ff57decc](https://github.com/jinzhx2026/duo-reader/commit/ff57deccf07215619f68316ba8566d939e6a21ad) 缩小了翻页起步与落页的采样间隔。[独立 CI 611d8988 / 作业 52935013977](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52935013977/job/163886894393) 16:55:17 结束，Linux Swift 6.4.3 实测原产品拖动 2.8 pt 时误差 2.63290 pt。修正副本通过原 testCurl、480 姿态及 2160 个起止和跨轴样本，触点误差要求 <0.25 pt。23076 个双精度模型样本最大 0.00422 pt，仅为模型结果。未改产品或实视纸张动画。

- [折展取证](../../ci/duo-fold-review/README.md) 核对同设备和测试 UUID、20 个标记、两屏就绪、五个窗口的回执与七个原片摘要。新增标记重放、错误就绪、串批、覆盖等拒绝检查。尚待真实设备时钟、simctl 就绪文本、同时录两屏、解码和片间同步验证。
- [普通机原片](../../ci/phone-reading-review/README.md) 增加局部缺字和 3 秒内漂移检查。K 原片 154 帧重排 4→5→5→5 行，L 的 141 帧仍仅 79.588389s 一帧符合目标，未到归架，尚无新 L2 真片。本地 60 项检查通过（折展 35、原片 12、EPUB 13）。
- [上次云 Mac](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52922391707/job/163845378499) 仍为 /Applications GROUP_WRITE_HOLD。独立标准免费云 Mac 申请继续，先核对同类作业，Linux 结果不重置 Mac 获机间隔。合格宿主先验 20→22 同句、真折展及归架冷重开，动画依现有要求用未剪原片判断。

## 2026-12-31 16:49（UTC+8）· 三模块并行验证，原生 Duo 仍待验

唯一产品验证分支 `codex/shelf-atlas-273`，五根仍为 1cede001。独立测试候选 [7f5426f3](https://github.com/jinzhx2026/duo-reader/commit/7f5426f349f5f5bbb0e1d28dc44f979191b33129)。[公有标准 Mac 52922391707](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52922391707/job/163845378499) 实际获机 runner 1000001992，macOS 27.0.1 / 26A434、xcode-27-arm64 20261216.0451.1，15:18:48 预检结束，/Applications GROUP_WRITE_HOLD。未进入 Xcode、App 或模拟器。独立免费 Mac 申请与只读简报分开，核实最近同类实际申请时间和队列后再申请，避免重复占机。

- [Swift 作业 52933900693](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52933900693/job/163883161387)（独立 CI aee0c9d3）16:46:52 完成。Linux Swift 6.4.3 实测原版偏心书脊 951/470 pt 半程触点误差 5.4999935 pt。[几何补丁](../../ci/paper-motion-review/README.md) 在隔离副本编译，原 testCurl 和额外 480 个姿态通过，新增阈值 <0.25 pt。未应用到产品，开书、纸厚、翻页起止与跨轴速度视觉未确认。
- [原生折展联测](../../ci/duo-fold-review/README.md) 串联 20→22、展开、折回、归架与新进程同句同字号。新增双路录屏适配候选，折展须两路都就绪，五组窗口共七份原片。联测模板及 [EPUB 第8段](../../ci/epub8-phone-position/README.md) 的定位函数片段仅通过 Swift 语法解析。EPUB 整体候选摘要 5692b28e… 替代 5af15f11…，首段就绪后标定、重开 3 秒首尾同位置。此前 L2 a2f18b64… 单列，勿重复调度。
- 37 项本地检查通过（折展标记 7、录制控制 9、EPUB 13、既有原片复核工具 8）。下一步在合格 Mac 上先做 Apple 编译和真实双屏录制能力验证，再核对同句、PID、同安装物理根与原片。缺新原生运行或原片，不能提高正式验收计数。

## 2026-12-31 15:15（UTC+8）· EPUB 第8段独立定位候选，待 Apple 验证

[普通机测试源码及复现说明](../../ci/epub8-phone-position/README.md) 从固定 e5264ec1… 生成 5af15f11…，与早期 L2 a2f18b64… 分开标识。归架前按实测段落位置双向纠偏、稳定复读，四处共用判据加强为整段框可见，归架及重开操作未改、禁止补滑。9 项本地几何模型及源码检查通过，尚未 Apple 编译、未运行新 XCTest、未取得新原片。先核实已有 L2 证据再选一份候选，避免重复占机。产品 1cede001、正式保护和唯一分支不变。

## 2026-12-31 15:09（UTC+8）· 普通 iPhone 16 Pro / iOS 27.2 原片独立复核

产品 1cede001 五根未改，K 测试补丁 f1dd7bbb。见[离线复核与复现方法](../../ci/phone-reading-review/README.md)。K 第2页字号20→22、暖重开、冷重开四段原片共154帧，正文4→5→5→5行，22号文字区域最低交并比99.39%以上。同句已实视，物理数据根未独立证实。L 归架前78.08–83.5秒141帧仅79.588389秒一帧符合第8段完整顶部匹配，未稳定，未到重开。优先核对 L2 归架前和重开后无补滑的原片，尚无新结果。离线单测8项通过，未新编译或运行 Apple 测试。

[52895988284](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52895988284/job/163759165882) 已于11:49结束，实际获机、预检作业成功，/Applications GROUP_WRITE_HOLD，未进入 Xcode 或 Duo。正式 Duo 27.3 验收与分支不变。

## 更新 · 2026-12-31 11:44（UTC+8）· L/M实际结果与临时云资源清理

- L actual `EPUBRootTests/testExportEPUBFirstReadable8AndReopen` 真红 rc65 / 118.950s，L14 epub8-target 未成立，发生在归架/marker前，恢复环节未达，不能认定恢复故障。原片58,885,020B，SHA256 a46ce17ee967303a61149343655da94ba428df22a7bccd4de92621254db90a6c；H264 1206×2622、138.196667s/2634帧、strict PTS/DTS、maxgap0.433922s、native完整AV解码rc0。实视实际Save/Files唯一PocketOrbit→馆藏潮汐回声，row1→粗拖row4/7→第8段短暂到顶但首行截断，后滑过至10/11、重复向上到底；没有目标稳定/归架/重开。独立实际App目录1条、原始 .epub 5481B SHA256 c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a 与fixture一致。L2 test-only仅归架前有界小幅双向测量反馈，firstReadable8严格判据不变、禁止归架后补滑，候选 SHA256 a2f18b64f6b7f5f65752af2c63ff69761338b0fda6af2ce58111fa993c14472e，公开stock121+新增测试、精确逆向，尚未Apple编译或执行。
- M 实际 stock `ReaderControlsTests/testControlsChangeReadingState` 1 PASS / 52.578s / rc0。原片23,673,542B，SHA256 33fa394d39de9b5ac50f213f23e0c106f348a4e7730d9c29f577305514c3b4a7；H264 1206×2622、66.993333s/717帧、strict PTS/DTS、maxgap0.571978s、完整AV解码rc0、AAC安静。实视p1→3、字号20→22、mint、亮度100→73、进度预览→实际p1→p3、实际合书书封；最终书架稳定仅XCTest、无完整光学证据。非Duo或全时控件遮挡/纸弧度验收。

L实际终止Xcode7m52s/iOS7m07s，M Xcode3m41s/iOS3m00s；本批A–M实际确认无活动实例，两临时create-only密钥均撤销、实际无keys，最终免费余额1714（1979→1714），现金$0、overage OFF、无账单。原始私有原片已交付，不公开私密路径、实例标识、媒体或秘密。标准GitHub 11:43独立路线正在执行，11:45安排L2与普通笔记两个独立免费验证，不改变正式代码或保护。复现包：[E/H/K test-only补丁与J/K实际记录](limrun/README.md)（固定提交 f1dd7bbb），非正式激活，五根不变。

## 更新 · 2026-12-31 11:31（UTC+8）· I2真实短DOCX闭环，J PDF/K普通机冷字号并行

- I1取回原片2,060,964B，SHA256 729057a227ea17058d68ea5c8969669dfbb194c3b08def657776c5612b5d7556；108.893333s/765帧 strict PTS、maxgap0.297945s、完整AV解码rc0，AAC近静音；实视Harbor DOCX Save→saved，未导入（02-import.start后ACK push非零，未发假ACK）。
- I2 fresh iPhone16 Pro/iOS27.2，实际1 PASS/185.086s/rc0，四个真实marker ACK 21.04/13.12/16.8/12.89s，单一未剪原片。52,003,110B，SHA256 39d11b9cc0be84067ae1eb2773386c8ebce499eabf66323c83031d619c8f6aae；H264 1206×2622、203.201667s/2733帧严格PTS/DTS、maxgap0.533322s、完整AV解码rc0、AAC近静音−91dB。实视On My iPhone唯一Harbor约34KB，一勾Open、馆藏0→1、全部11段含标题/表格/脚注、明确「原版暂不可用」「图形仅保留在原件中」、听读入口、同进程归架重开全部11段及脚注（允许滑动，不证明长文无补滑或Word原版）。独立实际App Collection/index.json 1 volume/0 removed，id 8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2，实际原始.docx 34,090B SHA等于冻结公开fixture。I2 iOS5m31s/Xcode11m23s已停止，I1 iOS4m28s已停，私有原片已交付；不证明正式生产owner/durability。
- J PDF：stock121精确六处历史afterimage，仅加PDFRootTests source SHA130bb0d1…，公开合成HarborMixed.pdf 151,383B SHA256 a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5；实际donor+product编译rc0、精确app archive229281B SHA43fed697…、安全donor安装且不加Assets角色、实际27.2 booted，连续真实marker导入正在运行，无原生结论。
- K 普通机P0冷字号候选仅ShelfAtlasTests SHA256 586d675706cc8f57a744315db566862d4303cfd446f560f0ade1518448682cf1（stock old39e5ac0…），121文件逆向精确；testPhonePage2Font22ColdReopen复用warm路径、20→22实读值、warm/cold及原第2页无更正/真实新launch，若实际宿主不支持独立PID/同数据根读取则不得正式宣称真冷持久化。K实际新Mac已分配编译中；EPUB8独立stock121+新增测试源候选可接续，仅源码准备、无App overlay/QA。

全部普通机27.2公开实验，仍保留正式Duo27.3保护及11:43原标准路径；主交接截至008a899e，待下一批真实结果自然同步。J/K仍live，不声明最终费用；不公开私密路径/实例/原片/链接，五正式根不变。

## 更新 · 2026-12-31 11:21（UTC+8）· H跨书与G2真实TXT通过，短DOCX I实际运行中

- H F2候选 SHA256 42443fa…实际1 PASS/108.721s/rc0。原片57,647,848B，SHA256 151ff324a5013361554188fab46d4fedd71ef3870fea3ecabe97d5718e327475；124.813333s/2533帧、strict PTS/DTS、maxgap0.733423s、原时间基完整AV解码rc0、AAC近静音。实视夜行第1页→真实最近书架→文学分类→雾港第1页两原段→真实输入 A beacon 合成note并标重点→全馆灯塔1/2「mist」正确note/原句→2/2「night」正确摘句且无A note卡→单向真实跳回夜行第1页同原文。不证明双向跳转/并排/A-B独立持久化或标准Duo。H实际停止Xcode5m14s/iOS4m08s。
- G2真实TXT native test 1 PASS/148.184s/rc0，四个实际新marker ACK 24.98/14.48/15.59/11.85s，单一连续原片（不是旧双片sealed）。32,472,879B，SHA256 6105f373d9016c52913f317477f45decf365f7b498493bb2603edd1ff4f9d2f4；163.146667s/2322帧、strict PTS+DTS、maxgap0.295655s、完整AV解码rc0、AAC近静音−91dB。实视真Save→saved→馆藏0册→系统Files唯一OrbitHarbor 80B→蓝勾1 item Open→馆藏1册→两句完整原文及听读入口（未播放）。独立 actual App 同容器取证 Collection/index.json：1 volume、0 removed、id6d97c23a…精确，档名精确 d09 digest.txt；实际原件80B SHA256 6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17。tmp lifecycle markers pull rc1不可取，不虚报。G2 iOS5m32s/Xcode12m10s已全部终止，A–H均终止。11:17实际余额1860、overage OFF、$0、无账单；I已申请另计，非最终批次费用。
- I短DOCX仅公开/test-only添加DOCXRootTests SHA256 06a19dfa…，正式121文件不变；donor Harbor.docx 34,090B SHA256 8a6e7…，实际Xcode27.2 donor和product build rc0；安全donor zip131494B SHA256 f2400235f50cfc724d02407d8055eee037d7b7e2a7cb39225cc614a1bc901115 内原始夹具有效，actual ios sync安装、iPhone16Pro27.2 booted，真实record/marker运行中，尚无原生结果；不能称Word原版支持或短文暖重开非零位置恢复。

以上均非标准Duo27.3，11:20已私有交付用户H/G2两原片及余额信息；无原片、私密路径、实例或秘密公开，五正式根及门槛不变。

## 更新 · 2026-12-31 11:15（UTC+8）· E/F/G1 真实回归结果，G2/H 续跑
 
- E：C修订 testLeather SHA256 db50f8fc…实际 Apple test package build rc0，普通 iPhone16 Pro/iOS27.2 1 PASS、87.767s、rc0。原片51,063,238B，SHA256 ec6cdcc2751a4d59568ab11725d03eacc58da1040bc8a34502052d778455f212；H264 1206×2622、108.086667s/1876帧、严格PTS/DTS、maxgap0.566667s、透传完整AV解码rc0。AAC −40.2/−8.4dB、约1.1s非静音，内容/可闻首声未证。实视78–82s知识星图 scope『我的藏书·已翻阅2页』，主题索引北极星/星轨/星光/灯塔，选北极星；87s系统Home→重启→同夜行第7页原段黄底下划线/已标为重点。新进程操作可见，但无独立PID/同物理数据根严格取证，不能正式确认冷持久化。E已停止 Xcode4m59s/iOS4m38s。
- F：test-only 2baa5f…实际build rc0，普通iPhone27.2 FAIL、97.641s/rc65、L78 stable literature condition。原片42,989,959B，SHA256 6324b2b883fe2ebecf4c9e39444dd5322492a68871cf4cec2fe75e424d3acd60；113.246667s/2698帧，严格PTS/DTS、maxgap0.8s、完整AV通过、AAC近静音−91dB。光学最初真实天文青色选中，归架后最近书架四类均未选中；源码 stopRotation section=nil，错误先验 astronomy value=已到馆 使F未达跨书。F2仅撤此错误先验，保留其余真实断言；test-only SHA256 42443fa59d295112daad5f7b2a657aa50772a226b8739e49b547e09794282910 已实际Apple编译rc0，H实际iPhone27.2续跑中，未确认结果。F实际停止 Xcode4m22s/iOS3m45s。
- G1：公开合成TXT donor、product实际 Xcode27.2 build 均rc0；实际 donor plist bundle com.jin.orbitcourier、zip 101666B/SHA256 3d2cd7f…安全解包后 scoped lim ios sync安装，不加Asset Storage角色。实际 Runner com.jin.duoreader.uitests.xctrunner Documents唯一真实UUID目录，01-export.start→录屏开始ACK→真实Save回调end；第一次stop/下载未在55s内成功，未发假ACK，actual D09Recorder Code1 red 93.953s/rc65。之后取回01-export原片1,064,463B，SHA256 f6b6bc6d9f0ab55fd97eac27cf11a033c79dff7ad211bcadccdb16dc1f9c2dc1；H264 1206×2622、68.823333s/492帧、严格PTS/maxgap0.272867s、完整解码rc0、AAC近静音；实视On My iPhone空目录、OrbitHarbor Save→saved。无80B独立目录读回、未达导入，不能当真Files通过。G1 iOS已停5m42s，复用Xcode；G2新iOS实际27.2及全新UUID，donor再安装成功，单一原始连续录屏覆盖整个导出+导入、真实四阶段marker+ACK，终端后stop+decode，不声称旧双片sealed，实际续跑中。TXT test-only SHA256 0c9fae…一处raw AX dump已屏蔽。

H/G2 活动临时key与最终实际费用待清理确认，原片/私有路径/实例不公开。全部普通机27.2独立实验，正式五根及验收保护不变；不将E的可见重启替代独立真冷取证，不将F/G1红判产品失败。

## 更新 · 2026-12-31 11:04（UTC+8）· Limrun C/D 真红；分离修订 E/F 继续验证

- C stock `testLeather` 实际 FAIL1/rc65、79.381s，L1453 `topics.waitForExistence(20)` 失败。原片42,985,810B，SHA256 571797e8cce2da5122750403c04072b887ee6d9d6741f23553ba3f0f5f7d50b4；H264 1206×2622、107.498333s/1884帧、严格PTS、maxgap0.499956s、AV完整解码rc0；AAC48k约1.07s非静音但未实听。原片实际暖夜行第7页完整段落、保存重点黄底下划线/复开已标识，85–101s真实天文书架星图按钮可见但未打开，非单AX缺失；后续真冷未执行。源码全馆4本及星轨/北极星预期索引合理，根因未完全证。E test-only candidate `ReadingModeVideoTests` SHA256 2ec960a4…→db50f8fc0329c281fb211eac7a2491690889ec21b93033ca3ffb1c41c1690192，3处逆向精确；真实唯一且稳定可命中→一次中心触点→title/scope/index；保留并加强原段、真冷断言。E实际Xcode27.2 build-for-testing rc0，正在实际27.2原生复测，未确认结果。
- D stock `AtlasTests/testTwoBooksShareTheLighthouse` 实际FAIL1/rc65、75.600s，L9 Missing volume-0。原片37,471,372B，SHA256 2d0497ede33c7122b78ffbcdd3228f27f8ccc46d771f20c00f6e6104b4bbdaa2；90.003333s/1981帧、严格PTS/DTS、maxgap0.900211s、AV完整透传解码rc0无错误，AAC近静音−91dB。实际夜行第1页归架后65–85s仍天文过滤、仅夜行，缺真实文学切换；测试前置缺，跨书功能未运行，不能称App故障。F test-only candidate `AtlasTests` SHA256 d671d457…→2baa5fea813a645332a48e6b5b9c8125edf57d92db13ce2491adc94c4c3beb82，单文件变更、121 inventory逆向；增加稳定真实文学触点、已到馆/唯一雾港/no夜行、强化两原句，保留原跨书断言。F接续申请中，未获复测结论。

C Xcode5m9s+iOS4m27s、D Xcode4m6s+iOS3m21s均实际停止；本批密钥仍需E/F，最终费用待确认。TXT候选122文件+donor2 exact manifest6ba04896，DOCX候选122文件+donor3 inventory47cef167，仅本地公开/test-only准备、未上传或编译；provider iOS sync方法避免安装资产角色扩张，先验证真实runner ACK。C/D/E/F均为普通机27.2非正式实验，原片/实例/私密路径不公开，未改正式App/门槛/CI。

## 更新 · 2026-12-31 10:57（UTC+8）· Limrun 两个独立普通机实际回归通过，第三路仍运行

A、B 均在各自独立 Limrun Xcode+iOS 双实例用公开 stock `1cede001`（121文件 exact），真实 Xcode27.2/27B52、SDK27.2，stock UI deploy27.1未改，build-for-testing rc0；A host macOS27.3/26C62，B macOS27.2.1/26B131；两者 /Applications775 正式保护仍 HOLD。各自 scope 精确独立 attach HTTP200、无权限扩张，实际 iPhone16 Pro/iOS27.2 booted。

- A：`testPhoneShelf` 实际1 PASS、0失败/rc0、156.857s。原片88,991,857B，SHA256 99883370f09f2428f1d81240dde49970254117faa7aee047f41f7d1b181082ef；190.630s/3992单调帧、H264 1206×2622、完整AV解码rc0、maxgap0.533633s、AAC mono近静音−91dB。多时点实视四分类筛选/重置、收藏/最近、横纵切换、第12页『归航』原句归架同进程重开不变、底部工具可见且当时不遮挡、flow5/5 focus隐现恢复并回原版12。仅搜索空态，不证明查询正确；无全时最小间距/真冷/连续光学/Duo证据。
- B：`testFlowListeningRoundTrip` 实际1 PASS、0失败/rc0、65.420s。原片40,615,739B，SHA256 785b681a8643f1fc1d1b8437717264e1a3ad99ef4f5b98b88ff16ae5b0ad41d2；92.956667s/1310帧、maxgap0.799956s、完整AV解码rc0、H264 1206×2622；AAC48kHz mono mean−35.7dB/max−6.3dB，lamp阶段62.162229–65.392417s约3.23s非静音，仅音量证据，未独立实听内容/首声。实视 flow2/5 原文『首行好搬到船上。』→lamp第3段水线→设置返回flow2/5→同进程归架再开同原文。不是独立音频验收/真冷。

A Xcode5m31s+iOS4m29s、B Xcode3m40s+iOS2m39s均已停止；原片私有交付用户，无公网原片、秘密或实例标识。C实际新stock27.2已附接，首次编译被附接打断，复编后待 exact testLeather 与原片；临时密钥仍为C保留，本轮未宣称最终扣费或撤销。程序约束：先完成实际attach再编译，勿在编译进行中附接。下一模块真实 Files TXT/短DOCX：stock D09 PersonalShelf 哈希已变但5处精确锚点仍唯一，取证仍用实际runner Documents/55秒ACK、独立安装的donor；仅只读前置，保留原 guard，不激活正式生产入口。以上均为公开普通机27.2实验结果，不能替Duo27.3真折展/真冷/正式保护，不提升保护门槛。

## 更新 · 2026-12-31 10:33（UTC+8）· Limrun EU 对照及剩余预检

- 10:29 用户明确允许免费余额内先跑不依赖27.3的功能，非放宽保护或收费授权。27.2 空白预检第2次限定 EU，实际 eu-north1 02:30:42Z ready，硬限5min/空闲3min、角色权限为空；独立零文件空工作区元数据：ARM64 macOS27.2.1 宿主，/ uid0 mode755，/Applications root:admin mode775，仍 GROUP_WRITE_HOLD。未执行 Xcode/runtime/App；实际停机1分1秒，临时 key 无存量、当地凭证目录清理；余额1995、无付费方案、overage OFF、现金$0。US/EU 两独立宿主同 HOLD，已用2/3，第3次只待独立版本或保护新证。10:33 已另请用户授权公开固定源码+合成材料的非正式隔离实验，尚待回复，不作为正式验收、不绕过保护、不收费。11:43 原免费路线复查不变。

## 更新 · 2026-12-31 10:28（UTC+8）· Limrun 空白 Xcode 预检实况

- 10:20 明确授权临时仅创建一个27.3空白环境；实际 scope 仅创建，sandbox ready 但 CLI 选择27.3 exit2，列26=26.4、27.0、27.1、27=27.2 GA；未执行 Xcode/App，1分13秒停机、撤销权限并清理本地凭证，余额1997、现金$0、overage OFF。10:24 另批准最多3次27.2免费空白预检：第1次02:26:14Z us-west2、27.2实际 ready，硬限5min、空闲3min，角色权限为空；官方要求先同步独立空目录（此前无同步目录而失败，未上传任何文件/源/秘密）。实际 scoped 元数据 exit0，arm64 macOS27.3 **宿主系统**，非 SDK/runtime；/ uid0 mode755，/Applications uid0 mode775 root/admin，GROUP_WRITE_HOLD。未执行 Xcode/runtime/App。1分29秒停机，API keys 无存量、临时本地凭证目录清理，显示余额1996、无付费方案、overage OFF、现金$0。已用1/3，余2仅在确有独立路线或新证据时使用，不盲目重试。11:43 原免费路线复查不变；其他供应商授权独立。

## 更新 · 2026-12-31 10:19（UTC+8）· Limrun 免费实测（仅空设备）

- 10:08 用户明确同意 GitHub 免费注册，已实际完成，仅基础身份、未授仓库范围。试用 2000→1998 单位，未选付费方案，overage OFF，现金 $0；空白 Duo 仅选择 iOS 大版本27，实际 ready→terminated 共33秒，当前活动0。流画面为空，尚未证明具体27.3、铰链、原片或 App。官方 CLI 0.90.6 实际 SHA256 `0726f8359970b527a74ec79ba8553a4b4cc7966692103a52bd21b34c88650642`；已核注册表 ECDSA 与官方源/运行、安全解包及 version/help，未完整核 Sigstore 链。实际官方 CLI 登录的 Xcode 全权限、继而仅创建权限均被阻断；10:19 已另请用户明确授权仅创建，仍待回复，未获凭证或 Mac sandbox。不上传、不运行 App、不收费；11:43 原云机复查不变。

## 更新 · 2026-12-31 10:10（UTC+8）· F05 原生双册回归与新云端试用候选

- F05 正式 `StarAtlas.swift`80bc6bc0 的对照分支 L458–530 共用 `source-页号` / `write-页号`，同页两册标识碰撞；旧 `AtlasTests/testTwoBooksShareTheLighthouse`0cefb297 仅访两册、保存雾港重点笔记、切夜行并点一次来源，旧截图不能验双册原句/非重叠。历史真实 [50876178625](https://github.com/jinzhx2026/duo-reader/actions/runs/50876178625) 的 `TopicReturnTests/testReturn`98b18a16 用预置双 EPUB、`-storeProbe -f04Atlas -f04Invalid`，验证晴芒/鹭纹往返与等长替换拒绝；原片仅核日志尺寸时长，非正常 Files/来访或真实双册跳转闭环。现成 [F05 双册 donor](../../ci/f05-bundled-pair-native-draft/README.md) `F05BundledPairNativeTests/testClosedDuoRealLighthousePairAndReturns()`5a1bf736（manifest8b89dc60）必须精确绑定 selected Map776e0820 / StarAtlas e2b09219（非 stock）。真实空参数开书访问 Mist1、Night1/2/3，再灯塔主题→对照、Night1↔Night3 保留 Mist1、退回全馆原焦点；唯一书键+页号哈希标识分别打开《雾港来信》《夜行手记》第1页，核真实标题/原段与首句且不补滑。未剪 f05-lighthouse-pairs 原片需完整原速解码、可视无重叠；不证明 A/B 笔记隔离或内屏/折展。实际 selected Apple 编译、专用 Runner/55秒 ACK、原片及私有收件绑定尚未闭环，保持 HOLD；不新增重复候选。
- 新条件式云路 [Limrun](https://limrun.com/pricing)：官方一次性 2,000 试用单位；iOS/Xcode 约2单位/实际分钟，须以实际账户免费余额和 overage 关闭（不可只依宣传）为准，不绑卡、不收费。[Duo 发布](https://limrun.com/changelog/2026-09-21-iphone-duo/) 明确 0–180° 真实模拟器铰链命令及 inner/outer 显示操作/录制；[XCTest](https://docs.limrun.com/testing/xctest) 支持独立精确 selector、xcresult、Xcode 版本选项，但 simulator 仅按 iOS 大版本选择且为 fleet 默认 runtime，实际 27.3 / 工具链保护 / 未剪原片仍未知。登录会创建账户并约束条款；10:08 已请求 GitHub 基础身份免费注册明确许可，尚待回复，未登录、上传或启动。Macswarm 60分钟、Macbox 每月100分钟宣传仅备选，实际 27.3 未证，不注册。10:00 独立复核一致；11:43 原路线复查计划不变。

## 更新 · 2026-12-31 08:10（UTC+8）· 真实导入验收入口与独立云路复核

- EPUB 第8段先做 [现成 warm 候选](../../ci/epub8-first-readable-native-draft/README.md)：stock 旧 testExportEPUBSpineAndReopen 只验证段16；精确 testExportEPUBFirstReadable8AndReopen 生成 SHA256 e5264ec1…，真实 Files 的 PocketOrbit.epub 5481B / SHA256 c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a；index7，首句“第08段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。”。归架前/同进程重开均禁止补滑，前0…6段拒绝正重叠，AX缺失不证明无早段墨迹；真实原片01-epub8-return须完整原速解码、单调PTS并独立可视首句。现有 iPhone17/27.3 仅比较，不替 Duo。独立 [cold 候选](../../ci/epub8-cold-alternate-draft/README.md) testExportEPUBFirstReadable8WarmAndColdReopen / SHA256 234e1689… 需原 warm 片及02-epub8-cold 真退进程、新PID、同安装/数据根、原件唯一记录及六阶段真实ACK；旧单片 runner 不适用，双片 host 尚缺且旧位置补丁不能直接套 typed 源。DOCX 长文实际 [52120284895](https://github.com/jinzhx2026/duo-reader/actions/runs/52120284895) 104样本 target10 与 row0 同在，短11行测试补滑不能证明位置恢复；[既有长文修复](../../ci/docx-restore-completion-native-draft/README.md) 仅历史私有变体55118168→53d9fef0，未与正式源组合。三个目标均须精确相容候选、合格宿主、原件/原片及收件验证；本轮无新增原生通过。
- 新官方渠道：AWS Device Farm [2026-11推出 iOS 虚拟设备](https://aws.amazon.com/about-aws/whats-new/2026/11/device-farm-virtual-devices/)，[仅按量计费](https://docs.aws.amazon.com/devicefarm/latest/developerguide/virtual-devices.html)，[XCTest Simulator 要预编译 App/Runner](https://docs.aws.amazon.com/devicefarm/latest/developerguide/test-types-ios-xctest-ui.html)；[定价1000试用分钟](https://aws.amazon.com/device-farm/pricing/)列于真实移动设备项，不能推定虚拟设备可用，AWS Free plan 未明确列该服务；账户/实际剩余额度/Duo 27.3/真实铰链及原片能力均未知，收费 HOLD，无登录/授权购买或运行。Sauce Labs [Duo Simulator 仅列27.1](https://docs.saucelabs.com/mobile-apps/automated-testing/appium/appium-versions/)且需企业邮箱；BrowserStack [App Live Duo 27](https://www.browserstack.com/list-of-browsers-and-platforms/app_live) 为人工交互，Automate 正式设备清单未列 Duo。08:00 独立复核一致，07:38 实际获机保护仍 HOLD；[官方排队事件](https://stspg.io/8nth7qgx66br) 23:38:05Z 仍有启动延迟，恢复不代表保护变更；09:40 原免费路线有界复查不变。

## 更新 · 2026-12-31 06:10（UTC+8）· 两个现有原生目标的真实取证前置

- **P0 真冷 ACK 归属**：held `7e73d3f6` JSON `4c4a4a0b`、stock ShelfAtlasTests `8d2dc2af` L258–279 在 Runner Documents/shelf76-UUID 写入阶段；旧 collector `20f2c5a6` L45–80、291/326 glob 全部 App roots，不能拿任意同名窗口作证明。实际编译 xctestrun + 真实 runner Info.plist 确定 runner ID（不猜 .xctrunner），同 owned UUID 精确 simctl get_app_container runner data，独有 fresh no-follow runner folder 与产品 App data 分开。before-stop 在 REOPEN_SHELF 后，stopped 在 .notRunning 后、launch 前，first-page 在 verifyColdFontPage 和 P0_COLD_FIRST_PAGE 后、appearance 前；原单片持续，三窗口各55秒硬限且实际 test+record 均 alive。只有定向 PID/old gone/new/same root 与原记录22标量等真实证据才 ACK。当前宿主能力未证，未创建/运行新解析器或代码，未知 HOLD。
- **P1 原生内屏 Atlas**：stock `1cede001` ShelfAtlasTests L558–616 testShelfInnerAtlasPage2，须实际重编 HAS_XCUI_HINGE+SHELF76 并精确枚举。真实闭→pi且正常双页稳定后才 start12-atlas-inner；collector `20f2c5a6` L1–44、310–333 按 LCD-1 2007×2853 的已有严格范围、fresh private citation-proof、精确 DUO_UDID，单次 test-without-building 仅指定 selector、parallel NO、test-iterations1、fresh resultBundle；此 selector 不用 keep_recordings/cover attachment。真实单原片核验独立左星图、左无正文、右第2页精确原文、关闭后双页恢复；不证明 setup 折展、双屏同步或冷启动。Apple [XCUIHinge.angle](https://developer.apple.com/documentation/xcuiautomation/xcuihinge/angle.md) 仅角度不等 layout；[UIHinge.Status](https://developer.apple.com/documentation/uikit/uihinge/status-swift.enum.md) fullyOpen 为设备允许最大，不证明倒扣命令或独立物理姿态；禁止用 faceDown、2pi 或 App injected 冒充倒扣。0/90/180 度分别真实 API + layout + clip 核证，比对缺证则 HOLD。
- 06:05独立简报一致：标准镜像未变，两仓 active=0，07:03有界复查计划不变；未执行新原生、不放宽保护/收费或新增重复夹具。正式五根/main/CI不变。

## 更新 · 2026-12-31 05:00（UTC+8）

最新标准 [52837581899/job163562712734](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52837581899/job/163562712734) 04:51启动排队，05:00公开元数据仍未分配runner/零步骤；不是实际原生失败或合格宿主。未另启、安排或重复投递，不改权限/收费。既有Duo原生折展/冷重开/连续原片未闭环。

两独立窄候选校正：PDF [原版提示](../../ci/pdf-original-only-reason-notice-draft/original-only-notice.patch) 遵循04:38公开复核和实际 [Apple PDFKit 文档](https://developer.apple.com/documentation/pdfkit/pdfdocument/allowscopying)，正式stock在入口拒绝加密/锁定，而未加密文件允许复制；因此04:30新增copy-denied接纳路径不可达，移除该分支并保留Git旧版本说明，统一为“本页未取得符合重排条件的文字，仅可查看原版，未进行 OCR。” 精确逆向，权限与原版/重排守卫不变，不打开实际原件。C [导入听读候选](../../ci/c-imported-paragraph-unit-notice-draft/README.md) 补充现有公开听读位置断言兼容条件：已有明确imported测试身份，普通页保持“页”，导入段才“段”；旧collectionFixture不是真实Files。仅候选说明，未改/准备正式测试或原片、未启用或执行。正式App/CI/main及历史证据保持，归档二阶段暂停。


## 更新 · 2026-12-31 04:38（UTC+8）· PDF 与听读候选真实可达边界

- **PDF**：stock `a9cd5506` L11–17 在创建可用文档前拒绝加密/锁定；Apple [allowsCopying](https://developer.apple.com/documentation/pdfkit/pdfdocument/allowscopying) 明确未加密文档始终允许复制。因此 `b5c0fe9f` 后像新增 copy-denied 文案目前不在合格真实原版路径可达，不能为此解锁、绕复制限制或放宽准入。L54–67 空 blocks 还可能因扫描/嵌套文字/短字/异常字符/页条件拒绝，后续建议准确使用“未取得符合重排条件的文字”。实际验收用合法合成 A 可重排页、扫描/短字原版页、A3 重开22磅，受限/加密/invalid 按原 guard 拒绝，原件 SHA 与原版真实画面独立核对。静态后像可逆，不是 Apple PDFKit mount/真实UI 证据。
- **听读**：stock ShelfView `e6eb00a5` 已将 PDF 送 PDFVolume（无 lamp）；PersonalShelf `ad378abb` L774–775 对实际 TXT/EPUB/DOCX 段数组使用 i+1/localImport=true，普通 ReaderScreen 则页单位。候选后像 `37ede349` 两唯一逆向，仅标题和 AX 位置单位；现有真实源测试 `f23818c4` L639 无条件期望“第 N 页，”，若有意改变单位必须只修 owned 分支期望“段”，普通“页”不变；旧 -collectionFixture 不是实际 Files 导入。真实 native 用独立 donor TXT/EPUB/DOCX 第2段两条确切原句、heading/AX orbit及前后切换，再验普通页不变；VoiceOver、实际首声/音频分别核证，不对“本页/单页/重读本页”等其它控制做全局替换。未编译/原生运行、不新增 fixture，不动正式App/CI/main/权限/费用；原04:49有界复查不变。

## 更新 · 2026-12-31 04:30（UTC+8）

两仓无新排队/运行/完成作业，标准最近02:48获机元数据仍正式保护HOLD。04:07公开资料与Atlas候选复核不代表实际合格云宿主或原生；无新作业、收费或权限变更。

专业代理两独立普通用户显示问题：[PDF 原版限定原因提示](../../ci/pdf-original-only-reason-notice-draft/original-only-notice.patch)，既有空重排结果可来自复制权限或文本条件拒绝，不应一律等同没有可靠文字层；仅区别明确复制权限与未取得合条件文字，不动原版/重排门槛、OCR/AX标识/数据。[导入听读段落单位](../../ci/c-imported-paragraph-unit-notice-draft/paragraph-unit.patch)，DOCX正文已经标明自适应而非原版，但同屏听读标题/AX值固定“页”，与导入段数组、既有计数“段”矛盾；仅两处沿用localImport区分段/页，不动索引、进度、音频、控制或状态。两补丁分别精确锚点并可逆，未编译/执行，未启用正式App/CI/main；不重做先前格式提示或镜像，归档二阶段保持停止。


## 更新 · 2026-12-31 04:07（UTC+8）· 独立云机资料与 Atlas 范围边界复核

- **GitLab**：[ARM64 官方 12-30 镜像清单](https://gitlab-org.gitlab.io/ci-cd/shared-runners/images/macos-image-inventory/macos-27-xcode-27/) 列 macOS 27.2/26B123、Xcode 27.0/27.2（27.2 为27B52），无27.3；特殊 iOS27.2.iPhone19.4 仅列出，未实际 boot。[官方 hosted macOS 规则](https://docs.gitlab.com/ci/runners/hosted_runners/macos/) 为 Premium/Ultimate 或已批准 OSS，headless runner 不提供 testmanagerd/UI 交互，不能据此宣称真实 Duo 原片。[OSS 申请](https://about.gitlab.com/solutions/open-source/join/) 需批准的非个人 group namespace、公开且 OSI 许可、非主要盈利目的；项目拟最终转私有，不能假定合资格。未注册、未外联、未新投递/付费；仅资料，原标准04:49有界复查与正式保护门槛不变。
- **Atlas**：精确 peer `9649ae84` 的两静态锚点，仅显示层候选；`CheckedBook` 先核当前完整 OwnedVolume membership，失效/归档仍走原 unavailable，再按精确 .pdf/.docx 文件名显示不支持（在 active 分支前，非活跃时亦可显示）。PDF/DOCX 在旧 source check 即拒绝、未物理打开，故已列但原件缺失/损坏的实际状态仍未知；提示不应冒称完整性通过或原件损坏。TXT/EPUB 无记录/未翻阅的空原段不证明原件已核验。现有 ContentUnavailableView 写法与 iOS18 部署仅静态可行，未 Apple 编译/原生验证。后续真实正常 Files 四格式同馆：PDF/DOCX 不支持、归档旧 membership unavailable、支持格式实际原件失败另验、同 edition/原段/页精确回读，AX/原始光学验证且不写阅读进度/原件/用户记录。F03 同类范围提示仍独立；本轮不新增测试、权限、费用或正式源码。

## 更新 · 2026-12-31 04:00（UTC+8）

公开两仓均无新排队/运行或完成作业，标准免费Mac最新仍02:48真实获机但保护HOLD；无新合格Duo原生结果。不安排新测试、不付费、不改权限。

两独立普通源码复核：Atlas [原段出处格式范围提示休眠补丁](../../ci/atlas-source-format-scope-notice-draft/format-notice.patch)，馆内目录列全部书，但实际原段核证只接纳TXT/EPUB，当前PDF/DOCX选入会显示泛“请检查馆藏、原件和采集版本”。候选仅改目录提示和已存在的精确PDF/DOCX入口显示，不以功能未支持冒称原件损坏或已核验，缺失/过期/真实失败仍用旧提示，原source检查/task/数据/导航不变。两唯一文本锚点机械逆向回原，未编译/执行；与F03全文检索范围提示不同。E07普通内容设置、来源/模型可用性复核已有候选覆盖，未确认新可达缺陷，不重做。正式App/CI/main保持不变，归档二阶段停止。


## 更新 · 2026-12-31 03:30（UTC+8）

截至03:30两仓均无排队/进行中作业；最近实际标准 free Mac metadata-only仍是02:48的[52816596372](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52816596372)，正式保护HOLD，非Xcode/App或Duo验收。03:08公开资料核查不代表获得新合格宿主或新授权。保持既有正式门槛，无新作业、付费或权限变更。

两独立普通用户功能复核：F03 [全文检索格式范围提示休眠窄补丁](../../ci/f03-search-format-scope-notice-draft/scope-notice.patch)，当前实际索引白名单TXT/EPUB却未向非空藏书明确范围，PDF/DOCX单独或混合藏书可能被误解为全库均检索。唯一精确锚点，仅添加持续可访问提示，不改变搜索/索引资格/错误/结果或扩格式；精确文本逆向回原，未编译或原生验证。C 完成听读进入设置丢失重读状态复核，既有 [completed-settings 候选](../../ci/c-completed-settings-draft/README.md) 已覆盖，保留原候选及实际控件验收，不再重复。正式App/CI/main保持、归档二阶段保持停止。


## 更新 · 2026-12-31 03:08（UTC+8）· 免费独立云候选的官方证据与限制

- **Appcircle**：[官方基础设施](https://docs.appcircle.io/infrastructure/ios-build-infrastructure) 列 ARM64 Xcode 27.3/27C47、27.2/27B52；[Starter](https://appcircle.io/pricing) 每月20 builds、1并发、30min，官方支持 artifacts 导出。[注册规则](https://docs.appcircle.io/account/my-account/sign-up-login) 新注册须公司邮箱，常见个人域拒绝，社交登录仅既有注册用户；当前无已授权账号。未来若有合法既有账号，可用[公开 Git URL](https://docs.appcircle.io/build/manage-the-connections/connection-guides/connecting-to-public-repository) 无须仓库授权；真实 Duo/runtime/物理保护与账户免费额度未证。未注册、未联络或试跑。
- **Azure/Travis**：[Azure 官方 FAQ](https://learn.microsoft.com/en-us/azure/devops/pipelines/agents/github-hosted-faq?view=azure-devops) Xcode27 使用同 GitHub 容量、按分钟计费，非独立免费池；[Travis 官方 macOS 文档](https://docs.travis-ci.com/user/reference/osx/) 2025-03-31 停止 Mac。GitHub custom images 需付费 larger runners，nested 不支持，不作免费替代；当前标准同镜像未变。
- **Bitrise**：官方 [27.3](https://bitrise.io/stacks/stack_reports/osx-xcode-27.3.x) / [27.3 Edge](https://bitrise.io/stacks/stack_reports/osx-xcode-27.3.x-edge) 同列 27C47 与 /Applications，未给出物理保护证明；只有 Edge 已实际宿主 GROUP_WRITE_HOLD，不能推断其他 stack。 [27.2 官方公告](https://discuss.bitrise.io/t/notice-ios-27-2-simulator-runtimes/26441) 明确 Duo 27.2 distinct runtime/build 24B91016s，不等普通 24B8117；27.2 不替代实际 Duo 27.3 验收。
- 仅资料核查，未新开账号、外联、付费、启动作业或改变权限。原标准同镜像04:49有界复查不变；正式 Xcode/App/真 hinge、冷重开仍待合格宿主。

## 更新 · 2026-12-31 02:09（UTC+8）· 真冷宿主能力前置与原生 Dock 优先

- **P0 真冷 22 磅**：合规同专用 VM、真实 owned UUID 下，使用官方 simctl `get_app_container` app/data；读取实际 Info.plist、同源 immutable executable hash/dev/inode。官方 [WWDC 模拟器工具](https://developer.apple.com/videos/play/wwdc2019/418/) 与 [Apple ps 手册源码](https://github.com/apple-oss-distributions/adv_cmds/blob/main/ps/ps.1) 支持工具查证方向，不等于本宿主能力已证。实际先验证内置 lsof 精确 executable text `-a -d txt -F pfnDi` 与 ps lstart/state 支持、positive+absence、无警告，只筛拥有的确切 path/dev/inode，唯一 PID 且二次核对出生和身份；不扫全系统、不用私有 libproc、不猜 launchctl label。实际旧 PID 停止后该 executable 无进程、真实新 PID 出生且同 root identity；原 `.phase/.ack` 三窗口 before-stop/stopped/first-page 与真实原 prefs 22/page2=1 读回。正常入口、首次同页同原句、无滚动，不 flush、注入或改数据，原录像与光学门槛保持。命令能力、归属或身份未知即 HOLD；未执行新原生。
- **Dock**：先用既有 held `0ac220fd` 零工具稳定 NavStack 实际验证宿主/普通 iPhone 原布局；`b458c086` 设计随后仅迁移单一回架原回调，真正 native 44×44、AX、实际点击及原文不遮挡；保留旧底部工具策略直到真实隐藏、insets 与单一 action 归属通过，未知姿态、内屏/星图不假迁移。右栏不是把 PaperTools 旋转；不再堆新镜像。
- F03 短 NUL 全表路径与长 NUL bind 异常可能造成输入故障误报，F04 候选 N² 仅源级边界，E06 排名策略未定；继续保持独立静态/休眠范围，不再另开镜像 CI，集中真正原生 P0、hinge/光学。正式五根、main、CI 不变。

## 更新 · 2026-12-31 02:00（UTC+8）

[上一轮三项纯值候选复跑](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52804707050) 公开元数据三步骤成功；公开续案01:41补记明确PIN16/3 units、Swift6.4.3/Linux amd64，A06、LAMP、D05各COMPILE_PASS/RUNTIME_PASS、MIRROR_ONLY=3 APP=NOT_TESTED。实际隔离编译运行，不是正式设置写入、真实小组编辑、旧Studio语料/音频、Apple原生。两仓无排队或进行中作业；两条已获机云宿主正式保护HOLD，无新Duo原生、折展、冷重开或连续原片结果。

本轮三独立休眠 Swift 候选：[F03 QueryNULAdmissionChecks](../../ci/f03-query-generation-v2-draft/QueryNULAdmissionChecks.swift) 6项NUL/7合法输入、trim后精确bytes、代次/清除/ABA、NFC/NFD合成，独立输入域且不冒称真实worker或检索；[E06 SubjectRankingLiteralChecks](../../ci/e06-chapter-exact-identity-draft/SubjectRankingLiteralChecks.swift) 两个可选排名策略、保留精确变体、主题组一次计分和前5边界，不选择正式产品策略；[F04 MatchedPairProjectionChecks](../../ci/f04-alert-consent-generation-draft/MatchedPairProjectionChecks.swift) 三关系×三规模，两条合成值精确比较及错误元数据/关系/序号/左右/假设gate负控，N²仅数学对照，非实际来源、同意、权限或真实epoch核证。全部未编译、未执行、未接入，App/CI/main不动，归档二阶段保持停止。


## 更新 · 2026-12-31 01:30（UTC+8）

公开交接 [HTML/HTM 41项](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52798464149) 独立合成端点/位置实际通过，不是 Web 原版或正式 Files/catalog。[收据隔离复跑](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52797430094) 公开交接确认 V1 14、独立 witness1、V2 17，完整尾部仍 HOLD_TAIL_UNANCHORED；不能推导生产持久化、外部权威或恢复，归档二阶段仍暂停。[格式矩阵](DUO_FORMAT_SUPPORT_MATRIX.md) 明确正式入口仅 TXT/EPUB/PDF/DOCX；不以增加格式数代替真实阅读。两云无新合格宿主，不再安排、启用或改变权限/收费；正式Duo折展、冷重开、持续光学均待验。

三项上一轮源码评审转为独立可复核休眠 Swift 候选： [A06 RawPreferenceDisplayChecks](../../ci/a06-typed-appearance-current-draft/RawPreferenceDisplayChecks.swift) 镜像已有安全规范化，9个异常/边界与9×37合法组合，纯不可变值、非真实设置读写；[D05 UnchangedVisibleKeywordsChecks](../../ci/group-draft-d05/UnchangedVisibleKeywordsChecks.swift) 精确可见UTF8、原词保留/明确改词与合成评分反例，既有create/inbox/stale guard维持不变且此夹具不证明它们；[C LampNestedClosingProjectionChecks](../../ci/c-lamp-text-segmentation-draft/LampNestedClosingProjectionChecks.swift) 11组旧/新字面数组，默认旧分句，显式新文本投影，Studio既有真实录音/对应旧语料未验、不接入。三夹具在本段01:30记录时尚未编译/执行，正式App/CI/主分支不变。

**01:41 实际复跑补记（UTC+8）**：[52804707050/job163450870118](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52804707050/job/163450870118) terminal SUCCESS，CI `c3249e8d`。实际 PIN16 / 3 units，Swift 6.4.3/Linux amd64；01:41:11.352 原始非命令回显日志分别确认 A06、LAMP、D05 各 `COMPILE_PASS` / `RUNTIME_PASS`，完整聚合 `MIRROR_ONLY=3 APP=NOT_TESTED`。三项只是严格固定纯值镜像的独立编译和运行，不是实际设置读写、Studio真实语料/音频、真实小组编辑/持久化、Apple 或正式原生。保留01:30的源审查范围与正式验证优先级。


## 更新 · 2026-12-31 01:00（UTC+8）

公开交接 [FB2](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52794013581) 隔离合成预览41项、[Markdown](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52796908977) 合成端点和位置40项实际成功；非原生/正式Files、原版渲染、catalog或batch原子性。 [ODT](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791660682) 已补公开交接34项。 [隔离收据新作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52797430094) 01:00:24公开元数据成功，详细交接待核，完整尾部HOLD、非正式持久性，不恢复归档二阶段。 [原标准云](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791449608) 获机前取消；[标准后续只读分配观察](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52794626692) 和 [Bitrise只读观察](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791863417) 实际获机及公开交接均APPLICATIONS GROUP_WRITE_HOLD，未执行Xcode/SDK/App，不称正式准入/原生验收；无新Duo折展、冷重开、连续原片证据。不新增或安排测试、收费、账号或权限变更。

三独立普通源评审：[C嵌套闭引号分句](../../ci/c-lamp-text-segmentation-draft/NESTED_CLOSING_PUNCTUATION.review.md) 第一层闭引号提前切句可能把外层引号分入下一句，未来独立新文本投影必须保留既有Studio逐句匹配与序号；[F03 NUL查询域](../../ci/f03-query-generation-v2-draft/QUERY_NUL_INPUT_DOMAIN.review.md) 短NUL全表literal与长NUL绑定拒绝差异，独立无效输入而非索引故障/重试；[E06主题 literal 排序](../../ci/e06-chapter-exact-identity-draft/SUBJECT_RANKING_LITERAL_SCOPE.review.md) canonical去重与literal匹配差异，不任意丢失原始别名，排名策略须声明并保留验证门槛。全部条件性纯值静态，未运行、不证明实际故障，未启用正式功能、不触主分支/CI。


## 更新 · 2026-12-31 00:30（UTC+8）

公开交接确认 [EPUB](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52786436726)、[DOCX](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52788419461) 隔离Linux合成快照夹具、[RTF](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52788967161) 29项隔离预览、[PDF](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52790514869) 23 pins/身份阶段公开成功。PDFKit、catalog均未执行，不能据身份推断PDF视觉/实际导入；其他格式非正式App/Apple正常入口。[ODT](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791660682) 公开作业三步骤成功，具体范围待更新交接。公开 [GitHub Mac](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791449608) 和 [独立Bitrise宿主观察](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52791863417) 在00:30均queued/未获机，未新启动或安排任何作业。既有Duo同进程功能证据保留，真实折展与冷重开/正式资格/连续原片仍HOLD。

三并行独立普通源复核：[A06异常设置展示](../../ci/a06-typed-appearance-current-draft/RAW_PREFERENCE_PRESENTATION_BOUNDARY.review.md) 对比持有renderer安全投影与desk原始亮度/字号、非有限数转换，未来只读规范化不得自动写回；[D05未改关键词](../../ci/group-draft-d05/UNCHANGED_VISIBLE_KEYWORDS_SCOPE.review.md) 合成旧值改名可能因再次拆词/去重改变建议分数，保留相同可见UTF8时原值；[F04单对核证枚举](../../ci/f04-alert-consent-generation-draft/MATCHED_PAIR_ENUMERATION_BOUNDARY.review.md) 源级N²组合成本，建议通过全部既有双侧验证后仅重新对照选中两项；不改变同意、完整性、列表范围。全部未编译/未运行、非实际用户故障，无正式App/CI/主分支改动，归档二阶段保持暂停。


## 更新 · 2026-12-31 00:00（UTC+8）

公开交接确认 [导入写入代次复测](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52782645388) 实际隔离 Swift 通过，前两次实际红（52780690860、52781776511）保留，仅修正 Linux 新空suite前提，原业务断言未放宽；非正式根/真实持久性或App。 [TXT独立合成发布回读](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52784877183) 公开交接通过，非真实用户Files、外部CAS或归档；[EPUB新同类作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52786436726) 在00:00跨界完成，公开元数据成功，详细交接待更新。 [公有Mac补单](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52781592003) runner0获机前取消，交接Tuist后续无新机器。官方事件与队列时间重叠不证明根因。此前独立Duo功能实验范围不扩、正式资格及原片时序仍HOLD。三格式交付公开发布审核阻止，未绕过或公开私有内容。

三并行专项：[TXT字素分段](../../ci/txt-grapheme-segmentation-boundary-draft/TXTGraphemeSegmentationChecks.swift) 5项纯内存投影（NFD/ZWJ、350字素与230尾区断句、原始行与段落差异），未编译，不改原解码器。[F05 同名编号可见范围](../../ci/f05-equal-title-pair-display-draft/VISIBLE_LABEL_SCOPE.review.md) 不同长标题可能截断相似，逻辑编号不等固定左右，真实视觉/AX/RTL另验，非证明误点。[批注规范化不变与关闭](../../ci/e02-formal-existing-note-editor-intent-hold-draft/NORMALIZED_NOOP_CLOSE_BOUNDARY.review.md) 有意义新增尾部经800字素限制可变成持久化no-op，未来区分真实草稿变化与规范化不变，保留既有规则同时明确显示限制或接受后关闭。两设计静态，正式App/主分支不改，归档二阶段暂停。


## 更新 · 2026-12-30 23:30（UTC+8）

最新公开交接23:17记录独立免费 Tuist Air 27.3 Duo 功能实验，公开 stock 源码构建成功，单例 fixed-page 往返 XCTest 1/1，同进程第2页/字号/归架重开/星图功能证据。仍非正式产品验收：该宿主资格 GROUP_WRITE_HOLD，原片 PTS 逆序，真实内外屏/折展/冷启动及连续光学未验。仅按公开交接记载，不新增原片、接收或实验安排。原公有 [23:16作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52778646376) 最终 failure，唯job cancelled、runner id 0，未分配，不算原生失败。 [导入书写代次](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52780690860) 最新公开作业失败，具体原因待交接，不归因生产App。此前22小时11个独立Linux作业公开交接完整确认，含ODT 38、FB2 42、固定选字、分类15、目录合成23等，均非正式导入或真实验收。

三并行专项：[FB2元数据解码边界](../../ci/local-fb2-metadata-bounds-draft/FB2MetadataBoundsChecks.swift) 5纯内存XML，4096/4097解码字节、实体原始字节与解码量分离、相邻字段重置且不混入正文，未编译。[跨书检索结果身份](../../ci/f03-indexed-retry-current-guard-draft/CROSS_BOOK_ROW_IDENTITY.review.md) 不同书/版本同段号可有相同 AX identifier；真实可点击与唯一书源需独立证明，非已证误点。[导入笔记挂载初次签发](../../ci/e01-formal-imported-note-settlement-hold-draft/NOTE_BOOTSTRAP_IDENTITY.review.md) 旧sheet可能凭相同key/page/witness查询到新会话，需事前携带精确已签发的呈现/事件/父mount，不能后取当前身份；非实际绕过、仅静态。正式App及主分支不改，归档二阶段仍暂停。


## 更新 · 2026-12-30 23:00（UTC+8）

本轮5个公开作业元数据成功：[ODT预览](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52770772628)、[固定页批注选字呈现](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52770992015)、[书架分类前缀投影](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52771535747)、[基础目录生命周期](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52772275666)、[FB2预览](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52774670390)。当前正式交接仍22:25，本轮按公开元数据记录，详细验收待更新；非实际真实用户目录、Files或原生。两仓无在途，合格Mac与真Duo暂无新结果。

三并行专项：[ODT行空白边界](../../ci/local-odt-row-whitespace-boundary-draft/ODTRowWhitespaceChecks.swift) 原字符等价谓词可能漏前导ASCII空格+组合符，独立纯String控制对照精确字节，未运行、不改解析；[FB2精确字节与容量](../../ci/local-fb2-exact-bounds-draft/FB2ExactBoundsChecks.swift) 5组纯内存XML，NFC/NFD与跨inline及一次entity解码、单行与总容量、深度/行数边界，未编译，不改先前夹具；[单字类别续架前缀](../../ci/shelf-category-one-grapheme-continuation-draft/ShelfCategoryOneGraphemeChecks.swift) 文/文·2（实际含空格）前缀差异导致现helper不都显示架号，三组现范围纯值夹具，未执行，无真实光学/目录结论。正式App不改，归档二阶段持续暂停。


## 更新 · 2026-12-30 22:30（UTC+8）

本轮新增6个独立作业均成功：[导入位置词法意图](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52765445932) 和 [批注双向意图](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52768247474) 保持其余字段的隔离值控制通过，不证明实际写入/并发；[DOCX同段恢复伴随记录](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52766110293) 公开交接25项隔离通过，非正式迁移/实际首行；[RTF有限子集](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52767450645) 50项独立通过；[旧版DOC必要结构](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52768884844) 43项受控合成，正例仍HELD，非完整Word验证或入馆；[裸目录格式](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52770240510) 公开作业元数据绿色，尚待详细交接，非正式用户馆藏。原生Mac无新合格结果。正式App未改，归档二阶段暂停。

三并行专项： [RTF精确字节与限额](../../ci/local-rtf-exact-bounds-draft/RTFExactBoundsChecks.swift) 5组纯内存 NFC/NFD、深度、行数、令牌、源容量/回退，未运行。[旧DOC链长度](../../ci/legacy-doc-chain-extent-draft/LegacyDOCChainExtentChecks.swift) 5项4096附近/整扇区长度边界纯合成，所有匹配仅诊断HELD，未执行。[导入首次访问与删除最后批注顺序](../../ci/e01-imported-first-visit-delete-order-draft/ImportedFirstVisitDeleteOrderChecks.swift) 先前已存在visited数组的双向字节一致不等于普遍交换律；缺visited的合成初始记录两种有效顺序可能有不同空白原始字节、语义相等，真实根须串行验证最新原像，不造统一合并，未编译。保留已通过夹具，不动旧文件和活跃App。


## 更新 · 2026-12-30 22:00（UTC+8）

本轮新增4个独立作业全绿：[已有批注完整原文意图](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52760882599) 保留旧完整引文/来源并区分真正 no-op，过期/异owner拒绝；[PDF 固定页标记](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52761375634) 22项隔离值通过，非真实 PDFKit；[双书星图挂载代次](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52762879792) 同记录新token/保护丢失/过期等隔离控制成功；[DOCX 预览原件复核](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52764052040) 公开交接旧反例8项/修正8项受控合成通过，不是实际 Quick Look/Word原版/真实用户文件或原生。仍无新增合格Mac、真实Duo验收，正式App不变。

三独立专项：[PDF 传入页数前提](../../ci/pdf-shelf-count-premise-draft/PDFCountPremiseChecks.swift) 4项纯内存 projected 检查同原始帧在不同合法页数可有不同位置，已知范围不证明实际页数，此非既有候选缺陷，需消费真实同源count证明，未编译；[批注选字及挂载退役](../../ci/e02-existing-note-editor-exact-intent-draft/PRINTED_QUOTE_BOUNDARY.review.md) UTF8唯一范围可仅空白，未来显示来源/有意义选择需独立证明，不改旧引文；root失效必须同步屏蔽挂载独立editor而非仅提交重查；[DOCX自适应呈现代次](../../ci/docx-preview-source-reverify-draft/ADAPTIVE_PRESENTATION_GENERATION.review.md) 新原件预览时旧自适应几何/dwell回调须退役、旧关闭回调不可改变同书新预览，恢复前一精确段落而非QL页映射。后两项静态设计，未接入实际 UI。归档二阶段暂停。


## 更新 · 2026-12-30 21:30（UTC+8）

新增4个独立作业成功：[新格式合成中断](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52756315734) 两类受控合成检查、非实际用户文件或断电；[只读根状态](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52758526423) 隔离值 admitted/creation/held/unavailable 区分，非真实根或 UI；[EPUB 完整 OPF 引用](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52758830686) 33项实际纯 FoundationXML 检查、原16段与第8段原句一致、默认旧模式不动；[21:13 实际公有 Mac 获机](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52757426490) 仅元数据成功，交接仍 GROUP_WRITE_HOLD，同镜像，未启动 Xcode/SDK/Duo。上轮 [历史检查点](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52754855436) 已两作业最终完成，交接两来源各4次受理与异常 HOLD，非实际生产存储/原生。归档二阶段保持暂停。

三独立专项：[EPUB 资源身份范围](../../ci/epub-opf-resource-identity-boundary-draft/OPFResourceIdentityChecks.swift) 新4项纯内存夹具区分不同ID、相同解码href与路径拼写别名；严格引用不等于真实资源唯一，当前三模式不改，未执行。[挂载星图读状态](../../ci/e02-bundled-root-read-projection-draft/MOUNTED_GRAPH_RETIREMENT.review.md) Atlas全局 @State 非随根证明更新，同值但新授权/来源或保护遮罩丢失需退役旧图谱、引文和草稿，不能用默认记录假未读，真实接入待验。[听书共享音色目录](../../ci/c-shared-stop-current-rebind-draft/SHARED_CATALOG_GENERATION.review.md) 后入初步查询可覆盖已完成目录，建议共享查询代次及完整性、保留冷启回退、迟到不发布、不自动播放，未执行系统或音频。均静态/休眠候选，未改正式 App，主分支不动。


## 更新 · 2026-12-30 21:00（UTC+8）

主分支现为 a1e43875572e3744f25016b3c7de7a21a1c3ce10，实际唯一父 cac3f4cc6b091777daa490a38046a333911f2b98 同树，旧历史保留；未触发新 main 作业。开发及验证仍在开发分支，本轮仅核对 main 元数据。新增[双来源两次受理](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52752186729) 隔离测试通过，原90秒超时保留，异常第二次保持阻断无第三次；[新格式合成暂存释放](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52754592267) 公开交接确认通过，非真实用户文件、外部并发或旧归档；[F05 双来源回原句源码核对](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52752483904) 修正初次成功缺实际 marker，仍未实际 SwiftUI/Duo。两次历史检查点工作流零作业失败保留；[修正后](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52754855436) 已创建两作业，截止更新一绿一在途，未声明整体验收。无新增合格 Mac/真实 Duo UI。

三专项独立复核：[EPUB结构先前范围夹具](../../ci/epub-opf-structure-boundary-draft/OPFStructureBoundaryChecks.swift) 11项纯XML（2未来允许、9未来拒绝但既有两模式预测允许），不改变旧模式，未来显式新模式约束真实 OPF namespace/层级及非线性引用，未编译。 [双来源二次落页权限](../../ci/e02-bundled-joined-two-ack-root-draft/SECOND_LANDING_CAPABILITY.review.md) rev3仍可有 renderer，不等于可操作；实际 owner 发唯一当前动作资格，rev2 HOLD与仍可继续的rev2不可由可见状态推断。 [PDF 标记来源边界](../../ci/pdf-shelf-ribbon-count-counterexample-draft/MARK_PROVENANCE_BOUNDARY.review.md) 旧 range 不检查 passageBookmarks，stock可单凭该字段显示已读；未证明实际可达，未知单一 passage 不等于有效 PDF 页位置，不变更原记录，保留独立有效固定页标记。后两项仅源码设计。正式 App 不变，归档二阶段暂停。


## 更新 · 2026-12-30 20:30（UTC+8）

公开作业元数据新增8成功、4失败，均保留。双来源 [统一 typed first ACK](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52747225989) 和 [同根开书](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52749521593) 独立隔离成功，早期 fixture 编译失败已修正；[CSV/JSON 合成目录连续提交及独立读者](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52747856705) 成功，真实用户目录、实际所有权与正式 App 未接入。A03 四独立资格/合成作业（[签名状态](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52746516326)、[包字节](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52747460563)、[环境资格](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52749356420)、[合成认证](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52749649940)）按公开交接成功，非实际原片、收件人或原生认证；[Duo 闭屏字号](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52749912082) 仅源码检查。未新增合格 Mac/原生 UI 结果。

三并行专项：新增 [Markdown UTF8 行夹具](../../ci/local-markdown-exact-row-draft/MarkdownExactRowsChecks.swift)，5组纯内存控制，实际既有自适应比较不区分 canonical 等价的字节，现未确定解析缺陷、夹具未编译执行。 [EPUB IDREF peer](../../ci/epub-opf-exact-idref-draft/PEER.review.md) 五输入和夹具、10个精确正反编辑一致，严格字节检查无新增缺陷，但外部命名空间及 manifest/spine 层级未约束，不能扩大准入。 [双来源首次落页边界](../../ci/e02-bundled-joined-origin-root-draft/FIRST_LANDING_ACK_BOUNDARY.review.md) 现旧绑定落页先反馈后写页码，单 setter 替换不足；真实释放绑定呈现代次且当前 ACK 后才更新、拒绝不反馈、首次之后禁用而非回退旧写入。仅静态设计。正式 App 不变，归档二阶段暂停。


## 更新 · 2026-12-30 20:00（UTC+8）

公开作业元数据新增4成功、8失败保留。成功：[实体书签往返源码核对](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52742934248) 仅源码，不是实际视频/SwiftUI/XCTest；[同字节不同文件身份保护隔离复测](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52743477071) 两次先前固定检查失败后修正，仍非真实用户存储/实际 App；[独立校验环境元数据](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52744023295) 不证明真实外部包/认证或原生；[F05 admitted pair](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52745270616) 模型成功，SwiftUI/AX未验。其余校验环境与固定检查失败仍不扩展实际执行，正式 App 未改。Mac 19:11后无新合格环境；原生仍未验。

三专项独立复核：[F05 配对显示 peer](../../ci/f05-admitted-pair-display-draft/PEER.review.md) 23 pins和生成夹具精确一致，先前无效 raw index 失配已覆盖，未见新确定纯逻辑缺陷，实际 async checkedTopic/生命周期另验。[严格新格式 picker 呈现身份](../../ci/d04-held-local-app-ingress-draft/PICKER_PRESENTATION_IDENTITY.review.md) 11 pins；因 makeCoordinator 固定 request/owner/format 而 updateUIViewController 空实现，必须以真实请求+呈现代次挂载，旧控制器不可借用、同次提交/关闭不得相互取消，未实际挂载。[HTML 行字节及精确容量](../../ci/local-html-exact-rows-draft/HTMLExactRowsChecks.swift) 5项纯内存 NFC/NFD 字节、标题、单次 entity、32/33 深度和20,000/20,001行检查；未编译/执行，不改解析器。归档二阶段暂停。


## 更新 · 2026-12-30 19:30（UTC+8）

本轮新8项独立成功：[PDF实体书签反例完整闭包](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52736042760)、[JSON字面/词元](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52737197246)、[有界历史检查点](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738000663)、[A03合成规则一](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738828138)、[五格式联合暂存](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52738967795)、[同记录开书隔离门控](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52739198088)、[A03合成规则二](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52739796843)、[明确首次准入](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52740593580)。A03 两项仅公开作业元数据合成测试，无真实原片、认证或原生。首次准入最新以公开成功作业为准，待更新交接明确边界。PDF stock 4编译单元成功，count1 teaser→多页均中央明确反例，不是正式修复。原公有 [19:11 Mac 再次实际获机](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52737757885)，交接仍 GROUP_WRITE_HOLD，仅基础元数据，无 Xcode/SDK/Duo或新视频。

三并行专项复核：JSON [词元原始字节与容量纯夹具](../../ci/local-json-exact-lexeme-draft/JSONExactLexemeChecks.swift) 5控制， NFC/NFD、转义与65,536字节边界，现解析未见新确定缺陷，未执行。PDF [只读已准入页数投影](../../ci/pdf-shelf-ribbon-count-counterexample-draft/ADMITTED_COUNT_PROJECTION.review.md) 明确源/版本/记录同一真实证明，未知保持pending而非中央/未读、不伪填段落数；仅设计。开书[异步交接增量](../../ci/e02-bundled-opening-ceremony-root-draft/MOUNTED_HANDOFF_DELTA.review.md) 发现同一书ID不代表同次飞入，异步完成后可读到改变的destination；须事前绑定当前动作/代次、独立 prior marker 与受理的预览，旧完成不重新签发。并行持有的 ShelfView/ReaderScreen 适配明确不包括 LibraryView 异步选书与实际根实现，暂不启用。正式 App 不改，归档二阶段暂停。


## 更新 · 2026-12-30 19:00（UTC+8）

本轮新10项独立成功，另上次汇报后补确认 [旧偏好隔离交接](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52731177200)。新通过：[跨书配对](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52731709560)、[Markdown](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52732082429)、[DOCX完整源锚点](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52732312640)、[显式历史连续重入](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52732449277)、[书架布局恢复](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52733249934)、[HTML](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52733691308)、[Word 私有预览副本](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52733983291)、[听书翻页根门控修正](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52734263870)、[CSV/TSV](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52735193873)、[显式新建记录](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52735661102)。后者以公开作业元数据为准，真实 App、用户迁移、Quick Look、原始 Apple Files、AV 音频未验。听书此前 donor 固定校验失败已另行修正。PDF 书架书签位置 [首次失败](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52735478984)，实际错误未核；独立[编译闭包复核](../../ci/pdf-shelf-ribbon-count-counterexample-draft/COMPILE_CLOSURE.review.json) 确认全 ReadingWindow 引用 ReaderLayout 中 TurnPickup，旧3编译单元缺后者；建议准确固定4单元，不改历史夹具、源码或流程，未重跑。

三并行复核：CSV/TSV [单元格字节边界](../../ci/local-delimited-preview-draft/BYTE_EXACT_CELL_BOUNDARY.review.md) 无确定新解析缺陷，现测试 Swift String canonical equality 无法确认 adaptive 保留 NFC/NFD；新增[纯内存4项夹具](../../ci/local-delimited-exact-cell-draft/DelimitedExactCellChecks.swift) 比较每格 UTF8，无实际文件/解析源改动，未执行。F05 [无效配对显示边界](../../ci/f05-cross-edition-partner-cycle-draft/INVALID_PAIR_DISPLAY.review.md) 21 pins 无核心新缺陷，旧 invalid preferred 回退星图却可能以 raw partnerIndex 隐藏 scoped return；实际可达性待验，未来统一 activePair 资格与显示。公有 Mac 仍无新原生结果，正式 App 保持，归档二阶段暂停。


## 更新 · 2026-12-30 18:30（UTC+8）

本轮公开元数据新确认九项独立成功：[EPUB 完整 Linux 依赖/解析](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52726506061)、[PDF 合成不覆盖发布](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52726643469)、[PDF 主记录范围2合法/11拒绝](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52727281562)、[显式原文去向纯命令](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52727754000)、[双PDF隔离](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52729252161)、[显式去向根门控](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52729942452)、[同进程偏好域](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52730283974)、[EPUB8独立文件见证](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52730604664)、[合成 PTS 规则](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52730788135)。最后四项中尚缺新版完整交接时以元数据为准，无真实原生、视频、Apple Files、正式 App 迁移。EPUB Linux-specific guard 后实际完整依赖和6解析控制通过；第8段旧域第二进程读回失败（曾先编译错误），独立见证不替代它。18:30 有 stock Foundation 文件交接独立作业已分配，未确认成功。

三项并行源码复核：显式[目录动作边界](../../ci/e02-explicit-original-destination-draft/CONTENTS_EVENT_BOUNDARY.review.md) 72 pins、纯提议未见新缺陷，实际未拖动的 Done 不得由 pendingPage 伪造成跳转页首；固定与连续[共享编辑器重叠](../../ci/e02-fixed-note-formal-adapter-hold-draft/CONTINUOUS_OVERLAP.review.md) 各19/20 hunk有14个共有锚点、8个后像不同，不可叠加，需共同呈现与同票据明确两种动作，旧 routes 全部 fence。新 EPUB [IDREF 精确字节候选](../../ci/epub-opf-exact-idref-draft/recipe.json) 现有新准入仅拒绝 duplicate，Swift canonical-equal 的 NFC/NFD 单项 idref 可选错键。两处 exact reversible 源编辑仅严格新准入采用已有 E06 exact UTF8 查法；旧默认保留。6项纯内存 XML 夹具未编译/运行；ZIP path/address 别名另验，不触碰旧归档。正式 App 不改，公有 Mac 无新原生验收。


## 更新 · 2026-12-30 18:00（UTC+8）

公开作业元数据新确认四项独立 Swift 成功：[原版书签根门控](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52722296251)、[连续批注全部命令](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52722632756)、[连续批注根门控树固定修正](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52724799454)、[PDF 位置/辅助记录同文件合成测试](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52725285422)。连续门控两次失败为树固定校验，不曾编译；EPUB 两次失败定位 ZIPFoundation 0.9.19 Linux optional 编译，尚未完整解析。DOCX 上轮成功交接已补充确认同源同标志、单 modulemap 平铺及6项合成控制。真实 App、源导入、原生未验。

三项独立源码复审：连续阅读[实际回调路径](../../ci/e02-continuous-reader-note-reservation-draft/MOUNTED_CALLBACK_BOUNDARY.review.md) 发现旧回调先写入再验证，编辑器可改引用、无确认即关闭，原文书签菜单与摘录共享 Int；实际根接入必须以真手势/当前 renderer/typed ACK、独立删除、关闭与取消票据对应，所有旧 writer 先隔离。ZIPFoundation [寿命边界](../../ci/d04-epub-linux-cookie-compat-draft/LIFETIME_BOUNDARY.review.md) 独立复审 Linux guard 正确；另旧上游 EOCD 失败已开流缺少 close，纯源码观察不等于实际资源测量，未改依赖。PDF [主记录范围准入](../../ci/pdf-pair-primary-range-draft/recipe.json) 未覆盖书签/访问/批注/摘录范围的明确后续严格整合缺口；对照 E01 一处精确双向改动，保留旧测试，新增 2 合法/11非法独立纯夹具，未执行。不推断上轮同文件成功失效。原公有 Mac 无新原生结果，正式 App 不改，归档二阶段暂停。


## 更新 · 2026-12-30 17:30（UTC+8）

本轮公开作业元数据确认 6 项独立 Swift 成功、7 项先前失败保留：[同记录多入口](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52718127860)、[原版书签修正测试预期](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52718580623)、[原版书签纳入同记录组合](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52719892159)、[混合根门控 Actor 修正](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52720892936)、[连续阅读批注预留](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52721161756)、[严格 DOCX 平铺测试挂载](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52721372442)。根门控与 DOCX 的早期编译失败不推断正式 App 缺陷；DOCX 新成功以作业元数据为准，实际控制范围待交接核对。两位独立源码复核：原版书签组合未发现新增纯逻辑确定缺陷，真实菜单仍仅以 pendingPin:Int 在 onDismiss 传递，需保留原版书签动作类型与真实 owner/renderer 一次性签发，不能由相同位置推断当下选择。连续预留 25 exact pins 复核无新增纯层缺陷，begin 的当前 exact page+flow 与语义 note 一致不等于真正 ACK 或排除同值 ABA；真实根必须绑定实际动作、ACK raw、owner/renderer。未启用真实根、Apple Files、真实 App 或原生。公有 Mac [17:08 获机](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52716456667)，交接仍为 GROUP_WRITE_HOLD，仅基础元数据，无 Xcode 或 Duo，非产品失败。正式 App 不改，归档二阶段暂停。


## 更新 · 2026-12-30 17:04（UTC+8）

本轮11项独立 Swift 全通过：根级纯命令、[组合连续书签跳转](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52713319767)、[显式进入连续阅读](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52713694591)、[固定阅读器批注预留](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52713798555)、[固定批注命令](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52714861057)、[进入/书签跳转命令](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52715600836)、[合成文件命令](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52713554718)、[双命令历史](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52714589180)、[合成根门控](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52716006579)、[听书会话假后端](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52714954477)、[合成严格复制源读取](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52715856110)。真实 App root/renderer/持久化/Apple Files/音频未验。新增[两类纯 dispatcher 合并](../../ci/e02-combined-root-dispatcher-fixed-note-entry-jump-draft/recipe.json) 实际前像a88ff27，两独立 5+2 edits 双序完全相同69b67457，各 exact inverse；仅两份已过独立夹具 replay 单一 main/独立状态，不证明共享状态或真命令，未编译。连续[批注来源边界](../../ci/e02-fixed-reader-note-reservation-draft/CONTINUOUS_READER_NOTE_BOUNDARY.review.md) 原文手势实际 snapped offset 需贯穿 onQuote 和真正 page+flow ACK；固定 printed 预留不接受 continuous，不改既有保护。C [会话门控复核](../../ci/c-native-session-lease-gate-draft/PEER.review.md) 同步 acquire/release/旧租约拒绝已通过，尚未处理激活中取消、同一会话内旧 utterance；不可假称真实系统停止。原标准 Mac [16:58 排队](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52716456667) 本轮复查尚无分配、Xcode或Duo执行。正式 App 不改，归档二阶段暂停。

## 更新 · 2026-12-30 16:34（UTC+8）

本轮11个独立作业实际10通过，初次异常退出运行器失败、修正后4个受管不同进程检查点通过（仅合成、正常时钟/同文件系统，非断电、正式 App）。连续阅读：[现有 flow 字段](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52708391085)、[原文书签严格身份](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52708661527)、[可见原页词法访问](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52709574913)、[原文书签精确数组](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52709941177)、[既有书签精确跳转](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52710982051)、[连续组合](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52711855855) 实测通过。新增[组合保存书签跳转](../../ci/e02-combined-continuous-saved-jump-draft/recipe.json) 精确26 pins、typed双序相同，strict从实际组合 f4f12eb4 新增唯一既有 jump，alternate仅声明顺序不同，全逆；夹具未编译，无实际 owner/store。E04 [导入笔记减动效补齐](../../ci/e04-owned-note-motion-rebind-draft/recipe.json)，系统或馆内 quiet 策略原四项已实测，typed editor缺相同策略，新两处 exact 源码重绑未编译，不改保存/cancel。C [会话抽象模型](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52710396050)、[E04 原策略](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52707885426)、[合成新选择器桥接](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52707996017) 实测通过。根命令分发器[独立 peer](../../ci/e02-bundled-root-command-dispatcher-draft/PEER.review.md) 现纯提议层无确定新增缺口；真实动作签发/实际持久化和 saved jump 接入另验。正式 App 不改，原生权限阻断持续、归档二阶段暂停。

## 更新 · 2026-12-30 16:04（UTC+8）

实际独立 Swift 五项通过：[不覆盖文件首次发布](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52704664620)、[连续原文批注位置](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52704859017)、[隔离记录 envelope 校验](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52705887649)、[合成新格式暂存](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52706321179)、[连续既有页码+flow精确原始字节提议](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52706614910)。不替代真实 Files、正式迁移、真实 owner/renderer 或原生 App。连续 [peer 复核](../../ci/e02-continuous-pair-lexical-draft/PEER.review.md) 14 pin/strict14 edits+typed2 精确正逆，旧 exact mark不依赖 relocate fallback，未发现新确定缺陷；不能从 acceptedOffset 推出可见实际字形。听书 [全局会话抽象模型](../../ci/c-audio-session-ownership-model-draft/manifest.json) 区分会话与一句请求，禁止未确认旧会话释放时开始新会话，过期 request/lease 不影响当下，未执行 Swift 或实际系统；真实取消/暂停/路由/音频 owned session仍需 native。PDF [隐藏文字边界](../../ci/pdf-hidden-text-visibility-draft/HIDDEN_TEXT_BOUNDARY.review.md)：此前 Linux 合成图像像素一致并可提取隐藏文字，不代表 Apple PDFKit 的文字可见性；新增[测试报告标记候选](../../ci/pdf-hidden-text-visibility-draft/MARKER_PRECISION.review.json) 区分两行完整、部分和无完整匹配，保留历史完整标记，不影响 App/原文/位置，6 抽象条件、未执行渲染。无新合格原生 Mac，正式 App 不改，归档二阶段暂停。

## 更新 · 2026-12-30 15:34（UTC+8）

[不确定写回隔离 latch 与严格新准入模型](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52700303681) 两项实际独立 Swift 通过（仅提取 latch / 无 source link 合成模型）。公开交接补充：[同域不同进程偏好读回](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52700576785) 与[诊断](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52701147756) 失败，fresh reader 找不到目标记录；[独立文件正常退出→另一进程精确读回](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52702025001) 成功，仅合作顺序写者合成记录，不代表生产迁移或 iOS/多进程 CAS/断电耐久。[独立新格式合成目录检查](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52700869865) 实际通过；旧归档与实际 Files 另验，不触碰旧流程。新增连续排版[成对位置边界](../../ci/continuous-note-range-ordered-draft/CONTINUOUS_PAIR_BOUNDARY.review.md)：已存在 ordered annotationTarget 先成功再 onQuote 的休眠 donor，避免重复修补；真实 owner 同步提交原页与 flow mark 待证。C [既有共享语音停止重绑](../../ci/c-shared-stop-current-rebind-draft/recipe.json)，当前 ACK 精确选定后像上4 edits全正逆，保留既有已读完状态，旧 stop 不应清另一 request，尚不证明实际队列/音频系统所有权，未编译。PDF [行号语义边界](../../ci/pdf-initial-source-reverify-draft/LINE_SEMANTIC_BOUNDARY.review.md) 7 pins/三阶段精确正逆，原始 bytes 与 ordinal 并不足证明跨提取环境同一文字；不宣称 PDFKit 实际错位，不改旧记录。公有 Mac 14:57实际获机后目录权限仍 HOLD，无 Xcode/Duo 启动。正式 App 不改、归档二阶段暂停。

## 更新 · 2026-12-30 15:03（UTC+8）

新增六个实际独立 Swift 作业通过：[共享笔记票据/抽象归架恢复/DOCX 路径](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52696103903)，[实际隔离 Word 核心](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52696837239)，[新笔记精确插入提议](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52696982342)，[真实隔离 Foundation 测试域读回](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52698716512)。完整正式 App、真实跨窗口/磁盘持久化、真实 Files 与原生未验。新增[插入 peer](../../ci/e02-bundled-note-cross-entry-authority-draft/NEW_INSERTION_PEER.review.md)，28 pins 与25正反编辑，无已证新问题。新增[隔离 authority 不确定读回 guard](../../ci/e02-bundled-root-fixture-authority-draft/FIXTURE_UNCERTAINTY_LATCH.review.json)：旧设计退役后可重新 acquire，当前候选同实例标记后禁止自动重新取得租约，无清除 API；仅独立 latch 夹具未执行，不是假造真实错误；[真实 owner/window 边界](../../ci/e02-bundled-root-fixture-authority-draft/AUTHORITY_PEER.review.md) 指出早期旧版布局首次延迟签发需真实 nomination，不能仅 page/version。新增[新格式拒收元数据模型](../../ci/d04-strict-admission-rejection-draft/METADATA_MODEL.review.json)，仅独立合成 current stage/digest/catalog witness，未知或不匹配 HOLD，候选/拒收仅模型观察，不执行实际保留或文件操作、不触碰旧流程，未执行。公有标准 Mac [14:57获机及完成基础元数据作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52697482770)，未证明可用工具链、无新增原生结果。正式 App 不改，归档二阶段保持暂停。

## 更新 · 2026-12-30 14:34（UTC+8）

[EPUB 显式身份模式](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52691951499) 与[新笔记真实样书原句投影](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52692448686) 实际独立 Swift 通过；旧书默认保持，来源新笔记的真正创建和写入未证。新增[创建专用票据](../../ci/e02-bundled-note-cross-entry-authority-draft/LIBRARY_NEW_RESERVATION.review.json)：同一 Library 实例与旧 edit 共用一次性 presentation，begin/submit 重新实际调用 source projection、比较当前 raw/source/subject，返回提议意图非字节或存储；6 新正逆 edits，夹具未编译。新增[归架恢复模型](../../ci/shelf-return-recovery-model-draft/manifest.json) 独立 synthetic mount/attempt/checkpoint 状态、保留原绝对期限、取消后显式同代恢复，丢失检查点保持 HOLD；真实 visual completion 和持久所有权另行确认，未编译/执行。DOCX [嵌入目录大小写策略](../../ci/docx-embedding-path-case-draft/recipe.json)：实际 stock 与旧大小写政策不一致，默认保持、显式 strict 新准入才关闭别名，3 正逆 edits 与12抽象条件，不是完整 ZIP 或既有书位置验收；与 EPUB 显式候选两种顺序精确同一源码 `d8d20e1d88e0bb6ce5c9468c799df05101c4b5c8`，未合入其他 provenance/原生。原生 Mac 未新增有效结果，正式 App 不改，归档二阶段暂停。

## 更新 · 2026-12-30 14:04（UTC+8）

[既有笔记精确删除](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52688208155) 及 [EPUB 重复 manifest ID 旧缺陷与修正](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52688850093) 独立 Swift 实际通过；没有真正读写 owner/完整 ZIP 或原生 UI 证明。新笔记 [来源准入边界](../../ci/e02-bundled-note-cross-entry-authority-draft/NEW_NOTE_BOUNDARY.review.md) 13 pins，旧 nil/nil editor 准入不证明新引用是独特原文，现有编辑/删除票据不授予创建；只在已有严格原始记录、独立真实 owner 和原文引用经验证时另设权威，四个抽象插入控制仅设计验证，无提前启用。EPUB [旧书/新增准入边界](../../ci/epub-opf-duplicate-manifest-draft/EXISTING_BOUNDARY.review.md)：全局拒绝可能使旧已收录文件无法打开、缓存仍暴露旧条目，不能改变旧索引/原件；混合 OPF 与外部命名空间同 ID 仍可覆盖。新增[显式严格模式候选](../../ci/epub-opf-explicit-identity-mode-draft/recipe.json)：默认保持旧行为、显式模式拒绝涉及 OPF ID 的混合歧义，3 新精确正逆，16 抽象控制，Swift 夹具未运行或启用；真正目录、权限与导入流程独立。跨书 [确认代次审查](../../ci/f04-alert-consent-generation-draft/PEER.review.md) 精确23编辑/13抽象控制，无新增确定缺陷，不能将系统清空弹窗 binding 当作取消实证。无新合格原生 Mac，正式 App 不改，归档二阶段保持暂停。

## 更新 · 2026-12-30 13:33（UTC+8）

[已有笔记文字/星标精确原始字节](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52684197021) 实际 Swift 通过。新增[显式删除最窄词法候选](../../ci/e02-bundled-note-cross-entry-authority-draft/FIXED_NOTE_LEXICAL_DELETE.review.json)，仅删除现有目标成员和必要的一个逗号，最后一条删除时移除整个可空 annotations 根成员以保持 typed nil；11 prior + 2 新修改精确重建、6 抽象字节和语义控制，未编译或实际保存。独立[三项作业](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52686973325) 中 EPUB 原始 XML 条目/分类动画策略两项实测成功，外观专项失败；后续[修正外观并新增首次提示](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52687296885) 两项均成功。仅把 A06 成功标记整个字符串加引号，保持精确比较和内容源不变；[源码复核](../../ci/a06-typed-appearance-current-draft/FAILURE_STATIC.review.md) 对照两次公开工作流，除触发身份外 A06 唯一修改为引号。EPUB [XML 边界审阅](../../ci/epub-chapter-provenance-v2-draft/STOCK_XML_BOUNDARY.review.md) 覆盖 exact entry 元数据/顺序/UTF-8 文本块，不代表 Swift ZIPFoundation、真实导入或位置；CDATA 未被当前 fixture 覆盖，旧索引版本不可直接修改。首提示纯策略及隔离 Linux prefs 不代表 App 首次展示。无新增原生 Duo 验收、正式 App 不改，归档二阶段暂停。

## 更新 · 2026-12-30 13:03（UTC+8）

[首次访问缺失字段实际 Swift 测试](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52680268935) 成功；显式 opt-in 仅针对已严格准入存在的原始记录。没有原始 key/真实 owner/实际读写证明。新增[已有笔记个人字段精确 token 方案](../../ci/e02-bundled-note-cross-entry-authority-draft/FIXED_NOTE_LEXICAL_PERSONAL.review.json)，10 prior + 2 新编辑，独立源码正逆/hash，原文/证据/其余原始字节不改；显式删除仍独立语义序列化，未编译。新增[归架代次审阅](../../ci/e02-bundled-note-cross-entry-authority-draft/RETURN_GENERATION.review.json) 11 pins、61 已有编辑正反、13 selectors；旧任务可清理后来状态的源码风险，15 真实回归设计尚未执行，不将视觉确认当成持久所有权。EPUB [未决控件状态](../../ci/epub-restore-pending-guard-draft/CONTROL_ALIGNMENT.review.json) 66 prior + 2 新编辑，64 抽象条件通过；听书和设置未决时统一禁用，与 handler 原有门槛一致，未进行完整 SwiftUI 编译。公有 Mac [12:47 真正获机](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52680918431)，交接报告祖先权限仍受阻，未启动 Xcode 或模拟器，正式 App 不改；归档二阶段保持暂停。

## 更新 · 2026-12-30 12:33（UTC+8）

独立 Swift 6.4.3 Linux 实测：[固定页码 token](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52675468308) 与[访问原始字节追加修正](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52676709499) 两项通过。首次访问夹具错误地拒绝 `[ ]`，修正预期并复测；保留真实失败历史，不修改严格 helper。新增[首次访问缺失字段](../../ci/e02-bundled-note-cross-entry-authority-draft/FIXED_FIRST_VISIT.review.json) 休眠候选，仅在显式选择且已严格准入存在的 raw record 时插入唯一根 visited 成员，默认仍拒绝，7 新编辑精确正逆；未编译。新增[根所有权写入审查](../../ci/e02-bundled-note-cross-entry-authority-draft/ROOT_WRITER_INVENTORY.review.md) 18 准确 blob、68/68 范围内文件静态扫描，真实飞出延迟 void 接受、旧回调与连续页/flow 耦合必须在单一所有权迁移中处理，禁止先启用任一 writer。F03 [工作线程复核](../../ci/f03-indexed-retry-current-guard-draft/WORKER_CONTEXT.review.md) 41 精确重建，无新确定过期结果提交缺陷，不做推测补丁。两仓无在途原生任务，无新增 Duo 验收；正式 App 未改变，归档二阶段保持暂停。

## 更新 · 2026-12-30 08:55（UTC+8）

两独立代理复核 [E02 固定页星图四入口与权威写入](../../ci/e02-bundled-note-cross-entry-authority-draft/README.md)。当前选定源 11 输入/77 正反/14 selectors/9 抽象路由，根独立验证最终 blob；三个篡改反例拒绝。四入口已共用来源保护，剩共享 void 保存、归一化后重复写及权威陈旧快照缺口，非三个入口分别绕过。11 固定数据 writer 模型通过，明确在保存与删除前复读现存记录、精确 UTF-8/星标未变零写、保留引文/有序 terms/版本、已调用写入但读回不明不能当零写。休眠验收包，未启用或编译 Swift、无新正式原生/Duo 结果；此前真实 Swift 10 保持独立。归档阶段暂停，Duo 优先。

## 更新 · 2026-12-29 16:04（UTC+8）

[当前验收矩阵](DUO_273_READINESS_MATRIX.md)：公有标准免费 macOS26/xcode-27 三次实际获机，第三受保护目录 GROUP_WRITE_HOLD；原生未启动，不改严格准入。三独立休眠源码：[E06 A06后原有三hook](../../ci/e06-a06-hook-rebind-draft/README.md) 9 pins/42+13+3正反和16控制；[PDF 首次原件再校验](../../ci/pdf-initial-source-reverify-draft/README.md) 4 pins/2前序+1 hunk/5抽象；[F03 同请求一次性原件检索](../../ci/f03-original-once-current-draft/README.md) 6 pins/5前序+7编辑/6抽象。根实际 Python 全部通过，篡改输入均拒。不改App，E06不改或执行任何探针、记录/接收，不推定真实设置遮挡和源位置。PDF无真实竞态/锁声明；F03无真实SwiftUI重入声明。源复核确定原生已有独立折展和字号用例不能拼接为同次通过。无新增 Swift 或原生正式验收；归档二阶段暂停，Duo优先。

## 更新 · 2026-12-29 15:36（UTC+8）

[当前验收矩阵](DUO_273_READINESS_MATRIX.md)：真实源码新增两个独立最窄休眠修正：[A06 导入阅读普通外观](../../ci/a06-typed-appearance-current-draft/README.md) V3，14 精确输入、13+3正反、旧 helper、实际设置 UUID/权威页 guard 与保留写入/笔记/听书；[F05 失焦连续刷新](../../ci/f05-verified-reload-unavailable-draft/README.md)，11 输入、77编辑正反及8抽象分支，不静默转到另一来源。根两组独立 Python 实际通过，拒绝篡改源/已有 helper（A06）；不启用App。其他两线 A07/A09 与E02 14个实际 selector 稳定、F05/E02 Atlas 14个 selector 稳定，当前笔记候选正反无需重复；A06 与旧 E06 诊断第三锚明确冲突，需另审真实布局。保持 15:00 两项真实 Swift 结果，不重跑。无新增合格 Mac 或原生、Duo 优先、归档二阶段暂停。并发 owner 新增独立 EPUB receipt object 源草案，仅保留，未运行或修改。

## 更新 · 2026-12-29 15:04（UTC+8）

[当前验收矩阵](DUO_273_READINESS_MATRIX.md)：[52465680799](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52465680799) C 当前听书 ACK 25项与 [52468622160](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52468622160) F04 组决策语义，真实独立 Swift 6.4.3 Linux 均成功。保留父级确认/实际音频、真实成组记录和 UI 验收，不重复已通过夹具。A07 当前五 hunk+旧 helper 精确重绑 V2 与 A09 现有三修改全排列独立 Python 复验，两个休眠组合无新功能、无产品启用。EPUB 缺旧 signal 与新独立证据接口，记录待验，不修改信号/接收。无合格新 Mac 或新增原生，Duo 优先，归档第二阶段暂停。

## 更新 · 2026-12-29 14:33（UTC+8）

新增[当前验收状态与并行收口矩阵](DUO_273_READINESS_MATRIX.md)：明确真实 Swift 运行范围、当前休眠候选与原生验收先后。三线只读复查：D01/A05 既有两序精确合并，不重复制造候选；A07 当前 typed 预览实际缺少候选、A09 三序精确兼容；Share 确定旧 POST 与当前 typed/单附件后像冲突，新 root-receipt 仅是测试生成/验证源码，不可直接接旧 runner。优先解决已知精确依赖，保留正常原生与原始证据门槛。未新增真实 Swift/原生通过、未改正式 App 或 workflow，归档第二阶段暂停。

## 更新 · 2026-12-29 14:10（UTC+8）

[开发交接](../../HANDOFF.md)：独立52461684144真实Linux Swift E05当前严格rows阅读线索、F03真实匹配helper16例均通过，保留之前五专项及各自范围，不是实际导入/索引/UI/Duo。四线继续：E02实际星图完整原文回跳、EPUB8 distinct cold正常新进程无补滚并用不可变warm viewport约束、C当前真正ACK匹配纯25例准备、F04纯源stage七项Python控制。E02/EPUB新源未编译/真实录像，C/F04纯Swift仍待；真实新PID、同原件／容器与原片、物理Duo分别核验。无在途或新合格Mac，不盲排、不改main或正式签名取证，归档第二阶段保持暂停。

## 更新 · 2026-12-29 13:38（UTC+8）

两新独立公开Linux实际编译运行5个Swift/Foundation程序：E02真实样书引文、E07授权/观测两项、A08保存准入、D03碰撞21例，详见[开发交接](../../HANDOFF.md)和[测试手册](DUO_273_TEST_RUNBOOK.md)。四条独立源准备：F04分组异常释放/精确标题，E05当前严格rows阅读线索，E06实际typed layout被动钩子（不推断字形范围/阅读/推荐），F03当前两函数精确纯fixture。128源码控制及5合成Python测试组，F03另28相关编辑正反；D02 owner单调角度稳定hunk根正反，不是折展原片。三新纯fixture尚未Swift，当前无合格新免费Mac、未原生；原件、实际编辑持久化、Fold内外屏/姿态与光学独立。归档第二阶段暂停，main/签名取证不动。

## 更新 · 2026-12-29 13:08（UTC+8）

[开发交接](../../HANDOFF.md)：D03分类同前缀显示、A08当前直达原句编辑、D02九层实际书籍结果点击及Duo折展正常导航、非TXT生成和新save-root验收记录精确同步。157项实际源码控制、6个Python测试组、3次纯Swift输入准备；未启用或Swift/真实设备验收。两套新独立Foundation夹具待实际合法编译；D02实时内部key/cue、D03动态字体和真实选中、A08旧私人保留与新原句存储/光学、真实Files/UTI/原片独立。现有owner13:05公开手册复核既有typed57/Unicode9/DOCX14，无新增原生，Duo仍优先实际27.3内外屏与折展。归档第二阶段保持暂停，免费Mac未新增合格分配、不盲排，不改签名取证或main。

## 更新 · 2026-12-29 12:51（UTC+8）

两项新的独立实际 Linux Swift CI 成功：52450390979 当前typed record de6001158 + strict helper fd27fa19的57纯 Foundation；52450101357 standalone Unicode9＋DOCX anchor14合成，不能替代真实原件、原生PDFKit/App/Duo。[开发交接](../../HANDOFF.md) 样书严格实际原文/current sheet守卫及非TXT Share/Open生成矩阵root语义修复215源码/准备检查，未运行SwiftUI/XCTest。实际长引文源、边界、真实系统文件/冷启动，B08触感单独验收。用户取消归档第二阶段保持暂停，freeMac尚无合格新分配，不盲排、不改main/签名取证。

## 更新 · 2026-12-29 12:31（UTC+8）

独立公开Linux Swift6.4.3阅读记录CI52446178951实际成功，脚本强制精确 stock 56 JSON+1 Codable marker（非当前typed后像）；当前最新 typed helper/record 同一57项的隔离源码准备见[开发交接](../../HANDOFF.md)，1+6 Python prep通过，实际Swift当前组合仍待。先保留已通过的 Foundation 范围，不重复同批/不算 App、真实存储、PDFKit、Duo。归档第二阶段因用户取消保持暂停，独立其他模块继续核对；无新免费Mac，不动main/签名取证。

Share 单项单附件真实runtime guard与E02原文布局/当前B12组合为独立候选，共63项源检查；真实系统Share/Files/Open与实际Canvas/长文滚动/编辑器保存未验，D01已有修复兼容。含纯record备料70项离线，archive暂停不触碰。



## 更新 · 2026-12-29 12:09（UTC+8）

189项新源码检查：[开发交接](../../HANDOFF.md) F03真实可导航范围与 sticky只读、B12明确编辑器被动证据、D04/D10阶段一history/非递归叶端。现有严格typed authority 保留；异步恢复与D07隐藏暂存/permit/queue非独立启用，真实rollback/冷进程仍待。D05源兼容无需新增候选。另[测试手册](DUO_273_TEST_RUNBOOK.md) owner 09e6ea4 记录已经获机的独立Linux Swift6.4.3 Foundation PDF 30/30实际编译通过（metadata 成功），不是PDFKit/App/Duo。只准备下一不同纯阅读记录夹具，不重跑此前批次，不盲排Mac，不改签名/取证或main。所有本轮新源码未实际Swift编译/原生。

## 更新 · 2026-12-29 11:53（UTC+8）

新F03显式原件核对、无数据库访问/写入、真实来源定位与查询/范围代次、未完整不判零命中候选，45项源控制及独立精确前后像见[开发交接](../../HANDOFF.md)。既有A09布局候选无新冲突，E06 R1 passive旧钩子与 typed VolumeText 当前源不同，待实际带授权渲染/遮挡/真实 forward落点的验证后才允许真实章末触发；不添加虚拟建议。正常快查、来源导航、实际原件、性能/取消、不改数据/真实Swift与Duo原生分开验收。无新免费Mac、不盲排、不改main及签名取证。

## 更新 · 2026-12-29 11:43（UTC+8）

实际听书转页确认65项源码控制/变体/顺序通过；跨 typed reader/Listening intent 的 exact current/source/target/persisted ack 与拒绝停、不更新、不重放候选已交接。E07/audio 实际增量47 inputs、29 prior＋3修复阶段、11最终后像精确，根Python和独立V8，基于前一完整可用E01。仅 source，不是 app/Swift/音频/设备验收。真实新/旧 reader 拒绝保留状态，F05真实Files+来源、E07实际 opt-in 设备、原速Duo内外屏/物理仍分开，免费云机合格分配无，不盲发、不改main/正式签名取证。

## 更新 · 2026-12-29 11:38（UTC+8）

133项新实际离线检查、E07 consent/严格来源、C02/C03完成状态与取消精确候选、F05另一真正受控词表隔离fixture见 [开发交接](../../HANDOFF.md)。保留下面 owner 灯塔/河道实际Files双书计划，独立番茄synthetic seed 不能替代真实阅读/访问。跨 typed read + audio turn 必须处理拒绝、待提交与准确目标后再核对新依赖；未启用未 Swift，D06真实OS授权及Duo real/optical 另验。不盲排云机不改正式签名、取证或main。

## 独立复核 · 2026-12-29 11:35（UTC+8）

- **F05 真词表与跨书回跳。** 固定现有合成导入段「灯塔照着远处。河道绕过村庄。」；只用实际样书派生的「灯塔」「河道」，不补造词。用《雾港来信》第一页的完整灯塔原段作另一侧。真实 Files 导入后核对原件摘要、馆藏书籍身份及段落序号，不能只按相同页号识别两册。两侧分别点按，核对正确书名、完整原段和来源位置。负例：只有首句的旧引文可伴随私人笔记保留，但不能成为引文、跳转或排序依据；「河道」只从独立核验的整段保留。固定源码及夹具 6 项离线通过；新增实际原生还未执行。
- **PDF 书架显示的是「上次核对」，不是实时证书。** 独立合成 8 项覆盖页面所有者、记录版本、书架代次、两份原始记录及原件一致性。真实试验分别让异步读取遇到取消／归档恢复／记录变动，以及在第二次摘要读取前更换原件：都不能显示旧确认标记。另测最后一次核对之后再替换原件，仍显示「上次核对」不等同已验证当前原件；手动发起新核对才能更新。不取持久化写入权限，不新增访问记录或修复数据。PDFKit 和真正冷重开仍待。
- **源码冻结只准备编译。** [246c89d2](https://github.com/jinzhx2026/duo-reader/commit/246c89d2a535c27227cc79198ba875e0a26b7452) 冻结的 181 个源码及夹具输入以仓库清单为准；不含独立 A09。未编译、未启用 App，也不改变原生签名及取证门槛。

## 更新 · 2026-12-29 11:24（UTC+8）

PDF书架与两项隔离夹具准备完成休眠实际源候选，117实际检查；可用整合依赖181原始 blob、57正反＋13替代，146编译/夹具输入引用逐项核对，见 [开发交接](../../HANDOFF.md)。最终 Store4694569 / Librarycdac9735 / PDFVolume1342543 / StarAtlas01e7bbc7。真实 F05 受控词汇/来源/双主题与返回焦点验收仍需专门真实夹具；不伪造旧语料、不更改未获授权的签名/取证或main。尚无Swift/真实 UI/optical 或持久化成果。Duo优先，免费云机合格分配仍无，不盲发。

## 更新 · 2026-12-29 11:15（UTC+8）

真实书架单书核对及中性3D/AX display、旧 AtlasTopicCheck 无宽松备用路径及隔离合成引用访问夹具已作为休眠源码候选，[开发交接](../../HANDOFF.md) 330项实际离线检查通过。PDF独立书架 descriptor/严格原件与侧车、test_collection.sh 临时 Book UI 字段隔离、完整 source membership 与最终组合继续并行；不要把合成访问当真实 reader 访问或把 last-observed 当实时来源。真实 UI/Swift、原件及合法历史、保存/删改、实际冷启、Duo普通/内外屏光学及物理待验。无新免费Mac，不重复未分配任务、不动main/正式签名取证。

## 更新 · 2026-12-29 11:05（UTC+8）

并发交接：`7e2b379` 仅更新 [Duo 原生验收手册](DUO_273_TEST_RUNBOOK.md)；新边界检查保留，依赖基线仍冻结68bdbb2含旧手册 pin，当前应用/候选源码 pin 未变。

实际源候选 [开发交接](../../HANDOFF.md)：成组引文真实 strict directory + 当前原件/代次与重查，开书实际 source/严格 pair 共用只读且健康预览不丢；157项源码及故意错误/禁止检查。书架32项真实源码审计（明确待核对不是未阅读；保留正常丝带/只读单书）；113 blob/35+7依赖重绑基线独立实际核对，须加本轮两个新 source。先解决实际书架中性与已核验标记、确认复用旧 fallback、冻结完整 source dependency；真实 Swift/Apple编译、同段正常和旧分歧预览、不同PID冷重开、实际 Files及双主题、PDF通知/双书、Duo内外屏及普通机光学、实际写前后原件均各自待验。两库无可核实新合格免费Mac，不重复未获机，不改签名/取证或main。

## 更新 · 2026-12-29 10:41（UTC+8）

本轮真实源基线 61747d4，父后继独立测试方案文档 ef61007 无源码变动。三项休眠真实源码候选与独立依赖核对见 [开发交接](../../HANDOFF.md)。合法 text 历史可读、严格星图 canonical 与 private-only、直接 Atlas owner 已有精确候选，909离线检查，Store 5fa464f1 / StarAtlas 1efbdf8b 两序一致；绝非 Swift/原生验收。先补实际 CitationReview 成组引用严格来源/代次和 ShelfView 独立无写 preview（真实源检查、健康一致 pair 保持，旧分歧只中性开书），复核 library shelf display、完整依赖重新冻结。实际验收需正常/旧历史真实原件、读页与预览一致、原键/数据冷重启逐项比较、Direct Atlas 真实保存/删除/旧回调及不确定恢复、PDFKit 通知归因另验、Duo 内外屏与普通机分别原速光学。无新合格云机分配；不盲发、不改签名/取证或 main。

## 独立复核 · 2026-12-29 10:35（UTC+8）

- **星图旧数据只读准入。** 发布的星图读取模型独立 28/28；另做旧数据和私有注释的准入对照 7/7。星图只显示经实际原件核对的整段，不把旧笔记当引文或导航来源。合法旧笔记保留在私人列表，只显示文字和重点；来源丢失或被替换不删除已有笔记；记录歧义或不可读时不展示具体字段、不修复或改写原字节。原生验收需同时观察图谱、私人列表、导航和前后数据，不能只测图谱为空。严格历史格式准入尚未接入。
- **PDFKit 的延迟页码通知。** 发布的调用模型独立 43/43，另做通知归因对照 9/9。真实测试用同一本已校验多页 PDF，分别记录无操作恢复及应用内程序定位、手动翻页、实际 VoiceOver 翻页、PDF 内部链接。同步记录定位开始/结束、实际页码、通知到达、是否触发权威写入和访问记录；无操作时不能写进度或访问。先测真实 PDFKit 行为，不预先拦截所有通知，未触发的输入类标待验。合法旧记录只读预览和双书冷启另验。
- 云机双库无活跃排队或执行；标准镜像版本未变化。没有新增 Duo 模拟器操作、纸面实录或正式产品通过项。

## 独立复核 · 2026-12-29 10:24（UTC+8）

开发只跟踪 `codex/shelf-atlas-273`，以 [6bc21e03](https://github.com/jinzhx2026/duo-reader/commit/6bc21e03f75e7bf6ea070e509ff8016ec67eb843) 的候选为本轮复跑对象。独立 CI 仓库只用于环境观察和测试协调，不是第二条产品分支。

- **书内笔记：** 精确发布模型独立 42/42。下一条原生用例：显式确认删除，实际阅读容器拆卸后重新挂载同一原件；不自动重试、关闭新编辑器、恢复已删笔记或用旧状态覆盖位置。另做不同 PID 冷重开，确认实际持久化。未保存的草稿不承诺跨容器保存。提交前取消与提交后待核对分开，难以稳定触发迟到结果的场景在确定性夹具验证，不把夹具当实际竞态证据。
- **开书减动效：** 精确发布 B10 模型独立 34/34。普通模式与系统减动效在书架点击前就打开，两次都走真实书架、同一本书、同一阅读锚点，保留各自原速短片。只有原片显示同一次开书过程没有退出、没有重挂载且实际完成了设置切换，才能验“动画中途开启减动效”；切换后再开书只能验初始状态。故意延后同书旧回调由确定性夹具另验。
- **PDF：** 现有严格词法发布模型独立 67/67；官方 Swift 归档的签名已核，但本次隔离解包环境未通过，30 项 Swift 夹具没有执行。不要把词法判定算作 PDFKit 调用验证，或把二者算作设备中断恢复。真实 PDFKit 优先看合法旧记录只读、重挂载旧回调不能写入，以及两本 PDF 互不影响的冷重开。

## 更新 · 2026-12-29 10:16（UTC+8）

当前实际工程依赖推进：四个休眠源码候选在 [最新交接](../../HANDOFF.md) 固定后像：阅读页 typed 笔记与 PDF 真实调用已完成源候选；全馆验证星图仅只读接续，直接编辑 owner 仍待；独立 B10 开书减动效与会话身份隔离须真实设置/光学实测。完整组合 CollectionStore 4de2cd37 未应用或编译。下一步先完成 text 合法旧记录非破坏性只读和明确恢复、严格 graph read legacy/private admission、直接 Atlas owner 与整套源码依赖冻结；分别可信 Swift 纯夹具、实际原生编译、真实 Files、原件和双主题、删除/读进度互不覆盖、不同 PID 冷启动、PDF 双书原样往返。没有已验证合格免费 Mac 分配，Duo优先但不重复盲排，不把离线候选算原生通过。

## 更新 · 2026-12-29 09:45（UTC+8）

此页旧表格为历史推进基准，当前以 [接手检查点](../../HANDOFF_TAKEOVER_273.md) 和 [开发交接](../../HANDOFF.md) 为准。S0 当前无合格共享免费项目原生作业，独立目录权限预检两次零步骤取消，不能推断 27.3 工具链失败；Duo 纸面实际启动/编译已发生，但校正后自然开书尚未运行。保留旧范围，不重发同一未分配触发。

独立开发优先收口依赖，而非堆叠候选：① 严格旧主记录／PDF侧车与真实来源词汇、只读兼容；② 共用所有 writer（旧阅读笔记仍缺正式迁移、PDF实际调用点、TXT/EPUB/DOCX、Atlas）和单次票据／UI owner；③ 精确组合重新绑定、独立可信 Swift 夹具及原生编译，确定历史合法记录、异常不覆写、确证不同 PID 的正常冷重开；④ 实际 Files 两主题完整引用、各格式页码／真实字节／听书与 Duo/手机各自原生验收。独立 A09 装饰带实际适配需真实内屏/系统大字体/纹理对照。所有休眠 Swift 包当前只获离线源码与合成检查，不启用任何单一路径、无原生通过。保持正式签名及私有取证门槛、免费共享限制，main 不动。

基线：产品工作分支 `codex/shelf-atlas-273` 的 `df02cb0583cc6bf3de8eb1ff30fce86d3dc8712c`。本轮只加入取证接收校验及测试，不改产品、main 或工作流，不派发云 Mac。以最新 [接手交接](../../HANDOFF_TAKEOVER_273.md) 与 [测试手册](DUO_273_TEST_RUNBOOK.md) 为准；50 项历史范围统计不因此改变。

## 当前状态

- PDF [51764262764](https://github.com/jinzhx2026/duo-reader/actions/runs/51764262764)、DOCX [51786230767](https://github.com/jinzhx2026/duo-reader/actions/runs/51786230767) 均已完成 27.3 SDK / App / 分享扩展 / XCTest 编译预检；两候选未集成、未实际选择文件或确认阅读排版。
- TXT [51744717785](https://github.com/jinzhx2026/duo-reader/actions/runs/51744717785)：系统独立供件 80 字节回读一致；产品馆藏入口仍未得到选择回调。后续启动 A/B [51768896381](https://github.com/jinzhx2026/duo-reader/actions/runs/51768896381) 密文上传成功、结果红；细分阶段及原片未能私下读取，原因不可归为选择器、启动或 Metal。
- 原速逐模块记录优先。用户已认可的外屏右页、双页、翻页、夹签、星图等证据仅按原测试范围保留；内屏封面中间角度、全格式导入、跨屏和真机仍待验。音频专项暂不扩展。

## 按依赖推进，不堆积候选

| 顺序 | 交付及验收门槛 | 当前 |
| --- | --- | --- |
| 0 | 私有接收可复核：合成样本跨授权会话，外层 ZIP 与公开密文摘要、身份、原始摘要一致；不公开原始日志、私钥和录像 | 合成及正式失败回执跨会话核验成功 |
| 1 | 27.3 正式开屏 → 书架 → 馆藏，短 A/B，若失联只诊断明确阶段 | A/B 两臂模拟器启动超时，未到应用；先隔离 27.3 云 Mac 启动 |
| 2 | TXT 系统 Files 实选，原件字节不变，馆藏索引、打开同段、听书入口；取消不得入库 | 等 1 |
| 3 | PDF 和 DOCX 分批：原件保真、文字提取、可选重排、阅读锚点、关闭重开；不支持原版或 OCR 时明确提示 | 编译候选已备，UI 未验 |
| 4 | 内外屏纸张、封面/回弹、红丝带、悬浮星图及同句恢复；Duo 优先，普通机对照 | 模块复查，缺口实录 |
| 5 | 批注、精确出处、跨书知识树/本机模型；再补物理姿态/声音/交接 | 部分证据、按清单逐项收口 |

## 接收校验

`ci/receipt/verify.py` 只离线读取。D09 和启动 A/B 使用独立允许文件清单，合成探针使用既有 random-probe-v1。先核对从官方 Actions 元数据取得的 ZIP SHA-256 和日志中的 SEALED/Cipher SHA-256，再对唯一合法密文条目解密，校验 run、commit、每个成员的字节和 SHA-256，核对声明缺失项；失败回执不得变成通过。拒绝路径穿越、附加/重复条目、错误身份、错误运行及损坏数据。无文件提取和私密内容输出。PDF 等不同格式不混用本接收器。

```sh
# age / age-keygen 来自可信已校验安装；不把密钥复制到仓库。
AGE_BIN=/path/to/age AGE_KEYGEN=/path/to/age-keygen \
  python3 -m unittest discover -s ci/receipt -v
python3 ci/receipt/verify.py /private/receipt.zip --kind start-ab \
  --zip-sha <official-zip-sha256> --cipher-sha <sealed-sha256> \
  --run <run-id> --commit <workflow-head-sha> --identity /private/authorized-key
```

实际本地运行 13 项通过，包括真实 age X25519 合成加密/解密、错钥拒绝、复用现有 D09 封包器的 D09/A-B 对照。**不是跨会话收件或 iOS 通过**；没有恢复旧密钥，没有将新密钥写入工作流。在独立授权会话确认可读取同一合成密文并重新匹配发送前原始摘要后才允许派真正录像测试。若持久位置或项目授权收件不可用，保持阻塞并继续不依赖该通道的离线验证，禁止公开明文代替。

每轮提交前核对工作分支 HEAD 与同项活跃运行；唯一一个正式模拟器批次、最多准备下一批。严禁降级代替 27.3 Duo 验收、付费、修改 main、打 IPA 或把编译/脚本通过写为实际产品验收。更新本计划和项目交接，而非扩大历史通过项。

## 21:20 接收门槛复核

[免费 Linux 单次合成探针 51791226484](https://github.com/jinzhx2026/duo-reader/actions/runs/51791226484) 已完成。使用独立接收身份，跨会话重连后下载唯一合成密文，核对 Actions 官方 ZIP SHA-256、发送端密文 SHA-256、运行与提交，以及发送前合成原始摘要，验证全部通过。仅证明合成云端回执可私下接收，不代表已检查旧 A/B 的实录。

正式 27.3 启动 A/B 未派发；两臂锁定版本和输入 SHA 本地校验通过。实际录屏及诊断的加密包上传公开 Artifact 仍需单独获得授权，未获授权前保持阻塞，不公开明文、不另开绕行。可独立验证的离线工作继续。


## 21:55 正式失败回执与下一步

[启动 A/B 51792224758](https://github.com/jinzhx2026/duo-reader/actions/runs/51792224758) 的两层摘要、run、commit、封包清单及成员校验均通过；首次取得本次真实失败回执，私有接收已通。A/B 两臂为 Xcode 27.3 (27C47)、SDK 27.3；均在 `boot` 阶段报 `TimeoutExpired`，均无原片／PTS、无应用事件；清理阶段亦分别有超时。没有证据证明实际运行的 iOS 已成功启动；没有进入 XCTest、应用或馆藏，不归因于应用闪退、Metal 或文件选择器。本次未恢复旧回执。

下一步只运行一个空白 iPhone 17 27.3 云 Mac 能力隔离探针，无产品、无录像、无用户内容；分段记录 boot、bootstatus、设备状态、SDK/运行时型号版本与清理的固定状态和耗时。只有同版空白设备可用才修订正式用例启动门槛及更细诊断；若探针仍失败，先排查环境，不盲目重跑两组产品构建。继续使用公开开发分支和加密证据通道，密钥及原文不公开，项目完成后才处理仓库转私有。


### 22:14 空白模拟器探针先停在运行时门槛

[51796082315](https://github.com/jinzhx2026/duo-reader/actions/runs/51796082315) 通过 arm64、Xcode 27.3/27C47 与 SDK 27.3，但此台云 Mac 的 iOS 27.3 可用运行时检查失败，未创建设备、未执行 boot。不能把这次结论直接归因到此前已通过运行时检查的 A/B。修订空白探针：和原 A/B 一样，只在缺失或不可用时由 Xcode 下载精确的 27.3 iOS 运行时，独立核对安装结果后再做原定唯一设备启动对照；仍不加载产品，不退版本，不重复正式 A/B。


### 22:18 离线补强启动 A/B 安全门槛

不等待云 Mac，先改测试框架而非产品：boot、bootstatus、设备列表、型号、版本、确认与初始应用状态分别记录阶段、固定状态与耗时；boot 命令非零不能当作应答成功，仍必须 bootstatus 成功、核对真实设备与版本、检查无既有 DuoReader。上一臂必须确认设备已经删除且清理无超时才可运行下一臂；否则 B 明确记为未执行，不消耗第二次产品构建。新增 8 项 Linux 模拟调用单测通过，涵盖阶段超时、非零、错误机型、既有应用、清理错误及 B 拒绝；它们不等于 iOS 测试。正式 A/B 工作流仍锁定旧 SHA，不派新原生批次；待空白探针通过才更新工作流以绑定这次新脚本和测试。


### 22:49 持续开发：TXT 导入验收加固

[补装运行时探针 51798210032](https://github.com/jinzhx2026/duo-reader/actions/runs/51798210032) 无执行步骤即取消，无作业日志；不是运行时下载或应用故障。最新测试手册已分清运行时与云 Mac 分配。暂不盲目派发重复原生批次。

继续离线推进 D09：`ci/d09/d09.py` 现在在汇总时再次核对真实 picker 回调、原件字节、唯一馆藏索引、完整出现/消失标记与正确 27.3 设备、XCTest 单项通过、两段独立录屏及原始摘要；拒绝符号/硬链接替代、重复 JSON 键和错用旧回执。新增 12 项合成反例测试；与原 13 项回执、8 项启动诊断合计 33 项离线测试全部通过。没有改变产品源代码、供件文本、27.3 门槛或主分支；现有旧 D09 运行是历史固定输入，未来正式派发时才重新锁定新脚本摘要。合成测试不等于真实导入，单独取消后不入库的负例仍需实际 UI 验收。


### 23:20 PDF/DOCX 接入前的离线基线门槛

新增 `ci/format-candidates/check.py`，从明确 Git ref 读取已编译过的候选补丁及三个合成原件，检查祖先、产品/分享扩展/项目配置基线、固定摘要，并在两个独立临时目录分别应用补丁。实跑 `68b21f204425c3b032c1c28e8c3671bd474c685b`：产品文件仍与两份编译基线一致；PDF 两样本和 DOCX 一样本摘要相符，各自补丁干净应用。5 个合成 Git 回归对照通过（工作区脏文件不影响已锁 SHA、实际产品改动/补丁改动/样本改动/范围错误拒收）。使用：`python3 ci/format-candidates/check.py --repo . --ref <exact-commit>`。此门槛不运行 Swift、不启动模拟器、不代表实际导入。

源代码核对：PDF、DOCX 候选共改 `Config/Inbox.swift`、`DuoReader/CollectionStore.swift`、`DuoReader/PersonalShelf.swift`，各自后像不同，不能直接叠加；必须在单项实际验收后显式整合格式列表、大小上限、归档保真、提示和阅读入口，并重新编译/回归 TXT/EPUB。另 `project.yml` 中系统打开/分享扩展 UTI 目前仅列 TXT/EPUB，`Share/ShareViewController.swift` 也只有这两种 fallback；故现有 PDF/DOCX 编译不证明系统分享或从其他 App 打开可用，本轮只准备应用内 Files 菜单实选，不扩大支持范围。


### 23:28 公共免费 27.3 空白机能力通过；恢复正式入口对照

[51804553207](https://github.com/jinzhx2026/duo-reader/actions/runs/51804553207) 在标准免费 `xcode-27` 上通过 `NATIVE_273_READY`：Xcode 27.3/SDK 27.3，经 Xcode 精确安装 iOS 27.3（约 200 秒），iPhone 17 创建、boot（6.2 秒）、bootstatus（120.2 秒）、真实设备状态查询（34.2 秒）、型号及运行版本、关机/删除/确认消失全部成功。相同上游镜像也有成功实例，不能把超时报告当所有机器必失败；未进入应用，27.2 兜底未执行。

[下一正式 A/B 51807115097](https://github.com/jinzhx2026/duo-reader/actions/runs/51807115097) 已排队，提交 `0c7eb85e50693aa8436733595ee8b67466a3d36e`。两臂仍锁定原 A/B 产品提交，不修改应用；接入 8 项已通过的启动/清理回归，依据此次真实查询耗时放宽设备列表、身份查询、清理超时，明确 27.3 运行时确认及加密回执。公共免费 Mac 一项工作，不降级、不公开原片。拿到真实报告后才判定应用启动或馆藏入口是否通过，再运行 TXT 正式选择。


### 00:00 正式 A/B 云机仍待分配（2026-12-26）

[51807115097](https://github.com/jinzhx2026/duo-reader/actions/runs/51807115097) 于排队后取消，作业无步骤、无日志／回执；未运行，不计应用测试失败。之前空白 27.3 设备实际就绪的阳性证据仍然成立。保持公共标准免费 `xcode-27` 线路，等待有可用分配再重新绑定；不立即做同设置连投。官方 [`macos-26` 镜像清单](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) 只列 Xcode 26.x，不能替代所需 27.3。同步保留已核验的 PDF/DOCX 编译、38 项离线回归与所有产品实测缺口；不降版、不动主分支、不买额度。


### 03:20 DOCX 合成正反样本矩阵（2026-12-26）

新增 `ci/docx-matrix/` 和 [验收门槛](docs/testing/DOCX_REJECTION_273_CASE.md)。从已有固定合成文件生成两份正例及八份拒收反例，覆盖脚注缺失、外部主关系、错误文档类型、XML、重复/父路径、CRC 与加密标志；逐项 SHA、两次生成一致，5 项生成器回归通过。不改既有候选、不启动产品或 Swift；密码保护不是此加密标志样本的结论。后续原生解析、真实 Files、馆藏、重开和拒收不入库分开核验。当前 TXT 直送 51826621255 未分配即取消，不重复派发或降级。


### 05:20 TXT 正式直送新窗口（2026-12-26）

相隔数小时核对分支及公共 Actions，无活跃/排队作业，重新派唯一一项 [51849495132](https://github.com/jinzhx2026/duo-reader/actions/runs/51849495132)（触发提交 `5fe38bcd6e5edb52804e4c2cfc5237c00fe975b0`）。保持直送供件及正式 Files 点选、字节、馆藏、阅读断言原样。复用已测试的 27.3 启动诊断与设备身份、初始应用检查、清理确认；精确运行时预检、12 项 D09 离线回归和较宽作业时间上限，避免旧超时截断回执。只用公共标准免费 Mac，单项测试不降版本；此次加密包的专用接收身份已在授权会话验证，可私下复核，原片/密钥不公开。不改应用、不宣称已执行。


### 05:46 已复现正式 TXT 白色系统选件面板，单变量候选（2026-12-26）

[51849495132](https://github.com/jinzhx2026/duo-reader/actions/runs/51849495132) 正式实测：公共标准 Mac、Xcode/SDK/iOS 27.3、原生 iPhone 17；设备启动、清理确认及工作流输入、12 项 D09 回归通过。授权私下接收的 `d09 fail` 已核对外层 ZIP、密文、run/commit、内部成员及原片 SHA。XCTest 1 项失败，`reader-system-picker controls inaccessible`。供件系统「我的 iPhone」保存成功，正式应用冷启到书架/馆藏成功，点击「本地」、馆藏 sheet 消失、UIKit picker 创建；但未见可用选择控件，回调／原件字节／馆藏三项均 false。两段原片完整解码退出 0，分别 262 帧/22.567 秒、1193 帧/224.562 秒；最大帧间隔 3.572/60.338 秒，解码输出有时间戳告警。按 3/7 秒抽查关键画面可见供件保存、正式书架、馆藏及白面板，未人工逐帧或全程原速播放，不验动画及响应速度。无新成功导入，不把 XCTest 结束后回桌面当成已证实应用闪退。

同一系统供件方原生打开选件器用 `asCopy: true`，产品用 `asCopy: false`，另有多选、类型、展示路径差异。因此只做一个可逆候选 `ci/d09/copy-mode.patch`：仅产品 picker 的 `asCopy` 置 true，保持多选、类型、原展示次序、回调、BookInbox 原件暂存、所有产品断言及供件方式不变。原固定基线与补丁字节分别锁定，临时应用后核对唯一源文件及候选 SHA；未把候选合入产品源。12 项离线回归通过，临时工作区验证默认原版、错用模式拒绝、显式 copy 模式成功，不是 Swift/iOS 结果。仅当实际 Files 选择和原件、馆藏、原文全部通过才考虑接入。[51852882915](https://github.com/jinzhx2026/duo-reader/actions/runs/51852882915) 已排队，触发提交 `f651a0a501145b03e20229a19409e56cd9ec82eb`；仍仅一个公开免费 27.3 Mac，原片加密、不改主分支。


### 06:06 D09 复制模式原生导入通过并接入修复（2026-12-26）

[51852882915](https://github.com/jinzhx2026/duo-reader/actions/runs/51852882915) 在公开免费 xcode-27、真实 iPhone 17 模拟器 iOS 27.3/24C64 上通过 XCTest 1/1，启动、清理亦确认。私下校验授权加密回执（ZIP、密文、run/commit、成员摘要、原片摘要），结果为 d09 pass；回调、80 字节原件、唯一馆藏均 true，handoff/created/dismissed/selected true、cancelled false。实测供件保存→正式冷启→馆藏→本地 Files→「我的 iPhone」→选中文件→Open→馆藏恢复→原文两段→朗读入口可用。两段原片分别 316 帧/26.833 秒、1775 帧/142.783 秒，完整 FFmpeg 解码退出 0；最大帧间隔 3.775/5.772 秒，10 秒抽查关键画面确认上述链路，未全程原速逐帧检查，不验动画/速度。仅一个阳性对照，不宣称所有云机和文件提供商均稳定。

将原生实测候选唯一一行 asCopy: true 正式接入开发分支（PersonalShelf.swift 后像 SHA-256 1b9555becbbe838f5ccf274f44d3ba9f5723f8e8de6157dbc7f0ee904f08c6e5）；保持同一类型列表、多选、协调器、回调及归档逻辑。历史 copy-mode.patch、原始工作流及历史格式编译证据保留，不重复贴补丁。下一步先在实际接入基线上准备取消不入库、再次打开和 TXT 阳性回归；两份 PDF/DOCX 原补丁在 picker 行有上下文冲突，历史 drift gate 应拒收新基线。需独立重基到此一行修复，保留 copy mode 并重新编译/实测，绝不将旧编译算作新基线通过。仍不动 main、不降级、不买额度、不公开原片/密钥。


### 06:10 PDF/DOCX 独立重基门槛通过（2026-12-26）

新增 `ci/format-candidates/rebase_copy.py`：锁历史编译候选、实际 TXT 通过后的接入提交 `de2f9c57f752ec1bc0b961b2becc6a8107b866e5` 和两份固定补丁／样本。只修订两份候选的 picker 上下文以及该文件 Git blob index，不变其格式逻辑；在两个独立临时目录应用，校验每个输出文件与历史候选逐字节相同（唯一例外为已验收复制模式）。新 PDF 补丁 SHA-256 `c3dbe8db425b9a0fe04e7ed4cdcf63d9cc0c469e2f98390c12ff51e9f51ef0df`，新 DOCX `2b42ba12a2e464bdd4ad0d7d127678918b35789a8d33b2bb6391e718fdd11126`。两次生成一致，旧门槛拒收新产品、重基门槛拒收未接入旧版本和重复输出目录，11 项回归通过（新 6 项）。两个候选仍互斥，不叠加，未重编译或实选。生成命令：`python3 ci/format-candidates/rebase_copy.py --repo . --ref <接入后明确提交> --out <新目录>`。下一轮以单项真实取消/阳性 TXT 回归为先，再分开 PDF 和 DOCX 原生验证。


### 06:15 TXT 取消回归独立原生批次（2026-12-26）

[51855612288](https://github.com/jinzhx2026/duo-reader/actions/runs/51855612288) 已排队，触发提交 `dba99264711a90b2951f235b9de537b18c1d67d1`。唯一公共免费 xcode-27，27.3 原生 iPhone 17，新设备和清理门槛不变。专门验证正式馆藏→实际 Files→第一次未选择即取消、第二次选中文件但不点击 Open 即取消、两次返回初始空馆藏；真实取消 delegate 计数恰为 2，禁止任何导入回调、最终书目及回收站为空、无 TXT/EPUB 原件、无 Incoming 残留。独立 case 和 checks schema；不能拿取消回执当 TXT 阳性通过，旧阳性逻辑与门槛保留。20 项 D09 离线回归通过（8 项新增），真实接入源的两种测试准备及全部工作流锁定摘要通过。另 11 项格式门槛回归、两份重基后像再核对通过。这些不是新 Swift/UI 结果；等本批私密证据确认再推进 PDF。录屏和诊断维持授权加密传输，主分支未动。


### 06:31 取消回归未分配云 Mac；并行准备首项 PDF 原生验收（2026-12-26）

[51855612288](https://github.com/jinzhx2026/duo-reader/actions/runs/51855612288) 在分配前取消，作业无步骤、无原片或回执。没有执行取消测试；不算产品故障，也不能据此清除负例门槛。保留已实际通过且接入的正向 TXT。暂不按同设置立即连投。

新增 `ci/pdf-d09/`：固定三页合成 `HarborMixed.pdf`（文字／纯扫描／不同文字，SHA-256 `a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5`），再次生成与历史 SHA 一致，Poppler 原页像素和文字层逐页核对通过。与已重基 PDF 补丁单独使用，供件 App 仅通过系统 export 保存；真实正式 Files 选件后，验收唯一入库和精确原件、原版→文字重排、20→22 磅、扫描页原版及无 OCR 提示、关书重开到第 2 页、第 3 页恢复重排及 22 磅、显式原版返回第 1 页的保留。新增独立收集门槛，要求精确选件回调、原件逐字节相等、唯一馆藏与最终逐书持久设置、实际 27.3 单项 XCTest、录像摘要和时间戳及按序 UI 标记。7 项离线证据反例单测通过；真实接入基线临时应用 PDF 重基补丁、候选 6 个源文件摘要与供件/测试安装检查通过。未运行 Swift、PDFKit、模拟器或实际原版画面；尚不验缩放、第二本设置隔离、分享入口和全部 PDF 类型。新 runner 已准备但不触发云机，下一轮仅在分配条件满足时锁定一个公开免费 27.3 原生批次。原片仍私下核验，不动 main。


### 06:50 公共免费 Mac 已分配，混合 PDF 原生批次启动（2026-12-26）

Joseph 再次要求持续推进。核实取消回归上次未分配、当前无重叠作业；不盲目重投同项，先派独立 PDF 原生候选，保留取消负例待验。新工作流 [51859992580](https://github.com/jinzhx2026/duo-reader/actions/runs/51859992580)，触发提交 `fcda26e58e178ca1402957928ee62241ac90224c`，实际已分配标准免费 Mac，作业 Set up job 成功、Verify and encrypt 运行中。锁定真实集成基线、独立 PDF 重基补丁及全部供件/脚本摘要，深度 64 仓库离线实测 18 项回归、单补丁范围和候选准备通过；仍不能把分配/预检当 PDF 实际通过。持续推进独立 DOCX 及其它离线工作，等原始加密回执实际核验后再判定，仍不付费、不降版、不动 main。


### 06:54 PDF 公共云机运行时，继续 DOCX 独立解析矩阵（2026-12-26）

新增 `ci/docx-matrix/main.swift` 和 `run_host.sh`。不启动第二台 Mac：首项 PDF 原生批次仍运行中，独立准备 DOCX 后续宿主原生解析。脚本只接受重基后四个 DOCX 产品源文件精确 SHA、Xcode 27.3 和既有固定 ZIPFoundation 提交，生成已固定的两正八反样本（manifest SHA-256 `a5810b82cc5046e7e935db59d751ea63719617b8411a746c39f783a09f9a9790`）；正例两个不同原件哈希，分别从文件和内存快照读取 11 段中文、标题层级、表格、脚注、图片提示，BookInbox 暂存原件逐字节不变；八反例两入口均须返回确切的 ImportedBook.Failure 类型，原件未改且不把加密标志样本称为真实密码文件。生成器 5 项离线回归、当前分支实际 DOCX 独立重基和四个源摘要、manifest 与 shell 语法检查通过。未编译或运行新 Swift 宿主矩阵，亦未执行 DOCX Files/馆藏 UI。后续与单项 DOCX 原生批次组合，仍要分别报告解析、iOS 构建与实际 UI，不叠加 PDF 候选。


### 06:55 同步完成 DOCX 正例实际 Files 验收用例（2026-12-26）

新增 `ci/docx-d09/`，以重基后的固定合成 Harbor.docx 原件（SHA-256 `8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2`）经系统真实保存和正式 Files 选件，不写入产品容器。验收 11 个确切段落、标题／表格／脚注和图形占位、明确原版暂不可用提示、阅读工具与重开内容；短文本可能一屏读完，不宣称非零段落恢复。独立回执核对真实回调、原件、唯一馆藏、合法持久段索引、27.3 XCTest、原片摘要及按序 UI 标记。7 项离线证据回归通过，实际分支独立重基及临时供件／源摘要／UI 准备成功，未运行 Swift/UI。宿主两正八反与实际拒收仍待验。PDF 云机仍在运行，不启动第二台。


### 07:04 公共 PDF 仍在运行，补上 EPUB 正式 Files 与非零段落回归准备（2026-12-26）

不重复旧的模拟注入 EPUB 听读用例。新增 `ci/epub-d09/`：稳定生成全合成 PocketOrbit.epub（5481 字节，SHA-256 `c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a`），16 段具有区分标志的中文、题名「潮汐回声」、作者「合成校验」，ZIP manifest 顺序与 spine 相反、跳过非线性导航；离线独立核对书目、ZIP 和文字顺序。真实系统保存→正式应用 Files→精确选件回调与原件→唯一馆藏及题名作者→第 1、8、9、16 段内容和顺序→关书重开不滑动恢复末段，必须存下非零且至少第 9 段索引。独立证据校验精确字节、书目、真实 27.3 单项 XCTest、两段原片摘要及按序标记。9 项离线回归通过；在实际复制模式接入基线上临时准备并核对六个源文件、供件与测试摘要通过。尚未执行 Swift/UI、朗读语音或封面及全部 EPUB 兼容性；仅准备下一批，不与正在运行的 PDF 抢云机。当前 PDF job 仍 Verify and encrypt 运行中，无终态证据。


### 07:12 混合 PDF 实测复现选择器加载延迟，单变量就绪复测（2026-12-26）

[51859992580](https://github.com/jinzhx2026/duo-reader/actions/runs/51859992580) 在免费标准 Mac、iPhone 17 27.3/24C64 上通过 18 项离线门槛、候选准备、Xcode/SDK/运行时及实际编译、正式冷启动至馆藏、供件真实系统保存、点击「本地」和 picker 创建/设备清理。XCTest 0/1，`reader-system-picker controls inaccessible`，callback/byte_match/catalog/persisted_page_mode 均 false；未实选、未实际 PDF 阅读。已私下核对加密回执外层、密文、run/commit/成员及原片摘要。两段原片完整 FFmpeg 解码退出 0：131 帧/23.880 秒、957 帧/257.612 秒，最大帧间隔 4.037/60.277 秒，无云端 PTS（失败先结束）。8 秒抽样与 48–76 秒窗口 2 秒抽样看到白色面板后**最近项目及浏览标签确实出现**，随后测试结束返回桌面。旧测试 reader root 仅 5 秒查询后即时判定 Browse 不存在；早期层级没有控件，但后续原片出现了。故优先判断为测试就绪窗口太短／系统远程控件暴露较慢，不能据此断定 PDF 解析失败、产品闪退、所有 copy 模式稳定或精准加载时长。录像帧时间不验动画性能，也没有证明控件最终可实际点选。

只变 PDF XCTest 的 readerRoot：最长 45 秒轮询实际可访问、可点击且 enabled 的本机位置／Browse 标签，最多一次每种导航，直到真实本机根目录出现；未出现仍失败。供件路径、实际选择和唯一性、原件／馆藏／阅读／重排／持久校验一项未放宽，产品和两份格式候选原样。18 项离线门槛、工作流语法、锁定输入摘要及实源准备通过，Swift 仍待新实际运行。唯一复测 [51862502494](https://github.com/jinzhx2026/duo-reader/actions/runs/51862502494) 已排队（提交 `9370788256bcb2db69e1e6f04554135ac13b7302`）。仍只用免费 27.3、不改主分支；真正证据再决定是否应调整产品 picker 展示方式并传播本测试就绪修订到其它用例。


### 07:16 格式后续合并与出处能力边界复核（2026-12-26）

继续在唯一 PDF 云机复测运行期间做源代码审查，不改变产品基线。新 [格式能力及合并门槛](docs/testing/FORMAT_INTEGRATION_273.md) 明确实际本地导入、系统打开／分享、同句原段和 PDF 页级出处、归档恢复、Duo 原生形态分别验收；追踪到现有 Share 的位置式 UTI fallback、`syncPassages`／`AtlasSourceCheck` TXT/EPUB 白名单及 Atlas 所有书目展示、回收恢复仅检查文件存在等后续须解决的边界。DOCX 可用一致原段解析扩展，PDF 不应伪装成原段或 OCR。先保持分项原生候选，待实际证据通过才逐项合并并重新验收，避免因提前改产品阻断现有已准备的真实测试。


### 07:34 PDF 第二批实测浏览已点选，第三批分阶段复测（2026-12-26）

[51862502494](https://github.com/jinzhx2026/duo-reader/actions/runs/51862502494) 实际 iPhone 17/iOS 27.3 编译、冷启动、供件系统保存、馆藏、picker 创建和清理通过，XCTest 0/1，`reader-system-picker root not ready within 45s`。私下验证加密回执全部摘要并检查原片；两个原片 142 帧/22.020 秒与 1786 帧/159.048 秒，完整 FFmpeg 解码退出 0，最大帧间隔 3.710/26.705 秒；10 秒抽样显示白面板后到 Recents，实际测试点 Browse 标签后原片出现「我的 iPhone」标题。日志从 inventory dismissed 到实际 Browse tap 约 50.26 秒，故共享 45 秒总窗口在导航动作时已耗尽；不能当作正常产品速度，也不能称 PDF 已选中。callback/byte_match/catalog/persisted_page_mode 均 false，handoff/created true，selected/dismissed/cancelled false；无实际原文。未证明产品闪退或文件解析故障。

新测试只将旧单一上限拆为初次容器/控件加载 80 秒、真实 Browse 动作后 45 秒、本机位置动作后 40 秒，实际文件出现 60 秒与确认 35 秒分段等待；只有真实导航动作才重置对应期限，最多各一次，不盲点，保留文件唯一性、真实选件、回调、馆藏／原件／原页／重排与持久模式等全部断言。记录 readiness 耗时及超时阶段，不能用加等待掩盖真实设备性能问题。18 项离线测试、锁定 SHA 和实际源准备通过，产品及 PDF 候选一字未改。[51864868081](https://github.com/jinzhx2026/duo-reader/actions/runs/51864868081) 已获公共免费 Mac，Verify and encrypt 正在运行，触发提交 `3d9fa4ea6c8af251a07afaaed591e10d34523958`。若仍未真实选择，按实际阶段重新判断呈现／系统控件／供件问题，非无限延长。Joseph 确认无需登录仅 Linux 的 Altare，因为不能提供所需 macOS/iOS/Duo 环境；不创建资源、不购买额度，保持此唯一免费 27.3 原生批次。


### 08:01 PDF 字号候选排队时，延续后续格式的实测准备（2026-12-26）

PDF 第三次 [实测 51864868081](https://github.com/jinzhx2026/duo-reader/actions/runs/51864868081) 已证实分阶段就绪方案能在该次模拟器真实完成选择、原件校验、馆藏及第一页阅读；不等于所有设备加载稳定。字号控制的下一独立候选 [51867659659](https://github.com/jinzhx2026/duo-reader/actions/runs/51867659659) 已触发，候选 commit `6c5a18c7d74b682789030503bbaffaf72f9acf0e`，仍待云机原生全链结果。

在其等待期间只把已经实际完成 PDF 选件的 readerRoot/pick 阶段就绪逻辑原样迁移到 DOCX 和 EPUB 用例。初始 80 秒、真实 Browse 后 45 秒、实际本机位置动作后 40 秒，具体正确文件出现 60 秒，确认控件轮询 35 秒；一次真实动作、没有盲点，没有更换两种文件的精确匹配、无产品或供件改动，所有实际选件、回调、原件、唯一馆藏及原文/重开断言保留。DOCX SHA-256 `f938effa40a17d603edebe943e67b91206dc1b62baaa42f47fe047063ae6063d`，EPUB SHA-256 `08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed`。独立 DOCX 重基、两种断言源准备、精确供件检查及 7+9 项离线回归全部通过；没有实际 DOCX/EPUB Swift/UI 结果。下次独立免费原生任务用新摘要，不与已触发 PDF 同时抢占云机。


### 08:24 PDF 字号自动验收全绿，转入 DOCX 独立原生验证（2026-12-26）

[51867659659](https://github.com/jinzhx2026/duo-reader/actions/runs/51867659659) 对精确候选 `6c5a18c7d74b682789030503bbaffaf72f9acf0e` 的免费 27.3 原生工作流全绿。公开固定阶段确认回归、候选、工具链、运行时、加密及 native-outcome 均成功；锁定脚本明确要求 XCTest 单项通过，真实导入、原件/馆藏、22 磅、第 2 扫描页关闭/重开、第 3 页恢复重排、显式原版模式、最终位置和字号存储，及原片 SHA 和云端解码门槛，故这些程序断言已通过。外层 ZIP SHA-256 `448576337d89092ad2fdb1adbae58c0d39940d8c46536283b2b5e11f489097ac` 与单个 age 密文 SHA-256 `85a645d2dd529872f3667f1c9e521729992eeafb68bb5df270e7764d3a95d567` 已独立下载验证。此前临时接收环境清理使此轮旧解密身份不再可用：只能确认工作流程序验收及密文完整性，未私下解密或查看此轮原片，**不算最终视觉验收，暂不合并 PDF 产品候选**。此前已实际核过的第三轮真实导入/首屏重排及 TXT 独立证据不变，代码和交接均保留。

重新建立独立接收身份（只公布公钥，私钥不公开），真实 age 合成回执和 sealer 14 项回归均通过；再次连接后同一私有身份认证合成回执成功。当前转入独立 DOCX 原生 [51870358595](https://github.com/jinzhx2026/duo-reader/actions/runs/51870358595)，提交 `1cc2f56a6563392f6fff5af75cfe4350dacd0343`。只新增精确单次工作流及 DOCX run.sh，将既有宿主两正八反矩阵在准备测试观察器前运行（原始候选源摘要不变），明确分开 host 与实际 iOS UI 结果：host 即使失败仍尝试 UI，最终两者均须通过，完整日志/原片只有加密回执。5+7+11 项离线回归、独立重基、所有固定摘要和工作流/脚本语法已通过，尚无该批 Swift/UI 结果。唯一公共免费 27.3 Mac 作业排队，不与 PDF 同时运行；DOCX 后安排用当前有效回执接收身份补齐 PDF 原片，随后 EPUB/取消负例及整合验证。仍不动 main、不买额度、不降版、不发 IPA。


### 08:31 取消负例准备延续（2026-12-26）

DOCX 原生批次仍在排队，不叠加第二台 Mac。取消回归的旧批次未获分配、未执行，仍不能记为通过。这次将 PDF 已实测成功的 readerRoot 阶段逻辑原样迁到 TXT 正式 Files 双取消负例；初次 80 秒、真实 Browse 后 45 秒、实际本机位置后 40 秒，唯一文件可见 60 秒，第二次选中后确认控件与关闭控件最多 35 秒。用例要求第一次不选，第二次选中但绝不按 Open，两次均须实际按取消、返回馆藏；两次回调计数、无导入回调、无原件/待处理入队/馆藏及录屏独立证据条件保持不变。新 `ci/d09/FilesCancelTests.swift` SHA-256 `3a7c1e6785eb3299b2162278f15c60303986b83c8c2a76ef3d7489d6855a154a`。实际当前复制模式基线的隔离准备和 20 项离线 D09 回归通过；没有新增产品改动，Swift/UI 仍待排期。历史工作流不重写、不触发；后续在无活动作业时为该新输入摘要及届时 HEAD/有效接收身份单独绑定。


### 08:59 DOCX 实际解析和原生阅读验收通过，PDF 补齐原片（2026-12-26）

[51870358595](https://github.com/jinzhx2026/duo-reader/actions/runs/51870358595)，精确候选 `1cc2f56a6563392f6fff5af75cfe4350dacd0343`。授权加密回执 ZIP SHA-256 `239012c0d128880d36113b0c48042df967d346b58b337c8fdba3822a6a93b367`、密文 `d450a6ce4b64240984b52a15958e63f9aeba2aad1fbfb6933aac135c7f665087`，新接收身份私下验证全部成员、原片及 run/commit，成功解密。macOS 宿主解析矩阵两正八反全部通过：两份合成原件均 11 段和标题 1/2 级，两入口一致、暂存字节不变；八反例两入口均 typed invalid，包括 CRC、路径、外链、重复、加密标志、XML、脚注及内容类型。不是实际密码文件的测试。iPhone 17/iOS 27.3/24C64 实际 XCTest 1/1，callback、byte_match、catalog、persisted_reading 全 true，handoff/created/selected/dismissed true、cancelled false，正式 Files 真实选件确认、唯一馆藏、11 段原文、表格/脚注、图形仅保留在原件中与原版暂不可用提示、朗读入口及关书重开原文均通过，设备清理确认。短样本一页，不宣称朗读实际发声或非零段落恢复。

整体 CI 红仅因云端 AVFoundation 对 01-export 报 Incomplete decode（未产生云端 PTS），非产品编译/XCTest/解析矩阵失败。原始两段视频已私下全部核对哈希：293 帧/29.171667 秒、2463 帧/214.493333 秒，所有声明帧均由独立 FFprobe 解码，均为 1206×2622、PTS 严格递增，最大间隔 4.438333/19.356667 秒；独立 FFmpeg 严格全解码（-xerror、-err_detect explode，仅对丢弃输出重置 PTS，不改原片）两段均退出 0、stderr 空。抽帧看到系统保存、真实 Harbor 34 KB 选件/Open、馆藏、实际 11 段与标题、表格、脚注、占位、阅读工具、关书重开相同内容。不把抽查录像当作流畅度或完整原速验收；不篡改云端失败状态，不伪造 PTS。DOCX 独立功能及私下原片门槛通过，结合后仍需回归，不重复改解析器或 picker。

下一项 [51874260171](https://github.com/jinzhx2026/duo-reader/actions/runs/51874260171) 只将前次已全绿的 PDF 候选工作流绑定当前开发分支、有效接收身份及单次触发（提交 `11d6ca1ccbdfe0ca078a870a94d752ae6c9ebdbe`）；所有原始代码/样本/断言源摘要不变，唯一公共免费 27.3 Mac 已分配并执行。用它补齐前次旧身份丢失的 PDF 原片，不重复修改已通过产品候选。两格式完全核验后按 FORMAT_INTEGRATION_273 分离正式合并、回归 EPUB/取消、Share 及 Duo 后续验收，不提前发布或改 main。仓库私有化仅在全部验收和公共专用作业关闭之后；届时核对公共 fork 状况，不假定已有。

## 2026-12-27 13:35 CST · 当前接续（覆盖上方历史运行状态）

- Duo [V5 52061162375](https://github.com/jinzhx2026/duo-reader/actions/runs/52061162375) 实际获得免费 Mac，准确 27.3 runtime、专用模拟器、官方 Metal 组件安装/复查、完整 build-for-testing 均通过，实际唯一 XCTest 命令已启动；首次同设备只读屏幕枚举20秒超时，未得到姿态/显示映射，严格设备清理通过。加密诊断独立核验，不能据此宣布折展、显示、UI 或物理设备通过。
- 当前唯一 [V6 52063429338](https://github.com/jinzhx2026/duo-reader/actions/runs/52063429338)，激活 `25ec8d5717f8573acca4791c749522868e675c84`。只把该次同设备枚举上限调整为40秒（不重试，仍受原有55秒 ACK 和300秒全局窗口约束），其他运行时、Metal、编译、XCTest/姿态/清理断言不变。源6/6、outer3/3离线通过；提交时 queued，状态以实际 Actions 和同次加密诊断为准，尚无V6实际姿态结论。
- EPUB [目标片段 52057796294](https://github.com/jinzhx2026/duo-reader/actions/runs/52057796294) 实际 Files、原件、唯一馆藏、归架及第16段无需滚动恢复通过；同屏真实终点见证和清理通过，但原样视频跨度不足、原始PTS重复，完整原片/光学验收未过。独立小应用原始录屏传输诊断（`f594682`）已准备，不重复运行已证 EPUB 功能、不修旧片。
- A03 普通手机几何实际专项通过的源码仅选五路径候选；正常启动默认行为、固定/连续同页和同锚的独立门槛、发送与接收已冻结（`74054ba`），当前仍为未实际执行候选，独立合成加密测试3/3。B10 系统安静封面、F03 选定计数性能、D10 归档恢复均保持独立、已准备未实际执行。其他候选不作批量正式合入。
- 继续独立模块开发和审查；同一时间仅一项免费共享 `xcode-27`，不降级、不付费、不碰 main、不发布 IPA；保留原片/诊断/身份私有，仅传授权密文。用户授权公共开发分支，正式合入仍须按各项实际原生、原样和所需视觉证据分别审核。

## 2026-12-27 14:00 CST · 当前接续（覆盖上方 13:35 状态）

- [Duo V6 52063429338](https://github.com/jinzhx2026/duo-reader/actions/runs/52063429338) 已实际执行：准确27.3 runtime、Metal补装复查、完整编译、原生XCTest启动均成功。第一次真实闭合0°同设备屏幕枚举成功（27.975 秒，request→ACK 39.751 秒），前后姿态稳定，实际 LCD／LCD-1映射有原始记录。下一次 opened.start 标记未在原全局窗口内到达，只有闭合一行，终止且清理确认，不宣称实际展开、折回、完整映射、产品UI或真机通过。下一 V7 仅准备辨别已进入/返回的真实 setter、getter、稳定AX读数、标记写入阶段，原全部30/40/55/300秒和姿态门槛不放宽，不盲目继续延时。
- 当前唯一新原生 [独立录屏控制 52065943919](https://github.com/jinzhx2026/duo-reader/actions/runs/52065943919)，精确激活 `3784b411dd9d6a6ae04d804b1f2845148e300f97`。合成小应用的真实运动/静止对照、原样录像和原始PTS／跨度检查，专用于定位EPUB原片传输问题；不是产品、Files或Duo验收。状态以实际运行与加密回执为准。
- A03 正常启动锚点休眠入口 `c0267f8`；B02 真实解码失败/静态海报/实际入馆的独立入口 `5508b60`（新测试源5/5、运行器6/6、私有回执4/4、外层3/3）；均为离线/源候选，尚待真实原生。A06已复查V4真实编译通过但Files初始加载阻断，现有只读诊断待空槽；D01已准备的两本真实历史路线不重复。
- K2 笔记出处 `fbcdea8` 独立源候选：复用现有原件校验保护导入笔记的出处、引文和相关操作，不影响用户个人笔记/重点；同长度原件替换、删除与恢复的合成反例3/3。尚未实际Swift/UI执行。所有候选保持可逆，按完整真实证据逐项合入；不付费、不降级、不碰main，不提前发布IPA，原始证据仅私有。

## 2026-12-27 14:18 CST · 当前真实任务与源码接续

- [独立录屏控制 52065943919](https://github.com/jinzhx2026/duo-reader/actions/runs/52065943919) 实际合成小应用 XCTest 1/1、实际两段约10秒运动、严格设备清理通过；未改原片原始1208样本均唯一、递增，独立严格全解码退出0。原始样本跨度39.13秒低于43.782秒要求，静止A/B时有较大记录间隔，结束静止C未完整覆盖，保留失败。私下运动像素与实际应用事件日志交叉核对显示运动确实被记录；支持当前录屏链路的静态采样不足，不确认内部实现原因、不代表全部EPUB异常有同因或产品验收。现有严格原始证据标准不改，不重复旧EPUB或合成录屏来刷绿灯。
- 现唯一 [Duo V7 52067485915](https://github.com/jinzhx2026/duo-reader/actions/runs/52067485915)，准确激活 `af550d65319a8bf982e41e8f8b558531ec9a44d0`，实际获云Mac且原生诊断执行中。源码、接收和外层新增5+5+3离线检查通过，只增加展开前被动阶段观察，原30/40/55/300秒和姿态/完整XCTest/清理门槛不变；事件记录时间不等于文件发布时间，不能从最后记录推定阻塞原因。等同次加密诊断，尚无V7实际展开结论。
- F02/F03 独立产品故障候选 `953fba5`，各3/3源码/合成复现检查通过。F02 发现馆藏索引/上下文对原件哈希后重新打开的窄缺口：合成POSIX文件目录交换能保留原子路径标识却读错邻段；修订候选以同一份有界原始字节验证和解析TXT/EPUB，格式范围、笔记、源版及取消门槛不改。F03 真实SQLite合成306匹配复现旧先100条截断再过滤的缺口，修订候选仅已验证来源计入100条上限，保留原精确匹配、排序、权限及最终版本核对。两个补丁经精确有序应用/逆向校验，尚待独立Swift宿主验收；不修改旧性能数据或历史缓存，不正式合入。
- K2 星图笔记修订与现有E02/E05/F05/E07候选24种补丁顺序兼容，仍依赖独立真实验收。A03、B02、A06、D01候选入口保持休眠，继续独立开发与审查。仍只允许一个免费共享xcode-27，不降版、不付费、不碰main、不发IPA，原始录像、诊断和身份私有。

## 2026-12-27 14:48 CST · 当前接续

- [Duo V7 52067485915](https://github.com/jinzhx2026/duo-reader/actions/runs/52067485915) 已实际完成并保留红灯：准确运行时/Metal、启动后受限重查、完整build-for-testing通过；首次同设备屏幕枚举40秒超时，未到展开阶段，零姿态行，严格清理通过。此前V6真实闭合0°/双LCD行保持有效。本轮不复用V6结果冒充V7，不再盲目加时。独立 CoreDevice 同设备只读显示身份/JSON诊断候选 `7ab7c7e` 6/6离线通过，尚无实际设备身份或映射。
- [CoreDevice实际叶帮助 52070227727](https://github.com/jinzhx2026/duo-reader/actions/runs/52070227727) 只查安装工具链和正确 `screenrecording --help`；实际参数支持MP4、显式主屏标识、HEVC/H.264、mask与固定时长，明确不支持副/外接屏录制。仅帮助已认证；没有创建设备、实际录屏或双屏/静态尾覆盖证据。普通机和不同稳定姿态须分别核验实际同一设备与主屏身份。
- [F02/F03真实宿主V1 52069764124](https://github.com/jinzhx2026/duo-reader/actions/runs/52069764124) 实际 Xcode27.3/27C47；SDK路径返回Release Candidate目录，旧精确前缀阻断在工具链阶段，未Swift编译或运行。V2窄路径修订 `768fd68`、独立宿主入口 `055de4c` 新7+3离线通过；仍限定两个准确开发根、实际解析路径与SDK配对、版本/编译/三独立测试及加密回执。不是产品故障，待下一适当免费分配。
- 当前唯一 [A03正常启动锚点52070687464](https://github.com/jinzhx2026/duo-reader/actions/runs/52070687464)，准确激活 `b2e4813c3a1f75013cacd8ff7039b4167397e0e2`，实际获得Mac、执行中。正常默认固定页↔连续↔同页恢复、同次原片与清理；不把先前合成几何证据当默认启动通过。
- A08失效原文保护候选 `0eb934a` 2/2：保留用户原笔记/重点，隐藏无法核验的旧出处，明确选择已验证句后才重新绑定；仅源候选。另 `babcc9b` 2/2 是可逆 A03+A08 直接笔记动作最小五路径组合，不含上述守卫/共享ReadingNote改动；新组合仍需真实独立编译和UI测试。保持所有正式路径不变，继续独立开发；一台免费共享Mac、不付费/降版/main/IPA，原始证据私有。

## 2026-12-27 15:15 CST · 当前接续

- [F02/F03 V2 52072311447](https://github.com/jinzhx2026/duo-reader/actions/runs/52072311447) 实际成功且独立加密回执认证。准确27.3/27C47、实际RC开发根/SDK、Apple arm64 Swift与原始二路径源绑定；三份独立Swift可执行程序均编译、架构核对、执行退出0，旧错误上下文真实复现，新F02原件同字节与F03已验证来源搜索上限、短长匹配及索引损坏修复回归通过。是实际宿主合成解析器/真实worker+index验证，不等于真实Files/EPUB解析器、App/UI、迁移/性能或正式合入。最小可逆两产品路径候选 `72f8689` 已独立3/3，依赖现有真实 parser/CollectionStore 接口；接续仅完整App/Share/XCT精确编译，随后单独真实双Files出处与迁移，不再重复已过宿主。
- [A03正常启动 52070687464](https://github.com/jinzhx2026/duo-reader/actions/runs/52070687464) 实际runtime、Metal补装/复查、decoder、完整build-for-testing及二进制绑定通过，专用机创建后进入设备准备，实际TimeoutExpired发生在built之后booted/boot-inventory之前；原件未含超时命令，不能推定是boot、bootstatus或inventory，未进入阅读UI/录像，严格清理确认。V2只增加原有每条命令被动诊断（期限/调用/断言不变），源码 `cd8e4ae` 5/5、外层 `c5324e9` 1/1（含2+3+5前置）离线通过，未实际执行。
- 当前唯一 [Duo CoreDevice只读身份诊断 52072965887](https://github.com/jinzhx2026/duo-reader/actions/runs/52072965887)，精准激活 `8b7d50238355bec276d8406e0c131e3f0290c5e0`，实际获Mac且诊断执行中。只用专用Duo模拟器及实际帮助验证的只读details，返回同UID方可查display；未知结构/身份不冒充通过，不做原生枚举重试/铰链/应用/录像。实际叶帮助先前已证主屏限定，不能当双屏或替代录屏成功。
- D04 `f9111e0` 选中原件/封面只删除叶项的安全修订合成POSIX与精确源码5/5；`450ee51` 精确提取Swift宿主fixture、`0131c34` 执行/回执已准备，尚待真实Apple编译。仅临时合成文件、内存书目/阅读记录替身，不访问真实书库/preferences或宣称持久化通过。保持正式产品路径不变，继续独立推进，唯一免费共享Mac，不付费/降版/main/IPA，原始证据私有。

## 2026-12-27 15:30 CST · 当前接续

- [Duo CoreDevice V1 52072965887](https://github.com/jinzhx2026/duo-reader/actions/runs/52072965887) 已实际查询并认证：准确自建设备的 details 返回自身 UUID 与 hardware UDID、Duo 型号和27.3；同一显式UID的 displays 返回两块集成LCD：1398×2034主屏activeOn、2007×2853副屏off。显示响应本身没有设备标识字段，旧严格未知结构门槛阻断，专用清理确认；不能据此宣称设备显示映射、折展、双屏录像或产品通过。V2独立源码 `4cea0e6` 6/6，以及独立外层/接收 `67a4fae` 6/6（实际浅512正例、256/64拒绝、回执重放）均已冻结；前后分别核验返回同UID与硬件标识，中间仅一次显示查询，记录实际耗时，不改变36分钟上限或声称显示输出自标识、铰链。下一唯一免费窗口优先此V2，不重复已失败原枚举。
- [D04 52074370802](https://github.com/jinzhx2026/duo-reader/actions/runs/52074370802) 实际宿主SUCCESS，准确激活 `a863e5a48a1856b3845cbb356f601d45fe31edba`；实际Apple Swift编译arm64、精确提取选中删除逻辑、原二进制执行、真实unlink及合成临时目录/清单/键值/严格临时清理通过。独立加密ZIP及发送摘要核验、私下age认证通过；未访问用户书库或真实应用preferences，不等于App持久化、故障中止/崩溃一致性或UI验收。独立两新专用合成书库的正常停止/重开与失败回滚测试继续准备，不对真实用户数据执行删除。
- 当前唯一 [F02/F03整App精确编译 52075026391](https://github.com/jinzhx2026/duo-reader/actions/runs/52075026391)，准确激活 `380c9279ce78fbba899494cd7942c79bf095ea46`，最新观察排队，非实际编译通过。源 `f76f7c8` 4/4，入口 `e7ff389` 3/3（真实浅克隆及精确Scope）；只使用最小二路径候选的实际App73、Share2、XCTest16完整文件列表，一次build-for-testing，不boot或执行XCTest，不重复已认证宿主三份回归。下一真实Files/原件/迁移须分开验收。A03 boot阶段诊断、B02静态海报、A06真实Files诊断、D01双书与其他独立专项保持休眠待适当免费窗口。保持正式产品路径不变、一个免费共享xcode-27、不付费/降级/main/IPA；仅公开密文，原始证据私有。

## 2026-12-27 15:52 CST · 最新接续

- [F02/F03最小整App V2 52076765157](https://github.com/jinzhx2026/duo-reader/actions/runs/52076765157) 真实Mac SUCCESS，精确激活 `07633a7727c959952d7b7ff09bd3235ea3782c51`，独立ZIP/发送摘要与私下age回执均认证。前次V1确实卡在124字节Metal缺项提示，未编译；V2精确识别后实际Metal探测/补装/复查、Metal编译链接、准确27.3开发目录/SDK、XcodeGen及一次完整build-for-testing、4个目标二进制arm64、精确App73/Share2/XCT16文件列表全部通过。此前三份独立实际宿主回归仍有效，不再重复；未启动模拟器或执行XCTest、真实Files或旧索引迁移，保持正式产品路径不变。独立真实Files遗留迁移源 `55d38e5` 3/3（真实SQLite合成旧18行→2见证、原件、来源、FTS完整性等），下一实际需正常旧版Files TXT/EPUB、同容器安装候选而不卸载、真实停机闭库四阶段原件与阅读记录相同、再分别查来源及重启；真实适配器准备中。 
- [Duo V2 52075806185](https://github.com/jinzhx2026/duo-reader/actions/runs/52075806185) 实际认证红灯：准确27.3运行时起初缺失，官方补装复查、专用新机创建、boot命令成功，但真实bootstatus 180秒超时、所属子进程退出，afterboot inventory/details/displays未调用，严格清理确认。不宣称双屏关系/耗时或折展。V1的真实两屏状态仍是独立历史记录，不与V2混合。V3源码 `8f822bb` 5/5 与外层 `41bfb78` 6/6 离线通过：仅在同一真实bootstatus所属子进程确定超时后，使用原有独立精确Booted设备清单（同UID/name/type/型号/运行时）及实际返回同一双重身份，只读核对通过方可继续原有一个显示查询和之后details；原bootstatus仍标记false、没有重复或延长180秒，上限36m不变，不代表应用启动、真机、折展、映射或录像验收。当前唯一 [Duo V3 52077498433](https://github.com/jinzhx2026/duo-reader/actions/runs/52077498433)，精确激活 `40f45a0e73de5482d70a53951d4c908f8f7552bd`，已获得免费Mac并执行，实际结果尚待加密回执。
- D04真实宿主安全删除已过；真实App正常重启持久化独立源 `63452ab` 4/4、原生生命周期 `aa04f94` 5/5、外层 `1387df6` 4+3/3均通过离线及真实浅克隆预检，下一独立两新建专用合成书库的真实成功/异常目录回滚、实际PID停止/不同新PID重开、原始清单/原件/阅读键只读观察及严格清理；不接触用户数据、非断电/崩溃一致性或原片产品验收，未实际运行。
- 普通机 CoreDevice 主屏录制能力独立休眠源 `b4c5419` 4/4（含实际合成age），外层 `aa23f69` 3/3，专用新普通机、实际主屏身份核验后至多一个15秒录屏命令；保留未改原件/命令与诊断，未证明录屏支持/真实开始信号/静止尾覆盖，不用作EPUB原片、双屏录像或UI通过。所有新测试与产品候选均可逆，保持唯一共享免费xcode-27、不购额/降级/main/IPA，公开仅密文，原始证据私有。

## 2026-12-27 16:15 CST · 最新接续

- [Duo V3 52077498433](https://github.com/jinzhx2026/duo-reader/actions/runs/52077498433) 实际准确bootstatus返回0，完成同设备Booted清单、型号/运行时核验、details返回同双重UUID；实际details 5.652s、displays 0.435s 均返回成功，但严格显示结构门槛阻断，after-details未执行，严格清理确认。独立私密认证及V1/V3实际原始字段对比：两LCD均新增唯一布尔 `active`（LCD true/LCD-1 false），共同字段与原来相同（按设备变化的uniqueId除外），仍无显示端自设备标识。两屏1398×2034和2007×2853、亮/灭状态保持观测，不从active推定铰链姿态或物理映射。V4源 `1f4436f` 6/6与外层 `dbf7309` 6/6（真实浅克隆）仅严格兼容实际两种完整统一结构，混合/附加字段、非布尔与先后设备身份不一致仍失败，保持36m不变。当前唯一 [Duo V4 52079329458](https://github.com/jinzhx2026/duo-reader/actions/runs/52079329458)，激活 `ae961225d3460f21fc542bacc1faf40c810c6ac1` 已提交，最新观察排队；尚非真实新结果。
- [普通机录屏能力 V1 52078422776](https://github.com/jinzhx2026/duo-reader/actions/runs/52078422776) 实际host/toolchain通过，runtime清单回执确认只有已装27.0/27.1/27.2等，完全缺27.3。按installed-only严格门槛退出，没有建机/录屏尝试，不能推定录屏不支持。V2源码 `8d295cb` 7/7（含实际合成age）及外层 `5c96893` 3/3，只有真实明确缺失且无冲突才一次官方安装27.3，复查24C64和机型支持；50m总限明确增补装/密封清理余量，原内层设备身份/15秒录制/35秒命令/原始文件保留、无ready推定门槛不变。保持休眠，待适当唯一免费窗口。
- F02/F03真实Files迁移独立生命周期 `b756b5d` 4/4，精确缺失plistlib修订 `c65d541` 5/5，外层 `c520da2` 3/3（真实浅克隆及嵌套3+5），完整实际App编译先前已过；旧版真实TXT/EPUB、同一新建专用容器不卸载安装新版、实际7次nonce/4次闭库原始数据与索引/源归属/阅读记录、严格进程和清理。独立状态诊断未实际执行、非录像/视觉或全产品通过。
- 长DOCX非零锚独立入口 `fa0d597` 4+2离线/真实浅克隆通过，双PDF语义选件/隔离入口 `f1895b7` 2组(16反例)+1真实浅克隆通过。均仅修正现有真实27.3 RC/Metal前置确认与确切24C64运行时、仅一次确知缺失时官方补装和复查；旧真实29段非零位置、双书隔离/选件/阅读锚、原始视频、180m原验收保持，既有短DOCX/PDF已过不重复。新入口休眠、未启动原生。
- D04崩溃窗口单独审查：第一次原子书目提交后原件unlink前、或unlink失败且第二次回滚写入失败时，可能保留未引用原件；其状态也可能由首次导入copy-before-manifest产生，现有文件名/键值不能恢复完整元数据及用户意图。现有正常启动不会自动删除孤立原件，不做自动删除或强制恢复、没有扩大产品改动；单独拟合成孤立文件/异常目录/无原件陈旧键不破坏验收；未来若确需恢复，须先定义持久事务记录及明确用户恢复选择。正常停止重开专项和实际宿主选中删除通过不等于进程崩溃、掉电或fsync一致性。保持单一免费Mac，不购额/降版/main/IPA，公开仅密文。

## 2026-12-27 16:26 CST · Duo 真正同设备关联及接续

- [Duo V4 52079329458](https://github.com/jinzhx2026/duo-reader/actions/runs/52079329458)，精确激活 `ae961225d3460f21fc542bacc1faf40c810c6ac1`；实际密文/ZIP/私下真实age及独立回执均认证，故意保留outer红灯且分类 bracketed-display-json-observed-schema-only。原bootstatus确切180秒超时仍记false、所属子进程退出；独立同UID Booted inventory、型号与运行时和实际返回双UUID的同一模拟设备核对成功。实际三条只读查询 details 8.742s、displays 1.609s、details-after 0.835s，整个身份夹11.301s。一次显示结果含两不同uniqueId：LCD1398×2034 activeOn/active true/主屏/rot0，LCD-1 2007×2853 off/active false/副屏/rot90；显示响应仍不自带设备标识，可靠的是**同一模拟器身份前后两次核验，中间一次显示查询**，不是两屏跨折展自身身份对照或物理映射。严格专用设备清理通过，无铰链/产品UI/原片/录屏/真机验收。下一独立真实铰链诊断正在准备：保持原 V7 真实 XCTest setter/getter、姿态与AX前后稳定门槛，30/40/55/300秒不延长，每阶段真实同设备 details→displays→details，未知展开结构仍失败保留，要求真实app bootstatus成功，不能将替代只读就绪当成App就绪；与历史慢IO映射不同，不偷换为映射验收。
- 当前唯一 [普通机 CoreDevice 录屏能力 V2 52080874354](https://github.com/jinzhx2026/duo-reader/actions/runs/52080874354)，精确激活 `4dd5adfe7eb78ade9a97adcf4f020a6500db8fcd`，实际获免费Mac、诊断执行中。前次缺27.3实际未创设备或录制；V2仅确认缺失才一次官方安装及精确复查，保持原独立15秒普通机主屏能力探测，不是假设Duo双屏录像或原片验收。
- E06 新发现 Swift 合成字符串相等可能将本应字节不同的章节/版本身份视为同一，从而保留失效展示/offer/ticket。独立候选 `5cc7b57` 精确UTF8及一致hash三字段，只改纯身份比较，源码/独立合成反例两项通过；本地无Swift，新Swift测试尚未实际运行。独立实际Apple旧/新两二进制host回归与私密接收 `b04d2219` 7/7、外层 `4cfea30` 3/3离线（含真实浅克隆与合成age），待下一适当免费窗口；未修改正式产品，不把它当真实章末渲染、来源可见性或UI验收。
- Share和OS Open分别独立新入口 `40cbe42` 2+1（同时两条真实浅克隆）检查通过，精确RC别名/SDK及Metal/runtime前置，Share旧256深度失效修为512、保留旧入口，OS Open真实原片span、冷启动和系统关联门槛不变。仍未实际OS关联/原件/冷重启，不重复已过短格式导入。真实Files迁移、D04正常重启、长DOCX锚、双PDF等已冻结独立入口保持待验证。继续只一个免费共享Mac，不付费/降版/main/IPA，原始证据私有。

## 2026-12-27 16:47 CST · 真实章身份回归与Duo铰链接续

- [E06章身份真实Apple宿主52082058963](https://github.com/jinzhx2026/duo-reader/actions/runs/52082058963) SUCCESS，精确激活 `592a42b1e43df7a76d8719ca80c83fb01a46afed`，独立ZIP/发送SHA及实际age认证。两份独立旧/新Swift程序实际分别编译arm64、运行退出0；实际旧字符串规范等价导致章节字节身份混淆并保留失效Entry/展示/offer/ticket的合成反例，新精确UTF8三字段和一致hash正确隔离。纯宿主合成回归通过，不是实际章末renderer/UI、来源可见范围、真实模型或完整产品。正式路径仍不合入。
- [普通机主屏能力V2 52080874354](https://github.com/jinzhx2026/duo-reader/actions/runs/52080874354) 实际认证红灯：27.3初始缺失，官方一次安装、确切24C64和机型、创机/启动/bootstatus、原生主LCD及CoreDevice before-details/displays均实际成功，同屏唯一ID/native mask/Chrome/scale等匹配。实际单主LCD1206×2622、rot0、activeOn；currentDeviceNonFlatOrientation portrait、currentDeviceOrientation unknown、未锁定，旧严格portrait断言阻断在before-displays，尚无after-details、录屏尝试和原片；严格清理通过。V3源 `adc0929` 9/9与外层 `7ff5c7a` 3/3仅兼容该确已观察的unknown并保留unknown，新增原生屏身份交叉核对，同设备前后严格身份/原15秒捕获/35秒命令/原片保留/50m外限不变，未实际执行，非ready/视觉/全录屏通过。
- 独立 **真实Duo铰链+CoreDevice显示观测** 源 `c508ccc` 4/4、外层 `b771df6` 3/3（真实512/浅256与64负例），当前唯一 [真实专项52082831624](https://github.com/jinzhx2026/duo-reader/actions/runs/52082831624)，精确激活 `55b0a9beec1781022e4b8352e84a8baf2b40eb7f`，最新排队。保留V7真正setter/getter/姿态、前后稳定foreground AX与原30/40/55/300秒，不重复慢IO，按已过的V4同设备身份夹实测11.301s可行性设计：每真实阶段限定40秒的details→display→details、每命令以全局与ACK剩余预算截断、无重试，要求App实际bootstatus成功。三完整稳定实际阶段+准确XCTest及严格清理方可观测真实模拟器铰链与屏幕关联；未知结构仍红且保留私密证据。V4只读就绪不能代替App就绪；不把display状态/active当铰链、不代替真实IO端口映射、不声称物理真机/产品/原片通过。
- D06独立源 `fdafc078` 3/3：实际系统定位权限已撤销或受限、代理回调尚未清除旧地区缓存的合成源码缺口，当前授权即时投影只用于两个来源scope路径，保留合法显式模拟注入，不请求权限、不扩大下载范围、未观察到实际OS竞争，待真实Swift/系统拒绝验收。旧真实系统拒绝baseline的独立深512外层 `f1776238` 4/4（原256失效），旧原生门槛与私有回执不改，非新修订实际通过。
- K2已审查同一份源字节SHA与实际解析，现有TXT/EPUB同字节快照不会重复F02路径二次打开错误；3/3离线通过不重复改动，真实笔记挂载时原件失效/原件恢复及个人笔记不变仍另验。Share/Open、真实Files迁移、D04正常重启、长DOCX与双PDF独立入口待执行。全部仍只单项免费共享Mac，不付费/降级/main/IPA，原始证据私有。

## 2026-12-27 17:00 CST · 共享云机接续

- [真实Duo铰链52082831624](https://github.com/jinzhx2026/duo-reader/actions/runs/52082831624) 已实际终态：job161043377267 cancelled且无steps、无artifact，未获得执行机，不是新功能/铰链/显示/UI失败，也没有新原片或实际姿态证据。原精确激活 `55b0a9beec1781022e4b8352e84a8baf2b40eb7f` 及已核对的源码入口保持，避免立即重投相同未分配作业。V4实际一次显示查询前后同一模拟器身份仍有效，真实折展尚待独立执行。
- 当前唯一 [普通机主屏能力V3 52084658768](https://github.com/jinzhx2026/duo-reader/actions/runs/52084658768)，精确激活 `9a40e310ed789c34e805f8b41a14964b6806146c`，已提交共享免费27.3云机，最新排队，未宣称原生执行或录像。前次实际核对单主LCD和unknown方向，V3源与外层保留真实unknown、实际原生屏交叉核对及设备前后身份，不扩大15秒探测为产品/EPUB原片。
- A03正常启动V2已修复仅离线测试目录存在时错误退出的问题 `64a644f`，真实浅克隆及底层2+3+5+外层1全通过，原native、app启动、精确阅读锚及录像门槛不变。D06真实权限旧baseline深512已通过，另新授权即时投影实际Apple旧/新提取宿主源 `6dfa3c8` 7/7、外层 `f9fbe18` 3/3 离线，待真实独立Swift，不等于实际OS竞争或定位拒绝通过。K2真实单TXT Files、挂载笔记中原件失效/恢复状态源 `c8877e3` 2/2、生命周期 `191ae65` 3/3，外层 `c0b368d` 3/3 离线完整；仅专用合成原件等长替换、移除、精确恢复，独立真实笔记/原件/位置/同一进程及背景前景门槛，不接触用户数据或声称连续监控、实际UI/原片。保持休眠。
- F04既有引用中断/负例入口和B10动画独立再审查实际已知27.3 Metal/runtime及有限历史，准备窄修订而不扩大原权限、动作/计时/原片验收；F04另外核对两源先后验证时旧原件变动风险，独立源候选不改正式用户记录。当前仅这一免费共享Mac，不付费、不降级、不改main/IPA，原始证据私有。

## 2026-12-27 17:17 CST · 原生主屏录制实际回执与Duo重新分配

- [普通机 V3 52084658768](https://github.com/jinzhx2026/duo-reader/actions/runs/52084658768) 精确激活 `9a40e310ed789c34e805f8b41a14964b6806146c`，实际独立ZIP/发送摘要与age回执通过，刻意保持诊断红灯。真实27.3/24C64官方安装与bootstatus、前后同一模拟设备、独立原生与CoreDevice同主屏标识严格核验，方向原样unknown；真实15秒录制命令rc0、正常自动终止、进程退出、设备严格清理。实际输出有Recording started.及明确对应主屏，最后报告18.0秒，JSON duration17.954s，host实际18.648s；但输出是结束后完整收集，未证实实时见到启动信号，不能据此推断frame readiness。生成未经修改的HEVC 1206×2622原片89249字节，独立原始FFprobe只有1个packet/1帧、PTS0、时基1/600、duration40tick=0.066667秒；严格独立完整解码rc0 stderr0。**原生录制命令确实能生成可解码原件，但静止画面没有连续覆盖报告时长**，不认完整录像、视觉、EPUB或Duo验收，不补帧/重定时/改原片。下一单独运动—静止对照方案只在实际读到匹配设备及主屏的live状态、所属进程仍存活后允许传输ACK，明确非画面ready；保留原有严格动作/原始样本门槛，独立源码准备中。
- 当前唯一 [Duo真实铰链重新分配 52086811882](https://github.com/jinzhx2026/duo-reader/actions/runs/52086811882) 精确激活 `5c8082da487cced482b415d69932ca1a70025f5a`，**已实际获得免费云Mac，执行中**。上次真实铰链52082831624未获分配且无回执，本次间隔独立实际普通机后用新唯一入口和严格旧run拒绝，外层 `e846450c` 4/4真实浅克隆预检；原66m、setter/getter/稳定AX和各phase同设备CoreDevice身份夹、全局/ACK原门槛保持，不扩大为IO端口映射、物理、录像或产品通过。实际结果以独立认证回执为准。
- F04独立实时端点候选 `cea7317` 2/2精确源码与独立同长度更换反例通过，旧worker可能先验A后解析B期间A变化，候选只在worker内重验实际提案对应的唯一源端点并过滤失效侧，保持取消/许可/用户记录与旧post-await门槛，不声称外部文件原子最新。真实Apple旧/新独立host源 `8a1f523d` 2/2、执行接收 `aed34144` 3/3、外层 `a02a6580` 3/3离线通过，待实际两份Swift程序旧反例/新正确过滤、健康对保留及取消，不代表实际App来源或UI。原F04负例和中断重启两个独立精确入口 `ba781d26` 2/2（真实512及浅历史拒绝），旧原始证据、120m及权限行为不变；B10独立RC前置 `9c23c9f` 4+1通过，原85m/安静封面/页2等门槛不变。均未实际运行。
- 新增 [候选组合与发布门槛](https://github.com/jinzhx2026/duo-reader/blob/a02a658031d4faeff2cc598f6c1825891b90b883/docs/testing/DUO_273_CANDIDATE_INTEGRATION_GATES.md)：实际最小F02/F03二路径编译不能直接套用已含lifecycle/terms的36/42组合，精确可逆前件链两种顺序最终哈希一致且四支持文件跨组合不同，需新完整编译及各模块真实UI。E06、D06、F04新候选源码直接写入范围无冲突但共享接口依赖，不提前合入或冒充产品。正式路径/唯一免费Mac、不付费、不降版、不碰main/IPA、原始证据私有均保持。

## 2026-12-27 17:37 CST · 实际权限回归与进一步原生诊断

- [Duo真实铰链重新分配52086811882](https://github.com/jinzhx2026/duo-reader/actions/runs/52086811882) 实际分配Mac，准确运行时官方安装、建机和boot成功，真实bootstatus -b等待180秒超时；严格清理确认。认证回执 blocked-before-native-case-no-pose-proof，0真实姿态行，尚无后续设备清单、Metal/完整构建、XCTest或折展证据。不是已观察到应用或铰链失败，不盲目延时或忽略原App就绪门槛。新独立微型UIKit应用能力诊断源 `713bd11` 4/4与外层 `01463ef` 4/4（真实浅克隆）仅在真实原bootstatus所属进程确证超时退出后、独立同UUID Booted/model/runtime与CoreDevice返回的同一模拟UUID身份通过时（本探针不查询双屏），才启动一份隔离小应用，通过真实安装、启动PID、nonce+bundle+PID实际前台回调及严格容器/清理验证独立运行能力；不借V4只读就绪作为正式App就绪、不改真实铰链门槛，无用户数据、产品/原片/物理声明，未执行。
- [F02/F03真实Files同容器迁移52088013452](https://github.com/jinzhx2026/duo-reader/actions/runs/52088013452) 实际分配后早期阻断，独立密文回执认证为 blocked-or-incomplete-no-migration-state-proof：ValueError、buildLog与phases为空、未尝试创建设备，无构建或实际Files/UI/旧索引结果，不能推定根因。先前实际完整App编译结果保持。独立V2诊断源 `e2440e66` 4/4精确离线通过，保持旧源不变，实际只读精确SDK/runtime及建机前实际清单命令回执、阶段和失败原因可核对，仍保留后续所有原门槛，不加运行时下载、不猜测旧错误为运行时缺失。新实际入口准备中。
- [D06当前权限真实Apple宿主52088339961](https://github.com/jinzhx2026/duo-reader/actions/runs/52088339961) SUCCESS，独立实际加密回执认证。精确提取旧/新Swift分别真实arm64编译/运行，合成 denied/restricted、授权回调未清除旧地区缓存时旧许可结果实测复现，新即时权限投影拒绝失效、保留正常授权及明确测试注入分支，真实Apple Swift合成对照通过。不是实际CoreLocation权限、模拟器、OS竞争、App/UI或正式合入。真实系统拒绝及重开仍待独立验收。
- 当前唯一 [CoreDevice运动／静态尾部对照52088834707](https://github.com/jinzhx2026/duo-reader/actions/runs/52088834707)，精确激活 `cfdfc7ea564aa31e569d84f4178c4a1fd4ef8e6d`，实际获免费Mac，诊断执行中。源 `ee0431b3` 6+6/6离线含真实本地非阻塞管道/缓冲输出拒绝和合成age，外层 `ea85c8ff` 3/3真实浅克隆。同一合成应用实际动作与原始样本跨度/PTS/解码严格门槛，实时非阻塞读取实际start+明确同主屏+时长状态且所属进程活着才ACK，不等同frame ready。新独立65/85/95限只是该控制用例，不修改旧录像、不补帧/等待冒充原始证据，不替代EPUB或产品验收。继续只一个免费共享Mac，不付费/降版/main/IPA，原始证据私有。


## 2026-12-27 17:52 CST · 普通机实际编译与启动瓶颈、独立组合推进

- [普通机CoreDevice运动/静态尾部对照52088834707](https://github.com/jinzhx2026/duo-reader/actions/runs/52088834707) 已结束，原始加密回执与独立精确重放认证。实际27.3 RC诊断 App/XCT TEST BUILD SUCCEEDED；原运行时缺失后官方安装成功，create/boot返回0，但 bootstatus 所属子进程180秒超时退出，未进入录屏/动作/帧视觉，不存在原片。shutdown超时且核查仍Booted，delete成功且核查已不存在，严格shutdown确认不成立。不是录屏传播、静态尾或产品结果；先隔离实际启动能力。
- 当前唯一 [Duo微型UIKit前台能力诊断52090309140](https://github.com/jinzhx2026/duo-reader/actions/runs/52090309140) 精确激活 `4214b0ef40419f1e2b56d93ae86a6a4386d142f3`，已排队。它仅在真实bootstatus超时并通过独立同UUID设备清单、Booted/model/runtime、CoreDevice返回同一模拟UUID的身份门槛（本探针不查询双屏）后，继续一次独立小应用安装、启动及真实前台回调；不作为铰链姿态、产品App或视觉证据。无更改原启动门槛、付费、降版、正式合入、IPA。
- E06真实章节渲染独立方案 `89241cc6` 根源码/结构反例2/2，现有SwiftUI Text.Layout opaque CharacterIndex不可转换为原文UTF16范围；分离被动真实布局R1、真正绘制与原文范围兼容的渲染R2（需实际AX/字体/锚点/控制/原片平价）及正向阅读R3，不将行/几何/停留等同准确字符可见或章节完成。未改产品渲染/按钮。
- 独立36路径组合 `a522d0bb` 根完整重建/测试3/3：仅对实际36基线换入 F02/F03 CollectionPassages/PassageIndex、有实际Swift宿主对照的E06 ChapterSuggestions、D06 SourcePolicy 四路径；双向精确逆补丁、全131文件映射、实际编译目标计划82App/2Share/16XCT。源组合映射 `7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542`，全映射 `b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f`。新组合仍没有实际完整Apple编译、App/OS/渲染或正式合入证明；下一休眠外层准备中，F04独立不纳入，继续并行。


## 2026-12-27 18:00 CST · Duo专项已实际获云Mac，组合入口冻结
- 当前唯一 [Duo微型UIKit前台能力诊断52090309140](https://github.com/jinzhx2026/duo-reader/actions/runs/52090309140) 已实际获免费Mac，job161067301047执行中。具体界限：只核对真实bootstatus超时与Booted清单、model/runtime、一次CoreDevice details实际返回相同模拟UUID；不查询display，不验双屏/铰链。若随后达到实际安装、PID、前台nonce回调和清理门槛，仅属隔离小程序能力诊断。
- 选定36路径组合休眠外层 `3dbbd0e1` 已根4/4真实512浅克隆、256/64拒绝、源及历史/范围/传输负例；180项精确输入、42个历史来源、60m外层/40m内层、一项真实通用全量编译，无重复旧宿主、无模拟器。新组合源根3/3，并不等同实际编译或各模块原生验收；当前唯一Mac结束后再独立激活。
- 同时独立审查F03性能基准与当前源、真实Files取消负例及E02实际批注用例，不重复已通过项。不付费、不降版、不碰main/IPA、原始证据私有。


## 2026-12-27 18:10 CST · Duo实际安装与启动PID、四路径完整编译

- [Duo微型UIKit前台能力52090309140](https://github.com/jinzhx2026/duo-reader/actions/runs/52090309140) 已结束，官方ZIP与发送密文、独立精确D09重放认证。真实bootstatus超时后独立Booted/model/runtime及CoreDevice同一模拟UUID成立，真实隔离小程序构建、native install返回0、安装二进制及plist核对、真实launch返回PID均成立。原10秒内未见实际前台nonce标记，严格清理通过。只证明安装和返回启动PID可达，不证明实际回调、画面、正式App/双屏/铰链/录屏或物理设备。接续单独被动生命周期与参数形状观察，保留原真前台标记与时限，不延时冒充原观测、不猜原因。
- 当前唯一 [选定36组合完整编译52092794978](https://github.com/jinzhx2026/duo-reader/actions/runs/52092794978) 精确激活 `0f3a3a0c55d4da82aeed309157ea3e6546b66e0c` 已排队，独立完整App82/Share2/XCT16，不启动模拟器，不重复旧宿主，对后续选定四路径兼容性验收；结果还未取得，不正式合入。
- F03当前选定36真实源性能基准源 `19e42f8d` 根2/2，新外层与加密回执 `6ba31344` 根3/3真实浅克隆预检。169册21,632段同一合成语料，三组交错新进程，5次热查询、同结果才比较性能，错误旧结果不产生提速比；不同于已通过3册正确性对照，尚未实际Apple宿主测时。真实解析、设备性能仍需独立证据。
- TXT Files双取消实际51954966760已完整验收（原生选中→Deselect All→Cancel两次，无存储、空馆藏、严格原片与清理），不重复旧部分回执/已通过项；真正选中态直接X未提供，不作声称。F04独立损坏、重复及中断负例、A07旋转取消仍为不同用例。E02 Canvas与实际TXT批注不同，V3严格工具链入口正在准备。不付费、不降版、不碰main/IPA，原始证据私有。


## 2026-12-27 18:18 CST · 组合运行器具体缺口与Duo生命周期第二轮

- [选定36组合完整编译52092794978](https://github.com/jinzhx2026/duo-reader/actions/runs/52092794978) 已结束，私有加密回执独立认证。真实脚本toolchain阶段尚未运行任何工具链命令即AttributeError，继承的scope缺少COLLECT；不是产品Swift编译失败。源码审查还发现对应COLLECT_SHA缺失，正在独立补齐精确别名并增加实际继承runner初始化的离线拦截回归；原四路径、完整映射和82/2/16编译门槛不变，不重复已过宿主。
- Duo被动V2源 `41b1873a` 根4/4及外层 `3bcf6481` 根4/4真实浅克隆/256、64拒绝。当前唯一 [Duo生命周期诊断52093817863](https://github.com/jinzhx2026/duo-reader/actions/runs/52093817863) 精确激活 `b8e1ce9df1fd2c1ab98fc759d09eada025482b9f` 已排队；前置真实bootstatus超时、同UUID、一次安装/启动、严格前台10秒与清理门槛不变。独立观察didFinish入/参数形状/返回、真实didBecomeActive状态/guard、标记写入结果、安装plist场景配置及固定文件单次前后快照；不额外等待、不收其他argv、不由阶段推定前台或原因。未获实际结果。
- E02独立实际Canvas的严格27.3 RC/SDK/Metal V5/确认缺失才装精确24C64运行时修订 `f0557070` 根setup3/3及精确生成通过；原V2真实浅克隆3/3；V3初次全套仅自身源码漂移负例失败，钉住精确哈希后专项1/1（7项变更）与修正后精确子入口通过，未声称修正后整套重跑。保持真实Canvas UI、原片与私有回执不变，尚未实际运行。继续单一免费Mac、无付费/降版/main/IPA/公开原片。


## 2026-12-27 18:32 CST · Duo V2六阶段未观测、组合修正版提交

- [Duo被动生命周期V2 52093817863](https://github.com/jinzhx2026/duo-reader/actions/runs/52093817863) 官方ZIP、实际发送密文与独立D09重放认证：真实180秒bootstatus超时后Booted/model/runtime与CoreDevice返回同模拟UUID、实际隔离程序安装0、安装二进制/plist及启动PID均确认，实际安装plist不含scene manifest。原10秒真实前台标记及六个被动阶段文件均未观测，严格清理通过。不能据缺失文件断定进程没执行/崩溃/参数错误，也没有实际前台、显示、铰链或产品证明。后续设计独立、仅本次拥有设备和确切PID/Bundle的进程存活与执行观察，避免重复相同录屏或增加等待。
- 组合编译前置运行器修正版 `b374eba3` 根实际继承初始化拦截2/2和完整源码3/3；仅测试浅克隆临时目录隔离更正 `e08cf382` 根2/2。新独立外层 `7fbac94c` 根4/4真实浅克隆512/256、64拒绝，190项输入、47历史来源，原60/40分钟、82/2/16、完整映射及私有门槛维持；继承脚本两精确别名已修，离线命令拦截并非实际编译。
- 当前唯一 [选定36组合完整编译V2 52095360969](https://github.com/jinzhx2026/duo-reader/actions/runs/52095360969) 激活 `48d58d7b45b1d12a8b8e350268e5d6428c9a9fff` 已排队。真实整体编译结果待验，不重复已过宿主或前一实际失败，未正式合入。E02严格前置入口及F03独立实际性能等待本轮结束；无第二免费云机作业，无付费/降版/main/IPA/公开原片。


## 2026-12-27 19:01 CST · Duo真实进程专项与独立历史深度准备

- [选定36组合V2 52095360969](https://github.com/jinzhx2026/duo-reader/actions/runs/52095360969) 未分配云机即取消，job无执行步骤、无artifact。不是脚本或Swift编译结果，V2修复保持未实际验证；不紧接重复投递。
- Duo V3准确归属PID进程观察源 `8761a01a` 根4/4及外层 `281b9146` 根4/4真实浅克隆512/256、64拒绝，现唯一 [Duo V3进程专项52098603758](https://github.com/jinzhx2026/duo-reader/actions/runs/52098603758) 精确激活 `3ff9f85b8bba350146b86544680f3843aec6aa36`，已实际获免费Mac执行。保留V2隔离App源码、真实bootstatus超时、一次安装/启动、原10秒真实前台标记和严格清理；仅实际返回PID和安装二进制精确路径对应到宿主只读进程身份/CPU计数，不列举其他进程、不收未匹配路径、无信号/调试器、无延时或重试。C真实SDK/ABI与权限仍待实际回执；CPU活动不证明Swift回调、前台/铰链/正式App。
- 独立历史深度审查已核验实际Git返回1024/512/256浅边界；F04宿主与D06系统授权引用所需最老祖先已接近512严格余量，准备分别1024深度候选及真浅克隆/短深度失败验证，保留历史与原生/权限/回执门槛，F02迁移现有余量足够暂不改。无第二实际Mac、无付费/降版/main/IPA/公开原片。


## 2026-12-27 19:11 CST · Duo实际启动成功；组合V2重新分配云机

- [Duo V3进程专项52098603758](https://github.com/jinzhx2026/duo-reader/actions/runs/52098603758) 官方ZIP、实际发出密文和独立D09认证。新独立云机实际准确Duo runtime缺失后官方安装完成，建机/boot后真实bootstatus -b 在原180秒时限返回0，严格清理通过。此用例仅限真实超时，按原约束在bootstatus成功后主动停止；未进行后续设备清单、CoreDevice、应用/宿主C/PID观察或铰链/画面，不能据此宣称前台或产品通过；也不外推下次必成功。已准备真实Duo原铰链专项独立重分配，维持原bootstatus成功、真实姿态/AX/双身份门槛。
- 原组合V2未获分配，间隔本次实际Duo后，独立重新分配入口 `38062c60` 根4/4真实浅克隆1024、旧512/256拒绝、单独余量负例及继承执行器回归；历史祖先不删除，源码与schema2/60/40m/82/2/16保持。当前唯一 [组合V2实际完整编译52099995241](https://github.com/jinzhx2026/duo-reader/actions/runs/52099995241) 激活 `79523b11180041ffaadcdb7b52a444a700226812`，已实际获取免费云Mac执行，待认证编译结果。不存在第二实际Mac。
- F04深1024独立现有Swift宿主 `b23d2ba2` 根3/3真实浅克隆和短深度失败，D06旧真实系统拒绝基线深1024 `0910dde4` 根4/4同源及新父精确生成；边界严格、原30m/60m、原私有回执和实际源码不变，未实际执行，非新D06源码权限证据。F02现有余量够，不盲目改。继续免费、无降版/main/IPA/公开原证据。

## 2026-12-27 19:32 CST · 选定36正式编译通过；真实Duo铰链重新排队

- [组合V2完整编译52099995241](https://github.com/jinzhx2026/duo-reader/actions/runs/52099995241) 在精确激活 `79523b11180041ffaadcdb7b52a444a700226812` 实际完成，官方作业成功并通过精确私有回执独立认证。结果 complete-selected36-app-share-xct-compile-only；actualAppCompile=true, actualNativeTest=false。完整131路径锁定、35 App+1 XCTest改动，DuoReader 82、BookShare 2、DuoReaderUITests 16 源及四个真实 arm64 二进制。仅实际 Xcode 编译，不是功能、UI、录屏或真机验收；不重跑同编译。F02/F03实际Files迁移、F04实际宿主、D06实际OS及E06真实渲染继续分别核验。
- [Duo真实铰链专项52102096538](https://github.com/jinzhx2026/duo-reader/actions/runs/52102096538) 独立激活 `060547bb93bb52d2521624c4003e72bc08e4cf23`，19:32 已排队，当前唯一共享免费云Mac任务。外层 `6b7c98f2` 真实1024浅历史4/4、512/256/64拒绝；严格同原真实bootstatus、运行时/Metal/build、实际原姿态setter/getter与AX、同UID显示身份和严格清理，维持66分钟，不因前次独立启动成功放宽。非产品/录屏/物理验证。独立代理同时推进F02/F04、E06布局和D06权限负例；无第二云Mac、付费/降版/main/IPA/公开原始证据。

## 2026-12-27 19:42 CST · F04实际Swift分项通过；三组独立候选

- 仓库另行准备了独立免费F04宿主通道，不取消Duo排队。其 [F04实际Swift回归52102876876](https://github.com/jinzhx2026/duo-reader/actions/runs/52102876876) 激活 `253b0de32e9d11f6e00ccf28189ec6c2265b56e1` 作业成功、官方ZIP及实际密文发出摘要经原私有接收器认证：complete-apple-extracted-citation-worker-synthetic-parser，actualAppleSwift=true，actualApp=false，legacyCounterexample=true，candidateLateEndpointRecheck=true。旧版错误反例与新版末端引用复核均通过，不重复此宿主；真实来源损坏/恢复、重复、中断及真实UI/录屏仍独立待验。当前Duo [52102096538](https://github.com/jinzhx2026/duo-reader/actions/runs/52102096538) 未分配，未观察到两台实际同时执行，不把排队当成运行。
- 三条彼此不依赖的离线候选已提交 `c23723e39b98dc0a8dfab1aefa88d09f37440857`：F02清单形状、D06在途授权不可见暂存/拒重试、E06真实段落布局被动观察；精确13新文件且不修改正式产品或已有真实入口。根复核2+2+3+3共10项离线通过。F02仅合成错误形状、非实际Mac故障；D06合成权限与实际源提取、未运行Swift/OS/provider；E06尚无实际Apple编译和布局，不映射原文或自动推荐。均不替代真实验收。保留仓库独立通道及Runbook，不重复既有绿项。

## 2026-12-27 19:50 CST · Duo未分配；真实Files迁移V2接续

- [Duo铰链52102096538](https://github.com/jinzhx2026/duo-reader/actions/runs/52102096538) 排队后取消，原生作业steps=null、产物为空。不是启动/编译/铰链错误，不产生新的姿态、画面或产品结论。保留先前真正启动成功与旧真正超时证据；不立刻重复同一未分配任务，先推进独立实际Files。
- 当前根代理唯一 [F02/F03真实Files迁移V2 52104086576](https://github.com/jinzhx2026/duo-reader/actions/runs/52104086576)，精确激活 `6cc345539fb717a9e510f9fb99627aea53b49151`，19:50 排队；已核精确原始V2入口、一文件工作流和父CAS。严格原120m与不安装runtime的前置证据、真实原件与书签/缓存/读书位置状态、严格清理均未放宽。未实际分配前不算迁移结果。
- 两组独立休眠执行器 `e4814d4bd0d19d40cd13a7cd780a2602070e6a17`：D06当前下载授权边界4case Apple Swift宿主及私有回执5/5；E06 R1诊断完整133源/84App、2Share、16XCT精确泛型编译及私有回执6/6（包含实际一次性临时age合成回执）。根代理严格执行精确跟踪版本11项通过，仍均未实际Apple运行，不证明真实OS、布局或UI。独立代理准备各自休眠外层、不触发额外实际云机。

## 2026-12-27 20:04 CST · Files真实前置阻塞明确；Duo实际分配

- [F02/F03真实Files迁移V2 52104086576](https://github.com/jinzhx2026/duo-reader/actions/runs/52104086576) 已获真实免费Mac、官方ZIP和实际密文经精确接收器独立认证。实际 `pre-create-toolchain-runtime` / `exact-runtime-absent`，未进入真实设备创建、App构建或迁移；不是应用源失败。V3仅在完整准确清单确证缺失时进行一次官方准确27.3运行时安装和一次精确复查，原120m、真实Files/原件、状态、清理与失败标准不放宽，独立代理正在修订。
- 已间隔真实F02专项，[全新Duo真实铰链52105672720](https://github.com/jinzhx2026/duo-reader/actions/runs/52105672720)，精确激活 `6feb8859ad06f172ecd2011e110c746f62d7a3d5`。20:04 真实云机setup成功、原生诊断执行中；不是姿态结果。新休眠 `89b9f9a7` 根4/4真实浅1024、512/256/64拒绝，精确老取消、真实独立F02及旧原生来源，仍要求180秒真实bootstatus成功、真实姿态Setter/Getter/AX和同机身份、原66m/严格清理。无第二根实际云机/付费/降版/main/IPA/公开原片。
- D06在途下载授权独立真实Swift宿主与E06 R1诊断完整编译外层 `52ae9d8c` 已分别根4/4和3/3验证（真实浅历史及回执负例），保留既有正式产品源码，不启动额外Mac。F04 已实际通过原文引用的独立Swift宿主；另审计确认旧实际UI用例仍绑定旧CitationReview，因此新37仅隔离纳入已证的F04补丁，不重跑旧宿主。真实晚端点变化与恢复UI设计仍独立待验。

## 2026-12-27 20:15 CST · Duo真实启动超时；F02修正版与D06实际专项

- [Duo 52105672720](https://github.com/jinzhx2026/duo-reader/actions/runs/52105672720) 实际分配、官方ZIP/密文和新精确D09接收器认证：blocked-before-native-case-no-pose-proof，实际准确27.3初缺、官方安装成功及复核ready、建机和boot均成功，但原180秒真实bootstatus超时，未到后续清单/Metal/build/姿态。严格清理通过、零姿态；不得称产品失败或铰链通过。不立刻重复原铰链，先查先前实际超时后未走过的精准宿主PID观察路径，保留原时限和真实证据门槛。
- F02真实迁移V3源 `3d619e91` 及休眠外层 `ac0a8122` 已严格复核根4/4 + 5/5（真实浅512/256/64和严格余量）。只在完整清单确认精确27.3运行时缺失时，允许一次官方安装和一次确切复查，其他情况阻断，保留原120m、真实Files迁移状态与8/9MiB私有回执；尚未实际执行。
- 仓库另行激活 [D06当前在途权限宿主52106802682](https://github.com/jinzhx2026/duo-reader/actions/runs/52106802682)，精确 `f2992e6e` 独立免费通道已实际分配并运行。待认证实际Apple Swift四分项结果，不把合成授权/传输当真实OS权限或产品持久化。
- F04已证晚端点修正独立组合编译源 `889f425d` 根3/3，精确仅新增CitationReview、完整131源与82/2/16及四个arm64门槛保持；新休眠外层独立限定60m真实编译、无模拟器、无旧宿主重复。待实际Apple编译，不替代真实UI/录屏。

## 2026-12-27 20:20 CST · D06独立实际Swift通过；F02 V3排队

- [D06 当前授权传输宿主52106802682](https://github.com/jinzhx2026/duo-reader/actions/runs/52106802682) 官方ZIP及实际密文经精确私有接收器认证，complete-apple-extracted-current-authorization-transfer-synthetic-status-fetch-not-OS，actualAppleSwift=true、actualExtractedDownload=true、actualOSPermission/actualProvider/actualProductDurability=false。四个当前方法场景（旧许可失效、成功fetch后拒绝、受限不重试、健康正例）真实Apple Swift使用合成状态和fetch通过，不重复此宿主；不替代真实系统授权或UI。
- [F02真实Files迁移V3 52107504591](https://github.com/jinzhx2026/duo-reader/actions/runs/52107504591) 精确激活 `5cee523710c2447df5d4d9f95e07ea41b0b0c1b1`，当前根唯一待分配；严格父/单工作流及新版本通过。只在真实完整清单确认准确27.3缺失时一次安装/复核，真实迁移仍待验。
- F04独立37组合编译休眠外层 `e2f77ffec` 真实浅1024、512/256拒绝与根4/4验证完成；原60m、82/2/16及四个arm64，未运行。Duo新超时专项目标补齐此前V3真正未执行的宿主PID、身份与CPU观察（先前bootstatus成功即按设计停止），不重复无新证据的铰链专项、不延长原180秒/10秒或更改验证门槛；新精确休眠入口只在独立实际任务结束、当前父深度合格后选用。仍无真实姿态/前台/物理证明。免费通道、无降版、主分支合并或公开原证据。

## 2026-12-27 20:37 CST · F02运行时实证修好；Duo精准PID实际分配

- [F02真实Files迁移V3 52107504591](https://github.com/jinzhx2026/duo-reader/actions/runs/52107504591) 官方ZIP、实际密文及新精确私有接收器认证：原准确27.3 runtime缺失，官方安装成功且复查exact-runtime-available。实际推进至build前置，原metal-probe报缺Metal Toolchain的准确错误，未进入真实Files迁移；严格清理确认。不是Swift源码或产品失败。V4仅针对真实已观察的准确Metal缺失复用正式V5一次官方安装/复查及实际编译链接，不泛化未知错误，不改变原120m与源、状态、私有回执门槛。
- 根下一唯一实际 [Duo精准PID专项52109545858](https://github.com/jinzhx2026/duo-reader/actions/runs/52109545858) 精确激活 `a50ea2e261eb4256cb5c57345bdaee4333fac1bb`，真实setup成功、原生诊断执行中。保留原48m、180s/10s时限；只在真实bootstatus超时后运行原准确独立同UUID、安装/启动PID、只读宿主进程观察；若bootstatus成功按设计停在本范围，不把这次当铰链、前台、物理或产品验收。上次铰链无姿态证据，不重复同旧任务。
- 三独立方向继续准备：A07实际旋转/确认原入口自然祖先深度>512，最窄重绑1024且不改原真实UI/录屏；F04三份真实Files来源晚端点独立诊断、当前选择37精确源且只观察真实parser边界，尚缺真实宿主事务/录屏；D06当前真实授权→系统撤权→重新启动/recheck/reopen独立候选，真实系统状态未达则阻断，不能用已经通过的Swift合成授权替代真实OS。均为休眠诊断/测试源、无正式产品变更，不启动额外根Mac或付费任务。

## 2026-12-27 20:53 CST · 两路实际云测结果；F02 V4接续

- [Duo 52109545858](https://github.com/jinzhx2026/duo-reader/actions/runs/52109545858) 实际独立准确归属回执认证：真正bootstatus超时后实际同返回UUID已Booted，准确隔离App安装成功并返回PID。原10秒前台标记未观察到、六个被动阶段文件缺失；实际宿主只读查询两次均pid-not-observed/errno3，无匹配进程/CPU/连续性，不推断已退出或原因。严格清理通过，无铰链/前台/产品/物理/录屏证据，不重复同宿主路径。独立下一候选只在实际官方help/ABI支持时用同一个拥有UUID的模拟器上下文准确观测，不猜launchd标签，不枚举进程或延长时限。
- [E06 R1实际完整编译52109817883](https://github.com/jinzhx2026/duo-reader/actions/runs/52109817883) 同时在独立免费通道运行并实际成功，私有回执完整133源、84App/2Share/16XCT及四arm64全部认证，actualAppCompile=true，actualLayoutObservation/actualNativeTest=false。后续只做真实原件阅读布局被动观察，非源字符映射、阅读证明、章末或自动推荐，不重复已过编译。
- 当前根唯一 [F02/F03 V4真实迁移52111244722](https://github.com/jinzhx2026/duo-reader/actions/runs/52111244722) 精确激活 `5bf0db658df31f95ec12d2cdbbc9663e24142dd3`，已实际获得Mac执行。保持120m、原8/9MiB私有回执、真实迁移和清理，已证缺运行时及Metal只在准确缺失后一次官方安装/复核。V4外层真实浅1024/512失败边界及所有门槛根5/5通过，根修复本地测试注释及错误新测试命令，未影响真实迁移标准。
- D06当前实际授权/撤权事务与F04真实晚端点owned宿主事务继续独立准备。只处理受控专用模拟器和合成原件、准确授权状态、原件替换及恢复/异常拒绝；暂无真实OS/UI/光学/产品证据。不替代当前真实云测，不开启根额外任务。

## 2026-12-27 21:13 CST · F02真实构建通过；E02真实界面断点；Duo与长DOCX实际执行

- [F02 V4实际迁移52111244722](https://github.com/jinzhx2026/duo-reader/actions/runs/52111244722) 精确官方ZIP/密文认证；原V4接收器因build runtime清单80991字节而截断为尾16384字节，初次完整接收拒绝。新仅绑定本次失败回执的严格独立恢复 `ab00883d` 通过完整清单摘要/长度/尾字节与原前置真实完整证据逐一核对，原始构建重放、真实阶段与严格清理验证成功。实际已补装准确27.3及Metal，Metal复查/编译/链接都通过，真实旧/新两套App、Share、XCTest和两套导入辅助应用构建通过；真实设备清单查询45秒超时，原记录不区分前/后boot调用位置，未执行真实迁移/光学/产品验收。V5只考虑阶段明确记录、确认为拥有超时子进程退出后的共享一次查询重试，仍原boot/bootstatus门槛和准确身份。
- [E02实际Canvas专项52111590430](https://github.com/jinzhx2026/duo-reader/actions/runs/52111590430) 精确原始span接收器认证fail，真实XCT一例在双击前复合几何断言失败：actual Canvas frame differs from painted CTFrame。第一段01-note原片存在；无第二段、完整绑定或PTS，严格清理确认，不声称保存/字号重排/重开或视觉通过。原失败日志没有具体几何值，不能判断产品渲染或AX关联原因；独立诊断保留原1pt容差及所有谓词，失败只记录有界真实几何且不点击。
- [Duo精确模拟器内PID V4 52113326654](https://github.com/jinzhx2026/duo-reader/actions/runs/52113326654) 与 [长DOCX非零位置52112111983](https://github.com/jinzhx2026/duo-reader/actions/runs/52112111983) 均已实际获独立免费Mac并运行，非结果。原有Duo精准owned身份/帮助/ABI、原10秒观察和清理；DOCX单独长文档非零恢复，不用短格式证据替代。根不添加第三云机。
- E06真实布局sender/F04真实用户Files前十checkpoint以及D06真实系统事务入口分别完成独立离线验证；E06下一私有双原片、真实布局packet、source/nonce/PID的接收器继续严格绑定，仍非实际视觉。F04选定37真实编译未执行，原件晚端点仍需真实原生；D06实际系统撤权仍待验。保持用户数据、正式产品和主线不变。

## 2026-12-27 21:22 CST · 新的原生入口；Duo分支诊断暂未取得进程证据

- [Duo内部PID专项52113326654](https://github.com/jinzhx2026/duo-reader/actions/runs/52113326654) 精确D09及新V4接收器认证：实际准确runtime就绪、真实bootstatus返回0，按原本仅超时诊断范围主动结束，未到实际spawn帮助、ABI、进程、铰链或App验收。delete/absence确认，但严格关机未确认，因此最终无能力证明。下一候选审查单个准确拥有UUID的分支独立真实原生入口：实际bootstatus成功才原真实铰链，真实超时且子进程严格结束才原V4诊断；整任务48m比原hinge更紧，分支实际命令/UI/私有证据门槛不放宽，时间不足明确阻断和清理，不在缺证时假定通过。
- F02 V5精确运行时/Metal已证基础上，仅在确认owned超时子进程退出后对阶段明确的设备清单45→120秒共享一次重试；原boot/bootstatus/状态、120m、完整实际runtime证据、三版本标记。源 `e52cb536` 根5+4+4，外层 `5267c367` 根5/5真实浅1024/512等拒绝测试通过，尚未实际运行。不重复已证V4构建来冒充迁移。
- E06 R1真实布局独立sender/receipt及原生外层 `5267c367` 根3/4/2项及实际ephemeral age/真实浅1024通过，保持同一真实Files原件及baseline/nonce双完整原始影片、实际只读布局packet，不推断原文字形范围、已读、原章末或推荐。E02几何诊断source binder `8a59a9a6` 根2/2，独立外层保留真实原测试、1pt容差及全部原片/回执，不猜坐标原因；均待后续真实执行。
- 当前独立 [长DOCX非零位置52112111983](https://github.com/jinzhx2026/duo-reader/actions/runs/52112111983) 仍在实际免费Mac运行。严格原非零段锚、不重滚重开及证据，不把短文档结果当此次。无第三根任务/额外费用/正式产品修改或公开原证据。

## 2026-12-27 21:33 CST · 长DOCX真实断点；F02 V5已提交；Duo双分支候选

- [长DOCX非零恢复52112111983](https://github.com/jinzhx2026/duo-reader/actions/runs/52112111983) 精确激活 `4aa69230`，实际D09失败回执认证。实际语义Files选件、真实滚至目标10、关闭→真实recent→重开及seen(anchor)均通过；精确生成测试330行 `XCTAssertFalse(seen(0))` 失败，首段仍可见。旧循环只对target出现等待，尚不能确认首段同现是AX暂态还是产品位置错误。01-export/02-import原始片存在，02-import.end及checks/pts缺失，严格清理通过；不算非零恢复/光学验收。独立候选只在旧60秒绝对时限内等待真实联合谓词、不加手势/时长、最后两断言不变。
- 当前唯一根 [F02/F03 V5 52116179253](https://github.com/jinzhx2026/duo-reader/actions/runs/52116179253)，精确激活 `debcd4f94b15de96a7e50b720ffd1b55fd8a1e3c`，当前排队，严格单工作流/精确旧父及新主题通过。已真实证实V4两套App和两套donor构建及运行时/Metal，V5仅继续实际清单阶段精确诊断；接受门槛无放宽。
- Duo双分支的独立源候选已准备：一个实际拥有UUID、真实180秒bootstatus成功后只走原真实铰链，确认超时拥有子进程退出后仅实际V4同机诊断；原动作/命令界限保持，整任务严格48m、明确原界限内300秒清理及300秒私有封存/传输预留，时间不足干净阻断、独立准确私有raw replay。无第二设备、不合并两个结果或由PID推断前台/铰链。尚需严格工作流及真实云验收，原先实际证据不改变。
