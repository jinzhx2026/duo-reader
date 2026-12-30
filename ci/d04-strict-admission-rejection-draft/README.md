# D04 新格式拒收原件保留（休眠审查）

审查基准：d765bf5cd78df357acaa228369087de9fdc29c45。此文件只记录最小接入边界和拟验收项；不创建真实目录、不添加工作流、不启用严格解析、不修改 App/Share/OS Open，不触碰真实馆藏。已有格式与旧馆藏默认仍按现有逻辑。

## 精确源边界

- `Config/Inbox.swift` blob 0e6f368320920423655ba791a42f6beeea5a2253：`BookInbox.stage(_:into:fallback:)` 由调用者选择目录，把系统提供的 URL 保存为 UUID 前缀文件；普通暂存并未证明所有格式的提供者最终原始字节都一致。
- `DuoReader/PersonalShelf.swift` blob ad378abbd5e015fba5a144a9e52a29a7a9bcb516：`ShelfDocumentPicker` 实际系统选择器 `asCopy: true` 与 delegate 选择/取消事件；不能以 sheet dismiss 或 URL 后缀代替真实选择事件。
- `DuoReader/LibraryView.swift` blob 73ee907b5a7f391022f3b0da3a3c312057e6f882：`ShelfDocumentPicker { urls in ... collection.receive(urls) }` 为现有馆藏 Files 完成入口；普通 OS Open/Share 不经过这条新授权。
- `DuoReader/CollectionStore.swift` blob 523db497f38d35e92b6376ee8553f51204928efb：`copyLocal` L703 暂存到 `root/Incoming`；`collect()` L724 只扫描 BookInbox.folder 和 Incoming；`drain()` L734–827 目前先解析文件，再单独读摘要，随后匹配 live/bin，再复制原件、写目录；通用 catch 会删除失败 EPUB 及部分其他输入。现成路径不能直接插入严格拒收，否则可能覆盖原有读者兼容、删除唯一剩余暂存，或重启后反复进入扫描。
- `ci/d04-first-import-collision-draft/first-import-collision.patch` blob 0c6e90e0442eb59aec55fd827e5273aebfd44c3a 与 `ci/archive-transaction-draft/archive-transaction.patch` blob e6e7135ec7d341045b5a4d5177ac0712e919e08c：已有休眠可信原件 proof、同根私有暂存、无覆盖 link、catalogGeneration、live/bin 全局唯一性及成功提交后核验并释放暂存。未证明整个正式 App 已安装此组合。
- EPUB 严格独立源码：`ci/epub-opf-explicit-identity-mode-draft/recipe.json` blob 6426509ad4ce2c86391ab35d0e3bdfdde0160948；DOCX 严格独立源码：`ci/docx-embedding-path-case-draft/recipe.json` blob 4a7e82c471f9b02b02ffb3bf277bcee506382caa。现有 default 继续旧行为，不能无条件加严格参数。此前真实 FoundationXML 和 WordPackage 核心通过不等于真实 Files 入库。

## 最小拟接入（保持关闭）

