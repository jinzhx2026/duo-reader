# 2026-12-31 · 第九批 EPUB 暖恢复、PDF B26 短路径实际闭环及 N12/MD4续跑

仅公开 stock 和隔离候选验证，不修改正式五根、不激活工作流、不公开媒体、私密路径、实例或凭据。下列原片 SHA256 按实际文件重新计算，其他带省略号为已核实前缀。普通机/iOS27.2 真实结果不替正式 Xcode27.3 保护和完整物理形态验收。

## EPUB N11：第8段真实暖重开通过，N12 独立冷重开启用

普通 iPhone16 Pro/iOS27.2，N11 精确隔离 App fdef5da7… + test9e161cad…，真实完整 PASS，167353ms、rc0；两 fresh marker 实际 ACK16.19/11.51s。真实用户「定位」第8段→归架→正常重开，第8段首个完整可读原句相同，无补滑或纠正。原片60,377,044B、181.057666s/2838帧、strict PTS、maxgap0.533244s，SHA256 e9411cdf321ad96766aeaed854dd77e11d7853b921fa97244a6d85959d9696d6；独立原件5481B digest精确、catalog唯一1条、实际 prefs1311B SHA256 735611133494fbcd8adce633b69641c9ff411728d52c68661a2beecc958f612f，primary/legacy均为零基7。该次闭环准确对应此前 N10 渲染恢复缺陷，不意味着真冷或正式生产 owner。

公开可复现候选提交 [b4ba26c1eaa929f1eda5a231818eb4429d64bc30](https://github.com/jinzhx2026/duo-reader/commit/b4ba26c1eaa929f1eda5a231818eb4429d64bc30)，未合并正式产品或启用额外工作流。N12 fresh 冷测试 selector 2f8d5f…实际编译、donor实际安装、真实iPhone，无临时数据根 flags；独立 host runner 已完成并已启动真实测试录制，核验真实新旧PID、同路径/install与偏好证据。尚无执行终局，不以本次暖 PASS 代替冷持久化。

## PDFshort B26：之前超时的最后 A 状态也真实验到

实际短路径 PASS、278737ms。原片100,179,457B、300.028333s/4697帧，SHA256 cc562da562438128cd0110f9f3853a2432c39bcf887fb9961d778e89bc37970c；独立实视 A/B 实际操作，B 原版191s、暖重开仍原版241s、26磅自适应256s、最终 A 原版第3页284.302s；两 PDF 原件均精确，真实 catalog2、最终 sidecar A page2/reflow=false/22，B page1/reflow=true/26。与此前外部超时的 B26 分列，不删除旧红；短路径完整功能通过不等于冷重开、图片OCR或正式Duo27.3验收。

## MD4：host marker读取链路超时，未达App诊断

MD4 实际编译成功、两次实际导出 ACK；随后 host scoped ls timeout，D09Recorder rc65，未取得 App 失败诊断，不可推断 capture/parser 当前根因。小原片2,815,592B、118.624667s，SHA256 48d88ad187598395e729386588217fc8e0fe13129d77cf736a44d003c7a4339c。精确有界 host 重试候选 aec892…，fresh实际编译/安装/测试及首marker进行中；不放宽 App 类型/根目录或伪造 ACK，不宣称真实 Markdown 入库完成。

## 资源与既有边界

N11/PDFshort 旧批均已实际停止。当前仅 N12 与 MD4retry 活动；最新免费余额1088，现金$0（非当前活动批最终结算）。N11/PDFshort原片按私有交付处理，公开仓库不含媒体/私密材料。之前 Dock V3 modal 部分实视改善而完整P超时、普通机通过，仍不增加正式完整闭环。继续保护同物理根与真实进程取证、原始录屏及完整光学/音频门槛，保持原正式五根和独立 CI 边界。
