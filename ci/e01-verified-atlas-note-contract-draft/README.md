# 导入星图 · 完整原段投影与显式核验笔记事务（设计 + 休眠纯模型）
  
冻结正式 d1718f8f2e13a3acc1d662e35d49d98f90da9a96 的九份相关源码，见 source-pins.json。此前 [临时保护](../e01-imported-atlas-note-route-draft/README.md) 尚未合入，仍为真实直接编辑协议实施前的保守路线。本项不修改正式 Swift、工作流、来源许可，不产生真实笔记、证明或文件操作，不解决历史受损记录。两条独立设计汇合如下。

## 1. 来源与个人笔记分离

在既有 AtlasSourceCheck.load 内部返回只读 `VerifiedAtlasBundle`（volume/key/title/revision/current full rows/捕获的原始持久 Data 与严格 decodedRecord）而不是由 UI 自造。保持 CitationReview.eligible 现在的完整段 UTF8、owned.SHA/revision、段数、已见或有精确 dwell 的附加访问资格（原本要求 seen 非空）；不把整个新解析文档、相似字符串、短摘录或没有版本的旧记录扩大成可核验来源。仍比较 await 前后同一原始记录 Data、volume、取消状态，补 store 锁／活跃世代。
  
构图只以 bundle 中确实合格的完整原段为 canonical row；从固定词汇和字面匹配得主题，完整 row 与私有 note.quote 分开保存。仅当前 row 逐 UTF8 相等、revision 相等且同一持久记录的合法 annotation 参与来源显示、主题权重；来源无效的个人笔记保留在原记录的私有列表（明确暂无来源），不以其覆盖独立有效的原段或排名，不展示未经核验的 source quote/action。现有 checkedTopic 同 row 与注释、原文开回、目录、K2 等门槛仍有效，须逐调用点核查；不能从投影精简记录回写持久层。独立有效摘录存在才承诺删笔记后保留原段；note-only 原段证据没了可以消失，不能自动造访问或补摘录。

## 2. 双阶段、单次编辑凭据（只在用户明确保存时写入）
  
`begin(address, expectedVisibleRowBytes, existing annotation slot)`：从严格源 bundle 再确认确切 key/title/page/revision/完整 UTF8、既有原始 record Data、store epoch/volume/未锁/页面活跃和取消状态。只在确实新建（存量 note 不存在且有独立已访问的完整摘录）或既有完整已认证 note 才允许**验证路径**。凭据由内部唯一世代持有，不由 UI 传入 rev/quote 作证明；既有 nil subject 保持 nil，不把当前主题回填；新建明确选题才容许该词在原段字面出现，否则拒绝或明确无主题。旧或格式损坏 note 不因文件匹配升级，原个人内容保留；私有内容修改、删除的迁移政策另行明确，不展示或重新认证来源。

`commit(ticket, intent: Save(text, important) | DeleteConfirmed)`：真实 Swift 需要新的 pending/result UI，不用原 ReadingNote void 回调立刻 dismiss。再次对确切 volume/source bytes、完整 row、原始 record Data 严格解码、预期旧 note、store revision、当前编辑凭据与取消状态做核验。所有 await 后、同一 MainActor 临界段再次比较并消费一次性凭据；新且有效时由内部为完整 row 传入真实 verified revision，已认证原段编辑保留旧证明、optional subject，禁止重新认证 legacy、禁止缩短 quote、空且非重点不隐式删除，删除必须明确确认且已有合法 note。仅修改 annotation（不是 VolumeSnapshot.capture/remember/visit/position），不重写摘录、已读或最近位置。编码后提交并核回读，成功才发布正式新 bundle／重排名；失败保留原持久记录及草稿可取消，不能乐观地先改 in-memory 图。

## 3. 目前能确定的模型与仍需解决的工程边界
  
`python3 ci/e01-verified-atlas-note-contract-draft/model.py` 实际 Linux Python3.12.16 38/38纯合成控制；`python3 ci/e01-verified-atlas-note-contract-draft/verify_sources.py .` 17/17 冻结源码事实检查。模型以自编短 TXT 字节、SHA 与完整 row、合成 JSON 记录、单 owner session 及明确 intent 表示边界，不是 Swift Codable、实际解析器/文件锁/UserDefaults/并发或持久回执。包括：
- 真同源新建、全文 proof/不改其余状态、既有 nil subject/原 quote proof、不丢独立原段、显式删除及仅笔记证据删除不补造；
- 无证明的旧/短 quote 保持私有不重认证、规范等价但 UTF8 不同拒绝、等长文件替换、wrong key/page/title/revision/filename、锁定、无 seen/独立来源/dwell、损坏记录；
- 过期／重复／取消 ticket、同 actor 原始 Data 或 store epoch 改变、有效新 editor、空保存及不存在删除拒绝，未写入就不能宣称保存。

工程尚待解决：Data CAS 与现有 store.revision 只能提供保守的进程内拒绝；同字节 ABA、交叉写入需所有读书／笔记 writer 共用 per-book mutation generation/所有权，外部文件修改与 detached digest 检查之间的 TOCTOU 需实际协调的不可变 source/事务策略，不能宣称全局原子。UserDefaults.set 回读不是崩溃/冷启耐久证明。未来 Swift 实现先冻结相关源，独立审查所有 caller 与 actor 边界，再测真实 TXT/EPUB、同段多主题、原生书内/星图新建/编辑／删除、归架冷启动、替换/取消/并发拒绝、真实原片及同次持久 bytes；固定样书普通编辑保留。临时导航保护在完整协议与原生通过之前不应被撤回。
