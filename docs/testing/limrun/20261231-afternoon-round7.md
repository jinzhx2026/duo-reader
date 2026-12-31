# 2026-12-31 · 第七批 EPUB 定位、原生 Dock V2、PDF B26/Markdown 真实结果及后续

仅公开 stock 和隔离候选实验，未修改正式五根、不启用工作流、不公开媒体/私密路径/实例/凭据。下列原片 SHA256 已按实际文件重新计算，其他带省略号部分为已核实前缀。此轮仍非正式 Xcode27.3 完整准入/光学验收。

## EPUB N9 前置仍红，N10 显式定位

N9 实际 rc65 `DEADLINE_LAST_TOP_GAP`：guide62pt/clip62pt/height778pt、gap18pt、早段仍 positive，未达到首完整可读且无早段的严格稳定条件，归架/恢复未执行。实际同一原件5481B/馆藏1条。原片76,395,969B、156.927s、完整解码，SHA256 `7e2a66dd16fdac9bd1d48cd869debe0df32d6b6449718851fdbf5006eb48149d`。不能认定恢复故障。

N10 提供真实用户可见「定位」及 sheet 输入8，真实 scrollTo 安全 anchor、无 eager keep；App-only 隔离候选 SHA256 740d405a…、test-only 9e161cad…，源精确。新云机实际编译中，无测试结论。不得使用内部注入/改目录代替实际定位；归架后无补滑、严格光学首句仍须单独核验。

## Dock V2 真 Duo 与普通机均实际通过，目录/星图等原生功能已验证

- P 真实 Duo/iOS27.2 native bar，实际 rc0 / 209.457s；原片74,666,908B、225.765s/2708帧、完整解码，SHA256 `dae3be9970bb3add62468ceae120c3327c09130f13f71bef60d2570e9e73f3ac`。实视黑色高对比右侧8按钮，真实目录取消/跳第2页/设置20、左浮动星图与右原文第2页、关闭恢复双页，均实际验证。部分 modal 偶见底部残留，后续 V3 独立优化；不能将本轮称正式27.3、全时无相交或全部折叠形态。
- Q 普通 iPhone 实际 rc0 / 79.912s；原片34,342,453B、95.697s，SHA256 `31c7a188a6c9a2da0ad184cb6c7d048548300fe9fc3e3c9ad23efefa7b124909`。原有深青方案、无 native Duo rail，普通手机保留，不因 Duo 适配覆盖普通机。V3 窄修订已实际申请两组云机，正在Apple编译，尚不宣称修复通过。

## PDF B26：新增真实原版/自适应暖切换证据，最后原版A重开未达

原片109,763,034B、325.648s/4950帧、完整解码，SHA256 `a4a685769bbff4ec24a598aef99810074c9c23795ac9815755a913445e4561c3`。实际 B 第2页原版在254.502s关闭前呈现，304.102s重开仍原版，311.286s改自适应26；A 原版第3页实际约282.8s。最终 A 最后一次重开不可见，TEST_RC124，外部320s超时；保留真部分证据，不宣称全流程通过。最后独立实际 preferences：A page2零基/reflow=false/22，B page1/reflow=true/26，两个原件精确。此前 PDF 双书暖闭环仍有效，额外 B26 终局受限；不是冷重开或其他格式全支持。

## Markdown MD2 定位回调竞态，MD3 精确修订编译中

MD2 实际诊断先 dismiss-without-consume 后 delegate-selected，随后 owner 已消费/current mismatch/presentation nil/bound mismatch，真实回调在 capture 前被拒绝。测试 rc65；recorder stop rc1 无原片，不伪造视觉证据；该次未证实际入库和自适应。MD3 单文件隔离修订 SHA256 9f54d757…：同一 controller/current UUID、有界3秒，不放宽类型/根目录。新云机实际构建中，待真实系统 Files、原件身份、明确空馆藏/无偏好写入、源文与自适应临时预览闭环；不能扩大正式 Files 支持。

## 资源与验收

前五组资源均已实际终止；N10/MD3 新活动、V3 两组实际已分配、正在编译，未有终局。最终费用/密钥清理继续按实际状态核实。保留真实模拟器、原片严格解码/光学边界、正式保护、原件 immutable、同进程与冷持久化独立区分。本记录不触发任何工作流。
