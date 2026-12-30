# TXT/EPUB 成对快照：当前 typed 组合与只读投影候选（休眠源码）

已通过的 [实际 extracted Foundation loop 7/7](https://github.com/jinzhx2026/duo-cloud-ci/actions/runs/52665363759) 只验证成对 legacy/display 行生成；旧段落不变，额外符号行 legacyIndex=nil。并非真实 ZIP/Files/SwiftUI。

在 `da2edb05cf8ab476d520bd337de8946b74c38943`，对八个精确公开输入回放现有 61 个 PersonalShelf 修改（typed、听书、A06、非零 EPUB 保护），现有 selected `6084318f260f8bd03c934cc2d9500080281b173f`。随后从原 owner PAIRED_SNAPSHOT.review.json 取 2 个 donor 修改，精确输出 `fabe5730d844c85c3440d2e51b1db861e40d8baa`；另外 restrict 2 个修改将 displayRows 和 openPaired 设为 private，输出 `c23249ceb39224b707fbfde10e690755275f382f`。根实际检查每阶段 Git blob、逐段逆向及 65 edits 全 inverse，ImportedBook 的 actual donor 6 edits 输出 `8141fb112613c05b50f1272211b5e86933bfbb3b` 也独立正反吻合。仅休眠组合，不启用、不暴露新的配对 reader 调用入口。

新增 [pure Foundation projection](PairedLegacyPreviewProjection.swift) 与 [源夹具](PairedLegacyPreviewProjectionFixtures.swift)：精确 key/digest/revision（UTF-8）、old/paired legacy 行数组及 headings、连续 legacyIndex 和重复正文索引区分、实际当前 owner opening/progress/legacyIndex/原段确证。显示消费者只收到 String 数组，不附写入索引、导航地址或 owner callback。额外根 guard 禁止空/边缘空白/超过350个 Character，以及 nil legacyIndex 含字母数字，防止明显不可能来自当前 paired loop 的行；仍不证明任意 nil 行的来源真实性，caller 必须直接传真实同原件验证的 paired parser 输出，不能任意组装。17 抽象投影模型由独立代理实际通过；新 Swift 夹具 16 precondition 调用位置（未执行），包含错误 key/来源/编码、同文不同段、异常映射、旧代和伪 nil 行。尚未编译此 helper / fixture。

**真实接入仍有阻塞：** 当前 VolumeText 的 geometry onChange、dwell、close、settings、lamp、note、onDisappear lease retirement 都可能触发真实生命周期写或退租，不能假定盖一个 sheet/overlay 安全。必须由真实 owner 管理单一只读 presentation，准确已观察到原 legacy anchor、无待恢复/设置/听书/笔记，冻结整个自动写界面，包括所有 callback；返回只核对 unchanged owner 和已冻结位置，不以显示行号 keep/seek/write、不重借旧 lease，源或 owner 变动则退休；同句/冷启/跨页实际验证另行。未新增 UI 入口、未迁移、未改旧默认。
