# D04 独立严格 Files 接入与待核对列表（休眠审查）

基准 d47c8fd55d278680c34cc37ed590ad9e1f20786b。本文仅记录真实入口与最小接入计划，不修改产品、源权限、目录、读取记录或 CI。关联 [拒收边界](README.md)、[合成文件系统夹具](PENDING_FILESYSTEM.review.md)：后者已独立测试通过，只能证明合成目录和第二进程在同一已打开根描述符下的安全隔离，不是实际 app 权限、冷启或恢复列表。

## 源码锚点

- `DuoReader/PersonalShelf.swift` ad378abbd5e015fba5a144a9e52a29a7a9bcb516，L44–78：`ShelfDocumentPicker.makeUIViewController` 真实系统 picker，`asCopy: true`、允许多选；现有 EPUB UTType 使用 `?? .data`。`Coordinator.resolve` 清空 completion，上报一次选取或取消，但没有以实际 controller 对象身份绑定该回调。正式旧路线保持原样。
- `DuoReader/LibraryView.swift` 73ee907b5a7f391022f3b0da3a3c312057e6f882，L467–505：`requestLocal` 将 `importAfterShelf=true`，关闭馆藏后打开已有 `localPickerOpen` sheet；真实选择闭包调用 `collection.receive(urls)`。`onDismiss` 也可能在没有 delegate 的情况下发生，不能视为选取成功。另有 `personalSelection` 会在馆藏 dismissal 后自动 fly。
- `DuoReader/CollectionStore.swift` 523db497f38d35e92b6376ee8553f51204928efb，L651–661 广域 receive；L703–736 copyLocal/collect/enqueue，只自动扫描 BookInbox.folder 和 Incoming；L734–827 drain 与失败清理。新严格支路不借用通用队列及 catch。
- `Config/Inbox.swift` 0e6f368320920423655ba791a42f6beeea5a2253，`BookInbox.stage` 使用调用者文件夹和 UUID 文件名，但路径复制、目录拥有者及所有格式原字节同一性仍需独立核证。
- 真实候选 owner/提交依赖：`ci/d04-first-import-collision-draft/first-import-collision.patch` 0c6e90e0442eb59aec55fd827e5273aebfd44c3a；`ci/archive-transaction-draft/archive-transaction.patch` e6e7135ec7d341045b5a4d5177ac0712e919e08c；严格 EPUB/DOCX 模式分别 6426509ad4ce2c86391ab35d0e3bdfdde0160948 / 4a7e82c471f9b02b02ffb3bf277bcee506382caa。这些休眠文件不得被当成已部署事务。

## 最小修改边界（仍关闭）

1. 增加明确用户选择的独立入口，例如“严格核对新书（EPUB / DOCX）”。仅由馆藏现有控制发起，复用**同一** Library 本地 picker sheet，保留原有普通 route。单独区分 picker intent，不能用全局 `receive` 扩展其它路由，不能用两个竞争的 modal。用户再次选择旧路径仍保持原行为；禁止后台 `collect`、Share、下载、OS Open 自动转入。
2. 新严格 intent 只列出实际 iOS 成功解析的 EPUB/DOCX UTType，不得退回 `.data` 或广义文本类型；若指定类型无法解析，明确不可用并停止，不能构造空的无效 picker。仅支持单份文件，不接受混选后假称整批拒收。实际 UTType 可见/系统 Files 选取仍需设备验证。
3. 由真实 MainActor owner 生成一次 request，并在实际 `makeUIViewController` 绑定**该 controller 对象身份**（不能拿 URL、id 字符串或布尔当 controller 证明）。真实 `didPickDocumentsAt` 只有同一 owner/request/controller 且未消费，才能交付精确一份被选的本地原件；先消费回调许可，重复/错误控制器/旧会话/取消/空输入均不建立暂存。沿用 D09 已审查的 controller identity seam，用实际 UIKit 委托观察，不能生成伪造回调。onDismiss 仅撤销未消费的 presentation；已被真实选取承认的 request 进入独立 staging owner，在此后 picker 关闭不等于该 stage 被丢弃。新 root/导航状态变化则 fail closed 并保留已拥有字节；禁止自动重开或替旧任务补开。
4. 新 `receiveStrictNewFiles` 只能接收真实 owner 的一次性选取许可（禁止裸 URL 替代），并建立 app-owned `AdmissionPending` 私有暂存 descriptor/leaf 与不可变 bytes/digest 的精确联系。严格要求 regular、no-follow、有界大小（EPUB 128 MiB / DOCX 8 MiB）及真实根/owner/leaf 身份。不调用通用 enqueue/pending/drain，不改变现有两个扫描目录及 Share provider 目录。旧同摘要/同格式 live 或 bin 使用已有 D04 重复/恢复规则，不严格重验或升级；异格式冲突保留旧对象、不覆盖。仅确认 absent 的新源开启严格判定并绑定当前 catalogGeneration；最终无覆盖发布、原件复核、单次目录提交与同一 stage 释放仍需实际 D04 owner。拒绝走局部 disposition，不进入旧失败删除。
5. 恢复列表单独置于真实馆藏管理内，不是普通书籍列表或阅读入口。只展示私有待核对目录中本 owner 独立验证的 leaf 与安全摘要描述，例如“待核对原件”；已验证拒收原因可用于具体提示，未知归属/缺收据或变动则“待核对”，不能据名称自动认证、读内容、重试、打开或删除。实际查验当前身份后可展示给用户自己的名称/大小，不把路径或原文写公开日志。不纳入搜索、阅读历史/批注、目录变更及自动入馆。明确导出、重新申请和用户清理是后续独立受管操作，不能靠恢复列表或 modal 消失自动执行。未具备用户可恢复入口时，不正式启用这一持有用户副本的功能。

## 下一实际验收

按真实 Files 入口验证正常选取、取消、另一个控制器的回调、重复回调、重建/关闭 picker、旧请求迟到、切换普通/严格模式；拒收保留待核对副本且无目录/索引/arrival 或阅读记录写入；真实重启后不自动扫入，未知 leaf/身份变动不被自动打开。正例新合法原件精确字节、旧同摘要兼容重复、D04 提交失败与 generation 变化均独立核验。对现有普通 TXT/PDF/EPUB/DOCX、Share 和 OS Open 不做入口/类型扩展。真实设备 UI 与原片、用户恢复/导出另行验收。本文件没有编译、运行或创建实际目录，不将过去的合成夹具通过提升为正式验收。
