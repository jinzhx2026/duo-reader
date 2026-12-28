# 知树阅读 27.3 · 并行接续检查点
**2026-12-28 12:35（UTC+8）** · 验证基线 [`35067e60`](https://github.com/jinzhx2026/duo-reader/commit/35067e60c03c5f4ccfb4131a9ea16894f969ff87)。本页为独立交接记录，不替换既往验收、正式产品或主分支。

## 已取得的独立实测

以下八项公有 Ubuntu / Swift 6.4.3 作业均核对为终态成功，确实编译并执行各自的 Swift 断言；另有一项共享依赖复验。它们不是 iOS App、完整组合 Apple 编译、原生 UI、光学原片或物理设备验收。

| 模块（独立范围） | 实际运行 | 已证边界 |
|---|---|---|
| E07 模型准备状态 | [52207114215](https://github.com/jinzhx2026/duo-reader/actions/runs/52207114215) | 已观察不可用时，仅清除相符的请求票据；不证明真实模型可用性或回调。 |
| B12 草稿选区 | [52207937839](https://github.com/jinzhx2026/duo-reader/actions/runs/52207937839) | 精确选区解析和 Unicode 边界；不证明真实中文输入法、选择/编辑或折展。 |
| F03 位置索引 | [52208127028](https://github.com/jinzhx2026/duo-reader/actions/runs/52208127028) | 旧/新完整索引的 SQLite 合成反例和整数位置门槛；非真实用户索引损坏或性能。 |
| F05 同键标题 | [52211048277](https://github.com/jinzhx2026/duo-reader/actions/runs/52211048277) | 同书籍键兄弟行的字节标题身份；非星图实际原文跳转。 |
| E01 导入笔记 | [52215364966](https://github.com/jinzhx2026/duo-reader/actions/runs/52215364966) | 只编辑个人笔记时保留原来源，陈旧编辑拒绝；非真实 Files 导入/保存/重开。 |
| F04 字面标题 | [52219416814](https://github.com/jinzhx2026/duo-reader/actions/runs/52219416814) | 规范等价但字节不同的标题身份；非实际改名、来源回读或决定界面。 |
| C 听书终止 | [52221511212](https://github.com/jinzhx2026/duo-reader/actions/runs/52221511212) | 当前语音对象终止一次、陈旧事件不消费新请求；非真实系统取消或可听首声。 |
| D06 授权语言 | [52223671728](https://github.com/jinzhx2026/duo-reader/actions/runs/52223671728) | 当前授权投影及语言回退；非真实 OS 授权撤销、下载或界面。 |
| F05/E01 共享依赖复验 | [52217904345](https://github.com/jinzhx2026/duo-reader/actions/runs/52217904345) | F05 六文件闭包加原测试，使用 E01 新 ReadingRecord 的实际 Swift 编译和断言；非 App 或 E06 构建。 |

## 云 Mac：实际阶段，不按排队次数计进度

- [E06/E01 Apple 52219816659](https://github.com/jinzhx2026/duo-reader/actions/runs/52219816659)、[DOCX XCTest 52221810089](https://github.com/jinzhx2026/duo-reader/actions/runs/52221810089)：复核均已取消、零步骤、未获分配；不属于编译失败。E06 新 ReadingRecord 的 Apple/CryptoKit/ZIPFoundation 宿主复验仍未执行，不能用 F05 Linux 结果代替；DOCX 未建立本轮 XCTest 类型检查或正式导入证明。
- [Duo Metal 52221810124](https://github.com/jinzhx2026/duo-reader/actions/runs/52221810124)（激活 [`c90d11ea`](https://github.com/jinzhx2026/duo-reader/commit/c90d11ea9df44dcf1dffcd37a110ec27944e5f01)）：已实际获机；精确 Xcode/SDK 已过，**Metal 版本查询**阻断，未达到合成着色器编译/链接。不能据此认定工具链缺失或不支持。
- 独立 [Metal 分类器 52224158434](https://github.com/jinzhx2026/duo-reader/actions/runs/52224158434)（激活 [`2c45a9e7`](https://github.com/jinzhx2026/duo-reader/commit/2c45a9e7cca54e2c08d4770d41cb3c4622eedcde)）：本次复核仍排队，零实际步骤。保留准确 SDK、一次版本查询及原编译/链接门槛，只区分有限真实故障类型；不安装组件、不签名、不启动 App。**通用模拟器签名构建阶段尚未开始。**
- 当前 Duo 同册外→内→外：真实姿态与面板映射、完整两屏原片及逐样本时序、内屏动作/完整同句、独立光学和物理真机仍未闭合。历史其他面板的阶段性结果及只读设备/显示观测不构成本轮完整通过。

## 休眠源码与下一步

- OS Open 原片唯一入口 [`a5f8029`](https://github.com/jinzhx2026/duo-reader/commit/a5f8029a75c6d068de80755be4b172770868a4c7)、D05 历史深度后继 [`0c8b1c0`](https://github.com/jinzhx2026/duo-reader/commit/0c8b1c0c9b1256827abe4c912174092827e8c69c) 已准备，仅源码/入口核验，无新原生验收。
- [C/D06 两路径可逆组合 `0f1c4345`](https://github.com/jinzhx2026/duo-reader/commit/0f1c43455403e46f0696b3e3cddf9dc10176b724) 保留当前 40 路径/133 文件组合；[F04 独立四路径 `35067e60`](https://github.com/jinzhx2026/duo-reader/commit/35067e60c03c5f4ccfb4131a9ea16894f969ff87) 单独保留 F04 标题及 C/D06 组合，不把 F04 整体合进前者。均未正式合入，也未用旧宿主结果代替新整体编译。
- F02 V9 [`589662d`](https://github.com/jinzhx2026/duo-reader/commit/589662d4ca478cb07b5a70d95418f2db19983f7c) 仅在首个精确自有进程清单超时且确证子进程回收后，允许同一查询按原 5 秒命令上限补查一次。A03 V5 [`d357af8`](https://github.com/jinzhx2026/duo-reader/commit/d357af83ccc9f4e4e6e8d3f1b423235527cb12d3) 仅新增被动命令来源记录。两入口在本页精确父提交重新生成通过：F02 138 个固定输入/最大祖先距离 745，A03 98 个固定输入，1024 深度门槛均满足；未激活或重复历史测试。此前实测均不证明完整迁移或正式开书原片。

下一优先：先等已排队的 Metal 分类器实际获机。只在同一已获分配主机有确切缺失报告时，再审独立受限官方组件安装、同机实际复查和编译/链接的下一入口；未知、超时或其他错误先按同轮真实阶段诊断，不盲目重投或据另一台机器推断。确认环境和剩余时限后，再考虑通用目标签名构建及 Duo 原片专项。E06、DOCX、F02、A03 和 E02 各自保留实际边界，免费容量许可时按独立优先级选用，不并发堆积同类或重跑已通过的 Swift。仅使用标准免费渠道，不降版、不发布原始证据、不碰 main、未正式合并。

**12:37 补记（UTC+8）**：[DOCX V5 52225403705](https://github.com/jinzhx2026/duo-reader/actions/runs/52225403705)（激活 `fd7b5317`）实际获得 Mac，源码、精确 Xcode 版本和 iOS SDK 均通过；XCTest 检查阶段阻断。不能认定为 DOCX 解析、恢复或 App 功能失败，也未建立本轮完整 XCTest 类型检查证明。Metal 分类器仍排队。后续按真实阶段定位，不原样重复申请。

**12:49 补记（UTC+8）**：Duo [Metal V4 52226271294](https://github.com/jinzhx2026/duo-reader/actions/runs/52226271294) 实际获机并精确确认 `missing-exact`。随后独立 [同机官方补装 52226806271](https://github.com/jinzhx2026/duo-reader/actions/runs/52226806271)（提交 `4da2358e`）实际获另一台标准免费 Mac：精确 Xcode/SDK 通过，再现场确证缺组件、官方补装约20秒、复查 ready，原 iOS27.3 合成着色器编译和链接通过。只证明该轮同机工具链能力，不推断其他机器已补装，不证明运行时/签名 App/Duo 双屏/原片。通用签名构建尚未开始。DOCX [V6 52226676065](https://github.com/jinzhx2026/duo-reader/actions/runs/52226676065) 实际获机、编译器调用核验通过，最小 XCTest 探针阻断；新[独立分层检查](https://github.com/jinzhx2026/duo-reader/actions/runs/52227107965) 按固定类别定位，仍待真实运行。A01/A02 完整纸面与首次提示的独立入口历史深度修正已各通过3/3，均无新原片/界面验收。

**13:30 补记（UTC+8）**：真实 Duo 环境和独立模块接续。

- [Duo 52227554694](https://github.com/jinzhx2026/duo-reader/actions/runs/52227554694) 实际确认准确 27.3 运行时未预装、官方补装成功、兼容 Duo 机型列出，但启动阶段超时；严格清理确认，旧失败保留。新的独立 [精确启动阶段 52229584043](https://github.com/jinzhx2026/duo-reader/actions/runs/52229584043)（激活 `13438955`）实际获得标准免费 Mac，源码预检成功，同机现场确认 27.3 缺失并官方补装；本轮真正完成一个专用 Duo 的创建、boot、180 秒原限内 bootstatus 返回成功、准确 Booted 清单、设备型号 `iPhone19,4` 与系统 `27.3` 复核。关机、删除、最终清单均严格确认，作业成功。该轮不签名、不安装 App、不做姿态或驱动录像，不把此机结果复制到新机。Metal 同机补装/合成编译链接已在此前另一台实测。通用签名构建尚未开始，仍待明确授权；正式开书、外内屏折展、半折、倒扣、完整未改原片、光学与物理设备验收未闭合。
- [DOCX 分层 52227107965](https://github.com/jinzhx2026/duo-reader/actions/runs/52227107965) 真正得到 Swift 前端、XCTest 导入和基础 XCUI 类型三项通过；历史与更名两份公共测试源码均有诊断，并非 DOCX 阅读行为失败。[行级 V1 52229717319](https://github.com/jinzhx2026/duo-reader/actions/runs/52229717319) 未获机（零步骤，作业取消），维护方独立 [V2 52231731617](https://github.com/jinzhx2026/duo-reader/actions/runs/52231731617) 已实际获机运行，尚无新诊断结果。仅报告固定类别、公共源码行号和计数，不公开原始日志；不签名、不运行 App、不上传证据。
- [Markdown 归档恢复修复候选](https://github.com/jinzhx2026/duo-reader/commit/f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a)：旧休眠集成用来件扩展名判断，一个同摘要 TXT 可能绕过已归档 MD 原件校验，手动恢复也只有存在性检查。新休眠修订在一次既有书目写入前按归档原件核对规范文件名、真实摘要和严格 UTF-8/NUL 规则；合成反例、源码与正反应用 4/4。未变更正式 App 或其他格式；真实 Apple Swift、Files 恢复、原件及 UI 仍待。
- [星图笔记/摘录列表身份候选](https://github.com/jinzhx2026/duo-reader/commit/e5f5e04e03ebf2eb2311eed364a547cf1e41f0ff)：两个版本同页的旧位置标识会冲突。独立休眠修订在同时同页且确为不同地址时提供稳定标识，保留单来源、配对、引用和笔记保护；源检查及合成覆盖 4/4，不把同名语音辨识、真实跳转或光学当作已通过。尚未与正式或已组合 StarAtlas 合入。

不重复已经通过的裸启动或单个纯 Swift 任务，避免替换在途作业。下一步按实际 DOCX 行级结果诊断，其他独立源和测试模块继续；正式签名、Duo App/折展及原片工作保持原授权、预算、归属和私密证据门槛。主分支与正式 App 源码未修改。
