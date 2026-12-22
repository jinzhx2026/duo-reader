# E06 · 要点原句与出处

专项 codex/e06-takeaway-sources，从 codex/duoreader-verification 1dc9c7c 分出。最新产品提交 1223a25。仅专项 Linux Swift 通过，未接入验证分支，ROADMAP E06 仍为部分。

## 正式路径与范围
- LibraryView.visitAtlas → ReadingSource.imported 从缓存摘录与笔记组成候选。StarAtlas 的“要点”及无可用主题时共用 excerpts，标签为“原文摘选”。KnowledgeMap.extract 在建图或刷新时挑选最多五句，按主题、重点和句型计分，按原书及段序输出。同句去重、固定版上限已有 KnowledgeTests 覆盖，E05 验驻留和进度，F05 按书与主题核对出处，均未直接覆盖这张卡的文字和操作。
- 固定版默认已访问、书签或批注页可参与，单书确认“显示全书”可临时纳入未读页，返回后恢复原范围。摘录与进度分离。主题双段对照的 AtlasCard 另有“用 Apple 智能归纳”按钮和 desk.localInsights 判断。要点本身不调用该入口，未加云端、自动弹窗、章末推荐或重写生成。没有将用户笔记当作摘要文字。
- 基线直接展示 graph.takeaways，未复核导入书。80b48b6 只将出处、原句和操作整体交给 F05 checkedTopic(item.quote, [item.source])。全馆入口传 citationStore，导入行按当前馆藏、原件、段号、版本、逐字原文和批注复核。拒绝时沿用已有不可用状态，不给原句或操作。未改变排名或用下一条递补。1223a25 将命中批注纳入 AtlasTopicCheck.Request 的相等条件，防止原地撤回笔记后同地址同文字复用旧结果。此检查也供主题和比较使用。

## 配对证据
运行 `python3 -B ci/e06_excerpts.py`，Ubuntu 24.04，按摘要固定官方 Swift 6.2.3，容器禁网且仅挂载临时只读 Swift 输入。
1. [#1 · 1655452](https://github.com/jinzhx2026/duo-reader/actions/runs/50933495266/job/157231501232) 基线编译通过但七种状态错误显示原句和按钮。覆盖未访、缺采集版本、错误版本、原句不同、退馆、文件不可用、仅有的笔记撤回。
2. [#2 · 80b48b6](https://github.com/jinzhx2026/duo-reader/actions/runs/50933738486/job/157232335922) 同一测试，七种均隐藏，有效与恢复对照保留书键、第 3 段和原句。
3. [#3 · 8c182d4](https://github.com/jinzhx2026/duo-reader/actions/runs/50934027719/job/157233306928) 新测原地编辑，删除笔记并刷新图，重新核验为 false，但 ForEach 行及任务标识相同。模拟留在原视图的状态复用失败。
4. [#4 · 1223a25](https://github.com/jinzhx2026/duo-reader/actions/runs/50934293909/job/157234194631) 相同测试通过，原地撤回后任务标识变化。固定版 7 页合成书默认 2 页 → 全书 5 条 → 默认 2 页。来源顺序、逐字引用、笔记文本隔离、记录和段锚不变。未观察到要点路径直接调用模型或网络服务。

## 边界与下一步
Linux 直接编译正式 KnowledgeMap、ReadingRecord、CitationReview.eligible、AtlasSourceCheck.load、AtlasTopicCheck.matches 与请求标识。要点视图去掉样式后用值接收器表示可见文本与按钮，传入实际核验布尔值。模拟馆藏与文件打开，未验物理字节、SwiftUI 渲染、真实任务调度或触控。检查是触发式，未实现原件变化的持续监控。候选本身仍可包含无效项。F05 要求 record.seen 包含段号，VolumeText.keep 对导入只写首次访问标志，后续有有效摘录的段也可能无法展示。没有放宽该边界。

仅当有明确 27.3 条件再从全馆→星图→要点，先 Duo 后 iPhone 17，核对空状态、可见原句、真实返回定位、原地撤回、恢复重核及多卡重复验书成本。另测共用的主题与对照入口。保留未剪原速录像。iOS 类型检查、模拟器、跨屏、真机、人工完整观看及 Apple Intelligence 未验，不把断网替身当作真机审计。

## 后续段驻留对照 · codex/e06-dwell-sources 自 498c4f9
复用 E05 虚拟时钟，从 VolumeText 提取 keep、恢复、1.4 秒驻留、实际 capture 和 UserDefaults 落盘，接现有 F05 load / matches 及 E06 卡片。第一段初始化，第二段 1399 ms 取消后仅写批注，第三段在分词中取消再正式驻留 1400 ms。新建阅读器重载，移出/恢复模拟馆藏，再驻留首段。对照段号、原句、版本、seen、书架位置与顺序。先测基线，不派 macOS。
