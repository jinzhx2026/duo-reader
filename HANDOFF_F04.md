# F04 摘录版本接续 · 2026-12-21

历史基线：验证分支 `1dfef5b`，#395 已在 Duo 与 iPhone 17 的 27.3 模拟器通过临时应用探针。没有产品接线、真实文件摘要或真机验收。

专项改动暂放 `codex/f04-capture-revision`，避免覆盖其他工作。代码 `78bf9c5`；[CI](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480) 的 [Duo 27.3 iPhone19,4](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480/job/156633209973) 已通过，日志 F04 READ CITATION PASS。[iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50758931480/job/156633209498)  同样通过，日志确认 27.3 iPhone18,3 与 F04 READ CITATION PASS。摘录和批注分别保存可选采集版本，旧 JSON 不迁移、不倒填；无版本的条目不参加 F04 建议。仅编辑笔记且引文逐字节未变则保留原出处；未核验的新引文不继承版本。探针覆盖旧 JSON、混合版本、编码重载、引文编辑与回改。未改界面，无录像；当时正式阅读入口尚未写入新版本，正式知识树与进度路径不变。

## 本地原件核验

175520c 为 ImportedBook 增加内存解析入口。e9b44cb 在临时应用中写入两份自编 TXT，读取 Data 核验 SHA-256 后用同一份数据解析，读取后替换路径，复查等长篡改、换版同句、还原、旧解析版本和错段。[#397](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771) 的 [Duo](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771/job/156639506214) 与 [iPhone 17](https://github.com/jinzhx2026/duo-reader/actions/runs/50760817771/job/156639506774) 均确认 27.3 F04 READ CITATION PASS。

旧记录不倒填，无版本不建议，保留两侧出处，不自动合并。

## 当前恢复点 · f3e9373 阅读采集接线

LibraryView 预载与 VolumeText 直接打开共享 VolumeSnapshot.open。段落与来源一起传递，摘要不符拒绝打开。停留与批注共用 capture，仅完整引文可获版本，旧摘录重读和旧批注编辑不补记。专项探针直接调用上述方法，核对错书拒绝、摘录编码重载、批注版本与旧记录不补记。未改界面，无手势录像。尚未验收真实界面操作、真机、EPUB 和建议展示。

[#398](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398) 成功。[Duo iPhone19,4](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398/job/156645090771) 和 [iPhone 17 iPhone18,3](https://github.com/jinzhx2026/duo-reader/actions/runs/50762497398/job/156645091132) 均在 iOS 27.3 模拟器启动并输出 F04 READ CITATION PASS。验证分支仍为 1dfef5b。

下一步用自编 EPUB 验证内存解析，走书架打开、停留、批注、退出后重开，核对落盘版本和旧记录，Duo 优先，iPhone 17 对照。涉及界面改动保留原速连续录像。建议逻辑仍限 CI，接展示前复核两侧原件和版本，不自动合并。

## EPUB 进程重开 · 805fa89

[#399](https://github.com/jinzhx2026/duo-reader/actions/runs/50765016523) 待核验。临时 CI 应用在隔离目录准备自编 EPUB，直接进入正式 VolumeText，XCUI 停留、双击、输入、保存，终止后重新启动。新进程进入阅读页之前检查磁盘 plist、版本与出处，等长替换后核对旧键与新键均无建议，还原后再打开笔记。通过标准为两端 F04 EPUB REOPEN UI PASS 与不同 PID。既有 F04 READ CITATION PASS 不能替代本批证据。没有更改产品界面，未覆盖书架选书或真机。
