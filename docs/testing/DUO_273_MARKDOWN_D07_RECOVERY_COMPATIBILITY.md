# Markdown 与 D07／D10 归档恢复兼容门槛（未接入）

截至 2026-12-28，独立 Markdown 文件描述符方案已通过 [Apple 纯 Swift 夹具](https://github.com/jinzhx2026/duo-reader/actions/runs/52252633761)，并精确映射为 [单文件候选](../../ci/markdown-archive-recovery-nofollow-product-mapping-draft/README.md)。此结果不代表实际 Files 选件、正式 App、目录事务或原片通过。先保持当前四格式（TXT / DOCX / EPUB / PDF）恢复规则，不能把独立旧同步恢复逻辑整块覆盖到 D07/D10 的异步事务。

## 现有行为保留
| 场景 | 严格条件 |
|---|---|
| 同格式现有馆藏，原件健康 | 核对供件及原件字节、摘要、普通文件类型，两次检查目录代次；仅在成功后消耗准确供件，保留原记录与书源。 |
| 同格式归档，原件缺失 | 只有准确供件且已证实目标确实不存在时才允许不覆盖补齐，再经原有全选、代次和一次 manifest 提交。代次失效或提交失败时不声称文件与目录事务同时回滚；保留已验证原件。 |
| 原件已损坏、链接、不明状态 | 拒绝，不覆盖、不删除、不建立新记录；异常不是缺失。 |
| 人工恢复，缺失或任一选项无效 | 无准确供件不能修补；整批拒绝，不部分恢复。 |
| 首次导入与遗留原件 | 保持 D04 不覆盖门槛和已验证健康孤立文件的处理；不得用同长度代替摘要。 |
| 跨格式相同摘要（TXT↔MD） | 延续现有同格式限制；兼容方案必须先拒绝，不自动重标、转换、删除或建立重复记录。是否改变格式冲突政策另行确定。 |

## 独立 Markdown 候选下一步
- .md 的 1 MiB 范围、严格 UTF-8 原字节往返、非空、无 NUL 需要在同一已验证的字节快照上一起证明。不得再次按路径读取不同文件。私有补齐临时名 original 不得误用为格式判断依据；以准确规范原件名为准。
- 仅真实本地 Files 入口具有候选准入；source=nil 不是来源授权。保持 Share／OS Open、D07 隐藏 EPUB 供件与 BookSource 的既有独立范围。
- 同一 O_NOFOLLOW 文件描述符验证终端普通文件、大小、摘要及读前读后身份；不声称证明祖先目录或提交后路径变化、崩溃恢复。
- 保留 D10 catalogGeneration、计划戳、全选一次 manifest、D04 不覆盖、D07 source/key 精确交接。删除仍只允许已验证末端文件，不递归、不扩大格式白名单。
- 先用自编合成材料分别验同格式健康、明确缺失、相同长度篡改、无效 UTF-8、NUL、跨格式相同摘要、变更代次、授权范围及已存在书源。真实系统 Files、目录/正文读回、普通机与 Duo 的原片另测。不与选取 40 路径组合候选直接合入。

候选与依赖：[现有 Markdown 归档恢复](../../ci/markdown-archive-recovery-draft/README.md)、[单文件 no-follow 映射](../../ci/markdown-archive-recovery-nofollow-product-mapping-draft/README.md)、[D07 隐藏供件保护](../../ci/d07-hidden-provider-publication-draft/README.md)、[D07 独立组合](../../ci/d07-selected40-composition-draft/README.md)。这是待复核的兼容方案，不是新功能已经集成、原生验收或格式政策授权。
