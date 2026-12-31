# 2026-12-31 下午第21轮｜纸页精度与内置书 typed 所有权候选

接续 [第20轮](20261231-afternoon-round20.md)。以下为隔离候选与实际离线编译/测试结果，本轮没有新增原生 Simulator 结果，未改变正式产品五根。

## 1. 纸页曲面精度：独立可逆候选

- 以此前真实验证 V5 外屏、内屏各自123文件基线和各自测试为准，第三公开补丁提交 13a9612d，blob 1194f8a2，补丁 SHA-256 8a4549a0a84d91378238471cf279c95922291429782671fee1a2c2a239e83d31。只改 CurlMesh：原 SHA-256 d62b1c67427183b51fe4bc1083c6e673f3a52bf428d02960904a53e194e001f1 → 候选 d4d4b783af6d767ce9bb0966d96ca3ba08f474893a0874d2869951d5d8076b09。精确124文件清单及 forward / inverse / reapply 一致。
- 实际合格 Linux Swift 6.4.3 编译 rc0，旧检查378+72+369项、新几何检查480+2160+2200项均通过。Python 模型最大误差分别0.00104/0.00422/0.00345 pt；这是模型几何精度，不是屏幕实际测量、原生 GPU 性能或真实动画优劣。
- 原先真实外屏录像用 PaperOpenTurnStackRibbon，内屏用 PhysicalHostSwipe，保持相同 V5 flag；二者须独立再次运行，固定真外屏0°/真内屏180°、实际触点与短拖阈值，比较原片、逐帧曲率/叠厚及近阈值回弹。尚无本候选新 Apple 编译、同机对照或微拖实际测量，不宣布视觉改进/正式验收通过。

## 2. 内置书 typed 写入：本轮隔离接线候选

- 清单从精确 stock121 → 123，inventory SHA-256 1629deab4245cce2ec7ded0e7c1e33e63b763f81e490288db6cca062928850b0；共六路径：新增 contract/store，修改 LibraryView、ReaderScreen、ReadingNote、StarAtlas。manifest SHA-256 521a7d6220bd5f054321c928f89d709bf3fe836ffd9f5a68ae0ee1197a980287。
- forward SHA-256 72aeca9bf2f56fa90e4297d7383d7b5e86bbe037d503a1b664cb6fe1163f53e4；inverse SHA-256 95bfc1c31e8ae6305efcd23ce0daa3020b7689c9f95ca0ae1385591bb78bf4bc；精准可逆。实际官方 Swift 模型24/24、隔离同进程 UserDefaults17/17、源检查22/22，parser rc0。测试隔离域已移除。
- 已验证的候选契约：过时 note 写入拒绝，不能假成功并关闭编辑器，恢复错误可提示；atlas 无乐观写；冲突时保留 pins；未知 schema HOLD；导入书和 ChapterLab 逐字节未改。本轮不声称 common nil 路径已经在真实原生 UI 测过，不声称 durable CAS、跨进程/ABA、防掉电或正式集成成立。
- 下一步独立 Apple 编译、先普通 iPhone 再真 Duo 内外屏，验证正确保存、旧 copy 的位置写入保持新 note、旧 note 冲突/不关闭、取消保留、冷重开与实际原文归属；保持 imported 和 ChapterLab 旧行为。勿与 EPUB、MD、V5 或 PDF owner 同时接线后把独立证据相加当正式通过。

## 3. 云机资源与真实可用性

- Limrun 余额结算23免费、所有实例终止，尚无另一安全的免费 Xcode+iOS 双实例组合，不自动付费。
- Revyl 原用户交接已缺失，新的 app 登录检查仍未认证；本轮未再次尝试。已备妥官方 CLI 校验及独立 synthetic gate，不代表已获 Free 权限或机器。
- Macbox 最新信息为首次30分钟无需绑卡，其他旧价格不作当前依据；未验证具体 runtime、原生 Duo hinge 或原始连续录屏。Macswarm 首次60分钟个人无卡 SSH 路线，同样未证明27.3、真实 Duo 或录屏。二者目前是待独立核实路线，不是已分配机器。
- 原 GitHub 公共仓库最新实际发布镜像仍为 20261216.0451.1；CI head 2d343f0dff9993102049fc4cdaa96a3c6b70cea7。保留前次 /Applications GROUP_WRITE_HOLD 原因和同镜像21:46安全复查安排，不因资源空闲绕过正式保护门槛。

继续分模块：Clean2 EPUB 严格定位/同一 host/冷重开；TXT、短 DOCX 回归；长 DOCX 末段、内屏 guard；新格式 Apple 入口；内置书 typed 真实操作；纸页几何对照与 V5 独立回归。所有实际通过与待复测、源/模型与原生光学分开报告，正式 Duo27.3及倒扣不降格。