1. **实际回调所有权**：仅真实馆藏 Files 委托成功且同一已承认选择会话可申请严格新入馆请求；明确选中一份合法类型源，取消/过期/重放/冒用均不建立此请求。旧 `receive`、Share、OS Open、下载、后台 sweeper 完全不扩容。合法老格式路由保持旧行为；若混合类型批次无法单独绑定，拒绝新增严格支路，而不是声称整批未发生任何旧操作。
2. **先隔离，不再迁移拒收文件**：从该已承认入口向新的私有同根目录 `AdmissionPending` 暂存已拥有副本，而非先放 Incoming 再移动出队。目录需真实 owner/权限、无符号链接、同根且不覆盖，叶与请求一一对应。仅该明确请求可以把其已验证暂存入严格新入馆队列；目录不纳入 `collect()`，不新增自动扫描、下载或共享入口。读取时应使用同一不可变有界 regular/no-follow descriptor snapshot，绑定实际 owner/request/leaf/file identity/digest；不将保存后路径当作原始系统提供者字节真伪的证据。源不可核对则不承认、保留所拥有的字节，不声称已有完整原件。
3. **先鉴别旧原件，再严格新入馆**：在主线程真实目录 owner 检查 canonical digest、格式、全局 live/bin 状态及唯一性；既有同 digest/format 进入已验证 D04 原重复/恢复路径，不调用新严格模式，不重排旧段落/笔记/缓存；同 digest 不同格式保留旧内容，不 relabel、overwrite、auto-open。只有确认为真正新增的源才绑定 catalogGeneration，并用同一冻结 bytes 调用显式严格 EPUB OPF 或 DOCX embedding 检查（其它解析路径仍 default）。无有效归属/暂存 proof 不得创建新记录。
4. **拒收是一个显式结果，不进入通用 catch 清理**：严格解析拒绝时，在新分支内局部处理并返回，显示例如“无法入馆：EPUB 章节标识冲突，已保留待导入原件。”或“无法入馆：DOCX 含暂不支持的嵌入目录，已保留待导入原件。”仅在确实保留已验证副本时才使用该提示。目录与派生记录、arrival、阅读记录均不变；不删除提供者原件、不删除唯一剩余暂存、不自动移动或尝试修复。请求结束但安全暂存保留。
5. **重启恢复和提交**：真实提交路径仍须 D04 的重新核证同一个 active request/owner/bytes/proof、未变化的目录 generation、live/bin 仍无关系、无覆盖发布并复核归档字节，然后一次目录提交。恰当提交成功后才释放那一个已验证暂存；目录提交失败或所有权不明确则保留原件和已拥有暂存，不自动删除归档孤儿。重启仅允许显式用户查看待处理副本列表，不自动入馆；任何未知/损坏归属信息一律待核，不猜测 owner、不复活旧请求。必须有真实可理解的可恢复列表、独立可验证的导出/新授权重试路径，才允许正式持有用户副本；在明确授权的处理流程外绝不自动删除。仅建立目录不会提供这些能力，此草案不声称已接入。

## 拟核验（非已通过）

- 真实 Files 选择明确回调与取消/空结果/旧会话/重复回调，在真实 app owner 下只建立合法一次请求；不以关弹窗代表选择。
- 独立合成 EPUB 重复 OPF ID、DOCX 大写 embedding 目录均在新严格模式拒收，默认旧模式不变；真实拒收信息、同一 stage identity/摘要及原字节存在；无 catalog/index、arrival、笔记、读取状态增写。
- 拒收后 collect 多次、应用关闭冷启，目标副本逐字节不变且不回到自动队列；找得到受管待处理副本，只有新授权重试/导出才会动作；未知/改 inode/改 bytes/丢 metadata 均拒绝自动晋级或清理。目录/成员 scope 不明时 fail closed。
- 已有同摘要书（包括历史 malformed）仍按旧兼容规则可打开，重复导入不能新严格拒收或自动升级/降级；bin 同摘要遵循独立既有 D04 恢复；不同格式不覆盖。
- 新合法 PocketOrbit/长 DOCX 正例，新提交前后的 staged/archived 字节和 digest 相同；人造 competing generation、copy/manifest 保存失败，保留 stage、旧目录和他人文件，不能由迟到的 callback 完成新请求。
- 旧 TXT/PDF/EPUB/DOCX、Share/OS Open、Incoming/BookInbox 扫描列表和原路由回归；无新增后台导入。真 iPhone17/27.3 首次实际 Files 测试及针对性原始录屏独立完成。以上是未来验收清单，不是新测试或原生通过。

**当前结论**：此源审查不启用 parser strict、也不引入真实 staging 目录。必须先实现并审查 D04 受管回调、真实暂存所有权、目录提交和可恢复列表，再做完整编译/原生验证；不把现有 standalone 核心通过视为实际入馆。
