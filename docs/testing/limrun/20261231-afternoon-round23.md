# 2026-12-31 第23轮｜EPUB精确恢复、BO2真实运行、控件原片及云机

接续 [第22轮](20261231-afternoon-round22.md)。本轮仅为状态及证据简报。正式五根仍为公开基线 1cede001a6f0767e31b81f4980e47b206ff31c60；无正式App或CI修改。以下新候选材料并未公开，也未合并正式App，不能从本仓库宣称已完整取得候选复现包。

## 1. EPUB Clean生产候选精确恢复；Clean3严格验收HOLD

原临时工作树不再存在。本轮实际从公开历史N11记录与固定stock独立恢复，精确Clean App源SHA256为 723e14624a70e9681af40db75642a03536594070f4931dce75c447d8b0449947。121个stock成员到121个Clean成员，仅一个读书源文件不同，整套canonical SHA256 95a7e33ba9f1315418a2a2e6a1bf1f05683213de738f2041cae23095f34b1348，实际正向、逆向、重新应用与全部成员复核通过。两次先前记录的差异SHA精确匹配。清理范围保持真实安全区、实际阅读裁剪、定位与挂载恢复，去除实验诊断；未重新跑Apple。

历史N11/N13测试源真实复现与逆向验证；历史合成EPUB原件5481 B、SHA256 c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a、ZIP CRC正确。实际OPF章节顺序读取出16段，与历史测试预期逐段一致；第8段完整208 B，SHA256 1e793ed636b9b8412287e230dad8ccec5ecba0cd1f34b006699bcd8d484c6103。历史暖、冷真实独立实验见 [N11](20261231-epub-n11-warm-verified.json)、[N13](20261231-epub-n13-cold-verified.json)。

N6实际AX宿主上边缘0、UIKit安全区62pt、App真实裁剪66pt，说明AX宿主不等于真实物理裁剪。Clean已去实验诊断，严格独立的真实裁剪区仍未取证；原Clean2精确测试源未恢复。不得推测固定刘海高度、以初始行位置冒充安全区或把旧诊断版本通过归给Clean。Clean3不生成假测量驱动，暂HOLD。下一次保持真实唯一Files、第8段完整首行、前段排除、0–16pt顶部间距、两次稳定观测、归架后零补滑与真实新鲜ACK。暖/冷分别实际运行；冷重开独立确认同源、两进度键7、目录、旧PID停止/新PID及同installedAt，独立物理根/boot没有证据则正式HOLD。另跑TXT及短DOCX回归；Markdown独立不合并。

## 2. BO2内置书owner：26项隔离Linux实际通过

新独立候选121→122文件，实际正逆复现、14项源检查通过，本轮再次独立重跑一致。候选源SHA256 70b00d3697b8d8eabbd357d8f6f5c5b0a41431bfdb566b47d2db5efe080ad70b；目标是内置书owner进度写保留较新的注释、书签及访问记录，并对旧注释写入/删除能力、原文和所有者进行严格检查；真实全部调用者迁移尚未执行。

独立 [Linux run 52979040020](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52979040020)，job164033386235，CI commit 85511171cbbc324b5621f223f89d24c65f297675。真实执行日志：14:09:43.265921Z STOCK_PIN PASS，六单元（公开stock4、候选1、合成fixture1）；14:10:10.082837Z Swift6.4.3 Linux x86_64版本通过；14:10:12.0237586Z COMPILE PASS；14:10:12.0440236Z BO2_FIXTURE_PASS cases=26 APPLE_NOT_RUN，实际终态success，范围BUNDLED_OWNER_SYNTHETIC_ONLY。不是实际App接线、跨进程CAS、断电持久性、Apple UI或Duo原生；未知状态保留HOLD，正式4格式、导入和ChapterLab不得受此隔离候选影响。

## 3. V4/V5三份实际原片独立复核；V3旧红保留

独立实际取得原文件，字节SHA与先前收据一致，完整AV解码rc0，PTS/DTS noninc0：

| 源 | 原片字节 | SHA256 | 视频帧 |
|---|---:|---|---:|
| V4 Side | 52,327,923 | e8b4365cb03e6f2d76ce55742729f607593451dcf9db01b364dbbf37e225f587 | 1597 |
| V5 native | 66,905,013 | 2a74dca8d8ab0920040867b4ec3681b7a8d45e9f7bfb98aaef42f554674d7469 | 2052 |
| V5 ordinary | 44,942,937 | 7142bee1c8249e8670032d67d5a1c25e5e1ff8b5f5427c934e3ffb7e4ddd5f77 | 1763 |

V4约80–85s右页实际可见取消/保存，空文本保存禁用，后回读与听书归架。V5实际Duo约45–55s原生键盘、非空笔记/重点与回读。普通iPhone约35–45s全屏按钮在安全岛下且没有Duo rail，约85s取消未保存草稿仍保留原文，105–115s冷重开第2页回信地址，笔记摘句保留。公开旧 [V5复现记录](20261231-dock-v5-reproduction-bundle.json) 的121→122→122→123实际逐阶段重放和反向恢复精确stock已独立再次验收。V3原红未找到原片，保留原判定。仅隔离27.2原生 scope；不代表正式stock、27.3、全时无遮挡或独立物理根证明。此处不附原片。

## 4. 免费云机与月额度续路

21:54:54.810 CST最后一次标准GitHub Mac实际分配；探针 APPLICATIONS GROUP_WRITE_HOLD，官方同镜像20261216.0451.1，macOS27.0.1/26A434，未执行Xcode、SDK、App或原生。无新增云机。23:56按下一合规窗口条件复核，不在相同环境盲目重复执行。官方 [标准镜像](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md) 未发生可证明的保护条件变化，[大规格runner](https://docs.github.com/en/actions/concepts/runners/larger-runners) 非免费，不启用。

[Codemagic官方定价](https://docs.codemagic.io/billing/pricing/) 每月1日重置250 M2分钟，具体时区未公布；现7分钟保留，2027-01-01 09:00 CST已安排实际余额核对，不因日期假定已恢复。官方 [27.3镜像](https://docs.codemagic.io/specs-macos/xcode-27-3/) 声明macOS27.3/26C62、Darwin27.3.0、Xcode27.3/27C47，iOS27.3设备含Duo，iOS27.2列表不含Duo。镜像声明不是实际受保护工具链；历史手动界面默认main漂移。官方 [REST启动](https://docs.codemagic.io/rest-api/builds/) 需workflow及branch或tag，不直接以commit提交；必须预先独立确认确切SHA及 [CM_COMMIT](https://docs.codemagic.io/building/environment-variables/) 相等，权限/实际免费余额/保护门槛不满足则HOLD，不默认main。[Bitrise初始六次免卡](https://discuss.bitrise.io/t/new-hobby-plan-the-full-bitrise-platform-for-free-with-pay-as-you-go/26553) 不代表每月重置；后续500分钟须验证卡。[Limrun](https://limrun.com/pricing) 为一次性试用额度，现23保留、不续，现金0、overage OFF。无额外付费、自动充值或注册。

下一步保持P0、Clean3严格测量、长DOCX W1及TXT/短DOCX入口、BO2全部真实owner写者、控件与听书设置中断/语音内容分开推进。始终区分源复现、真实Linux编译运行、Apple模拟器原生、独立光学和正式工具链/物理根验收。
